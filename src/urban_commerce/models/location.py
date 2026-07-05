"""Bangkok location intelligence scoring."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from urban_commerce.features.location import minmax_score
from urban_commerce.ingestion.schemas import CURATED_COLUMNS
from urban_commerce.utils.duckdb import connect


@dataclass(frozen=True)
class LocationScoringResult:
    scored_locations: int
    top_location: str

    def __str__(self) -> str:
        return (
            f"Location scoring complete. Scored locations: {self.scored_locations}; "
            f"top location: {self.top_location}."
        )


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _write_replace(con, table_name: str, frame) -> None:
    con.register("frame_to_write", frame)
    con.execute(f"create or replace table {table_name} as select * from frame_to_write")
    con.unregister("frame_to_write")


def _save_artifact(model_dir: Path, payload: dict) -> None:
    model_dir.mkdir(parents=True, exist_ok=True)
    try:
        import joblib

        joblib.dump(payload, model_dir / "location_model.joblib")
    except ModuleNotFoundError:
        pass


def _train_price_model(listings):
    feature_columns = [
        "latitude",
        "longitude",
        "minimum_nights",
        "availability_365",
        "number_of_reviews",
    ]
    clean = listings.dropna(subset=["price"]).copy()
    if len(clean) < 30:
        return None, None
    from sklearn.ensemble import RandomForestRegressor

    model = RandomForestRegressor(n_estimators=150, random_state=42, min_samples_leaf=5)
    model.fit(clean[feature_columns].fillna(0), clean["price"])
    importance = dict(zip(feature_columns, model.feature_importances_, strict=True))
    return model, importance


def score_locations(db_path: Path, model_dir: Path, top_n: int = 25) -> LocationScoringResult:
    import pandas as pd

    con = connect(db_path)
    try:
        listings = con.execute(
            """
            select *
            from fact_property_listings
            where neighbourhood is not null
            """
        ).fetchdf()
        if listings.empty:
            raise ValueError(
                "fact_property_listings is empty. Run build-warehouse with "
                "Inside Airbnb Bangkok data first."
            )
        poi = con.execute("select * from fact_poi_features").fetchdf()
        listings["price"] = pd.to_numeric(listings["price"], errors="coerce")
        listings["latitude"] = pd.to_numeric(listings["latitude"], errors="coerce")
        listings["longitude"] = pd.to_numeric(listings["longitude"], errors="coerce")
        listings["minimum_nights"] = pd.to_numeric(listings["minimum_nights"], errors="coerce")
        listings["availability_365"] = pd.to_numeric(listings["availability_365"], errors="coerce")
        listings["number_of_reviews"] = pd.to_numeric(
            listings["number_of_reviews"], errors="coerce"
        )
        listings["reviews_per_month"] = pd.to_numeric(
            listings["reviews_per_month"], errors="coerce"
        )
        neighborhood = listings.groupby("neighbourhood", as_index=False).agg(
            median_price=("price", "median"),
            listing_count=("listing_id", "nunique"),
            avg_availability=("availability_365", "mean"),
            review_count=("number_of_reviews", "sum"),
            reviews_per_month=("reviews_per_month", "mean"),
            avg_latitude=("latitude", "mean"),
            avg_longitude=("longitude", "mean"),
        )
        if not poi.empty:
            poi_grouped = poi.groupby("neighbourhood", as_index=False).agg(
                poi_count_total=("poi_count_total", "sum"),
                food_count=("food_count", "sum"),
                retail_count=("retail_count", "sum"),
                transit_count=("transit_count", "sum"),
                park_count=("park_count", "sum"),
            )
            neighborhood = neighborhood.merge(poi_grouped, on="neighbourhood", how="left")
        for column in [
            "poi_count_total",
            "food_count",
            "retail_count",
            "transit_count",
            "park_count",
        ]:
            if column not in neighborhood.columns:
                neighborhood[column] = 0
            neighborhood[column] = neighborhood[column].fillna(0)

        demand_proxy = (
            minmax_score(neighborhood["review_count"])
            + minmax_score(neighborhood["reviews_per_month"])
            + minmax_score(neighborhood["avg_availability"], inverse=True)
        ) / 3
        price_score = minmax_score(neighborhood["median_price"])
        poi_score = minmax_score(neighborhood["poi_count_total"])
        supply_score = minmax_score(neighborhood["listing_count"])
        neighborhood["demand_score"] = demand_proxy
        neighborhood["price_score"] = price_score
        neighborhood["poi_score"] = poi_score
        neighborhood["opportunity_score"] = (
            (0.40 * demand_proxy)
            + (0.25 * price_score)
            + (0.25 * poi_score)
            + (0.10 * supply_score)
        )
        neighborhood = neighborhood.sort_values("opportunity_score", ascending=False).head(top_n)
        neighborhood["rank"] = range(1, len(neighborhood) + 1)
        neighborhood["run_ts"] = _now()
        neighborhood["model_name"] = "weighted_location_score_v1"
        output = neighborhood[
            [
                "run_ts",
                "neighbourhood",
                "opportunity_score",
                "demand_score",
                "price_score",
                "poi_score",
                "median_price",
                "listing_count",
                "avg_latitude",
                "avg_longitude",
                "rank",
                "model_name",
            ]
        ][CURATED_COLUMNS["model_location_scores"]]
        _write_replace(con, "model_location_scores", output)
        price_model, importance = _train_price_model(listings)
        _save_artifact(
            model_dir,
            {
                "model_name": "weighted_location_score_v1",
                "price_model": price_model,
                "price_feature_importance": importance,
                "score_formula": "0.40*demand + 0.25*price + 0.25*poi + 0.10*supply",
            },
        )
        top_location = str(output.iloc[0]["neighbourhood"]) if not output.empty else "n/a"
        return LocationScoringResult(scored_locations=len(output), top_location=top_location)
    finally:
        con.close()

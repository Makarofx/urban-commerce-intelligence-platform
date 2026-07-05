"""FastAPI application for model outputs and scoring."""

from __future__ import annotations

import math
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from urban_commerce.config import ProjectPaths
from urban_commerce.models.forecasting import FEATURE_COLUMNS
from urban_commerce.models.growth import NUMERIC_FEATURE_COLUMNS
from urban_commerce.utils.duckdb import connect, table_exists

DB_PATH = Path(os.getenv("URBAN_COMMERCE_DB_PATH", ProjectPaths.from_env().db_path))
MODEL_DIR = Path(os.getenv("URBAN_COMMERCE_MODEL_DIR", ProjectPaths.from_env().model_dir))

app = FastAPI(
    title="Urban Commerce Intelligence Platform API",
    version="0.1.0",
    description="Prediction and scoring API backed by DuckDB model output tables.",
)


class DemandPredictionRequest(BaseModel):
    item_id: str
    store_id: str
    date: str = Field(description="Forecast date in YYYY-MM-DD format.")
    lag_1: float | None = None
    lag_7: float | None = None
    rolling_mean_7: float | None = None
    day_of_week: int | None = Field(default=None, ge=0, le=6)
    month: int | None = Field(default=None, ge=1, le=12)
    sell_price: float | None = None


class ChurnPredictionRequest(BaseModel):
    customer_id: str | None = None
    recency_days: float | None = None
    tenure_days: float | None = None
    order_count: float | None = None
    monetary_value: float | None = None
    avg_order_value: float | None = None
    lifecycle_segment: str | None = None


class LocationScoreRequest(BaseModel):
    neighbourhood: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


def _ensure_db_exists() -> None:
    if not DB_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail=f"DuckDB database not found at {DB_PATH}. Run build-warehouse first.",
        )


def _pd():
    try:
        import pandas as pd
    except ModuleNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail="pandas is required for API feature-based prediction.",
        ) from exc
    return pd


def _load_forecast_artifact() -> dict[str, object] | None:
    artifact_path = MODEL_DIR / "forecast_model.joblib"
    if not artifact_path.exists():
        return None
    try:
        import joblib
    except ModuleNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail="joblib is required to load forecast artifacts.",
        ) from exc
    return joblib.load(artifact_path)


def _load_growth_artifact() -> dict[str, object] | None:
    artifact_path = MODEL_DIR / "growth_model.joblib"
    if not artifact_path.exists():
        return None
    try:
        import joblib
    except ModuleNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail="joblib is required to load growth artifacts.",
        ) from exc
    return joblib.load(artifact_path)


def _feature_payload(request: DemandPredictionRequest) -> dict[str, float]:
    pd = _pd()
    requested_date = pd.to_datetime(request.date, errors="coerce")
    day_of_week = (
        request.day_of_week
        if request.day_of_week is not None
        else (int(requested_date.dayofweek) if pd.notna(requested_date) else 0)
    )
    month = (
        request.month
        if request.month is not None
        else (int(requested_date.month) if pd.notna(requested_date) else 1)
    )
    lag_1 = float(request.lag_1 or 0.0)
    lag_7 = float(request.lag_7 if request.lag_7 is not None else lag_1)
    rolling_mean_7 = float(
        request.rolling_mean_7
        if request.rolling_mean_7 is not None
        else (lag_7 if request.lag_7 is not None else lag_1)
    )
    return {
        "lag_1": lag_1,
        "lag_7": lag_7,
        "rolling_mean_7": rolling_mean_7,
        "day_of_week": float(day_of_week),
        "month": float(month),
        "sell_price": float(request.sell_price or 0.0),
    }


def _has_demand_features(request: DemandPredictionRequest) -> bool:
    return any(
        value is not None
        for value in [
            request.lag_1,
            request.lag_7,
            request.rolling_mean_7,
            request.day_of_week,
            request.month,
            request.sell_price,
        ]
    )


def _has_churn_features(request: ChurnPredictionRequest) -> bool:
    return any(
        value is not None
        for value in [
            request.recency_days,
            request.tenure_days,
            request.order_count,
            request.monetary_value,
            request.avg_order_value,
            request.lifecycle_segment,
        ]
    )


def _churn_feature_payload(request: ChurnPredictionRequest) -> dict[str, float]:
    order_count = float(request.order_count if request.order_count is not None else 1.0)
    monetary_value = float(request.monetary_value if request.monetary_value is not None else 0.0)
    avg_order_value = float(
        request.avg_order_value
        if request.avg_order_value is not None
        else monetary_value / max(order_count, 1.0)
    )
    return {
        "recency_days": float(request.recency_days if request.recency_days is not None else 365.0),
        "tenure_days": float(request.tenure_days if request.tenure_days is not None else 0.0),
        "order_count": order_count,
        "monetary_value": monetary_value,
        "avg_order_value": avg_order_value,
    }


def _lifecycle_segment_from_features(
    feature_payload: dict[str, float],
    supplied_segment: str | None,
) -> str:
    if supplied_segment:
        return supplied_segment
    order_count = feature_payload["order_count"]
    recency_days = feature_payload["recency_days"]
    if order_count <= 1 and recency_days <= 60:
        return "new_customer"
    if order_count > 1 and recency_days <= 90:
        return "repeat_active"
    if recency_days > 180:
        return "at_risk"
    return "needs_nurture"


def _predict_churn_from_features(request: ChurnPredictionRequest) -> dict[str, object]:
    pd = _pd()
    feature_payload = _churn_feature_payload(request)
    artifact = _load_growth_artifact()
    prediction_source = "api_rfm_heuristic"
    model_name = "rfm_heuristic"

    repeat_probability = min(feature_payload["order_count"] / 3, 1) * 0.45
    repeat_probability += (1 / (1 + feature_payload["recency_days"] / 90)) * 0.35
    repeat_probability += min(feature_payload["monetary_value"] / 1000, 1) * 0.20

    if artifact and artifact.get("model") is not None:
        model = artifact["model"]
        feature_row = pd.DataFrame([feature_payload])
        repeat_probability = float(
            model.predict_proba(feature_row[NUMERIC_FEATURE_COLUMNS].fillna(0))[:, 1][0]
        )
        prediction_source = "model_artifact"
        model_name = str(artifact.get("model_name") or "growth_model")

    repeat_probability = max(0.0, min(1.0, float(repeat_probability)))
    return {
        "customer_id": request.customer_id,
        "repeat_purchase_probability": repeat_probability,
        "churn_probability": 1 - repeat_probability,
        "lifecycle_segment": _lifecycle_segment_from_features(
            feature_payload,
            request.lifecycle_segment,
        ),
        "model_name": model_name,
        "prediction_source": prediction_source,
    }


def _predict_demand_from_features(request: DemandPredictionRequest) -> dict[str, object]:
    import numpy as np

    pd = _pd()
    feature_payload = _feature_payload(request)
    artifact = _load_forecast_artifact()
    prediction_source = "api_feature_heuristic"
    model_name = "feature_heuristic"
    prediction = max(
        0.0,
        feature_payload["lag_7"]
        if request.lag_7 is not None
        else feature_payload["rolling_mean_7"],
    )
    if artifact and artifact.get("model") is not None:
        feature_columns = artifact.get("feature_columns", FEATURE_COLUMNS)
        feature_row = pd.DataFrame([feature_payload])
        prediction = float(max(0.0, artifact["model"].predict(feature_row[feature_columns])[0]))
        prediction_source = "model_artifact"
        model_name = str(
            artifact.get("best_model") or artifact.get("ml_model_name") or "forecast_model"
        )

    baseline_values = [
        feature_payload["lag_1"],
        feature_payload["lag_7"],
        feature_payload["rolling_mean_7"],
    ]
    residual_std = float(np.std(baseline_values)) if len(baseline_values) > 1 else 0.0
    safety_stock = max(0.0, 1.65 * residual_std)
    rolling = feature_payload["rolling_mean_7"]
    return {
        "item_id": request.item_id,
        "store_id": request.store_id,
        "requested_date": request.date,
        "matched_forecast_date": None,
        "forecast_demand": prediction,
        "forecast_lower": max(0.0, prediction - 1.96 * residual_std),
        "forecast_upper": prediction + 1.96 * residual_std,
        "reorder_point": prediction + safety_stock,
        "stockout_risk_flag": bool(prediction > rolling + safety_stock),
        "model_name": model_name,
        "prediction_source": prediction_source,
    }


def _haversine_km(
    latitude_a: float,
    longitude_a: float,
    latitude_b: float,
    longitude_b: float,
) -> float:
    earth_radius_km = 6371.0088
    lat_a = math.radians(latitude_a)
    lat_b = math.radians(latitude_b)
    delta_lat = math.radians(latitude_b - latitude_a)
    delta_lon = math.radians(longitude_b - longitude_a)
    haversine = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat_a) * math.cos(lat_b) * math.sin(delta_lon / 2) ** 2
    )
    return 2 * earth_radius_km * math.asin(math.sqrt(haversine))


def _optional_float(value: object) -> float | None:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(numeric) else numeric


@app.get("/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "db_path": str(DB_PATH),
        "db_exists": DB_PATH.exists(),
        "model_dir": str(MODEL_DIR),
    }


@app.post("/predict/demand")
def predict_demand(request: DemandPredictionRequest) -> dict[str, object]:
    _ensure_db_exists()
    row = None
    forecast_table_exists = False
    con = connect(DB_PATH)
    try:
        forecast_table_exists = table_exists(con, "model_forecast_output")
        if forecast_table_exists:
            row = con.execute(
                """
                select *
                from model_forecast_output
                where item_id = ? and store_id = ? and forecast_date = cast(? as date)
                order by run_ts desc
                limit 1
                """,
                [request.item_id, request.store_id, request.date],
            ).fetchdf()
            if row.empty:
                row = con.execute(
                    """
                    select *
                    from model_forecast_output
                    where item_id = ? and store_id = ?
                    order by abs(date_diff('day', forecast_date, cast(? as date))), run_ts desc
                    limit 1
                    """,
                    [request.item_id, request.store_id, request.date],
                ).fetchdf()
    finally:
        con.close()

    if row is not None and not row.empty:
        record = row.iloc[0].to_dict()
        return {
            "item_id": request.item_id,
            "store_id": request.store_id,
            "requested_date": request.date,
            "matched_forecast_date": str(record["forecast_date"]),
            "forecast_demand": float(record["forecast_demand"]),
            "forecast_lower": float(record["forecast_lower"]),
            "forecast_upper": float(record["forecast_upper"]),
            "reorder_point": float(record["reorder_point"]),
            "stockout_risk_flag": bool(record["stockout_risk_flag"]),
            "model_name": record["model_name"],
            "prediction_source": "model_forecast_output",
        }

    if _has_demand_features(request):
        return _predict_demand_from_features(request)

    if not forecast_table_exists:
        raise HTTPException(status_code=404, detail="model_forecast_output table not found.")
    raise HTTPException(
        status_code=404,
        detail=(
            "No forecast found for item/store. Provide optional lag/rolling/price "
            "features for fallback prediction."
        ),
    )


@app.post("/predict/churn")
def predict_churn(request: ChurnPredictionRequest) -> dict[str, object]:
    _ensure_db_exists()
    con = connect(DB_PATH)
    try:
        if request.customer_id and table_exists(con, "model_churn_scores"):
            row = con.execute(
                """
                select *
                from model_churn_scores
                where customer_id = ?
                order by run_ts desc
                limit 1
                """,
                [request.customer_id],
            ).fetchdf()
            if not row.empty:
                record = row.iloc[0].to_dict()
                return {
                    "customer_id": request.customer_id,
                    "repeat_purchase_probability": float(record["repeat_purchase_probability"]),
                    "churn_probability": float(record["churn_probability"]),
                    "lifecycle_segment": record["lifecycle_segment"],
                    "model_name": record["model_name"],
                    "prediction_source": "model_churn_scores",
                }
    finally:
        con.close()

    if _has_churn_features(request):
        return _predict_churn_from_features(request)

    raise HTTPException(
        status_code=404,
        detail="No churn score found. Provide customer_id with existing score or RFM features.",
    )


@app.post("/score/location")
def score_location(request: LocationScoreRequest) -> dict[str, object]:
    _ensure_db_exists()
    con = connect(DB_PATH)
    try:
        if not table_exists(con, "model_location_scores"):
            raise HTTPException(status_code=404, detail="model_location_scores table not found.")
        match_method = "neighbourhood_exact"
        if request.neighbourhood:
            row = con.execute(
                """
                select *
                from model_location_scores
                where lower(neighbourhood) = lower(?)
                order by run_ts desc
                limit 1
                """,
                [request.neighbourhood],
            ).fetchdf()
        elif request.latitude is not None and request.longitude is not None:
            pd = _pd()
            scores = con.execute("select * from model_location_scores").fetchdf()
            scores["avg_latitude"] = pd.to_numeric(scores["avg_latitude"], errors="coerce")
            scores["avg_longitude"] = pd.to_numeric(scores["avg_longitude"], errors="coerce")
            scores = scores.dropna(subset=["avg_latitude", "avg_longitude"])
            if scores.empty:
                row = scores
            else:
                scores["distance_km"] = scores.apply(
                    lambda score: _haversine_km(
                        float(request.latitude),
                        float(request.longitude),
                        float(score["avg_latitude"]),
                        float(score["avg_longitude"]),
                    ),
                    axis=1,
                )
                row = scores.sort_values("distance_km").head(1)
                match_method = "nearest_coordinates"
        else:
            raise HTTPException(
                status_code=422,
                detail="Provide neighbourhood or latitude/longitude.",
            )
        if row.empty:
            raise HTTPException(status_code=404, detail="No location score found.")
        record = row.iloc[0].to_dict()
        return {
            "neighbourhood": record["neighbourhood"],
            "opportunity_score": float(record["opportunity_score"]),
            "rank": int(record["rank"]),
            "demand_score": float(record["demand_score"]),
            "price_score": float(record["price_score"]),
            "poi_score": float(record["poi_score"]),
            "model_name": record["model_name"],
            "match_method": match_method,
            "matched_latitude": _optional_float(record.get("avg_latitude")),
            "matched_longitude": _optional_float(record.get("avg_longitude")),
            "distance_km": _optional_float(record.get("distance_km")),
        }
    finally:
        con.close()


@app.get("/metrics/model")
def model_metrics(limit: int = 50) -> dict[str, object]:
    _ensure_db_exists()
    con = connect(DB_PATH)
    try:
        if not table_exists(con, "model_monitoring_metrics"):
            raise HTTPException(status_code=404, detail="model_monitoring_metrics table not found.")
        frame = con.execute(
            """
            select *
            from model_monitoring_metrics
            order by run_ts desc
            limit ?
            """,
            [limit],
        ).fetchdf()
        model_frame = frame[frame["module"] != "monitoring"].copy()
        data_quality_frame = frame[frame["module"] == "monitoring"].copy()
        latest_run_ts = str(frame["run_ts"].max()) if not frame.empty else None
        return {
            "metrics": frame.to_dict(orient="records"),
            "model_metrics": model_frame.to_dict(orient="records"),
            "data_quality_metrics": data_quality_frame.to_dict(orient="records"),
            "summary": {
                "total_metric_count": int(len(frame)),
                "model_metric_count": int(len(model_frame)),
                "data_quality_metric_count": int(len(data_quality_frame)),
                "latest_run_ts": latest_run_ts,
            },
        }
    finally:
        con.close()

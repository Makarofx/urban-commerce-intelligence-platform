"""User growth analytics and repeat-purchase modeling."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from urban_commerce.features.growth import assign_lifecycle_segment, build_customer_rfm
from urban_commerce.ingestion.schemas import CURATED_COLUMNS
from urban_commerce.utils.duckdb import connect, table_exists

NUMERIC_FEATURE_COLUMNS = [
    "recency_days",
    "tenure_days",
    "order_count",
    "monetary_value",
    "avg_order_value",
]

HEURISTIC_IMPORTANCE = {
    "order_count": (
        0.45,
        "Higher order frequency increases repeat-purchase probability.",
    ),
    "recency_days": (
        0.35,
        "Lower recency means the customer purchased more recently and is less likely to churn.",
    ),
    "monetary_value": (
        0.20,
        "Higher historical spend increases repeat-purchase probability.",
    ),
    "tenure_days": (
        0.00,
        "Tracked for model readiness; not weighted in the heuristic fallback.",
    ),
    "avg_order_value": (
        0.00,
        "Tracked for model readiness; not weighted in the heuristic fallback.",
    ),
}


@dataclass(frozen=True)
class GrowthTrainingResult:
    model_name: str
    scored_customers: int
    validation_metric: float | None

    def __str__(self) -> str:
        metric = (
            "not available" if self.validation_metric is None else f"{self.validation_metric:.4f}"
        )
        return (
            f"Growth model complete. Model: {self.model_name}; "
            f"scored customers: {self.scored_customers}; validation metric: {metric}."
        )


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _write_replace(con, table_name: str, frame) -> None:
    con.register("frame_to_write", frame)
    con.execute(f"create or replace table {table_name} as select * from frame_to_write")
    con.unregister("frame_to_write")


def _append_metrics(con, frame) -> None:
    if not table_exists(con, "model_monitoring_metrics"):
        _write_replace(con, "model_monitoring_metrics", frame)
        return
    row_count = con.execute("select count(*) from model_monitoring_metrics").fetchone()[0]
    if row_count == 0:
        _write_replace(con, "model_monitoring_metrics", frame)
        return
    con.register("metrics_to_insert", frame)
    con.execute("insert into model_monitoring_metrics select * from metrics_to_insert")
    con.unregister("metrics_to_insert")


def _load_orders(con):
    orders = con.execute(
        """
        select order_id, customer_id, order_status, order_date
        from fact_orders
        where customer_id is not null and order_date is not null
        """
    ).fetchdf()
    items = con.execute(
        """
        select order_id, price
        from fact_order_items
        """
    ).fetchdf()
    if orders.empty:
        raise ValueError("fact_orders is empty. Run build-warehouse with Olist data first.")
    return orders, items


def _build_labels(orders, features, cutoff_date):
    import pandas as pd

    orders = orders.copy()
    orders["order_date"] = pd.to_datetime(orders["order_date"], errors="coerce")
    future_customers = set(orders[orders["order_date"] > cutoff_date]["customer_id"].dropna())
    labeled = features.copy()
    labeled["repeat_purchase_label"] = labeled["customer_id"].isin(future_customers).astype(int)
    return labeled


def _train_repeat_model(features):
    X = features[NUMERIC_FEATURE_COLUMNS].fillna(0)
    y = features["repeat_purchase_label"]
    if len(features) < 20 or y.nunique() < 2 or y.value_counts().min() < 2:
        return "rfm_heuristic", None, None

    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import train_test_split

    X_train, X_valid, y_train, y_valid = train_test_split(
        X,
        y,
        test_size=0.25,
        random_state=42,
        stratify=y,
    )
    model = RandomForestClassifier(
        n_estimators=200,
        min_samples_leaf=5,
        random_state=42,
        class_weight="balanced_subsample",
    )
    model.fit(X_train, y_train)
    probability = model.predict_proba(X_valid)[:, 1]
    metric = float(roc_auc_score(y_valid, probability))
    return "random_forest_repeat_purchase", model, metric


def _score_customers(features, model_name: str, model, run_ts: str):
    import numpy as np
    import pandas as pd

    features = assign_lifecycle_segment(features)
    if model is not None:
        repeat_probability = model.predict_proba(features[NUMERIC_FEATURE_COLUMNS].fillna(0))[:, 1]
    else:
        frequency_score = np.minimum(features["order_count"].fillna(0) / 3, 1)
        recency_score = 1 / (1 + (features["recency_days"].fillna(365) / 90))
        value_score = np.minimum(
            features["monetary_value"].fillna(0)
            / max(float(features["monetary_value"].quantile(0.9)), 1.0),
            1,
        )
        repeat_probability = (
            (0.45 * frequency_score) + (0.35 * recency_score) + (0.20 * value_score)
        )
    output = pd.DataFrame(
        {
            "run_ts": run_ts,
            "customer_id": features["customer_id"],
            "repeat_purchase_probability": repeat_probability,
            "churn_probability": 1 - repeat_probability,
            "lifecycle_segment": features["lifecycle_segment"],
            "model_name": model_name,
        }
    )
    return output[CURATED_COLUMNS["model_churn_scores"]]


def _build_feature_importance(model_name: str, model, run_ts: str):
    import pandas as pd

    rows = []
    if model is not None and hasattr(model, "feature_importances_"):
        importances = model.feature_importances_
        total = float(sum(importances)) or 1.0
        for feature_name, importance in zip(NUMERIC_FEATURE_COLUMNS, importances, strict=True):
            rows.append(
                {
                    "run_ts": run_ts,
                    "module": "growth",
                    "model_name": model_name,
                    "feature_name": feature_name,
                    "importance": float(importance) / total,
                    "importance_type": "model_feature_importance",
                    "interpretation": (
                        "Random forest impurity-based feature importance on RFM/lifecycle inputs."
                    ),
                }
            )
    else:
        for feature_name in NUMERIC_FEATURE_COLUMNS:
            importance, interpretation = HEURISTIC_IMPORTANCE[feature_name]
            rows.append(
                {
                    "run_ts": run_ts,
                    "module": "growth",
                    "model_name": model_name,
                    "feature_name": feature_name,
                    "importance": importance,
                    "importance_type": "heuristic_weight",
                    "interpretation": interpretation,
                }
            )
    output = pd.DataFrame(rows).sort_values("importance", ascending=False)
    return output[CURATED_COLUMNS["model_growth_feature_importance"]]


def _build_cohort_retention(orders):
    import pandas as pd

    orders = orders.copy()
    orders["order_date"] = pd.to_datetime(orders["order_date"], errors="coerce")
    orders = orders.dropna(subset=["order_date", "customer_id"])
    orders["activity_month"] = orders["order_date"].dt.to_period("M").dt.to_timestamp()
    cohorts = (
        orders.groupby("customer_id", as_index=False)["activity_month"]
        .min()
        .rename(columns={"activity_month": "cohort_month"})
    )
    cohort_activity = orders.merge(cohorts, on="customer_id", how="left")
    cohort_activity["months_since_cohort"] = (
        cohort_activity["activity_month"].dt.year - cohort_activity["cohort_month"].dt.year
    ) * 12 + (cohort_activity["activity_month"].dt.month - cohort_activity["cohort_month"].dt.month)
    cohort_sizes = (
        cohorts.groupby("cohort_month")["customer_id"].nunique().rename("cohort_customers")
    )
    retention = (
        cohort_activity.groupby(["cohort_month", "activity_month", "months_since_cohort"])[
            "customer_id"
        ]
        .nunique()
        .rename("active_customers")
        .reset_index()
        .merge(cohort_sizes, on="cohort_month", how="left")
    )
    retention["retention_rate"] = retention["active_customers"] / retention["cohort_customers"]
    return retention[CURATED_COLUMNS["growth_cohort_retention"]]


def _build_funnel_metrics(orders, items):
    import pandas as pd

    delivered = orders["order_status"].astype(str).str.lower().eq("delivered").mean()
    customer_order_counts = orders.groupby("customer_id")["order_id"].nunique()
    repeat_rate = (customer_order_counts > 1).mean()
    average_order_value = (
        items.groupby("order_id")["price"].sum().mean() if not items.empty else 0.0
    )
    return pd.DataFrame(
        [
            {
                "metric_name": "unique_customers",
                "metric_value": float(orders["customer_id"].nunique()),
                "metric_unit": "customers",
                "details": "Customers with at least one order.",
            },
            {
                "metric_name": "orders",
                "metric_value": float(orders["order_id"].nunique()),
                "metric_unit": "orders",
                "details": "Unique order count.",
            },
            {
                "metric_name": "repeat_customer_rate",
                "metric_value": float(repeat_rate),
                "metric_unit": "ratio",
                "details": "Share of customers with more than one order.",
            },
            {
                "metric_name": "delivered_order_rate",
                "metric_value": float(delivered),
                "metric_unit": "ratio",
                "details": "Share of orders marked delivered.",
            },
            {
                "metric_name": "average_order_value",
                "metric_value": float(average_order_value),
                "metric_unit": "currency",
                "details": "Mean item revenue per order.",
            },
        ]
    )[CURATED_COLUMNS["growth_funnel_metrics"]]


def _save_artifact(model_dir: Path, payload: dict) -> None:
    model_dir.mkdir(parents=True, exist_ok=True)
    try:
        import joblib

        joblib.dump(payload, model_dir / "growth_model.joblib")
    except ModuleNotFoundError:
        pass


def train_growth_model(
    db_path: Path,
    model_dir: Path,
    holdout_days: int = 90,
) -> GrowthTrainingResult:
    import pandas as pd

    con = connect(db_path)
    try:
        orders, items = _load_orders(con)
        orders["order_date"] = pd.to_datetime(orders["order_date"], errors="coerce")
        cutoff = orders["order_date"].max() - pd.Timedelta(days=holdout_days)
        features = build_customer_rfm(orders, items, cutoff)
        if features.empty:
            raise ValueError("Not enough historical Olist orders to build customer features.")
        labeled = _build_labels(orders, features, cutoff)
        model_name, model, validation_metric = _train_repeat_model(labeled)
        run_ts = _now()
        scores = _score_customers(labeled, model_name=model_name, model=model, run_ts=run_ts)
        feature_importance = _build_feature_importance(
            model_name=model_name,
            model=model,
            run_ts=run_ts,
        )
        _write_replace(con, "model_churn_scores", scores)
        _write_replace(con, "model_growth_feature_importance", feature_importance)
        _write_replace(con, "growth_cohort_retention", _build_cohort_retention(orders))
        _write_replace(con, "growth_funnel_metrics", _build_funnel_metrics(orders, items))

        metric_value = (
            validation_metric
            if validation_metric is not None
            else float(labeled["repeat_purchase_label"].mean())
        )
        metrics = pd.DataFrame(
            [
                {
                    "run_ts": run_ts,
                    "module": "growth",
                    "model_name": model_name,
                    "metric_name": "repeat_purchase_auc_or_base_rate",
                    "metric_value": metric_value,
                    "metric_unit": "ratio",
                    "details": (
                        "AUC if model trained; base repeat-purchase rate for heuristic fallback."
                    ),
                }
            ]
        )[CURATED_COLUMNS["model_monitoring_metrics"]]
        _append_metrics(con, metrics)
        _save_artifact(
            model_dir,
            {
                "model_name": model_name,
                "model": model,
                "validation_metric": validation_metric,
                "feature_importance": feature_importance.to_dict(orient="records"),
                "run_ts": run_ts,
            },
        )
        return GrowthTrainingResult(
            model_name=model_name,
            scored_customers=len(scores),
            validation_metric=validation_metric,
        )
    finally:
        con.close()

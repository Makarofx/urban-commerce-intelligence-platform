"""Demand forecasting pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from urban_commerce.features.demand import add_demand_features
from urban_commerce.ingestion.schemas import CURATED_COLUMNS
from urban_commerce.utils.duckdb import connect, table_exists
from urban_commerce.utils.metrics import forecast_bias, mae, mape, rmse

FEATURE_COLUMNS = ["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month", "sell_price"]


@dataclass(frozen=True)
class ForecastTrainingResult:
    best_model: str
    validation_mape: float
    forecast_rows: int

    def __str__(self) -> str:
        return (
            f"Forecast training complete. Best model: {self.best_model}; "
            f"validation MAPE: {self.validation_mape:.4f}; "
            f"forecast rows: {self.forecast_rows}."
        )


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _load_demand(con, max_series: int):
    df = con.execute(
        """
        select date, series_id, item_id, store_id, demand, sell_price
        from fact_daily_demand
        where demand is not null
        """
    ).fetchdf()
    if df.empty:
        raise ValueError("fact_daily_demand is empty. Run build-warehouse with M5 data first.")
    top_series = (
        df.groupby("series_id")["demand"].sum().sort_values(ascending=False).head(max_series).index
    )
    return df[df["series_id"].isin(top_series)].copy()


def _split_train_validation(features, horizon: int):
    import pandas as pd

    features = features.dropna(subset=["date", "demand"]).copy()
    max_date = features["date"].max()
    cutoff = max_date - pd.Timedelta(days=max(7, horizon))
    train = features[features["date"] <= cutoff].copy()
    validation = features[features["date"] > cutoff].copy()
    if train.empty or validation.empty:
        ranked_dates = sorted(features["date"].dropna().unique())
        split_index = max(1, int(len(ranked_dates) * 0.8))
        split_date = ranked_dates[min(split_index, len(ranked_dates) - 1)]
        train = features[features["date"] < split_date].copy()
        validation = features[features["date"] >= split_date].copy()
    if train.empty or validation.empty:
        raise ValueError("Not enough demand history to create a train/validation split.")
    return train, validation


def _seasonal_naive_predictions(validation):
    series_mean = validation.groupby("series_id")["rolling_mean_7"].transform("median")
    prediction = validation["lag_7"].fillna(validation["lag_1"]).fillna(series_mean).fillna(0)
    return prediction.clip(lower=0)


def _exp_smoothing_predictions(train, validation):
    import pandas as pd

    predictions = []
    try:
        from statsmodels.tsa.holtwinters import ExponentialSmoothing
    except ModuleNotFoundError:
        return validation["rolling_mean_7"].fillna(validation["lag_1"]).fillna(0).clip(lower=0)

    for series_id, val_group in validation.groupby("series_id", sort=False):
        train_group = train[train["series_id"] == series_id].sort_values("date")
        history = train_group.set_index("date")["demand"].asfreq("D").fillna(0)
        if len(history) < 14:
            forecast = [float(history.mean()) if len(history) else 0.0] * len(val_group)
        else:
            try:
                fitted = ExponentialSmoothing(
                    history,
                    trend=None,
                    seasonal="add" if len(history) >= 21 else None,
                    seasonal_periods=7 if len(history) >= 21 else None,
                ).fit(optimized=True)
                forecast = fitted.forecast(len(val_group)).tolist()
            except Exception:
                forecast = [float(history.tail(7).mean())] * len(val_group)
        predictions.extend(
            pd.Series(forecast, index=val_group.index).reindex(val_group.index).fillna(0).tolist()
        )
    return pd.Series(predictions, index=validation.index).clip(lower=0)


def _fit_ml_model(train, validation):
    import numpy as np

    X_train = train[FEATURE_COLUMNS].fillna(0)
    y_train = train["demand"]
    X_validation = validation[FEATURE_COLUMNS].fillna(0)
    model_name = "xgboost"
    try:
        from xgboost import XGBRegressor

        model = XGBRegressor(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="reg:squarederror",
            random_state=42,
        )
    except ModuleNotFoundError:
        from sklearn.ensemble import GradientBoostingRegressor

        model_name = "sklearn_gradient_boosting"
        model = GradientBoostingRegressor(random_state=42)
    model.fit(X_train, y_train)
    predictions = model.predict(X_validation)
    return model_name, model, np.clip(predictions, 0, None)


def _score_model(model_name: str, actual, predicted, run_ts: str):
    return [
        {
            "run_ts": run_ts,
            "module": "forecasting",
            "model_name": model_name,
            "metric_name": "mape",
            "metric_value": mape(actual, predicted),
            "metric_unit": "ratio",
            "details": "Validation split.",
        },
        {
            "run_ts": run_ts,
            "module": "forecasting",
            "model_name": model_name,
            "metric_name": "mae",
            "metric_value": mae(actual, predicted),
            "metric_unit": "units",
            "details": "Validation split.",
        },
        {
            "run_ts": run_ts,
            "module": "forecasting",
            "model_name": model_name,
            "metric_name": "rmse",
            "metric_value": rmse(actual, predicted),
            "metric_unit": "units",
            "details": "Validation split.",
        },
        {
            "run_ts": run_ts,
            "module": "forecasting",
            "model_name": model_name,
            "metric_name": "bias",
            "metric_value": forecast_bias(actual, predicted),
            "metric_unit": "ratio",
            "details": "Validation split.",
        },
    ]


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


def _build_future_forecast(raw_demand, best_model: str, ml_model, horizon: int, run_ts: str):
    import numpy as np
    import pandas as pd

    rows = []
    for series_id, group in raw_demand.groupby("series_id"):
        group = group.sort_values("date")
        item_id = group["item_id"].iloc[-1]
        store_id = group["store_id"].iloc[-1]
        history = [float(value) for value in group["demand"].fillna(0).tail(60)]
        last_date = pd.to_datetime(group["date"].max())
        sell_price = pd.to_numeric(group["sell_price"], errors="coerce").dropna()
        price = float(sell_price.tail(1).iloc[0]) if not sell_price.empty else 0.0
        residual_std = float(np.std(history[-28:])) if len(history) > 1 else 0.0
        for step in range(1, horizon + 1):
            forecast_date = last_date + pd.Timedelta(days=step)
            lag_1 = history[-1] if history else 0.0
            lag_7 = history[-7] if len(history) >= 7 else lag_1
            rolling = float(np.mean(history[-7:])) if history else 0.0
            if best_model in {"xgboost", "sklearn_gradient_boosting"} and ml_model is not None:
                feature_row = pd.DataFrame(
                    [
                        {
                            "lag_1": lag_1,
                            "lag_7": lag_7,
                            "rolling_mean_7": rolling,
                            "day_of_week": forecast_date.dayofweek,
                            "month": forecast_date.month,
                            "sell_price": price,
                        }
                    ]
                )
                prediction = float(max(0, ml_model.predict(feature_row[FEATURE_COLUMNS])[0]))
            elif best_model == "seasonal_naive":
                prediction = max(0.0, lag_7)
            else:
                prediction = max(0.0, rolling)
            history.append(prediction)
            safety_stock = max(0.0, 1.65 * residual_std)
            rows.append(
                {
                    "run_ts": run_ts,
                    "forecast_date": forecast_date.date(),
                    "series_id": series_id,
                    "item_id": item_id,
                    "store_id": store_id,
                    "model_name": best_model,
                    "forecast_demand": prediction,
                    "forecast_lower": max(0.0, prediction - 1.96 * residual_std),
                    "forecast_upper": prediction + 1.96 * residual_std,
                    "safety_stock": safety_stock,
                    "reorder_point": prediction + safety_stock,
                    "stockout_risk_flag": bool(prediction > rolling + safety_stock),
                }
            )
    output = pd.DataFrame(rows)
    for column in CURATED_COLUMNS["model_forecast_output"]:
        if column not in output.columns:
            output[column] = None
    return output[CURATED_COLUMNS["model_forecast_output"]]


def _save_artifact(model_dir: Path, payload: dict) -> None:
    model_dir.mkdir(parents=True, exist_ok=True)
    try:
        import joblib

        joblib.dump(payload, model_dir / "forecast_model.joblib")
    except ModuleNotFoundError:
        pass


def train_forecast_models(
    db_path: Path,
    model_dir: Path,
    horizon: int = 28,
    max_series: int = 20,
) -> ForecastTrainingResult:
    con = connect(db_path)
    try:
        raw = _load_demand(con, max_series=max_series)
        featured = add_demand_features(raw)
        train, validation = _split_train_validation(featured, horizon=horizon)
        run_ts = _now()

        predictions = {
            "seasonal_naive": _seasonal_naive_predictions(validation),
            "exponential_smoothing": _exp_smoothing_predictions(train, validation),
        }
        ml_name, ml_model, ml_predictions = _fit_ml_model(train, validation)
        predictions[ml_name] = ml_predictions

        metric_rows = []
        model_map = {}
        for model_name, predicted in predictions.items():
            metric_rows.extend(_score_model(model_name, validation["demand"], predicted, run_ts))
            model_map[model_name] = predicted

        import pandas as pd

        metrics = pd.DataFrame(metric_rows)[CURATED_COLUMNS["model_monitoring_metrics"]]
        _append_metrics(con, metrics)
        mape_metrics = metrics[metrics["metric_name"] == "mape"].sort_values("metric_value")
        best_model = str(mape_metrics.iloc[0]["model_name"])
        best_mape = float(mape_metrics.iloc[0]["metric_value"])
        best_artifact = ml_model if best_model == ml_name else None

        forecast_output = _build_future_forecast(
            raw_demand=raw,
            best_model=best_model,
            ml_model=best_artifact,
            horizon=horizon,
            run_ts=run_ts,
        )
        _write_replace(con, "model_forecast_output", forecast_output)
        _save_artifact(
            model_dir,
            {
                "best_model": best_model,
                "ml_model_name": ml_name,
                "feature_columns": FEATURE_COLUMNS,
                "model": ml_model,
                "validation_mape": best_mape,
                "run_ts": run_ts,
            },
        )
        return ForecastTrainingResult(
            best_model=best_model,
            validation_mape=best_mape,
            forecast_rows=len(forecast_output),
        )
    finally:
        con.close()

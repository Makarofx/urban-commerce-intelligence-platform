"""SQL-backed monitoring metrics."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from urban_commerce.ingestion.schemas import CURATED_COLUMNS
from urban_commerce.utils.duckdb import connect, table_exists


@dataclass(frozen=True)
class MonitoringResult:
    metric_rows: int

    def __str__(self) -> str:
        return f"Monitoring refresh complete. Metric rows written: {self.metric_rows}."


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _append_metrics(con, frame) -> None:
    if not table_exists(con, "model_monitoring_metrics"):
        con.register("frame_to_write", frame)
        con.execute(
            "create or replace table model_monitoring_metrics as select * from frame_to_write"
        )
        con.unregister("frame_to_write")
        return
    row_count = con.execute("select count(*) from model_monitoring_metrics").fetchone()[0]
    if row_count == 0:
        con.register("frame_to_write", frame)
        con.execute(
            "create or replace table model_monitoring_metrics as select * from frame_to_write"
        )
        con.unregister("frame_to_write")
        return
    con.register("metrics_to_insert", frame)
    con.execute("insert into model_monitoring_metrics select * from metrics_to_insert")
    con.unregister("metrics_to_insert")


def _table_names(con):
    return {
        row[0]
        for row in con.execute(
            "select table_name from information_schema.tables where table_schema = 'main'"
        ).fetchall()
    }


def _append_prediction_volume(
    rows: list[dict[str, object]], table_name: str, row_count: int, run_ts: str
) -> None:
    if not table_name.startswith("model_"):
        return
    rows.append(
        {
            "run_ts": run_ts,
            "module": "monitoring",
            "model_name": table_name,
            "metric_name": "prediction_volume",
            "metric_value": float(row_count),
            "metric_unit": "rows",
            "details": f"Rows available in prediction/scoring table {table_name}.",
        }
    )


def _append_feature_drift(
    rows: list[dict[str, object]],
    table_name: str,
    frame,
    run_ts: str,
    date_column: str,
    feature_columns: list[str],
) -> None:
    import pandas as pd

    if date_column not in frame.columns or frame.empty:
        return
    available_features = [column for column in feature_columns if column in frame.columns]
    if not available_features:
        return

    drift_frame = frame[[date_column, *available_features]].copy()
    drift_frame[date_column] = pd.to_datetime(drift_frame[date_column], errors="coerce")
    drift_frame = drift_frame.dropna(subset=[date_column])
    distinct_dates = sorted(drift_frame[date_column].drop_duplicates())
    if len(distinct_dates) < 4:
        return

    split_index = max(1, int(len(distinct_dates) * 0.8))
    split_date = distinct_dates[min(split_index, len(distinct_dates) - 1)]
    baseline = drift_frame[drift_frame[date_column] < split_date].copy()
    recent = drift_frame[drift_frame[date_column] >= split_date].copy()
    if baseline.empty or recent.empty:
        return

    for feature_name in available_features:
        baseline_values = pd.to_numeric(baseline[feature_name], errors="coerce").dropna()
        recent_values = pd.to_numeric(recent[feature_name], errors="coerce").dropna()
        if baseline_values.empty or recent_values.empty:
            continue
        baseline_mean = float(baseline_values.mean())
        recent_mean = float(recent_values.mean())
        baseline_std = float(baseline_values.std(ddof=0))
        denominator = baseline_std if baseline_std > 0 else max(abs(baseline_mean), 1.0)
        standardized_difference = abs(recent_mean - baseline_mean) / denominator
        rows.append(
            {
                "run_ts": run_ts,
                "module": "monitoring",
                "model_name": table_name,
                "metric_name": f"feature_drift_{feature_name}",
                "metric_value": float(standardized_difference),
                "metric_unit": "standardized_mean_difference",
                "details": (
                    f"Recent mean {recent_mean:.4f} vs baseline mean {baseline_mean:.4f}; "
                    f"split on {date_column} at {split_date}."
                ),
            }
        )


def _drift_specs() -> dict[str, tuple[str, list[str]]]:
    return {
        "fact_daily_demand": ("date", ["demand", "sell_price"]),
        "model_forecast_output": (
            "forecast_date",
            ["forecast_demand", "safety_stock", "reorder_point"],
        ),
    }


def refresh_monitoring_metrics(db_path: Path) -> MonitoringResult:
    import pandas as pd

    con = connect(db_path)
    try:
        run_ts = _now()
        rows = []
        available_tables = _table_names(con)
        monitored_tables = [
            "fact_daily_demand",
            "fact_orders",
            "fact_experiments",
            "fact_property_listings",
            "model_forecast_output",
            "model_churn_scores",
            "model_location_scores",
        ]
        for table_name in monitored_tables:
            if table_name not in available_tables:
                continue
            frame = con.execute(f"select * from {table_name}").fetchdf()
            rows.append(
                {
                    "run_ts": run_ts,
                    "module": "monitoring",
                    "model_name": table_name,
                    "metric_name": "row_count",
                    "metric_value": float(len(frame)),
                    "metric_unit": "rows",
                    "details": f"Rows available in {table_name}.",
                }
            )
            _append_prediction_volume(rows, table_name, len(frame), run_ts)
            if not frame.empty:
                total_cells = frame.shape[0] * max(frame.shape[1], 1)
                missing_cells = int(frame.isna().sum().sum())
                rows.append(
                    {
                        "run_ts": run_ts,
                        "module": "monitoring",
                        "model_name": table_name,
                        "metric_name": "missing_value_rate",
                        "metric_value": missing_cells / total_cells,
                        "metric_unit": "ratio",
                        "details": f"Null cells divided by total cells in {table_name}.",
                    }
                )
                for date_column in ["date", "order_date", "forecast_date", "run_ts"]:
                    if date_column in frame.columns:
                        latest = pd.to_datetime(frame[date_column], errors="coerce").max()
                        if pd.notna(latest):
                            rows.append(
                                {
                                    "run_ts": run_ts,
                                    "module": "monitoring",
                                    "model_name": table_name,
                                    "metric_name": f"latest_{date_column}",
                                    "metric_value": float(latest.timestamp()),
                                    "metric_unit": "unix_seconds",
                                    "details": f"Latest {date_column}: {latest}.",
                                }
                            )
                            break
                drift_spec = _drift_specs().get(table_name)
                if drift_spec:
                    date_column, feature_columns = drift_spec
                    _append_feature_drift(
                        rows=rows,
                        table_name=table_name,
                        frame=frame,
                        run_ts=run_ts,
                        date_column=date_column,
                        feature_columns=feature_columns,
                    )
        output = pd.DataFrame(rows)
        if output.empty:
            raise ValueError("No warehouse tables were found to monitor.")
        output = output[CURATED_COLUMNS["model_monitoring_metrics"]]
        _append_metrics(con, output)
        return MonitoringResult(metric_rows=len(output))
    finally:
        con.close()

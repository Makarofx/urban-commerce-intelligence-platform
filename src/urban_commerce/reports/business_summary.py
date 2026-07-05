"""Generate a stakeholder-facing business summary from DuckDB outputs."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from urban_commerce.config import ProjectPaths
from urban_commerce.data_sources import (
    describe_required_group,
    evaluate_required_group,
    load_data_sources,
)
from urban_commerce.utils.duckdb import connect, table_exists


@dataclass(frozen=True)
class BusinessSummaryResult:
    report_path: Path
    json_path: Path
    sections_written: int

    def __str__(self) -> str:
        return f"Business summary written to {self.report_path}. Sections: {self.sections_written}."


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _pd():
    try:
        import pandas as pd
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "pandas is required for report generation. "
            'Install the project with `pip install -e ".[dev]"`.'
        ) from exc
    return pd


def _display_path(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root)).replace("\\", "/")
    except ValueError:
        return str(path)


def _fmt_number(value: Any, digits: int = 2) -> str:
    pd = _pd()
    if value is None or pd.isna(value):
        return "n/a"
    return f"{float(value):,.{digits}f}"


def _fmt_int(value: Any) -> str:
    pd = _pd()
    if value is None or pd.isna(value):
        return "n/a"
    return f"{int(value):,}"


def _fmt_pct(value: Any, digits: int = 1) -> str:
    pd = _pd()
    if value is None or pd.isna(value):
        return "n/a"
    return f"{float(value) * 100:.{digits}f}%"


def _fmt_date(value: Any) -> str:
    pd = _pd()
    if value is None or pd.isna(value):
        return "n/a"
    parsed = pd.to_datetime(value, errors="coerce")
    if pd.isna(parsed):
        return str(value)
    return str(parsed.date())


def _clean_cell(value: Any) -> str:
    text = "n/a" if value is None else str(value)
    return text.replace("|", "/").replace("\n", " ")


def _markdown_table(headers: list[str], rows: list[list[Any]]) -> list[str]:
    if not rows:
        return ["No rows available."]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_clean_cell(value) for value in row) + " |")
    return lines


def _safe_df(con, table_name: str, query: str):
    pd = _pd()
    if not table_exists(con, table_name):
        return pd.DataFrame()
    return con.execute(query).fetchdf()


def _dataset_status(paths: ProjectPaths) -> dict[str, Any]:
    datasets = []
    for data_source in load_data_sources():
        directory = paths.raw_root / data_source.id
        missing_groups = [
            group
            for group in data_source.required_file_groups
            if not evaluate_required_group(directory, group)
        ]
        datasets.append(
            {
                "id": data_source.id,
                "display_name": data_source.display_name,
                "raw_folder": _display_path(directory, paths.root),
                "ready": not missing_groups,
                "missing": [describe_required_group(group) for group in missing_groups],
                "source_url": data_source.source_url,
            }
        )
    ready = sum(1 for dataset in datasets if dataset["ready"])
    return {"ready": ready, "total": len(datasets), "datasets": datasets}


def _load_summary_frames(paths: ProjectPaths) -> dict[str, Any]:
    con = connect(paths.db_path, read_only=True)
    try:
        forecast_metrics = _safe_df(
            con,
            "model_monitoring_metrics",
            """
            select run_ts, model_name, metric_name, metric_value, metric_unit
            from (
                select *,
                    row_number() over (
                        partition by model_name, metric_name
                        order by run_ts desc
                    ) as rn
                from model_monitoring_metrics
                where module = 'forecasting'
            )
            where rn = 1
            order by model_name, metric_name
            """,
        )
        forecast_summary = _safe_df(
            con,
            "model_forecast_output",
            """
            select
                count(*) as forecast_rows,
                min(forecast_date) as first_forecast_date,
                max(forecast_date) as last_forecast_date,
                avg(forecast_demand) as avg_forecast_demand,
                avg(safety_stock) as avg_safety_stock,
                sum(case when stockout_risk_flag then 1 else 0 end) as stockout_risk_rows
            from model_forecast_output
            """,
        )
        top_stockout = _safe_df(
            con,
            "model_forecast_output",
            """
            select item_id, store_id, forecast_date, forecast_demand, safety_stock, reorder_point
            from model_forecast_output
            order by
                case when stockout_risk_flag then 1 else 0 end desc,
                reorder_point desc
            limit 5
            """,
        )
        churn_summary = _safe_df(
            con,
            "model_churn_scores",
            """
            select
                count(*) as scored_customers,
                avg(repeat_purchase_probability) as avg_repeat_purchase_probability,
                avg(churn_probability) as avg_churn_probability,
                sum(case when churn_probability >= 0.70 then 1 else 0 end) as high_churn_customers,
                max(model_name) as model_name
            from model_churn_scores
            """,
        )
        lifecycle = _safe_df(
            con,
            "model_churn_scores",
            """
            select
                lifecycle_segment,
                count(*) as customers,
                avg(churn_probability) as avg_churn_probability
            from model_churn_scores
            group by lifecycle_segment
            order by customers desc, lifecycle_segment
            """,
        )
        funnel = _safe_df(
            con,
            "growth_funnel_metrics",
            """
            select metric_name, metric_value, metric_unit, details
            from growth_funnel_metrics
            order by metric_name
            """,
        )
        growth_metric = _safe_df(
            con,
            "model_monitoring_metrics",
            """
            select model_name, metric_name, metric_value, metric_unit, details
            from model_monitoring_metrics
            where module = 'growth'
            order by run_ts desc
            limit 1
            """,
        )
        growth_importance = _safe_df(
            con,
            "model_growth_feature_importance",
            """
            select feature_name, importance, importance_type, interpretation
            from model_growth_feature_importance
            order by importance desc, feature_name
            limit 8
            """,
        )
        experiment = _safe_df(
            con,
            "experiment_results",
            """
            select *
            from experiment_results
            order by run_ts desc
            limit 1
            """,
        )
        locations = _safe_df(
            con,
            "model_location_scores",
            """
            select
                rank,
                neighbourhood,
                opportunity_score,
                demand_score,
                price_score,
                poi_score,
                median_price,
                listing_count
            from model_location_scores
            order by rank
            limit 5
            """,
        )
        monitoring = _safe_df(
            con,
            "model_monitoring_metrics",
            """
            select module, count(*) as metric_rows, max(run_ts) as latest_run_ts
            from model_monitoring_metrics
            group by module
            order by module
            """,
        )
        return {
            "forecast_metrics": forecast_metrics,
            "forecast_summary": forecast_summary,
            "top_stockout": top_stockout,
            "churn_summary": churn_summary,
            "lifecycle": lifecycle,
            "funnel": funnel,
            "growth_metric": growth_metric,
            "growth_importance": growth_importance,
            "experiment": experiment,
            "locations": locations,
            "monitoring": monitoring,
        }
    finally:
        con.close()


def _best_forecast_model(forecast_metrics):
    pd = _pd()
    if forecast_metrics.empty:
        return None
    mape_rows = forecast_metrics[forecast_metrics["metric_name"] == "mape"].copy()
    if mape_rows.empty:
        return None
    mape_rows["metric_value"] = pd.to_numeric(mape_rows["metric_value"], errors="coerce")
    mape_rows = mape_rows.dropna(subset=["metric_value"]).sort_values("metric_value")
    if mape_rows.empty:
        return None
    return mape_rows.iloc[0].to_dict()


def _build_highlights(frames: dict[str, Any]) -> dict[str, str]:
    best_model = _best_forecast_model(frames["forecast_metrics"])
    forecast_summary = (
        frames["forecast_summary"].iloc[0].to_dict() if not frames["forecast_summary"].empty else {}
    )
    churn_summary = (
        frames["churn_summary"].iloc[0].to_dict() if not frames["churn_summary"].empty else {}
    )
    experiment = frames["experiment"].iloc[0].to_dict() if not frames["experiment"].empty else {}
    top_location = frames["locations"].iloc[0].to_dict() if not frames["locations"].empty else {}
    risk_rows = forecast_summary.get("stockout_risk_rows")
    risk_phrase = "row is" if _fmt_int(risk_rows) == "1" else "rows are"
    return {
        "forecast": (
            "No forecast metrics available."
            if not best_model
            else (
                f"{best_model['model_name']} selected by lowest validation MAPE "
                f"({_fmt_pct(best_model['metric_value'])}). "
                f"{_fmt_int(forecast_summary.get('forecast_rows'))} forecast rows are available."
            )
        ),
        "inventory": (f"{_fmt_int(risk_rows)} forecast {risk_phrase} flagged for stockout risk."),
        "growth": (
            f"{_fmt_int(churn_summary.get('scored_customers'))} customers scored; average churn "
            f"probability is {_fmt_pct(churn_summary.get('avg_churn_probability'))}."
        ),
        "experiment": (
            "No experiment result available."
            if not experiment
            else (
                f"Experiment decision is {experiment.get('decision')} with absolute uplift "
                f"{_fmt_pct(experiment.get('absolute_uplift'))} and p-value "
                f"{_fmt_number(experiment.get('p_value'), 4)}."
            )
        ),
        "location": (
            "No location scores available."
            if not top_location
            else (
                f"Top Bangkok opportunity is {top_location.get('neighbourhood')} "
                f"(score {_fmt_number(top_location.get('opportunity_score'), 3)})."
            )
        ),
    }


def _forecast_section(lines: list[str], frames: dict[str, Any]) -> None:
    forecast_metrics = frames["forecast_metrics"]
    forecast_summary = frames["forecast_summary"]
    top_stockout = frames["top_stockout"]
    best_model = _best_forecast_model(forecast_metrics)

    lines.extend(["## Demand Forecasting", ""])
    if forecast_metrics.empty:
        lines.extend(["Forecast metrics are not available yet.", ""])
        return

    pivot = forecast_metrics.pivot_table(
        index="model_name",
        columns="metric_name",
        values="metric_value",
        aggfunc="first",
    ).reset_index()
    metric_rows = []
    for _, row in pivot.iterrows():
        metric_rows.append(
            [
                row.get("model_name"),
                _fmt_pct(row.get("mape")),
                _fmt_number(row.get("mae")),
                _fmt_number(row.get("rmse")),
                _fmt_pct(row.get("bias")),
            ]
        )
    lines.extend(_markdown_table(["Model", "MAPE", "MAE", "RMSE", "Bias"], metric_rows))
    lines.append("")
    if best_model:
        lines.append(
            "Model selection: the pipeline chooses the model with the lowest validation MAPE, "
            "then stores MAE, RMSE, and bias so stakeholders can inspect scale error and "
            "systematic over- or under-forecasting."
        )
        lines.append("")

    if not forecast_summary.empty:
        summary = forecast_summary.iloc[0].to_dict()
        lines.extend(
            [
                f"- Forecast horizon: {_fmt_date(summary.get('first_forecast_date'))} to "
                f"{_fmt_date(summary.get('last_forecast_date'))}.",
                f"- Forecast rows: {_fmt_int(summary.get('forecast_rows'))}.",
                f"- Average forecast demand: {_fmt_number(summary.get('avg_forecast_demand'))}.",
                f"- Average safety stock: {_fmt_number(summary.get('avg_safety_stock'))}.",
                f"- Stockout-risk rows: {_fmt_int(summary.get('stockout_risk_rows'))}.",
                "",
            ]
        )

    rows = [
        [
            row.get("item_id"),
            row.get("store_id"),
            _fmt_date(row.get("forecast_date")),
            _fmt_number(row.get("forecast_demand")),
            _fmt_number(row.get("safety_stock")),
            _fmt_number(row.get("reorder_point")),
        ]
        for _, row in top_stockout.iterrows()
    ]
    lines.extend(
        _markdown_table(["Item", "Store", "Date", "Forecast", "Safety Stock", "ROP"], rows)
    )
    lines.append("")


def _growth_section(lines: list[str], frames: dict[str, Any]) -> None:
    lines.extend(["## User Growth", ""])
    churn_summary = frames["churn_summary"]
    growth_metric = frames["growth_metric"]
    if not churn_summary.empty:
        summary = churn_summary.iloc[0].to_dict()
        lines.extend(
            [
                f"- Customers scored: {_fmt_int(summary.get('scored_customers'))}.",
                f"- Average repeat-purchase probability: "
                f"{_fmt_pct(summary.get('avg_repeat_purchase_probability'))}.",
                f"- Average churn probability: {_fmt_pct(summary.get('avg_churn_probability'))}.",
                f"- High-churn customers: {_fmt_int(summary.get('high_churn_customers'))}.",
                f"- Model: {summary.get('model_name')}.",
            ]
        )
    if not growth_metric.empty:
        metric = growth_metric.iloc[0].to_dict()
        lines.append(
            f"- Validation signal: {metric.get('metric_name')} = "
            f"{_fmt_number(metric.get('metric_value'), 4)}."
        )
    lines.append("")

    lifecycle_rows = [
        [
            row.get("lifecycle_segment"),
            _fmt_int(row.get("customers")),
            _fmt_pct(row.get("avg_churn_probability")),
        ]
        for _, row in frames["lifecycle"].iterrows()
    ]
    lines.extend(_markdown_table(["Lifecycle Segment", "Customers", "Avg Churn"], lifecycle_rows))
    lines.append("")

    importance_rows = [
        [
            row.get("feature_name"),
            _fmt_number(row.get("importance"), 3),
            row.get("importance_type"),
            row.get("interpretation"),
        ]
        for _, row in frames["growth_importance"].iterrows()
    ]
    lines.extend(["Growth feature drivers:", ""])
    lines.extend(
        _markdown_table(["Feature", "Importance", "Type", "Interpretation"], importance_rows)
    )
    lines.append("")

    funnel_rows = [
        [
            row.get("metric_name"),
            _fmt_number(row.get("metric_value"), 4),
            row.get("metric_unit"),
            row.get("details"),
        ]
        for _, row in frames["funnel"].iterrows()
    ]
    lines.extend(_markdown_table(["Funnel Metric", "Value", "Unit", "Definition"], funnel_rows))
    lines.append("")


def _experiment_section(lines: list[str], frames: dict[str, Any]) -> None:
    lines.extend(["## Experimentation", ""])
    experiment = frames["experiment"]
    if experiment.empty:
        lines.extend(["Experiment results are not available yet.", ""])
        return
    row = experiment.iloc[0].to_dict()
    lines.extend(
        [
            f"Decision: **{row.get('decision')}**",
            "",
            *_markdown_table(
                ["Metric", "Value"],
                [
                    ["Control variant", row.get("control_variant")],
                    ["Treatment variant", row.get("treatment_variant")],
                    ["Control users", _fmt_int(row.get("control_users"))],
                    ["Treatment users", _fmt_int(row.get("treatment_users"))],
                    ["Control conversion", _fmt_pct(row.get("control_rate"))],
                    ["Treatment conversion", _fmt_pct(row.get("treatment_rate"))],
                    ["Absolute uplift", _fmt_pct(row.get("absolute_uplift"))],
                    ["Relative uplift", _fmt_pct(row.get("relative_uplift"))],
                    [
                        "95% CI",
                        f"{_fmt_pct(row.get('ci_lower'))} to {_fmt_pct(row.get('ci_upper'))}",
                    ],
                    ["p-value", _fmt_number(row.get("p_value"), 4)],
                ],
            ),
            "",
            "Business interpretation: `ship` requires positive statistically significant uplift, "
            "`do not ship` requires negative statistically significant uplift, and all other "
            "outcomes remain inconclusive. Small samples should be treated as "
            "directional evidence, "
            "not a launch mandate.",
            "",
        ]
    )


def _location_section(lines: list[str], frames: dict[str, Any]) -> None:
    lines.extend(["## Location Intelligence", ""])
    rows = [
        [
            _fmt_int(row.get("rank")),
            row.get("neighbourhood"),
            _fmt_number(row.get("opportunity_score"), 3),
            _fmt_number(row.get("demand_score"), 3),
            _fmt_number(row.get("price_score"), 3),
            _fmt_number(row.get("poi_score"), 3),
            _fmt_number(row.get("median_price")),
            _fmt_int(row.get("listing_count")),
        ]
        for _, row in frames["locations"].iterrows()
    ]
    lines.extend(
        _markdown_table(
            [
                "Rank",
                "Neighbourhood",
                "Opportunity",
                "Demand",
                "Price",
                "POI",
                "Median Price",
                "Listings",
            ],
            rows,
        )
    )
    lines.extend(
        [
            "",
            "Limitation: Airbnb listings are a proxy for neighborhood demand and short-term rental "
            "activity, not a complete view of Bangkok real-estate fundamentals. "
            "Production use would "
            "add official transactions, zoning, transport distance, and demographic data.",
            "",
        ]
    )


def _monitoring_section(lines: list[str], frames: dict[str, Any]) -> None:
    lines.extend(["## Monitoring and Deployment", ""])
    rows = [
        [row.get("module"), _fmt_int(row.get("metric_rows")), row.get("latest_run_ts")]
        for _, row in frames["monitoring"].iterrows()
    ]
    lines.extend(_markdown_table(["Module", "Metric Rows", "Latest Run"], rows))
    lines.extend(
        [
            "",
            "Operational surfaces: DuckDB tables feed FastAPI endpoints, Streamlit pages, "
            "BI exports, "
            "and SQL-backed monitoring metrics for row counts, missing-value rates, freshness, "
            "forecast error, prediction volume, and feature drift.",
            "",
        ]
    )


def _interview_section(lines: list[str]) -> None:
    lines.extend(
        [
            "## Interview Talking Points",
            "",
            "- Project choice: one platform demonstrates forecasting, growth, experimentation, and "
            "location intelligence in a business setting rather than isolated notebooks.",
            "- Data model: curated dim/fact/model tables keep ingestion, modeling, "
            "dashboards, and APIs "
            "on the same contract.",
            "- Leakage control: forecasting uses lagged history; growth modeling uses a time-based "
            "holdout; experiments are evaluated from user-level assignment and conversion data.",
            "- Deployment path: local FastAPI and Streamlit can move behind Docker Compose, "
            "then to a "
            "scheduled cloud job with persisted DuckDB/Postgres outputs.",
            "- Monitoring path: freshness, missingness, forecast error, row volume, and "
            "feature drift "
            "are stored as queryable metrics instead of one-off notebook output.",
            "",
        ]
    )


def _data_section(lines: list[str], data_status: dict[str, Any]) -> None:
    lines.extend(["## Data Readiness", ""])
    lines.append(f"Ready datasets: {data_status['ready']} of {data_status['total']}.")
    lines.append("")
    rows = []
    for dataset in data_status["datasets"]:
        rows.append(
            [
                dataset["id"],
                "ready" if dataset["ready"] else "missing",
                dataset["raw_folder"],
                "; ".join(dataset["missing"]) if dataset["missing"] else "all required files found",
            ]
        )
    lines.extend(_markdown_table(["Dataset", "Status", "Folder", "Detail"], rows))
    lines.append("")


def _build_report(paths: ProjectPaths, frames: dict[str, Any], data_status: dict[str, Any]):
    generated_at = _now()
    highlights = _build_highlights(frames)
    lines = [
        "# Business Summary Report",
        "",
        f"Generated at: `{generated_at}`",
        "",
        "This report is generated from the current DuckDB outputs. If the database was built from "
        "fixture data, treat the numbers as workflow evidence; rerun after placing real "
        "raw datasets "
        "for portfolio-ready findings.",
        "",
        "## Executive Highlights",
        "",
    ]
    for value in highlights.values():
        lines.append(f"- {value}")
    lines.append("")

    _data_section(lines, data_status)
    _forecast_section(lines, frames)
    _growth_section(lines, frames)
    _experiment_section(lines, frames)
    _location_section(lines, frames)
    _monitoring_section(lines, frames)
    _interview_section(lines)

    lines.extend(
        [
            "## Next Steps",
            "",
            "- Replace fixture outputs with full M5, Olist, marketing A/B, "
            "Inside Airbnb Bangkok, and "
            "OSM-derived features.",
            "- Capture fresh dashboard screenshots after the real-data pipeline is complete.",
            "- Add production scheduling, cloud deployment, and model registry tooling after "
            "the local "
            "portfolio workflow is stable.",
            "",
        ]
    )

    payload = {
        "generated_at": generated_at,
        "db_path": _display_path(paths.db_path, paths.root),
        "data_readiness": data_status,
        "highlights": highlights,
    }
    return lines, payload


def generate_business_summary(paths: ProjectPaths | None = None) -> BusinessSummaryResult:
    """Write markdown/json business summary reports from current project outputs."""

    paths = paths or ProjectPaths.from_env()
    if not paths.db_path.exists():
        raise FileNotFoundError(
            f"DuckDB database not found at {_display_path(paths.db_path, paths.root)}. "
            "Run build-warehouse and model commands first."
        )

    paths.report_dir.mkdir(parents=True, exist_ok=True)
    frames = _load_summary_frames(paths)
    data_status = _dataset_status(paths)
    lines, payload = _build_report(paths, frames, data_status)
    report_path = paths.report_dir / "business_summary.md"
    json_path = paths.report_dir / "business_summary.json"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    sections_written = sum(1 for line in lines if line.startswith("## "))
    return BusinessSummaryResult(
        report_path=report_path,
        json_path=json_path,
        sections_written=sections_written,
    )

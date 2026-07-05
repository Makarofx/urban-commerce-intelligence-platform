"""Command line interface for the Urban Commerce Intelligence Platform."""

from __future__ import annotations

import argparse
from pathlib import Path

from urban_commerce.config import ProjectPaths, ensure_project_dirs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="urban-commerce",
        description="Urban Commerce Intelligence Platform command line interface.",
    )
    parser.add_argument("--db-path", type=Path, default=ProjectPaths.from_env().db_path)
    parser.add_argument("--raw-root", type=Path, default=ProjectPaths.from_env().raw_root)
    parser.add_argument("--report-dir", type=Path, default=ProjectPaths.from_env().report_dir)
    parser.add_argument("--model-dir", type=Path, default=ProjectPaths.from_env().model_dir)
    parser.add_argument("--export-dir", type=Path, default=ProjectPaths.from_env().export_dir)

    subparsers = parser.add_subparsers(dest="command", required=True)

    warehouse = subparsers.add_parser("build-warehouse", help="Build curated DuckDB tables.")
    warehouse.add_argument("--strict", action="store_true", help="Require every source dataset.")
    warehouse.add_argument("--m5-item-limit", type=int, default=500)

    raw_data = subparsers.add_parser("validate-raw-data", help="Validate raw dataset files.")
    raw_data.add_argument(
        "--skip-column-checks",
        action="store_true",
        help="Only check required file presence, not CSV headers.",
    )

    forecast = subparsers.add_parser("train-forecast", help="Train demand forecasting models.")
    forecast.add_argument("--horizon", type=int, default=28)
    forecast.add_argument("--max-series", type=int, default=20)

    growth = subparsers.add_parser("train-growth", help="Train growth and churn models.")
    growth.add_argument("--holdout-days", type=int, default=90)

    experiment = subparsers.add_parser("evaluate-experiment", help="Evaluate A/B test results.")
    experiment.add_argument("--alpha", type=float, default=0.05)

    location = subparsers.add_parser("score-locations", help="Score Bangkok neighborhoods.")
    location.add_argument("--top-n", type=int, default=25)

    osm = subparsers.add_parser("fetch-osm-poi-features", help="Fetch OSM POI features.")
    osm.add_argument("--listings-path", type=Path, default=None)
    osm.add_argument("--output-path", type=Path, default=None)
    osm.add_argument("--radius-meters", type=int, default=1000)
    osm.add_argument("--max-neighbourhoods", type=int, default=None)
    osm.add_argument("--overpass-url", default="https://overpass-api.de/api/interpreter")
    osm.add_argument("--timeout-seconds", type=int, default=60)
    osm.add_argument("--sleep-seconds", type=float, default=1.0)

    subparsers.add_parser("run-monitoring", help="Refresh monitoring metrics.")

    subparsers.add_parser(
        "write-business-report",
        help="Generate the stakeholder-facing business summary report.",
    )

    subparsers.add_parser(
        "write-data-checklist",
        help="Generate the raw-data download checklist from the source manifest.",
    )

    metrics_report = subparsers.add_parser(
        "write-business-metrics",
        help="Run SQL business metric queries and write reproducibility reports.",
    )
    metrics_report.add_argument(
        "--sql-path",
        type=Path,
        default=None,
        help="Optional named-query SQL file. Defaults to sql/business_metrics.sql.",
    )

    export = subparsers.add_parser("export-bi-tables", help="Export BI-ready CSV files.")
    export.add_argument(
        "--tables",
        nargs="+",
        default=None,
        help="Optional table list. Defaults to the project BI export table set.",
    )

    audit = subparsers.add_parser("audit-readiness", help="Write portfolio readiness report.")
    audit.add_argument("--api-url", default=None, help="Optional FastAPI health URL to check.")
    audit.add_argument(
        "--dashboard-url",
        default=None,
        help="Optional Streamlit dashboard URL to check.",
    )
    audit.add_argument(
        "--check-docker-runtime",
        action="store_true",
        help="Check Docker CLI and Compose availability for final local deployment verification.",
    )

    pipeline = subparsers.add_parser("run-pipeline", help="Run the full local pipeline.")
    pipeline.add_argument("--m5-item-limit", type=int, default=500)
    pipeline.add_argument("--forecast-horizon", type=int, default=28)
    pipeline.add_argument("--max-series", type=int, default=20)
    pipeline.add_argument("--growth-holdout-days", type=int, default=90)
    pipeline.add_argument("--experiment-alpha", type=float, default=0.05)
    pipeline.add_argument("--location-top-n", type=int, default=25)
    pipeline.add_argument("--skip-column-checks", action="store_true")
    pipeline.add_argument("--api-url", default=None, help="Optional FastAPI health URL to check.")
    pipeline.add_argument(
        "--dashboard-url",
        default=None,
        help="Optional Streamlit dashboard URL to check.",
    )
    pipeline.add_argument(
        "--check-docker-runtime",
        action="store_true",
        help="Include Docker CLI and Compose availability in the readiness audit step.",
    )

    demo = subparsers.add_parser(
        "run-demo",
        help="Run a fixture-backed demo pipeline without requiring downloaded raw data.",
    )
    demo.add_argument("--forecast-horizon", type=int, default=7)
    demo.add_argument("--max-series", type=int, default=3)
    demo.add_argument("--location-top-n", type=int, default=3)
    demo.add_argument("--api-url", default=None, help="Optional FastAPI health URL to check.")
    demo.add_argument(
        "--dashboard-url",
        default=None,
        help="Optional Streamlit dashboard URL to check.",
    )
    demo.add_argument(
        "--check-docker-runtime",
        action="store_true",
        help="Include Docker CLI and Compose availability in the demo readiness audit step.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    paths = ensure_project_dirs(
        ProjectPaths(
            raw_root=args.raw_root,
            processed_dir=args.db_path.parent,
            export_dir=args.export_dir,
            report_dir=args.report_dir,
            model_dir=args.model_dir,
            db_path=args.db_path,
        )
    )

    if args.command == "build-warehouse":
        from urban_commerce.ingestion.warehouse import build_warehouse

        result = build_warehouse(
            raw_root=paths.raw_root,
            db_path=paths.db_path,
            report_dir=paths.report_dir,
            strict=args.strict,
            m5_item_limit=args.m5_item_limit,
        )
        print(result.summary)
        return 0

    if args.command == "validate-raw-data":
        from urban_commerce.validation.raw_data import validate_raw_data

        result = validate_raw_data(
            raw_root=paths.raw_root,
            report_dir=paths.report_dir,
            root=paths.root,
            check_columns=not args.skip_column_checks,
        )
        print(result)
        return 0 if result.is_ready else 1

    if args.command == "train-forecast":
        from urban_commerce.models.forecasting import train_forecast_models

        result = train_forecast_models(
            db_path=paths.db_path,
            model_dir=paths.model_dir,
            horizon=args.horizon,
            max_series=args.max_series,
        )
        print(result)
        return 0

    if args.command == "train-growth":
        from urban_commerce.models.growth import train_growth_model

        result = train_growth_model(
            db_path=paths.db_path,
            model_dir=paths.model_dir,
            holdout_days=args.holdout_days,
        )
        print(result)
        return 0

    if args.command == "evaluate-experiment":
        from urban_commerce.models.experiment import evaluate_experiment

        result = evaluate_experiment(
            db_path=paths.db_path,
            report_dir=paths.report_dir,
            alpha=args.alpha,
        )
        print(result)
        return 0

    if args.command == "score-locations":
        from urban_commerce.models.location import score_locations

        result = score_locations(
            db_path=paths.db_path,
            model_dir=paths.model_dir,
            top_n=args.top_n,
        )
        print(result)
        return 0

    if args.command == "fetch-osm-poi-features":
        from urban_commerce.ingestion.osm import fetch_osm_poi_features

        result = fetch_osm_poi_features(
            raw_root=paths.raw_root,
            listings_path=args.listings_path,
            output_path=args.output_path,
            radius_meters=args.radius_meters,
            max_neighbourhoods=args.max_neighbourhoods,
            overpass_url=args.overpass_url,
            timeout_seconds=args.timeout_seconds,
            sleep_seconds=args.sleep_seconds,
        )
        print(result)
        return 0

    if args.command == "run-monitoring":
        from urban_commerce.monitoring.metrics import refresh_monitoring_metrics

        result = refresh_monitoring_metrics(db_path=paths.db_path)
        print(result)
        return 0

    if args.command == "write-business-report":
        from urban_commerce.reports.business_summary import generate_business_summary

        result = generate_business_summary(paths=paths)
        print(result)
        return 0

    if args.command == "write-data-checklist":
        from urban_commerce.reports.data_checklist import generate_raw_data_checklist

        result = generate_raw_data_checklist(paths=paths)
        print(result)
        return 0

    if args.command == "write-business-metrics":
        from urban_commerce.reports.business_metrics import (
            DEFAULT_SQL_PATH,
            generate_business_metrics_report,
        )

        result = generate_business_metrics_report(
            paths=paths,
            sql_path=args.sql_path or DEFAULT_SQL_PATH,
        )
        print(result)
        return 0

    if args.command == "export-bi-tables":
        from urban_commerce.exports.bi import export_bi_tables

        result = export_bi_tables(
            db_path=paths.db_path,
            export_dir=paths.export_dir,
            tables=args.tables,
        )
        print(result)
        return 0

    if args.command == "audit-readiness":
        from urban_commerce.audit.readiness import audit_readiness

        result = audit_readiness(
            paths=paths,
            api_url=args.api_url,
            dashboard_url=args.dashboard_url,
            check_docker_runtime=args.check_docker_runtime,
        )
        print(result)
        return 0

    if args.command == "run-pipeline":
        from urban_commerce.orchestration.pipeline import run_pipeline

        result = run_pipeline(
            paths=paths,
            m5_item_limit=args.m5_item_limit,
            forecast_horizon=args.forecast_horizon,
            max_series=args.max_series,
            growth_holdout_days=args.growth_holdout_days,
            experiment_alpha=args.experiment_alpha,
            location_top_n=args.location_top_n,
            check_raw_columns=not args.skip_column_checks,
            api_url=args.api_url,
            dashboard_url=args.dashboard_url,
            check_docker_runtime=args.check_docker_runtime,
        )
        print(result)
        return 0 if result.succeeded else 1

    if args.command == "run-demo":
        from urban_commerce.orchestration.pipeline import run_pipeline

        demo_raw_root = paths.root / "tests" / "fixtures" / "raw"
        demo_paths = ensure_project_dirs(
            ProjectPaths(
                raw_root=demo_raw_root,
                processed_dir=paths.processed_dir,
                export_dir=paths.export_dir / "demo",
                report_dir=paths.report_dir / "demo",
                model_dir=paths.model_dir / "demo",
                db_path=paths.processed_dir / "urban_commerce_demo.duckdb",
            )
        )
        result = run_pipeline(
            paths=demo_paths,
            m5_item_limit=3,
            forecast_horizon=args.forecast_horizon,
            max_series=args.max_series,
            growth_holdout_days=90,
            experiment_alpha=0.05,
            location_top_n=args.location_top_n,
            check_raw_columns=True,
            api_url=args.api_url,
            dashboard_url=args.dashboard_url,
            check_docker_runtime=args.check_docker_runtime,
        )
        print(result)
        return 0 if result.succeeded else 1

    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

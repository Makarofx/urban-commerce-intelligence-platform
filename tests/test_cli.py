from pathlib import Path

from urban_commerce.cli import build_parser, main

FIXTURE_RAW = Path(__file__).parent / "fixtures" / "raw"


def _base_args(tmp_path):
    return [
        "--db-path",
        str(tmp_path / "urban_commerce.duckdb"),
        "--raw-root",
        str(FIXTURE_RAW),
        "--report-dir",
        str(tmp_path / "reports"),
        "--model-dir",
        str(tmp_path / "models"),
        "--export-dir",
        str(tmp_path / "exports"),
    ]


def test_build_warehouse_cli_smoke(tmp_path):
    exit_code = main(
        [
            "--db-path",
            str(tmp_path / "urban_commerce.duckdb"),
            "--raw-root",
            str(FIXTURE_RAW),
            "--report-dir",
            str(tmp_path / "reports"),
            "build-warehouse",
            "--m5-item-limit",
            "2",
        ]
    )

    assert exit_code == 0


def test_cli_includes_bi_export_command():
    parser = build_parser()
    args = parser.parse_args(["export-bi-tables", "--tables", "model_forecast_output"])

    assert args.command == "export-bi-tables"
    assert args.tables == ["model_forecast_output"]


def test_cli_includes_readiness_audit_command():
    parser = build_parser()
    args = parser.parse_args(
        [
            "audit-readiness",
            "--api-url",
            "http://127.0.0.1:8000/health",
            "--dashboard-url",
            "http://127.0.0.1:8501",
            "--check-docker-runtime",
        ]
    )

    assert args.command == "audit-readiness"
    assert args.api_url == "http://127.0.0.1:8000/health"
    assert args.dashboard_url == "http://127.0.0.1:8501"
    assert args.check_docker_runtime is True


def test_validate_raw_data_cli_smoke(tmp_path):
    exit_code = main(
        [
            "--raw-root",
            str(FIXTURE_RAW),
            "--report-dir",
            str(tmp_path / "reports"),
            "validate-raw-data",
        ]
    )

    assert exit_code == 0


def test_cli_includes_osm_fetch_command():
    parser = build_parser()
    args = parser.parse_args(
        [
            "fetch-osm-poi-features",
            "--listings-path",
            str(FIXTURE_RAW / "inside_airbnb_bangkok" / "listings.csv"),
            "--max-neighbourhoods",
            "2",
        ]
    )

    assert args.command == "fetch-osm-poi-features"
    assert args.max_neighbourhoods == 2


def test_cli_includes_business_report_command():
    parser = build_parser()
    args = parser.parse_args(["write-business-report"])

    assert args.command == "write-business-report"


def test_cli_includes_data_checklist_command():
    parser = build_parser()
    args = parser.parse_args(["write-data-checklist"])

    assert args.command == "write-data-checklist"


def test_cli_includes_business_metrics_command():
    parser = build_parser()
    args = parser.parse_args(["write-business-metrics", "--sql-path", "sql/business_metrics.sql"])

    assert args.command == "write-business-metrics"
    assert args.sql_path == Path("sql/business_metrics.sql")


def test_run_pipeline_cli_smoke(tmp_path):
    exit_code = main(
        [
            "--db-path",
            str(tmp_path / "urban_commerce.duckdb"),
            "--raw-root",
            str(FIXTURE_RAW),
            "--report-dir",
            str(tmp_path / "reports"),
            "--model-dir",
            str(tmp_path / "models"),
            "--export-dir",
            str(tmp_path / "exports"),
            "run-pipeline",
            "--m5-item-limit",
            "3",
            "--forecast-horizon",
            "7",
            "--max-series",
            "3",
            "--location-top-n",
            "3",
        ]
    )

    assert exit_code == 0


def test_run_demo_cli_smoke(tmp_path):
    exit_code = main(
        [
            "--db-path",
            str(tmp_path / "ignored_default.duckdb"),
            "--report-dir",
            str(tmp_path / "reports"),
            "--model-dir",
            str(tmp_path / "models"),
            "--export-dir",
            str(tmp_path / "exports"),
            "run-demo",
        ]
    )

    assert exit_code == 0
    assert (tmp_path / "urban_commerce_demo.duckdb").exists()
    assert (tmp_path / "reports" / "demo" / "pipeline_run_report.md").exists()
    assert (tmp_path / "reports" / "demo" / "raw_data_download_checklist.md").exists()


def test_public_cli_commands_smoke_with_fixture_data(tmp_path, monkeypatch):
    import urban_commerce.ingestion.osm as osm

    monkeypatch.setattr(
        osm,
        "fetch_overpass_json",
        lambda *args, **kwargs: {
            "elements": [
                {"type": "node", "id": 1, "tags": {"amenity": "restaurant"}},
                {"type": "node", "id": 2, "tags": {"shop": "convenience"}},
                {"type": "node", "id": 3, "tags": {"highway": "bus_stop"}},
            ]
        },
    )

    command_args = [
        ["validate-raw-data"],
        ["build-warehouse", "--m5-item-limit", "3"],
        ["train-forecast", "--horizon", "7", "--max-series", "3"],
        ["train-growth", "--holdout-days", "90"],
        ["evaluate-experiment"],
        ["score-locations", "--top-n", "3"],
        ["run-monitoring"],
        ["export-bi-tables"],
        ["write-business-report"],
        ["write-data-checklist"],
        ["write-business-metrics"],
        ["audit-readiness"],
        [
            "fetch-osm-poi-features",
            "--listings-path",
            str(FIXTURE_RAW / "inside_airbnb_bangkok" / "listings.csv"),
            "--output-path",
            str(tmp_path / "poi_features.csv"),
            "--max-neighbourhoods",
            "1",
            "--sleep-seconds",
            "0",
        ],
    ]

    for command in command_args:
        assert main([*_base_args(tmp_path), *command]) == 0

    assert (tmp_path / "reports" / "business_summary.md").exists()
    assert (tmp_path / "reports" / "raw_data_download_checklist.md").exists()
    assert (tmp_path / "reports" / "business_metrics_report.md").exists()
    assert (tmp_path / "exports" / "bi" / "BI_EXPORT_MANIFEST.md").exists()
    assert (tmp_path / "poi_features.csv").exists()

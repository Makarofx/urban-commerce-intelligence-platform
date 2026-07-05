from pathlib import Path

from urban_commerce.config import ProjectPaths
from urban_commerce.ingestion.warehouse import build_warehouse
from urban_commerce.models.experiment import evaluate_experiment
from urban_commerce.models.forecasting import train_forecast_models
from urban_commerce.models.growth import train_growth_model
from urban_commerce.models.location import score_locations
from urban_commerce.monitoring.metrics import refresh_monitoring_metrics
from urban_commerce.reports.business_metrics import (
    DEFAULT_SQL_PATH,
    generate_business_metrics_report,
    load_named_queries,
)

FIXTURE_RAW = Path(__file__).parent / "fixtures" / "raw"


def test_business_metrics_sql_pack_is_named():
    queries = load_named_queries(DEFAULT_SQL_PATH)

    assert "executive_overview" in queries
    assert "forecast_accuracy_latest" in queries
    assert "location_top_opportunities" in queries


def test_business_metrics_report_runs_fixture_queries(tmp_path):
    db_path = tmp_path / "urban_commerce.duckdb"
    report_dir = tmp_path / "reports"
    model_dir = tmp_path / "models"
    paths = ProjectPaths(
        raw_root=FIXTURE_RAW,
        processed_dir=tmp_path,
        export_dir=tmp_path / "exports",
        report_dir=report_dir,
        model_dir=model_dir,
        db_path=db_path,
    )

    build_warehouse(
        raw_root=paths.raw_root,
        db_path=paths.db_path,
        report_dir=paths.report_dir,
        m5_item_limit=3,
    )
    train_forecast_models(
        db_path=paths.db_path,
        model_dir=paths.model_dir,
        horizon=7,
        max_series=3,
    )
    train_growth_model(db_path=paths.db_path, model_dir=paths.model_dir, holdout_days=90)
    evaluate_experiment(db_path=paths.db_path, report_dir=paths.report_dir)
    score_locations(db_path=paths.db_path, model_dir=paths.model_dir, top_n=3)
    refresh_monitoring_metrics(db_path=paths.db_path)

    result = generate_business_metrics_report(paths=paths)

    assert result.query_count >= 8
    assert result.report_path.exists()
    assert result.json_path.exists()
    report_text = result.report_path.read_text(encoding="utf-8")
    assert "Business Metrics SQL Report" in report_text
    assert "Executive Overview" in report_text
    assert "Forecast Accuracy Latest" in report_text

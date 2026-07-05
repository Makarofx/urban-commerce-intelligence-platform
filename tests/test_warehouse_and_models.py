from pathlib import Path

from urban_commerce.ingestion.warehouse import build_warehouse
from urban_commerce.models.experiment import evaluate_experiment
from urban_commerce.models.location import score_locations
from urban_commerce.monitoring.metrics import refresh_monitoring_metrics
from urban_commerce.utils.duckdb import connect

FIXTURE_RAW = Path(__file__).parent / "fixtures" / "raw"


def test_build_warehouse_with_fixture_data(tmp_path):
    db_path = tmp_path / "urban_commerce.duckdb"
    report_dir = tmp_path / "reports"

    result = build_warehouse(
        raw_root=FIXTURE_RAW,
        db_path=db_path,
        report_dir=report_dir,
        m5_item_limit=3,
    )

    assert db_path.exists()
    assert result.report_path.exists()
    report_text = result.report_path.read_text(encoding="utf-8")
    assert "Data Quality Report" in report_text
    assert "Dataset Validation" in report_text
    assert "Curated Warehouse Table Health" in report_text
    assert "fact_daily_demand" in report_text
    assert "model_forecast_output" not in report_text
    con = connect(db_path)
    try:
        assert con.execute("select count(*) from fact_daily_demand").fetchone()[0] > 0
        assert con.execute("select count(*) from fact_orders").fetchone()[0] > 0
        assert con.execute("select count(*) from fact_experiments").fetchone()[0] > 0
        assert con.execute("select count(*) from fact_property_listings").fetchone()[0] > 0
    finally:
        con.close()


def test_experiment_location_and_monitoring_outputs(tmp_path):
    db_path = tmp_path / "urban_commerce.duckdb"
    report_dir = tmp_path / "reports"
    model_dir = tmp_path / "models"
    build_warehouse(
        raw_root=FIXTURE_RAW,
        db_path=db_path,
        report_dir=report_dir,
        m5_item_limit=3,
    )

    experiment = evaluate_experiment(db_path=db_path, report_dir=report_dir)
    location = score_locations(db_path=db_path, model_dir=model_dir, top_n=3)
    monitoring = refresh_monitoring_metrics(db_path=db_path)

    assert experiment.decision in {"ship", "do not ship", "inconclusive"}
    report_text = (report_dir / "experiment_report.md").read_text(encoding="utf-8")
    assert "Sample-size note" in report_text
    assert "Business interpretation" in report_text
    assert location.scored_locations == 3
    assert monitoring.metric_rows > 0
    con = connect(db_path)
    try:
        assert (
            con.execute(
                """
                select count(*)
                from model_monitoring_metrics
                where metric_name like 'feature_drift_%'
                """
            ).fetchone()[0]
            > 0
        )
    finally:
        con.close()

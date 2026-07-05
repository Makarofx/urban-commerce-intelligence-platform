from pathlib import Path

from urban_commerce.config import PROJECT_ROOT, ProjectPaths
from urban_commerce.orchestration.pipeline import run_pipeline
from urban_commerce.utils.duckdb import connect

FIXTURE_RAW = Path(__file__).parent / "fixtures" / "raw"


def test_run_pipeline_with_fixture_data(tmp_path):
    paths = ProjectPaths(
        root=PROJECT_ROOT,
        raw_root=FIXTURE_RAW,
        processed_dir=tmp_path,
        export_dir=tmp_path / "exports",
        report_dir=tmp_path / "reports",
        model_dir=tmp_path / "models",
        db_path=tmp_path / "urban_commerce.duckdb",
    )

    result = run_pipeline(
        paths=paths,
        m5_item_limit=3,
        forecast_horizon=7,
        max_series=3,
        location_top_n=3,
    )

    assert result.succeeded
    assert result.report_path.exists()
    assert result.json_path.exists()
    assert len(result.steps) == 12
    assert (paths.report_dir / "raw_data_download_checklist.md").exists()
    assert (paths.report_dir / "business_summary.md").exists()
    assert (paths.report_dir / "business_metrics_report.md").exists()
    con = connect(paths.db_path)
    try:
        assert con.execute("select count(*) from model_forecast_output").fetchone()[0] == 21
        assert con.execute("select count(*) from model_churn_scores").fetchone()[0] > 0
        assert (
            con.execute("select count(*) from model_growth_feature_importance").fetchone()[0] >= 5
        )
        assert con.execute("select count(*) from model_location_scores").fetchone()[0] == 3
    finally:
        con.close()


def test_run_pipeline_fails_early_when_raw_data_missing(tmp_path):
    paths = ProjectPaths(
        root=PROJECT_ROOT,
        raw_root=tmp_path / "raw",
        processed_dir=tmp_path,
        export_dir=tmp_path / "exports",
        report_dir=tmp_path / "reports",
        model_dir=tmp_path / "models",
        db_path=tmp_path / "urban_commerce.duckdb",
    )
    paths.raw_root.mkdir()

    result = run_pipeline(paths=paths)

    assert not result.succeeded
    assert result.steps[0].name == "write_data_checklist"
    assert result.steps[0].status == "passed"
    assert result.steps[-1].name == "validate_raw_data"
    assert result.steps[-1].status == "failed"
    assert result.report_path.exists()

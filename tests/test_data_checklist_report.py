from pathlib import Path

from urban_commerce.config import ProjectPaths
from urban_commerce.reports.data_checklist import generate_raw_data_checklist

FIXTURE_RAW = Path(__file__).parent / "fixtures" / "raw"


def test_raw_data_download_checklist_reports_missing_and_ready_states(tmp_path):
    missing_paths = ProjectPaths(
        raw_root=tmp_path / "missing_raw",
        report_dir=tmp_path / "reports_missing",
        db_path=tmp_path / "urban_commerce.duckdb",
    )
    missing_paths.raw_root.mkdir()

    missing_result = generate_raw_data_checklist(paths=missing_paths)

    assert missing_result.dataset_count == 5
    assert missing_result.ready_count == 0
    missing_text = missing_result.report_path.read_text(encoding="utf-8")
    assert "Raw Data Download Checklist" in missing_text
    assert "M5 Forecasting Accuracy" in missing_text
    assert "python -m urban_commerce.cli validate-raw-data" in missing_text

    ready_paths = ProjectPaths(
        raw_root=FIXTURE_RAW,
        report_dir=tmp_path / "reports_ready",
        db_path=tmp_path / "urban_commerce.duckdb",
    )

    ready_result = generate_raw_data_checklist(paths=ready_paths)

    assert ready_result.ready_count == 5
    assert ready_result.json_path.exists()

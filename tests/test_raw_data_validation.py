from pathlib import Path

from urban_commerce.config import PROJECT_ROOT
from urban_commerce.validation.raw_data import validate_raw_data

FIXTURE_RAW = Path(__file__).parent / "fixtures" / "raw"


def test_validate_raw_data_with_fixture_sources(tmp_path):
    result = validate_raw_data(
        raw_root=FIXTURE_RAW,
        report_dir=tmp_path / "reports",
        root=PROJECT_ROOT,
    )

    assert result.is_ready
    assert result.failed == 0
    assert result.report_path.exists()
    report_text = result.report_path.read_text(encoding="utf-8")
    assert "Raw Data Validation Report" in report_text
    assert "Required columns present" in report_text


def test_validate_raw_data_reports_missing_files(tmp_path):
    raw_root = tmp_path / "raw"
    raw_root.mkdir()

    result = validate_raw_data(
        raw_root=raw_root,
        report_dir=tmp_path / "reports",
        root=PROJECT_ROOT,
    )

    assert not result.is_ready
    assert result.failed > 0
    report_text = result.report_path.read_text(encoding="utf-8")
    assert "Missing sales history" in report_text
    assert "Missing cached POI features" in report_text

"""Raw data validation against the source manifest."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from urban_commerce.data_sources import (
    DataSource,
    describe_required_group,
    evaluate_required_group,
    load_data_sources,
    matching_files,
)
from urban_commerce.utils.validation import normalize_column_name


@dataclass(frozen=True)
class RawDataValidationItem:
    dataset_id: str
    check_name: str
    status: str
    detail: str


@dataclass(frozen=True)
class RawDataValidationResult:
    report_path: Path
    json_path: Path
    passed: int
    warnings: int
    failed: int

    @property
    def is_ready(self) -> bool:
        return self.failed == 0

    def __str__(self) -> str:
        return (
            "Raw data validation complete. "
            f"Passed: {self.passed}; warnings: {self.warnings}; failed: {self.failed}; "
            f"report: {self.report_path}."
        )


def _status_counts(items: list[RawDataValidationItem]) -> tuple[int, int, int]:
    passed = sum(item.status == "passed" for item in items)
    warnings = sum(item.status == "warning" for item in items)
    failed = sum(item.status == "failed" for item in items)
    return passed, warnings, failed


def _display_path(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root)).replace("\\", "/")
    except ValueError:
        return str(path)


def _read_csv_header(path: Path) -> list[str]:
    try:
        import pandas as pd
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "pandas is required for raw-data header validation. "
            'Install the project with `pip install -e ".[dev]"`.'
        ) from exc
    frame = pd.read_csv(path, nrows=0)
    return [normalize_column_name(column) for column in frame.columns]


def _validate_file_groups(
    data_source: DataSource,
    dataset_dir: Path,
) -> list[RawDataValidationItem]:
    items = []
    for group in data_source.required_file_groups:
        passed = evaluate_required_group(dataset_dir, group)
        items.append(
            RawDataValidationItem(
                dataset_id=data_source.id,
                check_name=f"required_files:{group.name}",
                status="passed" if passed else "failed",
                detail=(
                    f"Found {describe_required_group(group)}."
                    if passed
                    else f"Missing {describe_required_group(group)}."
                ),
            )
        )
    return items


def _validate_required_columns(
    data_source: DataSource,
    dataset_dir: Path,
    root: Path,
) -> list[RawDataValidationItem]:
    items = []
    checked_paths: set[Path] = set()
    for pattern, required_columns in data_source.required_columns.items():
        paths = matching_files(dataset_dir, pattern)
        if not paths:
            continue
        for path in paths:
            if path in checked_paths:
                continue
            checked_paths.add(path)
            display = _display_path(path, root)
            try:
                available = set(_read_csv_header(path))
            except Exception as exc:
                items.append(
                    RawDataValidationItem(
                        dataset_id=data_source.id,
                        check_name=f"columns:{display}",
                        status="failed",
                        detail=f"Could not read CSV header: {exc}",
                    )
                )
                continue
            missing = sorted(
                {normalize_column_name(column) for column in required_columns} - available
            )
            items.append(
                RawDataValidationItem(
                    dataset_id=data_source.id,
                    check_name=f"columns:{display}",
                    status="passed" if not missing else "failed",
                    detail=(
                        f"Required columns present in {display}."
                        if not missing
                        else f"Missing columns in {display}: {', '.join(missing)}."
                    ),
                )
            )
    return items


def _validate_optional_files(
    data_source: DataSource, dataset_dir: Path
) -> list[RawDataValidationItem]:
    if not data_source.optional_files:
        return []
    found = [
        pattern for pattern in data_source.optional_files if matching_files(dataset_dir, pattern)
    ]
    return [
        RawDataValidationItem(
            dataset_id=data_source.id,
            check_name="optional_files",
            status="passed" if found else "warning",
            detail=(
                f"Optional files found: {', '.join(found)}."
                if found
                else "No optional files found; MVP can still run."
            ),
        )
    ]


def _write_reports(
    items: list[RawDataValidationItem],
    report_dir: Path,
) -> tuple[Path, Path]:
    report_dir.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(UTC).isoformat(timespec="seconds")
    report_path = report_dir / "raw_data_validation_report.md"
    json_path = report_dir / "raw_data_validation_report.json"
    passed, warnings, failed = _status_counts(items)

    lines = [
        "# Raw Data Validation Report",
        "",
        f"Generated at: `{generated_at}`",
        "",
        "| Status | Count |",
        "|---|---:|",
        f"| Passed | {passed} |",
        f"| Warning | {warnings} |",
        f"| Failed | {failed} |",
        "",
        "| Dataset | Check | Status | Detail |",
        "|---|---|---:|---|",
    ]
    for item in items:
        detail = item.detail.replace("|", "/")
        lines.append(f"| {item.dataset_id} | {item.check_name} | {item.status} | {detail} |")
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    payload = {
        "generated_at": generated_at,
        "summary": {"passed": passed, "warnings": warnings, "failed": failed},
        "items": [item.__dict__ for item in items],
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return report_path, json_path


def validate_raw_data(
    raw_root: Path,
    report_dir: Path,
    root: Path,
    check_columns: bool = True,
) -> RawDataValidationResult:
    """Validate raw-data folders and CSV headers against data/source_manifest.json."""

    items: list[RawDataValidationItem] = []
    for data_source in load_data_sources():
        dataset_dir = raw_root / data_source.id
        items.extend(_validate_file_groups(data_source, dataset_dir))
        items.extend(_validate_optional_files(data_source, dataset_dir))
        if check_columns:
            items.extend(_validate_required_columns(data_source, dataset_dir, root=root))
    report_path, json_path = _write_reports(items, report_dir)
    passed, warnings, failed = _status_counts(items)
    return RawDataValidationResult(
        report_path=report_path,
        json_path=json_path,
        passed=passed,
        warnings=warnings,
        failed=failed,
    )

"""Generate a raw-data acquisition checklist from the source manifest."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from urban_commerce.config import ProjectPaths
from urban_commerce.data_sources import (
    DataSource,
    describe_required_group,
    evaluate_required_group,
    load_data_sources,
)

POST_DOWNLOAD_COMMANDS = [
    "python -m urban_commerce.cli validate-raw-data",
    (
        "python -m urban_commerce.cli run-pipeline --m5-item-limit 500 "
        "--forecast-horizon 28 --max-series 20"
    ),
    (
        "python -m urban_commerce.cli audit-readiness --api-url "
        "http://127.0.0.1:8000/health --dashboard-url http://127.0.0.1:8501"
    ),
]


@dataclass(frozen=True)
class DataChecklistResult:
    report_path: Path
    json_path: Path
    dataset_count: int
    ready_count: int

    def __str__(self) -> str:
        return (
            f"Raw data download checklist written to {self.report_path}. "
            f"Datasets ready: {self.ready_count}/{self.dataset_count}."
        )


def _display_path(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root)).replace("\\", "/")
    except ValueError:
        return str(path)


def _dataset_payload(data_source: DataSource, paths: ProjectPaths) -> dict[str, Any]:
    raw_folder = paths.raw_root / data_source.id
    missing_groups = [
        group
        for group in data_source.required_file_groups
        if not evaluate_required_group(raw_folder, group)
    ]
    return {
        "id": data_source.id,
        "display_name": data_source.display_name,
        "status": "ready" if not missing_groups else "missing",
        "source_url": data_source.source_url,
        "requires_login": data_source.requires_login,
        "raw_folder": _display_path(raw_folder, paths.root),
        "required_files": [
            describe_required_group(group) for group in data_source.required_file_groups
        ],
        "missing_files": [describe_required_group(group) for group in missing_groups],
        "optional_files": list(data_source.optional_files),
        "required_columns": {
            pattern: list(columns) for pattern, columns in data_source.required_columns.items()
        },
        "optional_columns": {
            pattern: list(columns) for pattern, columns in data_source.optional_columns.items()
        },
        "license_note": data_source.license_note,
        "used_for": list(data_source.used_for),
    }


def _columns_text(columns_by_pattern: dict[str, list[str]]) -> str:
    if not columns_by_pattern:
        return "n/a"
    return "; ".join(
        f"{pattern}: {', '.join(columns)}" for pattern, columns in columns_by_pattern.items()
    )


def _list_text(values: list[str]) -> str:
    return ", ".join(values) if values else "n/a"


def _write_markdown(paths: ProjectPaths, datasets: list[dict[str, Any]], generated_at: str) -> Path:
    paths.report_dir.mkdir(parents=True, exist_ok=True)
    report_path = paths.report_dir / "raw_data_download_checklist.md"
    ready_count = sum(dataset["status"] == "ready" for dataset in datasets)
    lines = [
        "# Raw Data Download Checklist",
        "",
        f"Generated at: `{generated_at}`",
        "",
        (
            "Use this checklist to close the real-data blocker. Raw datasets are downloaded "
            "manually, placed under `data/raw/...`, validated, and then excluded from Git."
        ),
        "",
        f"Datasets ready: **{ready_count}/{len(datasets)}**",
        "",
        "| Dataset | Status | Login | Raw Folder | Required Files | Source |",
        "|---|---|---:|---|---|---|",
    ]
    for dataset in datasets:
        login = "yes" if dataset["requires_login"] else "no"
        required_files = "; ".join(dataset["required_files"]).replace("|", "/")
        lines.append(
            "| "
            f"{dataset['display_name']} | "
            f"{dataset['status']} | "
            f"{login} | "
            f"`{dataset['raw_folder']}` | "
            f"{required_files} | "
            f"{dataset['source_url']} |"
        )

    lines.extend(
        [
            "",
            "## Dataset Details",
            "",
        ]
    )
    for dataset in datasets:
        missing = (
            "; ".join(dataset["missing_files"])
            if dataset["missing_files"]
            else "all required files found"
        )
        lines.extend(
            [
                f"### {dataset['display_name']}",
                "",
                f"- Status: `{dataset['status']}`",
                f"- Source: {dataset['source_url']}",
                f"- Place files under: `{dataset['raw_folder']}`",
                f"- Login required: {'yes' if dataset['requires_login'] else 'no'}",
                f"- Used for: {', '.join(dataset['used_for'])}",
                f"- Missing now: {missing}",
                f"- Optional files: {_list_text(dataset['optional_files'])}",
                f"- Required columns: {_columns_text(dataset['required_columns'])}",
                f"- Optional columns: {_columns_text(dataset['optional_columns'])}",
                f"- License note: {dataset['license_note']}",
                "",
            ]
        )
    lines.extend(
        [
            "## After Downloading",
            "",
            "Run these commands from the repository root:",
            "",
            "```powershell",
            *POST_DOWNLOAD_COMMANDS,
            "```",
            "",
            "Keep raw files out of Git. The `.gitignore` keeps `data/raw/` contents untracked.",
        ]
    )
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def _write_json(paths: ProjectPaths, datasets: list[dict[str, Any]], generated_at: str) -> Path:
    paths.report_dir.mkdir(parents=True, exist_ok=True)
    json_path = paths.report_dir / "raw_data_download_checklist.json"
    payload = {
        "generated_at": generated_at,
        "summary": {
            "datasets": len(datasets),
            "ready": sum(dataset["status"] == "ready" for dataset in datasets),
            "missing": sum(dataset["status"] != "ready" for dataset in datasets),
        },
        "datasets": datasets,
        "post_download_commands": POST_DOWNLOAD_COMMANDS,
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return json_path


def generate_raw_data_checklist(paths: ProjectPaths | None = None) -> DataChecklistResult:
    """Write raw-data download checklist reports from the source manifest."""

    paths = paths or ProjectPaths.from_env()
    generated_at = datetime.now(UTC).isoformat(timespec="seconds")
    datasets = [_dataset_payload(data_source, paths) for data_source in load_data_sources()]
    report_path = _write_markdown(paths, datasets, generated_at)
    json_path = _write_json(paths, datasets, generated_at)
    return DataChecklistResult(
        report_path=report_path,
        json_path=json_path,
        dataset_count=len(datasets),
        ready_count=sum(dataset["status"] == "ready" for dataset in datasets),
    )

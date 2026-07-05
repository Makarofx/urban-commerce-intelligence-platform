"""Data validation helpers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class DataValidationError(ValueError):
    """Raised when a dataset is missing required files or columns."""


@dataclass(frozen=True)
class ValidationResult:
    dataset: str
    status: str
    detail: str
    row_count: int = 0


def normalize_column_name(name: str) -> str:
    return (
        str(name)
        .strip()
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
        .replace("/", "_")
        .replace(".", "_")
    )


def normalize_columns(frame):
    frame = frame.copy()
    frame.columns = [normalize_column_name(column) for column in frame.columns]
    return frame


def require_columns(frame, required: set[str], dataset_name: str) -> None:
    available = set(frame.columns)
    missing = sorted(required - available)
    if missing:
        raise DataValidationError(
            f"{dataset_name} is missing required columns: {', '.join(missing)}. "
            f"Available columns: {', '.join(sorted(available))}"
        )


def first_existing_file(directory: Path, candidates: list[str]) -> Path | None:
    for candidate in candidates:
        path = directory / candidate
        if path.exists():
            return path
    return None


def safe_read_csv(path: Path, **kwargs):
    try:
        import pandas as pd
    except ModuleNotFoundError as exc:
        raise DataValidationError(
            "pandas is not installed. Create the Python 3.11 environment and run "
            '`pip install -e ".[dev]"` before loading data.'
        ) from exc
    return pd.read_csv(path, **kwargs)

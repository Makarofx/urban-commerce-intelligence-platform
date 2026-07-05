"""Shared project paths and runtime settings."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class ProjectPaths:
    """Filesystem contract for the project."""

    root: Path = PROJECT_ROOT
    raw_root: Path = PROJECT_ROOT / "data" / "raw"
    processed_dir: Path = PROJECT_ROOT / "data" / "processed"
    export_dir: Path = PROJECT_ROOT / "data" / "exports"
    report_dir: Path = PROJECT_ROOT / "reports"
    model_dir: Path = PROJECT_ROOT / "models"
    db_path: Path = PROJECT_ROOT / "data" / "processed" / "urban_commerce.duckdb"

    @classmethod
    def from_env(cls) -> ProjectPaths:
        return cls(
            raw_root=Path(os.getenv("URBAN_COMMERCE_RAW_ROOT", cls.raw_root)),
            processed_dir=Path(os.getenv("URBAN_COMMERCE_PROCESSED_DIR", cls.processed_dir)),
            export_dir=Path(os.getenv("URBAN_COMMERCE_EXPORT_DIR", cls.export_dir)),
            report_dir=Path(os.getenv("URBAN_COMMERCE_REPORT_DIR", cls.report_dir)),
            model_dir=Path(os.getenv("URBAN_COMMERCE_MODEL_DIR", cls.model_dir)),
            db_path=Path(os.getenv("URBAN_COMMERCE_DB_PATH", cls.db_path)),
        )


def ensure_project_dirs(paths: ProjectPaths | None = None) -> ProjectPaths:
    """Create runtime directories that are safe to keep outside version control."""

    paths = paths or ProjectPaths.from_env()
    for directory in [
        paths.raw_root,
        paths.processed_dir,
        paths.export_dir,
        paths.report_dir,
        paths.model_dir,
    ]:
        directory.mkdir(parents=True, exist_ok=True)
    return paths

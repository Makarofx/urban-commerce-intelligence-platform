"""Data source manifest helpers."""

from __future__ import annotations

import fnmatch
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from urban_commerce.config import PROJECT_ROOT

MANIFEST_PATH = PROJECT_ROOT / "data" / "source_manifest.json"


@dataclass(frozen=True)
class RequiredFileGroup:
    name: str
    all_of: tuple[str, ...] = ()
    any_of: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> RequiredFileGroup:
        return cls(
            name=str(payload["name"]),
            all_of=tuple(payload.get("all_of", [])),
            any_of=tuple(payload.get("any_of", [])),
        )


@dataclass(frozen=True)
class DataSource:
    id: str
    display_name: str
    source_url: str
    raw_folder: str
    requires_login: bool
    license_note: str
    used_for: tuple[str, ...]
    required_file_groups: tuple[RequiredFileGroup, ...]
    optional_files: tuple[str, ...]
    required_columns: dict[str, tuple[str, ...]]
    optional_columns: dict[str, tuple[str, ...]]

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> DataSource:
        return cls(
            id=str(payload["id"]),
            display_name=str(payload["display_name"]),
            source_url=str(payload["source_url"]),
            raw_folder=str(payload["raw_folder"]),
            requires_login=bool(payload["requires_login"]),
            license_note=str(payload["license_note"]),
            used_for=tuple(payload.get("used_for", [])),
            required_file_groups=tuple(
                RequiredFileGroup.from_dict(group)
                for group in payload.get("required_file_groups", [])
            ),
            optional_files=tuple(payload.get("optional_files", [])),
            required_columns={
                str(file_name): tuple(columns)
                for file_name, columns in payload.get("required_columns", {}).items()
            },
            optional_columns={
                str(file_name): tuple(columns)
                for file_name, columns in payload.get("optional_columns", {}).items()
            },
        )


def load_data_sources(manifest_path: Path = MANIFEST_PATH) -> list[DataSource]:
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    return [DataSource.from_dict(item) for item in payload["datasets"]]


def file_pattern_exists(directory: Path, pattern: str) -> bool:
    return bool(matching_files(directory, pattern))


def matching_files(directory: Path, pattern: str) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(
        path
        for path in directory.iterdir()
        if path.is_file()
        and path.name != ".gitkeep"
        and fnmatch.fnmatch(path.name.lower(), pattern.lower())
    )


def evaluate_required_group(directory: Path, group: RequiredFileGroup) -> bool:
    all_ok = all(file_pattern_exists(directory, pattern) for pattern in group.all_of)
    any_ok = any(file_pattern_exists(directory, pattern) for pattern in group.any_of)
    if group.all_of and group.any_of:
        return all_ok and any_ok
    if group.all_of:
        return all_ok
    if group.any_of:
        return any_ok
    return False


def describe_required_group(group: RequiredFileGroup) -> str:
    parts = []
    if group.all_of:
        parts.append("all of " + ", ".join(group.all_of))
    if group.any_of:
        parts.append("any of " + ", ".join(group.any_of))
    return f"{group.name} ({'; '.join(parts)})"

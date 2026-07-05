"""Run reusable SQL business metric queries and write reviewer-friendly reports."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from urban_commerce.config import PROJECT_ROOT, ProjectPaths
from urban_commerce.utils.duckdb import connect

DEFAULT_SQL_PATH = PROJECT_ROOT / "sql" / "business_metrics.sql"
QUERY_NAME_PATTERN = re.compile(r"^--\s*name:\s*([a-zA-Z0-9_]+)\s*$")


@dataclass(frozen=True)
class BusinessMetricsReportResult:
    report_path: Path
    json_path: Path
    query_count: int

    def __str__(self) -> str:
        return (
            f"Business metrics report written to {self.report_path}. "
            f"Queries executed: {self.query_count}."
        )


def _pd():
    try:
        import pandas as pd
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "pandas is required for business metric reports. "
            'Install the project with `pip install -e ".[dev]"`.'
        ) from exc
    return pd


def _display_path(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root)).replace("\\", "/")
    except ValueError:
        return str(path)


def load_named_queries(sql_path: Path = DEFAULT_SQL_PATH) -> dict[str, str]:
    """Load `-- name: query_name` SQL sections from a metrics SQL file."""

    if not sql_path.exists():
        raise FileNotFoundError(f"Business metrics SQL file not found: {sql_path}")

    queries: dict[str, str] = {}
    current_name: str | None = None
    current_lines: list[str] = []

    def flush_current() -> None:
        if current_name is None:
            return
        statement = "\n".join(current_lines).strip().rstrip(";").strip()
        if not statement:
            raise ValueError(f"Named query `{current_name}` is empty in {sql_path}.")
        queries[current_name] = statement

    for line in sql_path.read_text(encoding="utf-8").splitlines():
        match = QUERY_NAME_PATTERN.match(line.strip())
        if match:
            flush_current()
            current_name = match.group(1)
            current_lines = []
            if current_name in queries:
                raise ValueError(f"Duplicate named query `{current_name}` in {sql_path}.")
            continue
        if current_name is not None:
            current_lines.append(line)
    flush_current()

    if not queries:
        raise ValueError(f"No named queries found in {sql_path}.")
    return queries


def _clean_cell(value: Any) -> str:
    pd = _pd()
    if value is None or pd.isna(value):
        return "n/a"
    return str(value).replace("|", "/").replace("\n", " ")


def _markdown_table(frame) -> list[str]:
    if frame.empty:
        return ["No rows returned."]
    headers = list(frame.columns)
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for _, row in frame.head(25).iterrows():
        lines.append("| " + " | ".join(_clean_cell(row[column]) for column in headers) + " |")
    if len(frame) > 25:
        lines.append("")
        lines.append(f"Showing 25 of {len(frame)} rows.")
    return lines


def _json_ready(value: Any) -> Any:
    pd = _pd()
    if value is None or pd.isna(value):
        return None
    if hasattr(value, "item"):
        try:
            return value.item()
        except ValueError:
            pass
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def _records_for_json(frame) -> list[dict[str, Any]]:
    records = []
    for row in frame.to_dict(orient="records"):
        records.append({key: _json_ready(value) for key, value in row.items()})
    return records


def generate_business_metrics_report(
    paths: ProjectPaths | None = None,
    sql_path: Path = DEFAULT_SQL_PATH,
) -> BusinessMetricsReportResult:
    """Execute named SQL business metric queries and write markdown/json reports."""

    paths = paths or ProjectPaths.from_env()
    queries = load_named_queries(sql_path)
    paths.report_dir.mkdir(parents=True, exist_ok=True)
    report_path = paths.report_dir / "business_metrics_report.md"
    json_path = paths.report_dir / "business_metrics_report.json"
    generated_at = datetime.now(UTC).isoformat(timespec="seconds")

    frames = {}
    con = connect(paths.db_path, read_only=True)
    try:
        for name, sql in queries.items():
            frames[name] = con.execute(sql).fetchdf()
    finally:
        con.close()

    lines = [
        "# Business Metrics SQL Report",
        "",
        f"Generated at: `{generated_at}`",
        "",
        f"Source SQL: `{_display_path(sql_path, paths.root)}`",
        "",
        (
            "These sections are generated from reusable SQL queries so headline "
            "portfolio metrics can be reproduced directly from DuckDB."
        ),
        "",
    ]
    for name, frame in frames.items():
        title = name.replace("_", " ").title()
        lines.extend([f"## {title}", ""])
        lines.extend(_markdown_table(frame))
        lines.append("")
    report_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    payload = {
        "generated_at": generated_at,
        "source_sql": _display_path(sql_path, paths.root),
        "queries": {
            name: {
                "row_count": len(frame),
                "records": _records_for_json(frame),
            }
            for name, frame in frames.items()
        },
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    return BusinessMetricsReportResult(
        report_path=report_path,
        json_path=json_path,
        query_count=len(frames),
    )

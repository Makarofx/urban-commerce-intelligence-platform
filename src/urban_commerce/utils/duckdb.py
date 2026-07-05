"""DuckDB connection helpers."""

from __future__ import annotations

from pathlib import Path

from urban_commerce.config import ProjectPaths


class DependencyMissingError(RuntimeError):
    """Raised when an optional runtime dependency has not been installed."""


def require_duckdb():
    try:
        import duckdb
    except ModuleNotFoundError as exc:
        raise DependencyMissingError(
            "duckdb is not installed. Create the Python 3.11 environment and run "
            '`pip install -e ".[dev]"` before executing this command.'
        ) from exc
    return duckdb


def connect(db_path: str | Path | None = None, read_only: bool = False):
    """Open a DuckDB connection, creating parent folders when writable."""

    duckdb = require_duckdb()
    path = Path(db_path or ProjectPaths.from_env().db_path)
    if not read_only:
        path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(path), read_only=read_only)


def table_exists(con, table_name: str) -> bool:
    result = con.execute(
        """
        select count(*) as table_count
        from information_schema.tables
        where lower(table_name) = lower(?)
        """,
        [table_name],
    ).fetchone()[0]
    return bool(result)


def fetch_table(con, table_name: str):
    if not table_exists(con, table_name):
        raise ValueError(f"Required table '{table_name}' does not exist in DuckDB.")
    return con.execute(f"select * from {table_name}").fetchdf()

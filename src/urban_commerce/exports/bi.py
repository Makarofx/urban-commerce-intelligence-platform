"""Export DuckDB tables into BI-ready CSV files."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from urban_commerce.utils.duckdb import connect, table_exists

BI_EXPORT_TABLES = [
    "dim_date",
    "dim_product",
    "dim_customer",
    "dim_location",
    "dim_store_or_merchant",
    "fact_orders",
    "fact_order_items",
    "fact_daily_demand",
    "fact_experiments",
    "fact_property_listings",
    "fact_poi_features",
    "growth_cohort_retention",
    "growth_funnel_metrics",
    "experiment_results",
    "model_forecast_output",
    "model_churn_scores",
    "model_growth_feature_importance",
    "model_location_scores",
    "model_monitoring_metrics",
]


@dataclass(frozen=True)
class BiExportResult:
    export_dir: Path
    files_written: int
    manifest_path: Path

    def __str__(self) -> str:
        return (
            f"BI export complete. Files written: {self.files_written}; "
            f"manifest: {self.manifest_path}."
        )


def _write_markdown_manifest(export_dir: Path, manifest_rows: list[dict[str, object]]) -> Path:
    manifest_path = export_dir / "BI_EXPORT_MANIFEST.md"
    generated_at = datetime.now(UTC).isoformat(timespec="seconds")
    lines = [
        "# BI Export Manifest",
        "",
        f"Generated at: `{generated_at}`",
        "",
        "| Table | Rows | File |",
        "|---|---:|---|",
    ]
    for row in manifest_rows:
        lines.append(f"| {row['table_name']} | {row['row_count']} | `{row['file_name']}` |")
    lines.extend(
        [
            "",
            "These CSV files are designed for Power BI, Tableau, spreadsheet review, "
            "or dashboard mockups. Raw source datasets are not exported here.",
        ]
    )
    manifest_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return manifest_path


def export_bi_tables(
    db_path: Path,
    export_dir: Path,
    tables: list[str] | None = None,
) -> BiExportResult:
    """Write selected DuckDB tables as CSV files and produce an export manifest."""

    export_dir = export_dir / "bi"
    export_dir.mkdir(parents=True, exist_ok=True)
    selected_tables = tables or BI_EXPORT_TABLES
    con = connect(db_path, read_only=True)
    manifest_rows: list[dict[str, object]] = []
    try:
        for table_name in selected_tables:
            if not table_exists(con, table_name):
                continue
            frame = con.execute(f"select * from {table_name}").fetchdf()
            if frame.empty:
                continue
            file_name = f"{table_name}.csv"
            frame.to_csv(export_dir / file_name, index=False)
            manifest_rows.append(
                {
                    "table_name": table_name,
                    "row_count": len(frame),
                    "file_name": file_name,
                }
            )
    finally:
        con.close()
    if not manifest_rows:
        raise ValueError(
            "No non-empty BI tables were available to export. Run the warehouse and "
            "model commands first."
        )
    manifest_path = _write_markdown_manifest(export_dir, manifest_rows)
    return BiExportResult(
        export_dir=export_dir,
        files_written=len(manifest_rows),
        manifest_path=manifest_path,
    )

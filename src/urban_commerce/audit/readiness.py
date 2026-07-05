"""Portfolio readiness audit for the Urban Commerce Intelligence Platform."""

from __future__ import annotations

import json
import shutil
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from urban_commerce.config import ProjectPaths
from urban_commerce.data_sources import (
    describe_required_group,
    evaluate_required_group,
    load_data_sources,
)
from urban_commerce.ingestion.schemas import CURATED_COLUMNS
from urban_commerce.utils.duckdb import connect, table_exists

REQUIRED_REPO_PATHS = [
    "README.md",
    "IMPLEMENTATION_PLAN.md",
    "pyproject.toml",
    ".env.example",
    "Dockerfile",
    "docker-compose.yml",
    ".dockerignore",
    ".github/workflows/tests.yml",
    "data/README.md",
    "data/source_manifest.json",
    "sql/schema.sql",
    "sql/business_metrics.sql",
    "notebooks/README.md",
    "notebooks/01_portfolio_walkthrough.ipynb",
    "scripts/finalize_portfolio.ps1",
    "reports/process_log.md",
    "src/urban_commerce/cli.py",
    "src/urban_commerce/api/main.py",
    "streamlit_app/app.py",
    "tests/test_full_pipeline_and_api.py",
]

MODEL_ARTIFACTS = [
    "forecast_model.joblib",
    "growth_model.joblib",
    "location_model.joblib",
]

PORTFOLIO_SCREENSHOT_PATTERNS = ["*.png", "*.jpg", "*.jpeg"]

DOCKER_ARTIFACT_CHECKS = [
    (
        "dockerfile_runtime",
        "Dockerfile",
        ["FROM python:3.11-slim", "pip install -e .", "EXPOSE 8000 8501"],
        "Dockerfile defines the Python runtime, package install, and service ports.",
    ),
    (
        "dockerfile_project_artifacts",
        "Dockerfile",
        [
            "COPY data/README.md data/source_manifest.json ./data/",
            "COPY notebooks/README.md notebooks/01_portfolio_walkthrough.ipynb ./notebooks/",
            "COPY sql ./sql",
            "COPY src ./src",
            "COPY streamlit_app ./streamlit_app",
        ],
        "Dockerfile copies package code plus portfolio support artifacts.",
    ),
    (
        "compose_api_service",
        "docker-compose.yml",
        [
            "api:",
            "uvicorn urban_commerce.api.main:app",
            "8000:8000",
            "URBAN_COMMERCE_DB_PATH: /app/data/processed/urban_commerce.duckdb",
            "./data:/app/data",
            "./models:/app/models",
            "./reports:/app/reports",
        ],
        "Compose API service has command, port, environment, and persistent mounts.",
    ),
    (
        "compose_streamlit_service",
        "docker-compose.yml",
        [
            "streamlit:",
            "streamlit run streamlit_app/app.py",
            "8501:8501",
            "URBAN_COMMERCE_DB_PATH: /app/data/processed/urban_commerce.duckdb",
            "./data:/app/data",
            "./models:/app/models",
            "./reports:/app/reports",
        ],
        "Compose Streamlit service has command, port, environment, and persistent mounts.",
    ),
    (
        "compose_healthchecks",
        "docker-compose.yml",
        ["http://127.0.0.1:8000/health", "http://127.0.0.1:8501/_stcore/health"],
        "Compose defines API and Streamlit health checks.",
    ),
    (
        "dockerignore_large_local_artifacts",
        ".dockerignore",
        ["data/raw/**", "data/processed/**", "data/exports/**", "models/**", ".venv"],
        "Docker ignore excludes raw data, generated databases, model artifacts, and local envs.",
    ),
]


@dataclass(frozen=True)
class AuditItem:
    category: str
    name: str
    status: str
    detail: str


@dataclass(frozen=True)
class ReadinessAuditResult:
    report_path: Path
    json_path: Path
    passed: int
    warnings: int
    missing: int

    def __str__(self) -> str:
        return (
            "Readiness audit complete. "
            f"Passed: {self.passed}; warnings: {self.warnings}; "
            f"missing: {self.missing}; report: {self.report_path}."
        )


def _status_counts(items: list[AuditItem]) -> tuple[int, int, int]:
    passed = sum(item.status == "passed" for item in items)
    warnings = sum(item.status == "warning" for item in items)
    missing = sum(item.status == "missing" for item in items)
    return passed, warnings, missing


def _path_exists(root: Path, path: str) -> bool:
    return (root / path).exists()


def _display_path(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root)).replace("\\", "/")
    except ValueError:
        return str(path)


def _audit_repo_structure(paths: ProjectPaths) -> list[AuditItem]:
    items = []
    for required_path in REQUIRED_REPO_PATHS:
        exists = _path_exists(paths.root, required_path)
        items.append(
            AuditItem(
                category="repo",
                name=required_path,
                status="passed" if exists else "missing",
                detail="Present." if exists else "Required project artifact is missing.",
            )
        )
    return items


def _audit_text_artifact(
    root: Path,
    artifact_name: str,
    relative_path: str,
    required_fragments: list[str],
    success_detail: str,
) -> AuditItem:
    path = root / relative_path
    if not path.exists():
        return AuditItem(
            category="docker_artifact",
            name=artifact_name,
            status="missing",
            detail=f"{relative_path} is missing.",
        )

    text = path.read_text(encoding="utf-8")
    missing_fragments = [fragment for fragment in required_fragments if fragment not in text]
    if missing_fragments:
        return AuditItem(
            category="docker_artifact",
            name=artifact_name,
            status="missing",
            detail=(
                f"{relative_path} is missing required deployment fragments: "
                + ", ".join(missing_fragments)
            ),
        )

    return AuditItem(
        category="docker_artifact",
        name=artifact_name,
        status="passed",
        detail=success_detail,
    )


def _audit_docker_artifacts(paths: ProjectPaths) -> list[AuditItem]:
    return [
        _audit_text_artifact(
            paths.root,
            artifact_name,
            relative_path,
            required_fragments,
            success_detail,
        )
        for (
            artifact_name,
            relative_path,
            required_fragments,
            success_detail,
        ) in DOCKER_ARTIFACT_CHECKS
    ]


def _audit_raw_data(paths: ProjectPaths) -> list[AuditItem]:
    items = []
    for data_source in load_data_sources():
        directory = paths.raw_root / data_source.id
        display = _display_path(directory, paths.root)
        missing_groups = [
            group
            for group in data_source.required_file_groups
            if not evaluate_required_group(directory, group)
        ]
        present = not missing_groups
        source_note = f" Source: {data_source.source_url}."
        if present:
            detail = f"Found required files under {display}.{source_note}"
        else:
            missing_detail = "; ".join(describe_required_group(group) for group in missing_groups)
            detail = f"Missing {missing_detail}. Place files under {display}.{source_note}"
        items.append(
            AuditItem(
                category="raw_data",
                name=data_source.id,
                status="passed" if present else "missing",
                detail=detail,
            )
        )
    return items


def _audit_database(paths: ProjectPaths) -> list[AuditItem]:
    if not paths.db_path.exists():
        return [
            AuditItem(
                category="database",
                name="urban_commerce.duckdb",
                status="missing",
                detail=f"DuckDB database not found at {_display_path(paths.db_path, paths.root)}.",
            )
        ]

    items = [
        AuditItem(
            category="database",
            name="urban_commerce.duckdb",
            status="passed",
            detail=f"Database found at {_display_path(paths.db_path, paths.root)}.",
        )
    ]
    con = connect(paths.db_path, read_only=True)
    try:
        for table_name in CURATED_COLUMNS:
            if not table_exists(con, table_name):
                items.append(
                    AuditItem(
                        category="database_table",
                        name=table_name,
                        status="missing",
                        detail="Table does not exist.",
                    )
                )
                continue
            row_count = con.execute(f"select count(*) from {table_name}").fetchone()[0]
            status = "passed" if row_count > 0 else "warning"
            items.append(
                AuditItem(
                    category="database_table",
                    name=table_name,
                    status=status,
                    detail=f"{row_count} rows.",
                )
            )
    finally:
        con.close()
    return items


def _audit_models(paths: ProjectPaths) -> list[AuditItem]:
    items = []
    for artifact_name in MODEL_ARTIFACTS:
        path = paths.model_dir / artifact_name
        items.append(
            AuditItem(
                category="model_artifact",
                name=artifact_name,
                status="passed" if path.exists() else "warning",
                detail="Artifact exists." if path.exists() else "Run the related model command.",
            )
        )
    return items


def _audit_exports(paths: ProjectPaths) -> list[AuditItem]:
    export_dir = paths.export_dir / "bi"
    manifest = export_dir / "BI_EXPORT_MANIFEST.md"
    csv_count = len(list(export_dir.glob("*.csv"))) if export_dir.exists() else 0
    return [
        AuditItem(
            category="bi_export",
            name="BI_EXPORT_MANIFEST.md",
            status="passed" if manifest.exists() else "warning",
            detail="Manifest exists." if manifest.exists() else "Run export-bi-tables.",
        ),
        AuditItem(
            category="bi_export",
            name="csv_files",
            status="passed" if csv_count > 0 else "warning",
            detail=f"{csv_count} CSV files found.",
        ),
    ]


def _audit_screenshots(paths: ProjectPaths) -> list[AuditItem]:
    screenshot_dir = paths.root / "dashboards"
    screenshots = []
    for pattern in PORTFOLIO_SCREENSHOT_PATTERNS:
        screenshots.extend(screenshot_dir.glob(pattern))
    return [
        AuditItem(
            category="portfolio_polish",
            name="dashboard_screenshots",
            status="passed" if screenshots else "warning",
            detail=(
                f"{len(screenshots)} screenshot files found."
                if screenshots
                else "Add dashboard screenshots before final portfolio publication."
            ),
        )
    ]


def _audit_business_reports(paths: ProjectPaths) -> list[AuditItem]:
    reports = [
        ("raw_data_download_checklist.md", "Run write-data-checklist."),
        ("data_quality_report.md", "Run build-warehouse."),
        ("business_metrics_report.md", "Run write-business-metrics after model commands."),
        ("business_summary.md", "Run write-business-report after model commands."),
        ("experiment_report.md", "Run evaluate-experiment."),
    ]
    items = []
    for report_name, missing_detail in reports:
        path = paths.report_dir / report_name
        items.append(
            AuditItem(
                category="portfolio_polish",
                name=report_name,
                status="passed" if path.exists() else "warning",
                detail=(
                    f"{_display_path(path, paths.root)} exists."
                    if path.exists()
                    else missing_detail
                ),
            )
        )
    return items


def _check_url(url: str) -> AuditItem:
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            status_code = response.status
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return AuditItem(
            category="runtime",
            name=url,
            status="warning",
            detail=f"Runtime check failed: {exc}.",
        )
    return AuditItem(
        category="runtime",
        name=url,
        status="passed" if 200 <= status_code < 400 else "warning",
        detail=f"HTTP {status_code}.",
    )


def _audit_runtime(api_url: str | None, dashboard_url: str | None) -> list[AuditItem]:
    items = []
    if api_url:
        items.append(_check_url(api_url))
    if dashboard_url:
        items.append(_check_url(dashboard_url))
    return items


def _audit_docker_runtime() -> list[AuditItem]:
    docker_path = shutil.which("docker")
    if not docker_path:
        return [
            AuditItem(
                category="runtime",
                name="docker_cli",
                status="warning",
                detail=(
                    "Docker CLI was not found. Install Docker Desktop before final "
                    "`docker compose up --build` verification."
                ),
            )
        ]

    compose_command = ["docker", "compose", "version"]
    try:
        result = subprocess.run(
            compose_command,
            capture_output=True,
            check=False,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        result = subprocess.CompletedProcess(compose_command, returncode=1, stderr=str(exc))

    compose_source = "`docker compose`"
    if result.returncode != 0:
        docker_compose_path = shutil.which("docker-compose")
        if docker_compose_path:
            compose_command = ["docker-compose", "--version"]
            try:
                result = subprocess.run(
                    compose_command,
                    capture_output=True,
                    check=False,
                    text=True,
                    timeout=10,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                result = subprocess.CompletedProcess(
                    compose_command,
                    returncode=1,
                    stderr=str(exc),
                )
            compose_source = f"`docker-compose` at {docker_compose_path}"

    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "No command output.").strip()
        return [
            AuditItem(
                category="runtime",
                name="docker_compose",
                status="warning",
                detail=f"Docker CLI found at {docker_path}, but Compose is not ready: {detail}",
            )
        ]

    compose_detail = (result.stdout or result.stderr or "Docker Compose command succeeded.").strip()
    try:
        daemon_result = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            check=False,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        daemon_result = subprocess.CompletedProcess(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            returncode=1,
            stderr=str(exc),
        )

    if daemon_result.returncode != 0:
        detail = (daemon_result.stderr or daemon_result.stdout or "No command output.").strip()
        return [
            AuditItem(
                category="runtime",
                name="docker_daemon",
                status="warning",
                detail=(
                    f"Docker Compose is installed via {compose_source} ({compose_detail}), "
                    f"but the Docker daemon is not ready: {detail}"
                ),
            )
        ]

    daemon_version = (daemon_result.stdout or "unknown").strip()
    return [
        AuditItem(
            category="runtime",
            name="docker_compose",
            status="passed",
            detail=(
                f"Docker Compose is installed via {compose_source}: {compose_detail}. "
                f"Docker daemon server version: {daemon_version}."
            ),
        )
    ]


def _audit_completion_gate(items: list[AuditItem]) -> AuditItem:
    missing = [item for item in items if item.status == "missing"]
    warnings = [item for item in items if item.status == "warning"]
    if missing:
        return AuditItem(
            category="definition_of_done",
            name="portfolio_complete",
            status="missing",
            detail=f"{len(missing)} missing items remain before final portfolio completion.",
        )
    if warnings:
        return AuditItem(
            category="definition_of_done",
            name="portfolio_complete",
            status="warning",
            detail=f"{len(warnings)} warning items remain before final portfolio completion.",
        )
    return AuditItem(
        category="definition_of_done",
        name="portfolio_complete",
        status="passed",
        detail="All audited gates passed.",
    )


def _write_reports(paths: ProjectPaths, items: list[AuditItem]) -> tuple[Path, Path]:
    paths.report_dir.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(UTC).isoformat(timespec="seconds")
    report_path = paths.report_dir / "portfolio_readiness_report.md"
    json_path = paths.report_dir / "portfolio_readiness_report.json"
    passed, warnings, missing = _status_counts(items)

    lines = [
        "# Portfolio Readiness Report",
        "",
        f"Generated at: `{generated_at}`",
        "",
        "| Status | Count |",
        "|---|---:|",
        f"| Passed | {passed} |",
        f"| Warning | {warnings} |",
        f"| Missing | {missing} |",
        "",
        "| Category | Item | Status | Detail |",
        "|---|---|---:|---|",
    ]
    for item in items:
        detail = item.detail.replace("|", "/")
        lines.append(f"| {item.category} | {item.name} | {item.status} | {detail} |")
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    payload = {
        "generated_at": generated_at,
        "summary": {"passed": passed, "warnings": warnings, "missing": missing},
        "items": [item.__dict__ for item in items],
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return report_path, json_path


def audit_readiness(
    paths: ProjectPaths | None = None,
    api_url: str | None = None,
    dashboard_url: str | None = None,
    check_docker_runtime: bool = False,
) -> ReadinessAuditResult:
    """Audit current portfolio readiness and write markdown/json reports."""

    paths = paths or ProjectPaths.from_env()
    items: list[AuditItem] = []
    items.extend(_audit_repo_structure(paths))
    items.extend(_audit_docker_artifacts(paths))
    items.extend(_audit_raw_data(paths))
    items.extend(_audit_database(paths))
    items.extend(_audit_models(paths))
    items.extend(_audit_exports(paths))
    items.extend(_audit_business_reports(paths))
    items.extend(_audit_screenshots(paths))
    items.extend(_audit_runtime(api_url, dashboard_url))
    if check_docker_runtime:
        items.extend(_audit_docker_runtime())
    items.append(_audit_completion_gate(items))
    report_path, json_path = _write_reports(paths, items)
    passed, warnings, missing = _status_counts(items)
    return ReadinessAuditResult(
        report_path=report_path,
        json_path=json_path,
        passed=passed,
        warnings=warnings,
        missing=missing,
    )

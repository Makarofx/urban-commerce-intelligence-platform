from pathlib import Path

import urban_commerce.audit.readiness as readiness
from urban_commerce.audit.readiness import audit_readiness
from urban_commerce.config import PROJECT_ROOT, ProjectPaths
from urban_commerce.exports.bi import export_bi_tables
from urban_commerce.ingestion.warehouse import build_warehouse
from urban_commerce.models.experiment import evaluate_experiment
from urban_commerce.models.forecasting import train_forecast_models
from urban_commerce.models.growth import train_growth_model
from urban_commerce.models.location import score_locations
from urban_commerce.monitoring.metrics import refresh_monitoring_metrics
from urban_commerce.reports.business_metrics import generate_business_metrics_report
from urban_commerce.reports.business_summary import generate_business_summary
from urban_commerce.reports.data_checklist import generate_raw_data_checklist

FIXTURE_RAW = Path(__file__).parent / "fixtures" / "raw"


def test_readiness_audit_writes_reports(tmp_path):
    db_path = tmp_path / "urban_commerce.duckdb"
    report_dir = tmp_path / "reports"
    model_dir = tmp_path / "models"
    export_dir = tmp_path / "exports"
    paths = ProjectPaths(
        root=PROJECT_ROOT,
        raw_root=FIXTURE_RAW,
        processed_dir=tmp_path,
        export_dir=export_dir,
        report_dir=report_dir,
        model_dir=model_dir,
        db_path=db_path,
    )

    build_warehouse(
        raw_root=paths.raw_root,
        db_path=paths.db_path,
        report_dir=paths.report_dir,
        m5_item_limit=3,
    )
    train_forecast_models(
        db_path=paths.db_path,
        model_dir=paths.model_dir,
        horizon=7,
        max_series=3,
    )
    train_growth_model(db_path=paths.db_path, model_dir=paths.model_dir, holdout_days=90)
    evaluate_experiment(db_path=paths.db_path, report_dir=paths.report_dir)
    score_locations(db_path=paths.db_path, model_dir=paths.model_dir, top_n=3)
    refresh_monitoring_metrics(db_path=paths.db_path)
    export_bi_tables(db_path=paths.db_path, export_dir=paths.export_dir)
    generate_business_summary(paths=paths)
    generate_business_metrics_report(paths=paths)
    generate_raw_data_checklist(paths=paths)

    result = audit_readiness(paths=paths)

    assert result.report_path.exists()
    assert result.json_path.exists()
    assert result.passed > 0
    assert result.warnings == 0
    assert result.missing == 0
    report_text = result.report_path.read_text(encoding="utf-8")
    assert "Portfolio Readiness Report" in report_text
    assert "IMPLEMENTATION_PLAN.md" in report_text
    assert ".github/workflows/tests.yml" in report_text
    assert "notebooks/01_portfolio_walkthrough.ipynb" in report_text
    assert "scripts/finalize_portfolio.ps1" in report_text
    assert "portfolio_complete" in report_text
    assert "dashboard_screenshots" in report_text
    assert "raw_data_download_checklist.md" in report_text
    assert "data_quality_report.md" in report_text
    assert "business_summary.md" in report_text
    assert "business_metrics_report.md" in report_text
    assert "sql/business_metrics.sql" in report_text
    assert "docker_artifact" in report_text
    assert "dockerfile_runtime" in report_text
    assert "compose_healthchecks" in report_text
    assert "Source:" in report_text


def test_readiness_audit_can_check_missing_docker_runtime(tmp_path, monkeypatch):
    monkeypatch.setattr(readiness.shutil, "which", lambda name: None)
    paths = ProjectPaths(
        root=PROJECT_ROOT,
        raw_root=tmp_path / "raw",
        processed_dir=tmp_path,
        export_dir=tmp_path / "exports",
        report_dir=tmp_path / "reports",
        model_dir=tmp_path / "models",
        db_path=tmp_path / "urban_commerce.duckdb",
    )

    result = audit_readiness(paths=paths, check_docker_runtime=True)

    assert result.warnings > 0
    report_text = result.report_path.read_text(encoding="utf-8")
    assert "docker_cli" in report_text
    assert "Docker CLI was not found" in report_text


def test_docker_runtime_accepts_standalone_compose_and_warns_on_daemon(monkeypatch):
    def fake_which(name: str) -> str | None:
        return {
            "docker": "C:/Program Files/Docker/Docker/resources/bin/docker.exe",
            "docker-compose": "C:/Program Files/Docker/Docker/resources/bin/docker-compose.exe",
        }.get(name)

    def fake_run(command, **kwargs):
        if command == ["docker", "compose", "version"]:
            return readiness.subprocess.CompletedProcess(
                command,
                returncode=1,
                stderr="docker: unknown command: docker compose",
            )
        if command == ["docker-compose", "--version"]:
            return readiness.subprocess.CompletedProcess(
                command,
                returncode=0,
                stdout="Docker Compose version v5.1.4\n",
            )
        if command == ["docker", "info", "--format", "{{.ServerVersion}}"]:
            return readiness.subprocess.CompletedProcess(
                command,
                returncode=1,
                stderr="permission denied while trying to connect to the docker API",
            )
        raise AssertionError(f"Unexpected command: {command}")

    monkeypatch.setattr(readiness.shutil, "which", fake_which)
    monkeypatch.setattr(readiness.subprocess, "run", fake_run)

    items = readiness._audit_docker_runtime()

    assert len(items) == 1
    assert items[0].name == "docker_daemon"
    assert items[0].status == "warning"
    assert "Docker Compose is installed via `docker-compose`" in items[0].detail
    assert "Docker daemon is not ready" in items[0].detail


def test_docker_runtime_passes_with_standalone_compose_and_daemon(monkeypatch):
    def fake_which(name: str) -> str | None:
        return {
            "docker": "C:/Program Files/Docker/Docker/resources/bin/docker.exe",
            "docker-compose": "C:/Program Files/Docker/Docker/resources/bin/docker-compose.exe",
        }.get(name)

    def fake_run(command, **kwargs):
        if command == ["docker", "compose", "version"]:
            return readiness.subprocess.CompletedProcess(
                command,
                returncode=1,
                stderr="docker: unknown command: docker compose",
            )
        if command == ["docker-compose", "--version"]:
            return readiness.subprocess.CompletedProcess(
                command,
                returncode=0,
                stdout="Docker Compose version v5.1.4\n",
            )
        if command == ["docker", "info", "--format", "{{.ServerVersion}}"]:
            return readiness.subprocess.CompletedProcess(
                command,
                returncode=0,
                stdout="29.6.1\n",
            )
        raise AssertionError(f"Unexpected command: {command}")

    monkeypatch.setattr(readiness.shutil, "which", fake_which)
    monkeypatch.setattr(readiness.subprocess, "run", fake_run)

    items = readiness._audit_docker_runtime()

    assert len(items) == 1
    assert items[0].name == "docker_compose"
    assert items[0].status == "passed"
    assert "Docker Compose version v5.1.4" in items[0].detail
    assert "Docker daemon server version: 29.6.1" in items[0].detail

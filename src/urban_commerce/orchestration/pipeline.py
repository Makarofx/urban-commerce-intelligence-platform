"""One-command project pipeline orchestration."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from urban_commerce.audit.readiness import audit_readiness
from urban_commerce.config import ProjectPaths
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
from urban_commerce.validation.raw_data import validate_raw_data


@dataclass(frozen=True)
class PipelineStep:
    name: str
    status: str
    detail: str


@dataclass(frozen=True)
class PipelineRunResult:
    report_path: Path
    json_path: Path
    steps: tuple[PipelineStep, ...]

    @property
    def succeeded(self) -> bool:
        return all(step.status == "passed" for step in self.steps)

    def __str__(self) -> str:
        passed = sum(step.status == "passed" for step in self.steps)
        failed = sum(step.status == "failed" for step in self.steps)
        return (
            f"Pipeline run complete. Passed steps: {passed}; failed steps: {failed}; "
            f"report: {self.report_path}."
        )


def _write_pipeline_report(paths: ProjectPaths, steps: list[PipelineStep]) -> tuple[Path, Path]:
    paths.report_dir.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(UTC).isoformat(timespec="seconds")
    report_path = paths.report_dir / "pipeline_run_report.md"
    json_path = paths.report_dir / "pipeline_run_report.json"
    passed = sum(step.status == "passed" for step in steps)
    failed = sum(step.status == "failed" for step in steps)
    lines = [
        "# Pipeline Run Report",
        "",
        f"Generated at: `{generated_at}`",
        "",
        "| Status | Count |",
        "|---|---:|",
        f"| Passed | {passed} |",
        f"| Failed | {failed} |",
        "",
        "| Step | Status | Detail |",
        "|---|---:|---|",
    ]
    for step in steps:
        detail = step.detail.replace("|", "/")
        lines.append(f"| {step.name} | {step.status} | {detail} |")
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    payload = {
        "generated_at": generated_at,
        "summary": {"passed": passed, "failed": failed},
        "steps": [step.__dict__ for step in steps],
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return report_path, json_path


def _run_step(
    steps: list[PipelineStep],
    name: str,
    action: Callable[[], Any],
) -> Any | None:
    try:
        result = action()
    except Exception as exc:
        steps.append(PipelineStep(name=name, status="failed", detail=str(exc)))
        return None
    steps.append(PipelineStep(name=name, status="passed", detail=str(result)))
    return result


def run_pipeline(
    paths: ProjectPaths,
    m5_item_limit: int = 500,
    forecast_horizon: int = 28,
    max_series: int = 20,
    growth_holdout_days: int = 90,
    experiment_alpha: float = 0.05,
    location_top_n: int = 25,
    check_raw_columns: bool = True,
    api_url: str | None = None,
    dashboard_url: str | None = None,
    check_docker_runtime: bool = False,
) -> PipelineRunResult:
    """Run the full local pipeline in dependency order."""

    steps: list[PipelineStep] = []

    checklist = _run_step(
        steps,
        "write_data_checklist",
        lambda: generate_raw_data_checklist(paths=paths),
    )
    if checklist is None:
        report_path, json_path = _write_pipeline_report(paths, steps)
        return PipelineRunResult(report_path=report_path, json_path=json_path, steps=tuple(steps))

    try:
        validation = validate_raw_data(
            raw_root=paths.raw_root,
            report_dir=paths.report_dir,
            root=paths.root,
            check_columns=check_raw_columns,
        )
    except Exception as exc:
        steps.append(PipelineStep(name="validate_raw_data", status="failed", detail=str(exc)))
        report_path, json_path = _write_pipeline_report(paths, steps)
        return PipelineRunResult(report_path=report_path, json_path=json_path, steps=tuple(steps))

    steps.append(
        PipelineStep(
            name="validate_raw_data",
            status="passed" if validation.is_ready else "failed",
            detail=str(validation),
        )
    )
    if not validation.is_ready:
        report_path, json_path = _write_pipeline_report(paths, steps)
        return PipelineRunResult(report_path=report_path, json_path=json_path, steps=tuple(steps))

    workflow: list[tuple[str, Callable[[], Any]]] = [
        (
            "build_warehouse",
            lambda: build_warehouse(
                raw_root=paths.raw_root,
                db_path=paths.db_path,
                report_dir=paths.report_dir,
                strict=True,
                m5_item_limit=m5_item_limit,
            ),
        ),
        (
            "train_forecast",
            lambda: train_forecast_models(
                db_path=paths.db_path,
                model_dir=paths.model_dir,
                horizon=forecast_horizon,
                max_series=max_series,
            ),
        ),
        (
            "train_growth",
            lambda: train_growth_model(
                db_path=paths.db_path,
                model_dir=paths.model_dir,
                holdout_days=growth_holdout_days,
            ),
        ),
        (
            "evaluate_experiment",
            lambda: evaluate_experiment(
                db_path=paths.db_path,
                report_dir=paths.report_dir,
                alpha=experiment_alpha,
            ),
        ),
        (
            "score_locations",
            lambda: score_locations(
                db_path=paths.db_path,
                model_dir=paths.model_dir,
                top_n=location_top_n,
            ),
        ),
        ("run_monitoring", lambda: refresh_monitoring_metrics(db_path=paths.db_path)),
        (
            "export_bi_tables",
            lambda: export_bi_tables(db_path=paths.db_path, export_dir=paths.export_dir),
        ),
        ("write_business_report", lambda: generate_business_summary(paths=paths)),
        ("write_business_metrics", lambda: generate_business_metrics_report(paths=paths)),
        (
            "audit_readiness",
            lambda: audit_readiness(
                paths=paths,
                api_url=api_url,
                dashboard_url=dashboard_url,
                check_docker_runtime=check_docker_runtime,
            ),
        ),
    ]
    for name, action in workflow:
        result = _run_step(steps, name, action)
        if result is None:
            break

    report_path, json_path = _write_pipeline_report(paths, steps)
    return PipelineRunResult(report_path=report_path, json_path=json_path, steps=tuple(steps))

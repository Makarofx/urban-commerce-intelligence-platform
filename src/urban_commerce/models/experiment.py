"""A/B test evaluation pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from urban_commerce.ingestion.schemas import CURATED_COLUMNS
from urban_commerce.utils.duckdb import connect
from urban_commerce.utils.metrics import (
    experiment_decision,
    two_proportion_z_test,
    uplift_confidence_interval,
)


@dataclass(frozen=True)
class ExperimentResult:
    experiment_id: str
    decision: str
    absolute_uplift: float
    p_value: float

    def __str__(self) -> str:
        return (
            f"Experiment {self.experiment_id} evaluated. Decision: {self.decision}; "
            f"absolute uplift: {self.absolute_uplift:.4f}; p-value: {self.p_value:.4f}."
        )


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _write_replace(con, table_name: str, frame) -> None:
    con.register("frame_to_write", frame)
    con.execute(f"create or replace table {table_name} as select * from frame_to_write")
    con.unregister("frame_to_write")


def _choose_variants(summary):
    variants = summary["variant"].astype(str).tolist()
    control_candidates = ["psa", "control", "a"]
    treatment_candidates = ["ad", "treatment", "b", "variant"]
    control = next(
        (candidate for candidate in control_candidates if candidate in variants), variants[0]
    )
    treatment = next(
        (
            candidate
            for candidate in treatment_candidates
            if candidate in variants and candidate != control
        ),
        next(variant for variant in variants if variant != control),
    )
    return control, treatment


def _sample_size_note(result_row: dict) -> str:
    control_users = int(result_row["control_users"])
    treatment_users = int(result_row["treatment_users"])
    control_conversions = int(result_row["control_conversions"])
    treatment_conversions = int(result_row["treatment_conversions"])
    control_non_conversions = control_users - control_conversions
    treatment_non_conversions = treatment_users - treatment_conversions
    smallest_cell = min(
        control_conversions,
        treatment_conversions,
        control_non_conversions,
        treatment_non_conversions,
    )
    if smallest_cell < 5:
        return (
            "Sample-size note: at least one conversion/non-conversion cell has fewer than "
            "5 users, so the z-test should be treated as directional evidence. In production, "
            "run a power analysis and continue the test until each variant has enough users for "
            "the target minimum detectable effect."
        )
    return (
        "Sample-size note: observed variant cells are large enough for the normal approximation "
        "used here, but production launches should still be paired with a pre-test power analysis "
        "and guardrail metrics."
    )


def _decision_rationale(result_row: dict) -> str:
    decision = result_row["decision"]
    absolute_uplift = result_row["absolute_uplift"]
    p_value = result_row["p_value"]
    if decision == "ship":
        return (
            "Business interpretation: treatment conversion is higher and statistically "
            f"significant at the configured alpha, so the recommendation is `ship` "
            f"(absolute uplift {absolute_uplift:.4f}, p-value {p_value:.4f})."
        )
    if decision == "do not ship":
        return (
            "Business interpretation: treatment conversion is lower and statistically "
            f"significant at the configured alpha, so the recommendation is `do not ship` "
            f"(absolute uplift {absolute_uplift:.4f}, p-value {p_value:.4f})."
        )
    return (
        "Business interpretation: the observed uplift is not statistically significant at the "
        f"configured alpha, so the recommendation is `inconclusive` "
        f"(absolute uplift {absolute_uplift:.4f}, p-value {p_value:.4f})."
    )


def _write_report(report_dir: Path, result_row: dict) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    path = report_dir / "experiment_report.md"
    lines = [
        "# Experiment Evaluation Report",
        "",
        f"Experiment: `{result_row['experiment_id']}`",
        f"Decision: **{result_row['decision']}**",
        "",
        "| Variant | Users | Conversions | Conversion Rate |",
        "|---|---:|---:|---:|",
        (
            f"| {result_row['control_variant']} | {result_row['control_users']} | "
            f"{result_row['control_conversions']} | {result_row['control_rate']:.4f} |"
        ),
        (
            f"| {result_row['treatment_variant']} | {result_row['treatment_users']} | "
            f"{result_row['treatment_conversions']} | {result_row['treatment_rate']:.4f} |"
        ),
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Control conversion rate | {result_row['control_rate']:.4f} |",
        f"| Treatment conversion rate | {result_row['treatment_rate']:.4f} |",
        f"| Absolute uplift | {result_row['absolute_uplift']:.4f} |",
        f"| Relative uplift | {result_row['relative_uplift']:.4f} |",
        f"| p-value | {result_row['p_value']:.4f} |",
        f"| 95% CI lower | {result_row['ci_lower']:.4f} |",
        f"| 95% CI upper | {result_row['ci_upper']:.4f} |",
        "",
        _decision_rationale(result_row),
        "",
        _sample_size_note(result_row),
        "",
        "Method note: statistical significance is evaluated with a two-proportion z-test. "
        "The decision rule is intentionally conservative for interview discussion.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def evaluate_experiment(db_path: Path, report_dir: Path, alpha: float = 0.05) -> ExperimentResult:
    import pandas as pd

    con = connect(db_path)
    try:
        experiments = con.execute(
            """
            select experiment_id, user_id, variant, converted
            from fact_experiments
            where experiment_id is not null and variant is not null
            """
        ).fetchdf()
        if experiments.empty:
            raise ValueError(
                "fact_experiments is empty. Run build-warehouse with marketing A/B data first."
            )
        experiments["converted"] = (
            experiments["converted"].astype(str).str.lower().isin(["true", "1", "yes"])
        ).astype(int)
        experiment_id = str(experiments["experiment_id"].iloc[0])
        current = experiments[experiments["experiment_id"] == experiment_id]
        summary = (
            current.groupby("variant", as_index=False)
            .agg(users=("user_id", "nunique"), conversions=("converted", "sum"))
            .sort_values("variant")
        )
        if len(summary) < 2:
            raise ValueError("A/B evaluation requires at least two variants.")
        control, treatment = _choose_variants(summary)
        control_row = summary[summary["variant"].astype(str) == control].iloc[0]
        treatment_row = summary[summary["variant"].astype(str) == treatment].iloc[0]
        stats = two_proportion_z_test(
            int(control_row["conversions"]),
            int(control_row["users"]),
            int(treatment_row["conversions"]),
            int(treatment_row["users"]),
        )
        ci_lower, ci_upper = uplift_confidence_interval(
            int(control_row["conversions"]),
            int(control_row["users"]),
            int(treatment_row["conversions"]),
            int(treatment_row["users"]),
        )
        absolute_uplift = stats["treatment_rate"] - stats["control_rate"]
        relative_uplift = (
            absolute_uplift / stats["control_rate"] if stats["control_rate"] > 0 else 0.0
        )
        decision = experiment_decision(absolute_uplift, stats["p_value"], alpha=alpha)
        row = {
            "run_ts": _now(),
            "experiment_id": experiment_id,
            "control_variant": control,
            "treatment_variant": treatment,
            "control_users": int(control_row["users"]),
            "treatment_users": int(treatment_row["users"]),
            "control_conversions": int(control_row["conversions"]),
            "treatment_conversions": int(treatment_row["conversions"]),
            "control_rate": stats["control_rate"],
            "treatment_rate": stats["treatment_rate"],
            "absolute_uplift": absolute_uplift,
            "relative_uplift": relative_uplift,
            "ci_lower": ci_lower,
            "ci_upper": ci_upper,
            "p_value": stats["p_value"],
            "decision": decision,
        }
        result_frame = pd.DataFrame([row])[CURATED_COLUMNS["experiment_results"]]
        _write_replace(con, "experiment_results", result_frame)
        _write_report(report_dir, row)
        return ExperimentResult(
            experiment_id=experiment_id,
            decision=decision,
            absolute_uplift=absolute_uplift,
            p_value=stats["p_value"],
        )
    finally:
        con.close()

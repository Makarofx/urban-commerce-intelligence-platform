"""Model and experimentation metrics."""

from __future__ import annotations

import math
from collections.abc import Iterable


def _as_float_list(values: Iterable[float]) -> list[float]:
    return [float(value) for value in values if value is not None]


def mae(y_true: Iterable[float], y_pred: Iterable[float]) -> float:
    actual = _as_float_list(y_true)
    predicted = _as_float_list(y_pred)
    if len(actual) != len(predicted) or not actual:
        raise ValueError("mae requires non-empty arrays with equal length.")
    return sum(abs(a - p) for a, p in zip(actual, predicted, strict=True)) / len(actual)


def rmse(y_true: Iterable[float], y_pred: Iterable[float]) -> float:
    actual = _as_float_list(y_true)
    predicted = _as_float_list(y_pred)
    if len(actual) != len(predicted) or not actual:
        raise ValueError("rmse requires non-empty arrays with equal length.")
    return math.sqrt(
        sum((a - p) ** 2 for a, p in zip(actual, predicted, strict=True)) / len(actual)
    )


def mape(y_true: Iterable[float], y_pred: Iterable[float]) -> float:
    actual = _as_float_list(y_true)
    predicted = _as_float_list(y_pred)
    if len(actual) != len(predicted) or not actual:
        raise ValueError("mape requires non-empty arrays with equal length.")
    nonzero_pairs = [
        (a, p) for a, p in zip(actual, predicted, strict=True) if abs(a) > 1e-8
    ]
    if not nonzero_pairs:
        return 0.0
    return sum(abs((a - p) / abs(a)) for a, p in nonzero_pairs) / len(nonzero_pairs)


def forecast_bias(y_true: Iterable[float], y_pred: Iterable[float]) -> float:
    actual = _as_float_list(y_true)
    predicted = _as_float_list(y_pred)
    if len(actual) != len(predicted) or not actual:
        raise ValueError("forecast_bias requires non-empty arrays with equal length.")
    total_actual = sum(actual)
    if abs(total_actual) < 1e-8:
        return 0.0
    return (sum(predicted) - total_actual) / total_actual


def normal_cdf(value: float) -> float:
    return 0.5 * (1.0 + math.erf(value / math.sqrt(2.0)))


def two_proportion_z_test(
    converted_a: int,
    total_a: int,
    converted_b: int,
    total_b: int,
) -> dict[str, float]:
    """Return conversion rates, z-score, and two-sided p-value for two variants."""

    if total_a <= 0 or total_b <= 0:
        raise ValueError("Both variants require positive sample sizes.")
    rate_a = converted_a / total_a
    rate_b = converted_b / total_b
    pooled = (converted_a + converted_b) / (total_a + total_b)
    standard_error = math.sqrt(pooled * (1 - pooled) * ((1 / total_a) + (1 / total_b)))
    if standard_error == 0:
        z_score = 0.0
        p_value = 1.0
    else:
        z_score = (rate_b - rate_a) / standard_error
        p_value = 2 * (1 - normal_cdf(abs(z_score)))
    return {
        "control_rate": rate_a,
        "treatment_rate": rate_b,
        "z_score": z_score,
        "p_value": p_value,
    }


def uplift_confidence_interval(
    converted_a: int,
    total_a: int,
    converted_b: int,
    total_b: int,
    z_value: float = 1.96,
) -> tuple[float, float]:
    if total_a <= 0 or total_b <= 0:
        raise ValueError("Both variants require positive sample sizes.")
    rate_a = converted_a / total_a
    rate_b = converted_b / total_b
    diff = rate_b - rate_a
    standard_error = math.sqrt(
        (rate_a * (1 - rate_a) / total_a) + (rate_b * (1 - rate_b) / total_b)
    )
    return diff - z_value * standard_error, diff + z_value * standard_error


def experiment_decision(absolute_uplift: float, p_value: float, alpha: float = 0.05) -> str:
    if p_value < alpha and absolute_uplift > 0:
        return "ship"
    if p_value < alpha and absolute_uplift < 0:
        return "do not ship"
    return "inconclusive"

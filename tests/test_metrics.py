from urban_commerce.utils.metrics import (
    experiment_decision,
    forecast_bias,
    mae,
    mape,
    rmse,
    two_proportion_z_test,
)


def test_forecast_metrics_are_stable():
    actual = [10, 20, 30]
    predicted = [12, 18, 33]

    assert round(mae(actual, predicted), 4) == 2.3333
    assert round(rmse(actual, predicted), 4) == 2.3805
    assert round(mape(actual, predicted), 4) == 0.1333
    assert round(forecast_bias(actual, predicted), 4) == 0.05


def test_mape_ignores_zero_actuals_for_intermittent_demand():
    actual = [0, 0, 10, 20]
    predicted = [5, 1, 12, 18]

    assert round(mape(actual, predicted), 4) == 0.15


def test_experiment_decision_rule():
    result = two_proportion_z_test(10, 100, 20, 100)

    assert result["treatment_rate"] > result["control_rate"]
    assert experiment_decision(0.05, 0.01) == "ship"
    assert experiment_decision(-0.05, 0.01) == "do not ship"
    assert experiment_decision(0.05, 0.20) == "inconclusive"

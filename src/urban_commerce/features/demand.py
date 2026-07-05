"""Demand forecasting feature engineering."""

from __future__ import annotations


def add_demand_features(frame):
    """Add lag, rolling, price, and calendar features for daily demand."""

    df = frame.copy()
    df["date"] = df["date"].pipe(_to_datetime)
    df = df.sort_values(["series_id", "date"])
    grouped = df.groupby("series_id", group_keys=False)
    df["lag_1"] = grouped["demand"].shift(1)
    df["lag_7"] = grouped["demand"].shift(7)
    df["rolling_mean_7"] = grouped["demand"].transform(
        lambda series: series.shift(1).rolling(7, min_periods=1).mean()
    )
    df["day_of_week"] = df["date"].dt.dayofweek
    df["month"] = df["date"].dt.month
    df["sell_price"] = _to_numeric(df.get("sell_price"))
    df["sell_price"] = df["sell_price"].fillna(
        df.groupby("series_id")["sell_price"].transform("median")
    )
    df["sell_price"] = df["sell_price"].fillna(df["sell_price"].median()).fillna(0)
    return df


def _to_datetime(series):
    import pandas as pd

    return pd.to_datetime(series, errors="coerce")


def _to_numeric(series):
    import pandas as pd

    if series is None:
        return pd.Series(dtype="float64")
    return pd.to_numeric(series, errors="coerce")

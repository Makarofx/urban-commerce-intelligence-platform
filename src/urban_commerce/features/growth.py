"""User growth feature engineering."""

from __future__ import annotations


def build_customer_rfm(orders, order_items, cutoff_date):
    """Create customer-level RFM features using orders on or before cutoff_date."""

    import pandas as pd

    orders = orders.copy()
    order_items = order_items.copy()
    orders["order_date"] = pd.to_datetime(orders["order_date"], errors="coerce")
    cutoff = pd.to_datetime(cutoff_date)
    history = orders[orders["order_date"] <= cutoff].copy()
    if history.empty:
        return pd.DataFrame()

    order_value = (
        order_items.groupby("order_id", as_index=False)["price"]
        .sum()
        .rename(columns={"price": "order_value"})
    )
    history = history.merge(order_value, on="order_id", how="left")
    history["order_value"] = history["order_value"].fillna(0)
    features = history.groupby("customer_id", as_index=False).agg(
        first_order_date=("order_date", "min"),
        last_order_date=("order_date", "max"),
        order_count=("order_id", "nunique"),
        monetary_value=("order_value", "sum"),
    )
    features["recency_days"] = (cutoff - features["last_order_date"]).dt.days.clip(lower=0)
    features["tenure_days"] = (
        features["last_order_date"] - features["first_order_date"]
    ).dt.days.clip(lower=0)
    features["avg_order_value"] = features["monetary_value"] / features["order_count"].clip(lower=1)
    return features


def assign_lifecycle_segment(frame):
    """Assign simple business-readable lifecycle segments."""

    df = frame.copy()
    conditions = [
        (df["order_count"] <= 1) & (df["recency_days"] <= 60),
        (df["order_count"] > 1) & (df["recency_days"] <= 90),
        df["recency_days"] > 180,
    ]
    choices = ["new_customer", "repeat_active", "at_risk"]
    import numpy as np

    df["lifecycle_segment"] = np.select(conditions, choices, default="needs_nurture")
    return df

"""Streamlit dashboard for the Urban Commerce Intelligence Platform."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from urban_commerce.config import ProjectPaths
from urban_commerce.utils.duckdb import connect, table_exists

DB_PATH = Path(os.getenv("URBAN_COMMERCE_DB_PATH", ProjectPaths.from_env().db_path))


st.set_page_config(
    page_title="Urban Commerce Intelligence",
    page_icon="UC",
    layout="wide",
)


@st.cache_data(show_spinner=False)
def load_table(table_name: str) -> pd.DataFrame:
    if not DB_PATH.exists():
        return pd.DataFrame()
    con = connect(DB_PATH)
    try:
        if not table_exists(con, table_name):
            return pd.DataFrame()
        return con.execute(f"select * from {table_name}").fetchdf()
    finally:
        con.close()


def latest_forecast_accuracy(metrics_frame: pd.DataFrame) -> pd.DataFrame:
    if metrics_frame.empty:
        return pd.DataFrame()
    wanted_metrics = ["mape", "mae", "rmse", "bias"]
    subset = metrics_frame[
        (metrics_frame["module"] == "forecasting")
        & (metrics_frame["metric_name"].isin(wanted_metrics))
    ].copy()
    if subset.empty:
        return pd.DataFrame()
    subset["run_ts"] = pd.to_datetime(subset["run_ts"], errors="coerce")
    subset["metric_value"] = pd.to_numeric(subset["metric_value"], errors="coerce")
    latest = subset.sort_values("run_ts").drop_duplicates(
        ["model_name", "metric_name"], keep="last"
    )
    output = latest.pivot_table(
        index="model_name",
        columns="metric_name",
        values="metric_value",
        aggfunc="last",
    ).reset_index()
    available_columns = ["model_name", *[column for column in wanted_metrics if column in output]]
    output = output[available_columns]
    sort_columns = [column for column in ["mape", "rmse"] if column in output]
    if sort_columns:
        return output.sort_values(sort_columns, na_position="last")
    return output


st.title("Urban Commerce Intelligence Platform")
st.caption("Demand forecasting, user growth, experiments, and Bangkok location intelligence.")

if not DB_PATH.exists():
    st.warning(
        f"DuckDB database not found at {DB_PATH}. Run the warehouse and model commands first."
    )
    st.stop()

forecast = load_table("model_forecast_output")
daily_demand = load_table("fact_daily_demand")
metrics = load_table("model_monitoring_metrics")
churn = load_table("model_churn_scores")
experiments = load_table("experiment_results")
locations = load_table("model_location_scores")
cohorts = load_table("growth_cohort_retention")
funnel = load_table("growth_funnel_metrics")
growth_importance = load_table("model_growth_feature_importance")
forecast_accuracy = latest_forecast_accuracy(metrics)

overview_tab, demand_tab, growth_tab, experiment_tab, location_tab = st.tabs(
    [
        "Executive Overview",
        "Demand Forecasting",
        "User Growth",
        "Experimentation",
        "Location Intelligence",
    ]
)

with overview_tab:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Forecast Rows", f"{len(forecast):,}")
    if not forecast_accuracy.empty and "mape" in forecast_accuracy:
        mape_rows = forecast_accuracy.dropna(subset=["mape"])
        if not mape_rows.empty:
            best_forecast = mape_rows.iloc[0]
            col2.metric(
                "Best Forecast MAPE",
                f"{best_forecast['mape']:.1%}",
                best_forecast["model_name"],
            )
        else:
            col2.metric("Best Forecast MAPE", "n/a")
    else:
        col2.metric("Best Forecast MAPE", "n/a")
    if not churn.empty:
        col3.metric("Avg Churn Risk", f"{churn['churn_probability'].mean():.1%}")
    else:
        col3.metric("Avg Churn Risk", "n/a")
    if not locations.empty:
        top_location = locations.sort_values("rank").iloc[0]
        col4.metric("Top Location", top_location["neighbourhood"])
    else:
        col4.metric("Top Location", "n/a")
    left_col, right_col = st.columns(2)
    if not daily_demand.empty:
        demand_trend = daily_demand.copy()
        demand_trend["date"] = pd.to_datetime(demand_trend["date"], errors="coerce")
        demand_trend = (
            demand_trend.dropna(subset=["date"])
            .groupby("date", as_index=False)["demand"]
            .sum()
            .sort_values("date")
        )
        left_col.plotly_chart(
            px.line(demand_trend, x="date", y="demand", title="Demand Trend"),
            use_container_width=True,
        )
    if not forecast_accuracy.empty and "mape" in forecast_accuracy:
        right_col.plotly_chart(
            px.bar(
                forecast_accuracy,
                x="model_name",
                y="mape",
                title="Forecast Accuracy by Model",
            ).update_yaxes(tickformat=".0%"),
            use_container_width=True,
        )
    lower_left_col, lower_right_col = st.columns(2)
    if not funnel.empty:
        lower_left_col.plotly_chart(
            px.bar(
                funnel,
                x="metric_name",
                y="metric_value",
                color="metric_unit",
                title="Growth Metrics",
            ),
            use_container_width=True,
        )
    if not locations.empty:
        lower_right_col.dataframe(
            locations.sort_values("rank")[
                ["rank", "neighbourhood", "opportunity_score", "poi_score", "listing_count"]
            ].head(10),
            use_container_width=True,
        )
    if not metrics.empty:
        st.subheader("Latest Monitoring Metrics")
        st.dataframe(
            metrics.sort_values("run_ts", ascending=False).head(25), use_container_width=True
        )

with demand_tab:
    st.subheader("Actual vs Forecast and Inventory Risk")
    if forecast.empty:
        st.info("Run `python -m urban_commerce.cli train-forecast` after loading M5 data.")
    else:
        plot_df = forecast.copy()
        plot_df["forecast_date"] = pd.to_datetime(plot_df["forecast_date"])
        selected_series = st.selectbox("Series", sorted(plot_df["series_id"].unique()))
        selected = plot_df[plot_df["series_id"] == selected_series]
        forecast_plot = selected[["forecast_date", "forecast_demand"]].rename(
            columns={"forecast_date": "date", "forecast_demand": "demand"}
        )
        forecast_plot["series"] = "forecast"
        if not daily_demand.empty:
            actual_plot = daily_demand[daily_demand["series_id"] == selected_series].copy()
            actual_plot["date"] = pd.to_datetime(actual_plot["date"], errors="coerce")
            actual_plot = actual_plot[["date", "demand"]].dropna(subset=["date"])
            actual_plot["series"] = "actual"
            combined_plot = pd.concat([actual_plot, forecast_plot], ignore_index=True)
        else:
            combined_plot = forecast_plot
        st.plotly_chart(
            px.line(
                combined_plot,
                x="date",
                y="demand",
                color="series",
                title="Actual Demand History and Forecast",
            ),
            use_container_width=True,
        )
        if not forecast_accuracy.empty:
            st.subheader("Forecast Accuracy")
            st.plotly_chart(
                px.bar(
                    forecast_accuracy.melt(
                        id_vars="model_name",
                        value_vars=[
                            column
                            for column in ["mape", "mae", "rmse", "bias"]
                            if column in forecast_accuracy
                        ],
                        var_name="metric_name",
                        value_name="metric_value",
                    ),
                    x="model_name",
                    y="metric_value",
                    color="metric_name",
                    barmode="group",
                    title="MAPE, MAE, RMSE, and Bias",
                ),
                use_container_width=True,
            )
            st.dataframe(forecast_accuracy, use_container_width=True)
        risk_mask = plot_df["stockout_risk_flag"].astype(str).str.lower().isin(["true", "1", "yes"])
        risk_items = plot_df[risk_mask].copy()
        if not risk_items.empty:
            st.subheader("High-Risk Items")
            st.dataframe(
                risk_items.sort_values("reorder_point", ascending=False)[
                    [
                        "forecast_date",
                        "item_id",
                        "store_id",
                        "forecast_demand",
                        "safety_stock",
                        "reorder_point",
                        "stockout_risk_flag",
                    ]
                ].head(25),
                use_container_width=True,
            )
        st.dataframe(
            selected[
                [
                    "forecast_date",
                    "forecast_demand",
                    "forecast_lower",
                    "forecast_upper",
                    "safety_stock",
                    "reorder_point",
                    "stockout_risk_flag",
                ]
            ],
            use_container_width=True,
        )

with growth_tab:
    st.subheader("Retention, Funnel, and Churn Risk")
    if churn.empty:
        st.info("Run `python -m urban_commerce.cli train-growth` after loading Olist data.")
    else:
        segment_summary = (
            churn.groupby("lifecycle_segment", as_index=False)
            .agg(
                customers=("customer_id", "nunique"),
                avg_churn_probability=("churn_probability", "mean"),
                avg_repeat_purchase_probability=("repeat_purchase_probability", "mean"),
            )
            .sort_values("avg_churn_probability", ascending=False)
        )
        st.plotly_chart(
            px.bar(
                segment_summary,
                x="lifecycle_segment",
                y="customers",
                color="avg_churn_probability",
                title="Lifecycle Segments by Churn Risk",
            ).update_yaxes(title="Customers"),
            use_container_width=True,
        )
        st.plotly_chart(
            px.scatter(
                churn,
                x="repeat_purchase_probability",
                y="churn_probability",
                color="lifecycle_segment",
                hover_data=["customer_id"],
                title="Repeat Purchase vs Churn Risk",
            )
            .update_xaxes(tickformat=".0%")
            .update_yaxes(tickformat=".0%"),
            use_container_width=True,
        )
        st.plotly_chart(
            px.histogram(churn, x="churn_probability", color="lifecycle_segment", nbins=20),
            use_container_width=True,
        )
        st.dataframe(
            churn.sort_values("churn_probability", ascending=False).head(50),
            use_container_width=True,
        )
    if not cohorts.empty:
        pivot = cohorts.pivot_table(
            index="cohort_month",
            columns="months_since_cohort",
            values="retention_rate",
            aggfunc="mean",
        )
        st.subheader("Cohort Retention")
        st.dataframe(pivot, use_container_width=True)
    if not funnel.empty:
        st.subheader("Growth Funnel Metrics")
        st.dataframe(funnel, use_container_width=True)
    if not growth_importance.empty:
        st.subheader("Growth Feature Drivers")
        importance_plot = growth_importance.sort_values("importance", ascending=True)
        st.plotly_chart(
            px.bar(
                importance_plot,
                x="importance",
                y="feature_name",
                color="importance_type",
                orientation="h",
                hover_data=["interpretation"],
                title="Repeat-Purchase Feature Importance",
            ),
            use_container_width=True,
        )
        st.dataframe(
            growth_importance.sort_values("importance", ascending=False),
            use_container_width=True,
        )

with experiment_tab:
    st.subheader("A/B Test Decision")
    if experiments.empty:
        st.info(
            "Run `python -m urban_commerce.cli evaluate-experiment` after "
            "loading marketing A/B data."
        )
    else:
        latest = experiments.sort_values("run_ts", ascending=False).iloc[0]
        c1, c2, c3 = st.columns(3)
        c1.metric("Decision", latest["decision"])
        c2.metric("Absolute Uplift", f"{latest['absolute_uplift']:.2%}")
        c3.metric("p-value", f"{latest['p_value']:.4f}")
        conversion_df = pd.DataFrame(
            [
                {
                    "variant": latest["control_variant"],
                    "users": latest["control_users"],
                    "conversions": latest["control_conversions"],
                    "conversion_rate": latest["control_rate"],
                },
                {
                    "variant": latest["treatment_variant"],
                    "users": latest["treatment_users"],
                    "conversions": latest["treatment_conversions"],
                    "conversion_rate": latest["treatment_rate"],
                },
            ]
        )
        st.plotly_chart(
            px.bar(
                conversion_df,
                x="variant",
                y="conversion_rate",
                text="conversions",
                hover_data=["users", "conversions"],
                title="Conversion Rate by Variant",
            ).update_yaxes(tickformat=".0%"),
            use_container_width=True,
        )
        ci_figure = go.Figure()
        ci_figure.add_trace(
            go.Scatter(
                x=[latest["ci_lower"], latest["absolute_uplift"], latest["ci_upper"]],
                y=["Absolute uplift"] * 3,
                mode="lines+markers",
                marker={"size": [8, 12, 8]},
                line={"width": 4},
                name="95% CI",
            )
        )
        ci_figure.add_vline(x=0, line_dash="dash", line_color="gray")
        ci_figure.update_layout(
            title="Absolute Uplift with 95% Confidence Interval",
            xaxis_tickformat=".0%",
            yaxis_title=None,
            showlegend=False,
        )
        st.plotly_chart(ci_figure, use_container_width=True)
        st.caption(
            "Decision rule: ship only when positive uplift is statistically significant; "
            "do not ship only when negative uplift is statistically significant; otherwise "
            "the result remains inconclusive."
        )
        st.dataframe(experiments.sort_values("run_ts", ascending=False), use_container_width=True)

with location_tab:
    st.subheader("Bangkok Neighborhood Opportunity")
    if locations.empty:
        st.info(
            "Run `python -m urban_commerce.cli score-locations` after loading Inside Airbnb data."
        )
    else:
        st.plotly_chart(
            px.bar(
                locations.sort_values("rank"),
                x="neighbourhood",
                y="opportunity_score",
                color="poi_score",
                title="Top Neighborhood Scores",
            ),
            use_container_width=True,
        )
        component_columns = ["demand_score", "price_score", "poi_score"]
        component_df = locations.sort_values("rank")[["neighbourhood", *component_columns]].melt(
            id_vars="neighbourhood",
            value_vars=component_columns,
            var_name="score_component",
            value_name="score",
        )
        st.plotly_chart(
            px.bar(
                component_df,
                x="neighbourhood",
                y="score",
                color="score_component",
                barmode="group",
                title="Location Score Components",
            ),
            use_container_width=True,
        )
        map_df = locations.rename(columns={"avg_latitude": "lat", "avg_longitude": "lon"}).dropna(
            subset=["lat", "lon"]
        )
        if not map_df.empty:
            st.map(map_df[["lat", "lon", "opportunity_score"]])
        st.caption(
            "Airbnb listings are used as a short-term rental demand proxy, not a complete "
            "Bangkok real-estate market view. Production scoring should add official "
            "transactions, zoning, transport, and demographic data."
        )
        st.dataframe(locations.sort_values("rank"), use_container_width=True)

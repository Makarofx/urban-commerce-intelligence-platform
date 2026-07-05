-- Reproducible business metric queries for the Urban Commerce Intelligence Platform.
-- Each query is named with `-- name: ...` so the report generator can execute
-- the same SQL pack that a reviewer can inspect manually.

-- name: executive_overview
select
    (select count(*) from model_forecast_output) as forecast_rows,
    (select avg(forecast_demand) from model_forecast_output) as avg_forecast_demand,
    (select sum(cast(stockout_risk_flag as integer)) from model_forecast_output) as stockout_risk_rows,
    (select count(*) from model_churn_scores) as scored_customers,
    (select avg(churn_probability) from model_churn_scores) as avg_churn_probability,
    (select count(*) from experiment_results) as experiment_runs,
    (select count(*) from model_location_scores) as ranked_locations;

-- name: forecast_accuracy_latest
with ranked_metrics as (
    select
        run_ts,
        model_name,
        metric_name,
        metric_value,
        row_number() over (
            partition by model_name, metric_name
            order by run_ts desc
        ) as metric_rank
    from model_monitoring_metrics
    where module = 'forecasting'
      and metric_name in ('mape', 'mae', 'rmse', 'bias')
)
select
    model_name,
    max(case when metric_name = 'mape' then metric_value end) as mape,
    max(case when metric_name = 'mae' then metric_value end) as mae,
    max(case when metric_name = 'rmse' then metric_value end) as rmse,
    max(case when metric_name = 'bias' then metric_value end) as bias
from ranked_metrics
where metric_rank = 1
group by model_name
order by mape nulls last, rmse nulls last;

-- name: inventory_risk_top_items
select
    item_id,
    store_id,
    forecast_date,
    model_name,
    forecast_demand,
    safety_stock,
    reorder_point,
    stockout_risk_flag
from model_forecast_output
order by stockout_risk_flag desc, reorder_point desc, forecast_date
limit 20;

-- name: growth_lifecycle_segments
select
    lifecycle_segment,
    count(*) as customers,
    avg(repeat_purchase_probability) as avg_repeat_purchase_probability,
    avg(churn_probability) as avg_churn_probability
from model_churn_scores
group by lifecycle_segment
order by avg_churn_probability desc, customers desc;

-- name: growth_funnel_metrics
select
    metric_name,
    metric_value,
    metric_unit,
    details
from growth_funnel_metrics
order by metric_name;

-- name: cohort_retention_summary
select
    cohort_month,
    months_since_cohort,
    cohort_customers,
    active_customers,
    retention_rate
from growth_cohort_retention
order by cohort_month, months_since_cohort;

-- name: experiment_decision_latest
select
    experiment_id,
    control_variant,
    treatment_variant,
    control_rate,
    treatment_rate,
    absolute_uplift,
    relative_uplift,
    ci_lower,
    ci_upper,
    p_value,
    decision
from experiment_results
order by run_ts desc
limit 1;

-- name: location_top_opportunities
select
    rank,
    neighbourhood,
    opportunity_score,
    demand_score,
    price_score,
    poi_score,
    median_price,
    listing_count
from model_location_scores
order by rank
limit 15;

-- name: monitoring_latest_modules
select
    module,
    count(*) as metric_rows,
    max(run_ts) as latest_run_ts
from model_monitoring_metrics
group by module
order by module;

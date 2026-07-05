-- Urban Commerce Intelligence Platform curated table contract.
-- The ingestion code creates tables from pandas frames so exact physical types are inferred by DuckDB.
-- This file documents the analytical contract expected by models, API, and dashboards.

-- Dimensions:
-- dim_date(date, year, month, day, day_of_week, week_of_year, is_weekend)
-- dim_product(product_id, product_name, category, subcategory, source_system)
-- dim_customer(customer_id, source_customer_id, city, state, source_system)
-- dim_location(location_id, location_name, city, state, country, latitude, longitude, source_system)
-- dim_store_or_merchant(merchant_id, merchant_name, merchant_type, city, state, source_system)

-- Facts:
-- fact_orders(order_id, customer_id, source_customer_id, order_status, order_ts, order_date, city, state, source_system)
-- fact_order_items(order_id, order_item_id, product_id, merchant_id, price, freight_value, source_system)
-- fact_daily_demand(date, series_id, item_id, store_id, demand, sell_price, event_name, event_type, source_system)
-- fact_user_events(event_id, customer_id, event_name, event_ts, event_date, source_system)
-- fact_experiments(experiment_id, user_id, variant, converted, total_ads, most_ads_day, most_ads_hour, source_system)
-- fact_property_listings(listing_id, listing_name, neighbourhood, latitude, longitude, room_type, price, minimum_nights, availability_365, number_of_reviews, reviews_per_month, source_system)
-- fact_poi_features(neighbourhood, poi_count_total, food_count, retail_count, transit_count, park_count, source_system)

-- Model outputs:
-- model_forecast_output(run_ts, forecast_date, series_id, item_id, store_id, model_name, forecast_demand, forecast_lower, forecast_upper, safety_stock, reorder_point, stockout_risk_flag)
-- model_churn_scores(run_ts, customer_id, repeat_purchase_probability, churn_probability, lifecycle_segment, model_name)
-- model_growth_feature_importance(run_ts, module, model_name, feature_name, importance, importance_type, interpretation)
-- experiment_results(run_ts, experiment_id, control_variant, treatment_variant, control_users, treatment_users, control_conversions, treatment_conversions, control_rate, treatment_rate, absolute_uplift, relative_uplift, ci_lower, ci_upper, p_value, decision)
-- model_location_scores(run_ts, neighbourhood, opportunity_score, demand_score, price_score, poi_score, median_price, listing_count, avg_latitude, avg_longitude, rank, model_name)
-- model_monitoring_metrics(run_ts, module, model_name, metric_name, metric_value, metric_unit, details)

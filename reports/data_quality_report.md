# Data Quality Report

Generated at: `2026-07-05T06:35:25+00:00`

Raw root: `D:\RATTANUNT\Project\Urban Commerce Intelligence Platform\data\raw`
DuckDB path: `D:\RATTANUNT\Project\Urban Commerce Intelligence Platform\data\processed\urban_commerce.duckdb`

## Dataset Validation

| Dataset | Status | Rows | Detail |
|---|---:|---:|---|
| m5 | loaded | 970500 | Loaded sales_train_evaluation.csv. |
| olist | loaded | 99441 | Loaded Olist marketplace tables. |
| marketing_ab | loaded | 588101 | Loaded marketing_AB.csv. |
| inside_airbnb_bangkok | loaded | 17396 | Loaded Bangkok listing data. |
| osm | loaded | 50 | Loaded poi_features.csv. |

Datasets with `skipped` status were not found in `data/raw/` and were not loaded.
Datasets with `loaded` status passed required-column validation.

## Curated Warehouse Table Health

| Table | Rows | Columns | Missing Cells | Missing Value Rate |
|---|---:|---:|---:|---:|
| dim_date | 2575 | 7 | 0 | 0.0000 |
| dim_product | 33451 | 5 | 33561 | 0.2007 |
| dim_customer | 99441 | 5 | 0 | 0.0000 |
| dim_location | 4360 | 8 | 8620 | 0.2471 |
| dim_store_or_merchant | 3096 | 6 | 1 | 0.0001 |
| fact_orders | 99441 | 9 | 0 | 0.0000 |
| fact_order_items | 112650 | 7 | 0 | 0.0000 |
| fact_daily_demand | 970500 | 9 | 1962984 | 0.2247 |
| fact_user_events | 99441 | 6 | 0 | 0.0000 |
| fact_experiments | 588101 | 8 | 0 | 0.0000 |
| fact_property_listings | 17396 | 12 | 8 | 0.0000 |
| fact_poi_features | 50 | 7 | 0 | 0.0000 |

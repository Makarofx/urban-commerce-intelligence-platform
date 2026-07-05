# Business Summary Report

Generated at: `2026-07-05T06:35:49+00:00`

This report is generated from the current DuckDB outputs. If the database was built from fixture data, treat the numbers as workflow evidence; rerun after placing real raw datasets for portfolio-ready findings.

## Executive Highlights

- exponential_smoothing selected by lowest validation MAPE (105.3%). 560 forecast rows are available.
- 0 forecast rows are flagged for stockout risk.
- 87,008 customers scored; average churn probability is 97.6%.
- Experiment decision is ship with absolute uplift 0.8% and p-value 0.0000.
- Top Bangkok opportunity is Khlong Toei (score 0.710).

## Data Readiness

Ready datasets: 5 of 5.

| Dataset | Status | Folder | Detail |
| --- | --- | --- | --- |
| m5 | ready | data/raw/m5 | all required files found |
| olist | ready | data/raw/olist | all required files found |
| marketing_ab | ready | data/raw/marketing_ab | all required files found |
| inside_airbnb_bangkok | ready | data/raw/inside_airbnb_bangkok | all required files found |
| osm | ready | data/raw/osm | all required files found |

## Demand Forecasting

| Model | MAPE | MAE | RMSE | Bias |
| --- | --- | --- | --- | --- |
| exponential_smoothing | 105.3% | 5.59 | 7.90 | -4.1% |
| seasonal_naive | 149.8% | 7.70 | 11.05 | 5.0% |
| xgboost | 124.8% | 5.85 | 7.83 | 9.4% |

Model selection: the pipeline chooses the model with the lowest validation MAPE, then stores MAE, RMSE, and bias so stakeholders can inspect scale error and systematic over- or under-forecasting.

- Forecast horizon: 2016-05-23 to 2016-06-19.
- Forecast rows: 560.
- Average forecast demand: 6.94.
- Average safety stock: 11.70.
- Stockout-risk rows: 0.

| Item | Store | Date | Forecast | Safety Stock | ROP |
| --- | --- | --- | --- | --- | --- |
| HOBBIES_1_008 | CA_1 | 2016-05-28 | 22.09 | 20.05 | 42.14 |
| HOBBIES_1_008 | CA_1 | 2016-05-29 | 19.53 | 20.05 | 39.58 |
| HOBBIES_1_008 | CA_1 | 2016-05-27 | 19.45 | 20.05 | 39.50 |
| HOBBIES_1_008 | CA_1 | 2016-06-03 | 19.26 | 20.05 | 39.31 |
| HOBBIES_1_008 | CA_1 | 2016-06-04 | 19.23 | 20.05 | 39.29 |

## User Growth

- Customers scored: 87,008.
- Average repeat-purchase probability: 2.4%.
- Average churn probability: 97.6%.
- High-churn customers: 86,139.
- Model: random_forest_repeat_purchase.
- Validation signal: repeat_purchase_auc_or_base_rate = 0.6165.

| Lifecycle Segment | Customers | Avg Churn |
| --- | --- | --- |
| at_risk | 47,837 | 98.2% |
| needs_nurture | 27,806 | 97.5% |
| new_customer | 10,711 | 95.7% |
| repeat_active | 654 | 91.8% |

Growth feature drivers:

| Feature | Importance | Type | Interpretation |
| --- | --- | --- | --- |
| recency_days | 0.411 | model_feature_importance | Random forest impurity-based feature importance on RFM/lifecycle inputs. |
| monetary_value | 0.275 | model_feature_importance | Random forest impurity-based feature importance on RFM/lifecycle inputs. |
| avg_order_value | 0.268 | model_feature_importance | Random forest impurity-based feature importance on RFM/lifecycle inputs. |
| tenure_days | 0.029 | model_feature_importance | Random forest impurity-based feature importance on RFM/lifecycle inputs. |
| order_count | 0.017 | model_feature_importance | Random forest impurity-based feature importance on RFM/lifecycle inputs. |

| Funnel Metric | Value | Unit | Definition |
| --- | --- | --- | --- |
| average_order_value | 137.7541 | currency | Mean item revenue per order. |
| delivered_order_rate | 0.9702 | ratio | Share of orders marked delivered. |
| orders | 99,441.0000 | orders | Unique order count. |
| repeat_customer_rate | 0.0312 | ratio | Share of customers with more than one order. |
| unique_customers | 96,096.0000 | customers | Customers with at least one order. |

## Experimentation

Decision: **ship**

| Metric | Value |
| --- | --- |
| Control variant | psa |
| Treatment variant | ad |
| Control users | 23,524 |
| Treatment users | 564,577 |
| Control conversion | 1.8% |
| Treatment conversion | 2.6% |
| Absolute uplift | 0.8% |
| Relative uplift | 43.1% |
| 95% CI | 0.6% to 0.9% |
| p-value | 0.0000 |

Business interpretation: `ship` requires positive statistically significant uplift, `do not ship` requires negative statistically significant uplift, and all other outcomes remain inconclusive. Small samples should be treated as directional evidence, not a launch mandate.

## Location Intelligence

| Rank | Neighbourhood | Opportunity | Demand | Price | POI | Median Price | Listings |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Khlong Toei | 0.710 | 0.980 | 0.404 | 0.500 | 1,600.00 | 2,320 |
| 2 | Vadhana | 0.692 | 0.861 | 0.489 | 0.500 | 1,800.00 | 2,515 |
| 3 | Bang Rak | 0.542 | 0.654 | 0.489 | 0.500 | 1,800.00 | 844 |
| 4 | Parthum Wan | 0.526 | 0.585 | 0.588 | 0.500 | 2,033.50 | 502 |
| 5 | Ratchathewi | 0.515 | 0.630 | 0.358 | 0.500 | 1,493.00 | 1,225 |

Limitation: Airbnb listings are a proxy for neighborhood demand and short-term rental activity, not a complete view of Bangkok real-estate fundamentals. Production use would add official transactions, zoning, transport distance, and demographic data.

## Monitoring and Deployment

| Module | Metric Rows | Latest Run |
| --- | --- | --- |
| forecasting | 12 | 2026-07-05T06:35:26+00:00 |
| growth | 1 | 2026-07-05T06:35:36+00:00 |
| monitoring | 27 | 2026-07-05T06:35:43+00:00 |

Operational surfaces: DuckDB tables feed FastAPI endpoints, Streamlit pages, BI exports, and SQL-backed monitoring metrics for row counts, missing-value rates, freshness, forecast error, prediction volume, and feature drift.

## Interview Talking Points

- Project choice: one platform demonstrates forecasting, growth, experimentation, and location intelligence in a business setting rather than isolated notebooks.
- Data model: curated dim/fact/model tables keep ingestion, modeling, dashboards, and APIs on the same contract.
- Leakage control: forecasting uses lagged history; growth modeling uses a time-based holdout; experiments are evaluated from user-level assignment and conversion data.
- Deployment path: local FastAPI and Streamlit can move behind Docker Compose, then to a scheduled cloud job with persisted DuckDB/Postgres outputs.
- Monitoring path: freshness, missingness, forecast error, row volume, and feature drift are stored as queryable metrics instead of one-off notebook output.

## Next Steps

- Replace fixture outputs with full M5, Olist, marketing A/B, Inside Airbnb Bangkok, and OSM-derived features.
- Capture fresh dashboard screenshots after the real-data pipeline is complete.
- Add production scheduling, cloud deployment, and model registry tooling after the local portfolio workflow is stable.


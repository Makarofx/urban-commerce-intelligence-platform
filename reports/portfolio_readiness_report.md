# Portfolio Readiness Report

Generated at: `2026-07-05T07:59:37+00:00`

| Status | Count |
|---|---:|
| Passed | 67 |
| Warning | 0 |
| Missing | 0 |

| Category | Item | Status | Detail |
|---|---|---:|---|
| repo | README.md | passed | Present. |
| repo | IMPLEMENTATION_PLAN.md | passed | Present. |
| repo | pyproject.toml | passed | Present. |
| repo | .env.example | passed | Present. |
| repo | Dockerfile | passed | Present. |
| repo | docker-compose.yml | passed | Present. |
| repo | .dockerignore | passed | Present. |
| repo | .github/workflows/tests.yml | passed | Present. |
| repo | data/README.md | passed | Present. |
| repo | data/source_manifest.json | passed | Present. |
| repo | sql/schema.sql | passed | Present. |
| repo | sql/business_metrics.sql | passed | Present. |
| repo | notebooks/README.md | passed | Present. |
| repo | notebooks/01_portfolio_walkthrough.ipynb | passed | Present. |
| repo | scripts/finalize_portfolio.ps1 | passed | Present. |
| repo | reports/process_log.md | passed | Present. |
| repo | src/urban_commerce/cli.py | passed | Present. |
| repo | src/urban_commerce/api/main.py | passed | Present. |
| repo | streamlit_app/app.py | passed | Present. |
| repo | tests/test_full_pipeline_and_api.py | passed | Present. |
| docker_artifact | dockerfile_runtime | passed | Dockerfile defines the Python runtime, package install, and service ports. |
| docker_artifact | dockerfile_project_artifacts | passed | Dockerfile copies package code plus portfolio support artifacts. |
| docker_artifact | compose_api_service | passed | Compose API service has command, port, environment, and persistent mounts. |
| docker_artifact | compose_streamlit_service | passed | Compose Streamlit service has command, port, environment, and persistent mounts. |
| docker_artifact | compose_healthchecks | passed | Compose defines API and Streamlit health checks. |
| docker_artifact | dockerignore_large_local_artifacts | passed | Docker ignore excludes raw data, generated databases, model artifacts, and local envs. |
| raw_data | m5 | passed | Found required files under data/raw/m5. Source: https://www.kaggle.com/competitions/m5-forecasting-accuracy/data. |
| raw_data | olist | passed | Found required files under data/raw/olist. Source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce. |
| raw_data | marketing_ab | passed | Found required files under data/raw/marketing_ab. Source: https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing. |
| raw_data | inside_airbnb_bangkok | passed | Found required files under data/raw/inside_airbnb_bangkok. Source: https://insideairbnb.com/get-the-data/. |
| raw_data | osm | passed | Found required files under data/raw/osm. Source: https://wiki.openstreetmap.org/wiki/Overpass_API. |
| database | urban_commerce.duckdb | passed | Database found at data/processed/urban_commerce.duckdb. |
| database_table | dim_date | passed | 2575 rows. |
| database_table | dim_product | passed | 33451 rows. |
| database_table | dim_customer | passed | 99441 rows. |
| database_table | dim_location | passed | 4360 rows. |
| database_table | dim_store_or_merchant | passed | 3096 rows. |
| database_table | fact_orders | passed | 99441 rows. |
| database_table | fact_order_items | passed | 112650 rows. |
| database_table | fact_daily_demand | passed | 970500 rows. |
| database_table | fact_user_events | passed | 99441 rows. |
| database_table | fact_experiments | passed | 588101 rows. |
| database_table | fact_property_listings | passed | 17396 rows. |
| database_table | fact_poi_features | passed | 50 rows. |
| database_table | model_forecast_output | passed | 560 rows. |
| database_table | model_churn_scores | passed | 87008 rows. |
| database_table | model_growth_feature_importance | passed | 5 rows. |
| database_table | model_location_scores | passed | 25 rows. |
| database_table | model_monitoring_metrics | passed | 40 rows. |
| database_table | experiment_results | passed | 1 rows. |
| database_table | growth_cohort_retention | passed | 225 rows. |
| database_table | growth_funnel_metrics | passed | 5 rows. |
| model_artifact | forecast_model.joblib | passed | Artifact exists. |
| model_artifact | growth_model.joblib | passed | Artifact exists. |
| model_artifact | location_model.joblib | passed | Artifact exists. |
| bi_export | BI_EXPORT_MANIFEST.md | passed | Manifest exists. |
| bi_export | csv_files | passed | 19 CSV files found. |
| portfolio_polish | raw_data_download_checklist.md | passed | reports/raw_data_download_checklist.md exists. |
| portfolio_polish | data_quality_report.md | passed | reports/data_quality_report.md exists. |
| portfolio_polish | business_metrics_report.md | passed | reports/business_metrics_report.md exists. |
| portfolio_polish | business_summary.md | passed | reports/business_summary.md exists. |
| portfolio_polish | experiment_report.md | passed | reports/experiment_report.md exists. |
| portfolio_polish | dashboard_screenshots | passed | 1 screenshot files found. |
| runtime | http://127.0.0.1:8000/health | passed | HTTP 200. |
| runtime | http://127.0.0.1:8501/_stcore/health | passed | HTTP 200. |
| runtime | docker_compose | passed | Docker Compose is installed via `docker compose`: Docker Compose version v5.3.0. Docker daemon server version: 29.6.1. |
| definition_of_done | portfolio_complete | passed | All audited gates passed. |

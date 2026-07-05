# Urban Commerce Intelligence Platform Implementation Plan

This is the living implementation tracker for the portfolio project. It translates
`urban_commerce_intelligence_project_requirements.md` and the MVP implementation
plan into executable phases, acceptance evidence, and remaining completion gates.

## Current Status

The local MVP codebase is implemented, fixture-verified, rebuilt against the real
raw datasets placed under `data/raw/`, and Docker-verified. The readiness audit
now reports all gates passed. The only remaining data-quality improvement is
replacing the temporary OSM zero-count fallback with real Overpass POI features
when the API is available.

Latest local evidence to review:

- Readiness audit: `reports/portfolio_readiness_report.md`
- Business summary: `reports/business_summary.md`
- Data quality report: `reports/data_quality_report.md`
- Raw-data checklist: `reports/raw_data_download_checklist.md`
- Experiment report: `reports/experiment_report.md`
- Process log: `reports/process_log.md`
- Reviewer notebook: `notebooks/01_portfolio_walkthrough.ipynb`
- Dashboard screenshot: `dashboards/streamlit_executive_overview.png`

## Phase Tracker

| Phase | Status | Evidence | Remaining Work |
|---|---|---|---|
| Phase 0 - Project Foundation | Implemented | `pyproject.toml`, package under `src/urban_commerce/`, public CLI in `src/urban_commerce/cli.py`, tests, linting, CI, Docker files | Python 3.11 is the portfolio target; Python 3.12 remains locally verified compatibility |
| Phase 1 - Data Ingestion and DuckDB Warehouse | Implemented with real raw data | `build-warehouse`, `validate-raw-data`, `sql/schema.sql`, `reports/data_quality_report.md` | Replace the temporary OSM fallback cache with real Overpass POI features |
| Phase 2 - Demand Forecasting | Implemented | `src/urban_commerce/models/forecasting.py`, `model_forecast_output`, `model_monitoring_metrics`, forecast API fallback tests | Default portfolio runtime uses `--m5-item-limit 500`; increase the limit for deeper modeling when local runtime allows |
| Phase 3 - User Growth Analytics | Implemented with real raw data | `src/urban_commerce/models/growth.py`, `model_churn_scores`, `model_growth_feature_importance`, cohort and funnel tables | Optional model tuning and calibration |
| Phase 4 - A/B Test Evaluation | Implemented with real raw data | `src/urban_commerce/models/experiment.py`, `experiment_results`, `reports/experiment_report.md` | Optional sensitivity analysis |
| Phase 5 - Bangkok Location Intelligence | Implemented with Airbnb data and fallback OSM cache | `src/urban_commerce/models/location.py`, `fetch-osm-poi-features`, `model_location_scores`, Streamlit map | Generate or add real OSM POI cache when Overpass is available |
| Phase 6 - FastAPI and Streamlit | Implemented locally | `src/urban_commerce/api/main.py`, `streamlit_app/app.py`, API and dashboard tests, screenshot | Re-check runtime URLs during final local demo |
| Phase 7 - Monitoring, Documentation, and Portfolio Polish | Implemented and Docker-verified | monitoring tables, reports, README, reviewer notebook, GitHub Actions, Docker files, readiness audit | Optional publication polish only |

## Public Commands

Core MVP commands:

```powershell
python -m urban_commerce.cli validate-raw-data
python -m urban_commerce.cli build-warehouse
python -m urban_commerce.cli train-forecast
python -m urban_commerce.cli train-growth
python -m urban_commerce.cli evaluate-experiment
python -m urban_commerce.cli score-locations
python -m urban_commerce.cli run-monitoring
```

Portfolio workflow commands:

```powershell
python -m urban_commerce.cli run-pipeline --m5-item-limit 500 --forecast-horizon 28 --max-series 20
python -m urban_commerce.cli export-bi-tables
python -m urban_commerce.cli write-data-checklist
python -m urban_commerce.cli write-business-report
python -m urban_commerce.cli write-business-metrics
python -m urban_commerce.cli audit-readiness
```

Final portfolio verification command:

```powershell
.\scripts\finalize_portfolio.ps1 -CheckRuntimeUrls -CheckDockerRuntime
```

Fixture-backed demo command:

```powershell
python -m urban_commerce.cli run-demo
```

Runtime commands:

```powershell
uvicorn urban_commerce.api.main:app --reload
streamlit run streamlit_app/app.py
```

## Data Readiness Checklist

Place these files manually before the final full-data run:

| Dataset | Folder | Required Files |
|---|---|---|
| M5 Forecasting Accuracy | `data/raw/m5/` | `sales_train_evaluation.csv` or `sales_train_validation.csv`, plus `calendar.csv` and `sell_prices.csv` |
| Olist Brazilian E-Commerce | `data/raw/olist/` | `olist_orders_dataset.csv`, `olist_customers_dataset.csv`, `olist_order_items_dataset.csv` |
| Marketing A/B Testing | `data/raw/marketing_ab/` | Any CSV with user, variant, and conversion columns |
| Inside Airbnb Bangkok | `data/raw/inside_airbnb_bangkok/` | `listings.csv` or `listings.csv.gz` |
| OpenStreetMap POI Features | `data/raw/osm/` | `poi_features.csv`, or generate it with `fetch-osm-poi-features` after Airbnb listings are present |

Run this immediately after adding data:

```powershell
python -m urban_commerce.cli validate-raw-data
```

## Acceptance Evidence

The project should be considered locally verified when:

- `python -m ruff check .` passes.
- `pytest` passes.
- GitHub Actions workflow runs lint and tests.
- `python -m urban_commerce.cli run-pipeline` completes against real raw data.
- `.\scripts\finalize_portfolio.ps1 -CheckRuntimeUrls -CheckDockerRuntime` completes after real raw data, local API/Streamlit, and Docker are available.
- `python -m urban_commerce.cli write-business-metrics` reproduces headline metrics from `sql/business_metrics.sql`.
- `reports/portfolio_readiness_report.md` shows no missing items.
- `GET /health` returns HTTP 200 from the FastAPI app.
- Streamlit opens and reads the DuckDB model outputs.
- `python -m urban_commerce.cli audit-readiness --check-docker-runtime` passes after Docker is available.
- Docker Compose starts API and dashboard services after Docker is available.

## Final Portfolio Checklist

Before publishing or using the project in interviews:

- Keep the Docker Compose services running for demo review, or restart them with `docker compose up --build -d`.
- Replace the temporary zero-count OSM cache with real POI features when Overpass is available.
- Confirm README results, limitations, interview talking points, and resume bullets match the generated reports.

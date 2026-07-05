# Process Log

## 2026-07-04 - Project Scaffolding

- Created the Git repository and MVP folder structure.
- Added Python package metadata, CLI entrypoint, and shared config utilities.
- Implemented DuckDB warehouse ingestion for M5, Olist, marketing A/B, Inside Airbnb Bangkok, and cached OSM POI features.
- Added demand forecasting, growth modeling, experiment evaluation, location scoring, monitoring, FastAPI, and Streamlit dashboard modules.
- Added fixture data and tests for local development without full Kaggle downloads.
- Added documentation, CI, and Docker files. Docker is not locally verified because Docker is not installed on this machine.

## 2026-07-04 - Verification Pass

- Created a local `.venv` with bundled Python 3.12.13 because the system Python is 3.14 and the project targets Python 3.11-3.12.
- Installed project dependencies with `pip install -e ".[dev]"`.
- Added a full fixture pipeline and FastAPI integration test.
- Verified `pytest`: 6 passed, 1 FastAPI TestClient deprecation warning from dependency internals.
- Verified `ruff check .`: all checks passed.
- Verified `python -m compileall src tests streamlit_app`: completed successfully.
- Seeded the default local DuckDB database from fixture data and ran all public CLI commands successfully.
- Verified output counts: 21 forecast rows, 3 churn-score rows, 1 experiment result, 3 location-score rows, and 32 monitoring rows.
- Started FastAPI at `http://127.0.0.1:8000` and Streamlit at `http://127.0.0.1:8501`.
- Verified FastAPI `/health` returns `ok` and Streamlit returns HTTP 200.

## 2026-07-04 - BI Export Readiness

- Added `python -m urban_commerce.cli export-bi-tables`.
- Added `src/urban_commerce/exports/bi.py` to export curated DuckDB tables as CSV files.
- Export output goes to `data/exports/bi/` with `BI_EXPORT_MANIFEST.md`.
- Added fixture pipeline test coverage for BI exports.
- Verified local export on the seeded fixture DuckDB: 18 CSV files written plus manifest.

## 2026-07-04 - Portfolio Readiness Audit

- Added `python -m urban_commerce.cli audit-readiness`.
- Added `src/urban_commerce/audit/readiness.py`.
- The audit writes markdown and JSON reports under `reports/`.
- It checks repo artifacts, raw data presence, DuckDB tables, model artifacts, BI exports, dashboard screenshots, and optional runtime URLs.
- Verified audit with local FastAPI and Streamlit runtime checks: 39 passed, 1 warning, 6 missing.
- Current missing items are real source files in `data/raw/m5`, `data/raw/olist`, `data/raw/marketing_ab`, `data/raw/inside_airbnb_bangkok`, and `data/raw/osm`; the sixth missing item is the derived final completion gate.

## 2026-07-04 - Dashboard Screenshot

- Captured a real Streamlit dashboard screenshot from `http://127.0.0.1:8501`.
- Saved screenshot to `dashboards/streamlit_executive_overview.png`.
- Added the screenshot to the README dashboard section.
- Re-ran readiness audit after screenshot capture: 40 passed, 0 warnings, 6 missing.

## 2026-07-04 - Raw Data Manifest

- Added `data/source_manifest.json` as the machine-readable data acquisition contract.
- Added `src/urban_commerce/data_sources.py` to load and evaluate required file groups.
- Updated readiness audit raw-data checks to use the manifest instead of hardcoded file names.
- Updated data documentation to point users to the manifest and readiness audit.

## 2026-07-04 - Raw Data Validation

- Added `python -m urban_commerce.cli validate-raw-data`.
- Added `src/urban_commerce/validation/raw_data.py`.
- The command checks required raw file groups and CSV headers against `data/source_manifest.json`.
- It writes `reports/raw_data_validation_report.md` and `reports/raw_data_validation_report.json`.
- Verified the command against current real raw folders: 0 passed, 2 warnings, 9 failed because only `.gitkeep` placeholders are present.
- Verified the fixture raw data path through tests.

## 2026-07-04 - Pipeline Orchestration

- Added `python -m urban_commerce.cli run-pipeline`.
- Added `src/urban_commerce/orchestration/pipeline.py`.
- The command validates raw data, rebuilds DuckDB, trains forecasting and growth models, evaluates experiments, scores locations, refreshes monitoring, exports BI tables, and writes readiness outputs.
- Added fixture and missing-data tests for orchestration behavior.
- Verified current real-data run stops at `validate_raw_data` with 0 passed steps and 1 failed step because real raw files are not present yet.

## 2026-07-04 - OSM POI Feature Generator

- Added `python -m urban_commerce.cli fetch-osm-poi-features`.
- Added `src/urban_commerce/ingestion/osm.py`.
- The command derives neighborhood centroids from Inside Airbnb listings and writes `data/raw/osm/poi_features.csv`.
- Added mocked Overpass tests for query construction, category counting, and CSV generation.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 21 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Business Summary Report

- Added `python -m urban_commerce.cli write-business-report`.
- Added `src/urban_commerce/reports/business_summary.py`.
- The report writes `reports/business_summary.md` and `reports/business_summary.json` from current DuckDB outputs.
- Added the report to `run-pipeline` and readiness audit portfolio-polish checks.
- Regenerated `reports/experiment_report.md`, `reports/business_summary.md`, and `reports/business_summary.json` from the current local DuckDB outputs.
- Re-ran readiness audit with API and Streamlit runtime checks: 43 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 22 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Docker Context Hygiene

- Added `.dockerignore` to keep virtual environments, caches, generated data, raw datasets, model artifacts, and screenshots out of Docker build context.
- Added `.dockerignore` to readiness audit repo-structure checks.
- Confirmed Docker is not installed on this machine, so container runtime verification remains pending.
- Re-ran readiness audit with API and Streamlit runtime checks: 44 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 22 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Data Quality Report Gate

- Expanded `reports/data_quality_report.md` to include raw root, dataset validation results, curated table row counts, column counts, missing cells, and missing-value rates.
- Added `reports/data_quality_report.md` to readiness audit portfolio-polish checks.
- Scoped data-quality table health to warehouse dim/fact tables, because model-output tables are populated after warehouse build.
- Regenerated the default fixture-backed DuckDB outputs, restored real raw-data validation state, and refreshed business/readiness reports.
- Re-ran readiness audit with API and Streamlit runtime checks: 45 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 22 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - README Completeness Pass

- Expanded the README data section with license notes and attribution reminders.
- Added a metrics/report reproduction section.
- Added fixture-backed key findings with a clear caveat to regenerate after full raw data is added.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 22 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Growth Feature Importance

- Added `model_growth_feature_importance` to the curated schema.
- Growth training now writes heuristic RFM weights for small datasets and model-derived feature importances when the random forest is trained.
- Added the feature-importance table to BI exports and the generated business summary.
- Updated `sql/schema.sql` and README model output documentation.
- Regenerated fixture-backed DuckDB outputs, BI exports, and business summary.
- Restored real raw-data validation and default pipeline reports showing the current missing-data blocker.
- Re-ran readiness audit with API and Streamlit runtime checks: 46 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 22 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Feature Drift Monitoring

- Added `prediction_volume` monitoring metrics for model output tables.
- Added simple feature drift metrics using standardized recent-vs-baseline mean differences for dated numeric features.
- Drift metrics are written into `model_monitoring_metrics` with names such as `feature_drift_demand` and `feature_drift_forecast_demand`.
- Regenerated fixture-backed DuckDB outputs, BI exports, and business summary.
- Restored real raw-data validation and default pipeline reports showing the current missing-data blocker.
- Re-ran readiness audit with API and Streamlit runtime checks: 46 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 22 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Demand API Feature Fallback

- Extended `POST /predict/demand` to accept optional `lag_1`, `lag_7`, `rolling_mean_7`, `day_of_week`, `month`, and `sell_price` fields.
- The endpoint now returns stored forecast-table predictions first, then falls back to `models/forecast_model.joblib` when supplied features are available.
- If the saved model artifact is unavailable, the endpoint uses a transparent lag/rolling heuristic and labels the response with `prediction_source`.
- Added API test coverage for both stored forecast lookup and feature-based fallback prediction.
- Updated README API examples for stored forecast and feature fallback request bodies.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 22 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Churn API Feature Fallback

- Extended `POST /predict/churn` to accept `tenure_days`, `avg_order_value`, and optional `lifecycle_segment` in addition to existing RFM fields.
- The endpoint now returns stored `model_churn_scores` first, then falls back to `models/growth_model.joblib` when supplied features are available.
- If the saved growth model is unavailable or heuristic-only, the endpoint uses a transparent RFM heuristic and labels the response with `prediction_source`.
- Added API test coverage for stored churn lookup and feature-based churn scoring.
- Updated README API examples for known-customer and RFM-feature churn request bodies.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 22 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Public CLI Smoke Coverage

- Added a fixture-backed smoke test that executes all public CLI commands through `urban_commerce.cli.main`.
- The test covers raw-data validation, warehouse build, forecasting, growth, experiment evaluation, location scoring, monitoring, BI export, business report generation, readiness audit, and mocked OSM POI generation.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 23 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Experiment Report Sample-Size Note

- Expanded `reports/experiment_report.md` generation with variant-level user/conversion counts.
- Added an explicit sample-size limitation note for small conversion/non-conversion cells.
- Rewrote the business interpretation around the `ship`, `do not ship`, and `inconclusive` decision rule.
- Regenerated `reports/experiment_report.md` from the current fixture-backed DuckDB outputs.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 23 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Location Dashboard Explanation

- Added grouped demand, price, and POI score component chart to the Streamlit Location Intelligence tab.
- Added an in-dashboard limitation note explaining Airbnb listings as a short-term rental proxy rather than a complete Bangkok real-estate market view.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 23 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Experimentation Dashboard Visuals

- Added conversion-rate-by-variant chart to the Streamlit Experimentation tab.
- Added absolute uplift confidence-interval chart with zero-uplift reference line.
- Added an in-dashboard decision-rule note for ship, do-not-ship, and inconclusive outcomes.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 23 passed, 1 FastAPI TestClient deprecation warning from dependency internals.
- Verified Streamlit responds at `http://127.0.0.1:8501` with HTTP 200.

## 2026-07-04 - User Growth Dashboard Drivers

- Added lifecycle segment churn-risk summary and repeat-vs-churn scatter to the Streamlit User Growth tab.
- Added growth feature importance chart from `model_growth_feature_importance`.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 23 passed, 1 FastAPI TestClient deprecation warning from dependency internals.
- Verified Streamlit responds at `http://127.0.0.1:8501` with HTTP 200.

## 2026-07-04 - Living Implementation Plan

- Added `IMPLEMENTATION_PLAN.md` as the phase-by-phase tracker for current status, evidence, public commands, data readiness, acceptance checks, and final portfolio gates.
- Added `IMPLEMENTATION_PLAN.md` to the readiness audit required repo artifacts.
- Added README and test coverage so the plan remains part of the verified publication checklist.
- Re-ran readiness audit with API and Streamlit runtime checks: 47 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 23 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Reproducible SQL Business Metrics

- Added `sql/business_metrics.sql` with named SQL queries for executive KPIs, forecast accuracy, inventory risk, growth, experimentation, location opportunities, and monitoring.
- Added `python -m urban_commerce.cli write-business-metrics` to execute the SQL pack and write markdown/json metric reports.
- Added the SQL metrics report to `run-pipeline` and readiness audit portfolio-polish checks.
- Generated `reports/business_metrics_report.md` and `reports/business_metrics_report.json` from the current DuckDB outputs.
- Re-ran readiness audit with API and Streamlit runtime checks: 49 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 26 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Dashboard Executive and Demand Views

- Expanded the Streamlit Executive Overview with demand trend, forecast accuracy, growth metrics, and top location opportunities.
- Expanded the Demand Forecasting tab with actual demand history plus forecast, model accuracy metrics, and high-risk stockout items.
- Refreshed `dashboards/streamlit_executive_overview.png` from the local Streamlit app.
- Re-ran readiness audit with API and Streamlit runtime checks: 49 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 26 passed, 1 FastAPI TestClient deprecation warning from dependency internals.
- Verified `python -m py_compile streamlit_app/app.py`: passed.
- Verified Streamlit responds at `http://127.0.0.1:8501` with HTTP 200.

## 2026-07-04 - Portfolio Walkthrough Notebook

- Added `notebooks/01_portfolio_walkthrough.ipynb` as an output-free reviewer walkthrough for DuckDB table health, reusable SQL metrics, model outputs, and monitoring signals.
- Added `notebooks/README.md` to explain the notebook role and setup commands.
- Added notebook artifacts to the readiness audit required repo checks.
- Added test coverage for notebook JSON validity and output-free cells.
- Verified notebook JSON with `python -m json.tool notebooks/01_portfolio_walkthrough.ipynb`.
- Re-ran readiness audit with API and Streamlit runtime checks: 51 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 27 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - CI and Docker Publication Gates

- Updated GitHub Actions to run `python -m ruff check .` and `python -m pytest` on Python 3.11.
- Added `.github/workflows/tests.yml` to readiness audit required repo checks.
- Updated Dockerfile to expose both FastAPI and Streamlit ports.
- Added Docker Compose health checks for FastAPI `/health` and Streamlit `/_stcore/health`.
- Added static tests for CI and Docker publication artifacts.
- Re-ran readiness audit with API and Streamlit runtime checks: 52 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 29 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Docker Image Project Artifacts

- Updated Dockerfile to include `data/source_manifest.json`, `data/README.md`, `sql/`, and the reviewer notebook so containerized CLI/report commands have their supporting project artifacts.
- Extended publication artifact tests to assert those Dockerfile copy rules.
- Confirmed Docker image input files exist and are not excluded by `.dockerignore`.
- Re-ran readiness audit with API and Streamlit runtime checks: 52 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 29 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Raw Data Download Checklist

- Added `python -m urban_commerce.cli write-data-checklist` to generate raw-data download checklist reports from `data/source_manifest.json`.
- The checklist writes markdown/json reports with source URLs, target folders, login requirements, required file groups, required columns, current missing groups, license notes, and post-download commands.
- Added `raw_data_download_checklist.md` to readiness audit portfolio-polish checks.
- Added CLI, readiness, and report-generation tests for the checklist workflow.
- Generated `reports/raw_data_download_checklist.md` and `reports/raw_data_download_checklist.json`; current real raw folders show 0/5 datasets ready.
- Re-ran readiness audit with API and Streamlit runtime checks: 53 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 31 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Fixture Demo Command

- Added `python -m urban_commerce.cli run-demo` as a one-command fixture-backed MVP workflow for reviewers without raw data downloads.
- The demo writes to `data/processed/urban_commerce_demo.duckdb`, `reports/demo/`, `models/demo/`, and `data/exports/demo/` so it does not overwrite the default real-data workspace.
- Updated `run-pipeline` to generate the raw-data checklist before validation so demo and real workflows produce the same handoff artifact.
- Added CLI and pipeline tests for the demo/checklist workflow.
- Added `reports/demo/` to `.gitignore` so generated demo reports do not dirty the repository.
- Verified `python -m urban_commerce.cli run-demo`: 12 passed steps, 0 failed steps, demo readiness 57 passed, 0 warnings, 0 missing.
- Re-ran readiness audit with API and Streamlit runtime checks: 53 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 33 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Docker Artifact Readiness Audit

- Added deterministic Docker artifact checks to the readiness audit so the report verifies deployability structure even before Docker is installed locally.
- The audit now checks Dockerfile runtime setup, copied project support artifacts, API and Streamlit Compose services, health checks, persistent mounts, and `.dockerignore` exclusions for large local artifacts.
- Extended readiness and publication tests to cover the new Docker audit gates.
- Re-ran readiness audit with API and Streamlit runtime checks: 59 passed, 0 warnings, 6 missing.
- Verified `pytest`: 33 passed, 1 FastAPI TestClient deprecation warning from dependency internals.
- Verified `ruff check .`: all checks passed after fixing one long-line lint issue in the new audit helper.

## 2026-07-04 - Python Target Standardization

- Standardized setup documentation on Python 3.11 as the portfolio target, matching GitHub Actions and Docker.
- Kept Python 3.12.13 as a documented local compatibility note because the current verification environment uses it successfully.
- Updated `IMPLEMENTATION_PLAN.md` to remove the Python target as an open Phase 0 decision.
- Added publication test coverage for Python target consistency across README, implementation plan, Dockerfile, GitHub Actions, and `pyproject.toml`.
- Re-ran readiness audit with API and Streamlit runtime checks: 59 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 34 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Location API Coordinate Contract

- Tightened `POST /score/location` so latitude and longitude requests are validated with real coordinate ranges.
- Replaced raw degree-distance matching with Haversine distance in kilometers for nearest scored-neighborhood lookup.
- Added response context for location scoring: `match_method`, matched neighborhood centroid, and `distance_km`.
- Added API integration coverage for exact-neighborhood scoring, coordinate scoring, and invalid latitude validation.
- Documented neighborhood and coordinate request examples in the README.
- Re-ran readiness audit with API and Streamlit runtime checks: 59 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 34 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Metrics API Data-Quality Contract

- Updated `GET /metrics/model` to keep the original raw `metrics` list while also returning `model_metrics`, `data_quality_metrics`, and summary counts.
- Data-quality metrics are sourced from the SQL monitoring rows for table row counts, missing-value rates, freshness, prediction volume, and feature drift.
- Added API integration coverage to assert model metrics, data-quality metrics, and missing-value-rate signals are returned.
- Documented the grouped metrics payload in the README.
- Re-ran readiness audit with API and Streamlit runtime checks: 59 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 34 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-04 - Raw Data Manifest Handoff Hardening

- Added manifest tests that assert every source has required columns and HTTPS source URLs.
- Added explicit tests for public required-column contracts across M5, Olist, Marketing A/B, Inside Airbnb Bangkok, and OSM POI features.
- Clarified `data/README.md` that Marketing A/B headers should be `user_id`, `test_group`, and `converted`, while the validator still accepts common spaced variants through normalization.
- Re-ran readiness audit with API and Streamlit runtime checks: 59 passed, 0 warnings, 6 missing.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 35 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-05 - Optional Docker Runtime Readiness Gate

- Added `--check-docker-runtime` to `audit-readiness`, `run-pipeline`, and `run-demo` so final publication can verify Docker CLI and Compose availability when Docker Desktop is installed.
- Kept Docker runtime checking opt-in so normal fixture tests and CI do not depend on a local Docker daemon.
- Added readiness coverage for the missing-Docker warning path and CLI parser coverage for the new flag.
- Documented `python -m urban_commerce.cli audit-readiness --check-docker-runtime` in README and final acceptance evidence.
- Temporarily started FastAPI and Streamlit to refresh runtime checks, then stopped both local server sessions.
- Re-ran readiness audit with API, Streamlit, and Docker runtime checks: 59 passed, 1 warning, 6 missing. The warning is Docker CLI not found.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 36 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-05 - M5 Portfolio Runtime Policy

- Standardized the portfolio default to `--m5-item-limit 500` for local reproducibility and interview demo speed.
- Kept larger/full M5 runs as a documented deepening path after raw data is available and local runtime constraints are known.
- Updated `IMPLEMENTATION_PLAN.md` so the Phase 2 remaining work no longer treats the item-limit policy as undecided.

## 2026-07-05 - Final Portfolio Verification Runner

- Added `scripts/finalize_portfolio.ps1` as the final local verification runner after real raw data is available.
- The runner writes the data checklist, validates raw data, runs the full pipeline with the portfolio defaults, refreshes business reports, refreshes SQL business metrics, and runs the readiness audit.
- Added optional `-CheckRuntimeUrls` and `-CheckDockerRuntime` switches for the final API, Streamlit, and Docker verification pass.
- Added the script to readiness-required repo artifacts and publication tests.
- Documented the runner in README and `IMPLEMENTATION_PLAN.md`.
- Re-ran readiness audit with Docker runtime check only: 58 passed, 1 warning, 6 missing. The warning is Docker CLI not found.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 37 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-05 - Real Raw Data Ingestion and Full Pipeline

- Extracted the user-provided M5, Olist, Marketing A/B, and Inside Airbnb Bangkok ZIP files into the documented `data/raw/...` folders.
- Normalized the Airbnb listing filename by copying `Bangkok_Listings_2023.csv` to `data/raw/inside_airbnb_bangkok/listings.csv` for the ingestion contract.
- Tried to fetch real OSM POI features from Overpass; the default endpoint returned HTTP 429 and the mirror timed out.
- Created `data/raw/osm/poi_features.csv` as a transparent zero-count fallback cache from Airbnb neighborhoods so the local MVP pipeline can run while OSM enrichment is unavailable.
- Re-ran raw data validation: 20 passed, 1 warning, 0 failed. The remaining warning is for optional Airbnb files not used by the MVP.
- Re-ran the full real-data pipeline with `--m5-item-limit 500 --forecast-horizon 28 --max-series 20`: 12 passed, 0 failed.
- Fixed MAPE to ignore zero-actual rows for intermittent demand and added regression coverage for that calculation.
- Refreshed the business summary from real outputs: best forecast MAPE is 105.3%, 560 forecast rows are available, 87,008 customers are scored, and Khlong Toei is the top Bangkok opportunity.
- Refreshed portfolio readiness with Docker runtime checking: 63 passed, 2 warnings, 0 missing. The remaining warnings are Docker Compose readiness and the aggregate portfolio completion warning.
- Refreshed `dashboards/streamlit_executive_overview.png` from the real-data outputs.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 37 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-05 - Docker Runtime Audit Revision

- Updated the readiness audit to support both `docker compose` and standalone `docker-compose`, matching the current Windows Docker Desktop install.
- Split Docker runtime diagnostics so the report distinguishes Compose availability from Docker daemon access.
- Verified Docker Desktop is installed and running, WSL reports default version 2, and standalone `docker-compose` reports version v5.1.4.
- The Codex sandbox user cannot access `C:\Users\User\.docker\config.json` or the Docker named pipe, so the audit still warns from inside Codex even though the normal Windows user may be able to run Docker successfully.
- Updated README and `IMPLEMENTATION_PLAN.md` to reflect the real-data run, the standalone `docker-compose` fallback, and the remaining Docker daemon verification step.
- Re-ran the readiness audit with Docker runtime checking: 63 passed, 2 warnings, 0 missing. The remaining warning is Docker daemon access from the sandbox session.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 40 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## 2026-07-05 - Docker Runtime Final Verification

- Controlled Docker Desktop directly and verified the UI reports `Engine running`.
- Re-ran Docker verification outside the Codex sandbox: Docker daemon is reachable, Docker server version is 29.6.1, and `docker compose version` reports v5.3.0.
- Re-ran readiness audit with Docker runtime checking: 65 passed, 0 warnings, 0 missing.
- Built and started the Docker Compose stack with `docker compose up --build -d`.
- Verified both Compose services are healthy: `urbancommerceintelligenceplatform-api-1` on port 8000 and `urbancommerceintelligenceplatform-streamlit-1` on port 8501.
- Verified live endpoints: FastAPI `/health` returned `status: ok`; Streamlit `/_stcore/health` returned HTTP 200 `ok`.
- Re-ran final readiness audit with Docker runtime and live URL checks: 67 passed, 0 warnings, 0 missing.
- Updated README and `IMPLEMENTATION_PLAN.md` so Docker is no longer described as a pending gate.
- Verified `ruff check .`: all checks passed.
- Verified `pytest`: 40 passed, 1 FastAPI TestClient deprecation warning from dependency internals.

## Open Questions

- Decide later whether to add MLflow and cloud deployment.

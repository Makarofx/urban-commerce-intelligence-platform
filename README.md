# Urban Commerce Intelligence Platform

End-to-end business ML portfolio platform for demand forecasting, user growth analytics, A/B test evaluation, and Bangkok location intelligence.

## Business Problem

Retail, marketplace, and property-tech teams need reusable analytics and ML outputs for planning, growth, experimentation, and expansion decisions. This project demonstrates a production-style workflow: raw data ingestion, SQL-modeled warehouse tables, model training, BI-ready outputs, API serving, monitoring, and a Streamlit dashboard.

Target company fit:

| Company | Proof in this project |
|---|---|
| SCG | End-to-end ML pipeline, evaluation, deployment-ready API, monitoring, stakeholder reports |
| CP Axtra | Demand forecasting, MAPE/MAE/RMSE, inventory-style recommendations, BI outputs |
| LINE MAN Wongnai | Cohort retention, funnel metrics, churn/repeat prediction, A/B test evaluation |
| AP Thailand | Bangkok listing intelligence, POI enrichment, location scoring, map dashboard |

## Architecture

```mermaid
flowchart LR
    raw["Manual Raw Data\nKaggle, Inside Airbnb, OSM cache"] --> ingest["Python Ingestion\nColumn validation + cleaning"]
    ingest --> duckdb["DuckDB Warehouse\nCurated dim/fact/model tables"]
    duckdb --> forecast["Demand Forecasting\nNaive + statsmodels + XGBoost"]
    duckdb --> growth["User Growth\nCohorts + RFM + churn/repeat model"]
    duckdb --> exp["A/B Evaluation\nUplift + CI + p-value"]
    duckdb --> loc["Location Intelligence\nBangkok opportunity score"]
    forecast --> outputs["Model Output Tables"]
    growth --> outputs
    exp --> outputs
    loc --> outputs
    outputs --> api["FastAPI"]
    outputs --> st["Streamlit Dashboard"]
    outputs --> monitor["Monitoring Metrics"]
```

## Repository Structure

```text
src/urban_commerce/      Python package
data/raw/                Manual raw-data folders, not committed
data/processed/          DuckDB database, not committed
models/                  Saved model artifacts, not committed
notebooks/               Reviewer walkthrough notebook
reports/                 Data quality and business reports
sql/                     Warehouse schema documentation
streamlit_app/           Streamlit dashboard
tests/                   Unit and fixture-based integration tests
```

The phase-by-phase build tracker lives in `IMPLEMENTATION_PLAN.md`.
The reviewer walkthrough notebook lives in `notebooks/01_portfolio_walkthrough.ipynb`.

## Data Sources and Licenses

Place downloaded files under these folders:

| Folder | Source | Purpose | License note |
|---|---|---|---|
| `data/raw/m5/` | Kaggle M5 Forecasting Accuracy | Demand forecasting | Use Kaggle competition terms |
| `data/raw/olist/` | Kaggle Olist Brazilian E-Commerce | User growth analytics | Use Kaggle dataset terms |
| `data/raw/marketing_ab/` | Kaggle Marketing A/B Testing | Experiment evaluation | Use Kaggle dataset terms |
| `data/raw/inside_airbnb_bangkok/` | Inside Airbnb Bangkok | Location intelligence | Inside Airbnb states CC BY 4.0 |
| `data/raw/osm/` | OpenStreetMap / Overpass POI features | POI enrichment | Include OpenStreetMap attribution |

Raw datasets are intentionally ignored by Git because of size and licensing constraints.

The full machine-readable data contract is in `data/source_manifest.json`. The readiness audit uses it to report exact missing file groups and source URLs.

## Setup

Use Python 3.11 for the portfolio environment. CI and Docker both target Python 3.11. The local verification environment also passed on Python 3.12.13, but Python 3.14 is intentionally not targeted yet because ML library support can lag behind new Python releases.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

If your machine only has Python 3.14, install Python 3.11 first, then rerun the setup commands.

## Run the MVP Pipeline

```powershell
python -m urban_commerce.cli validate-raw-data
python -m urban_commerce.cli run-pipeline
```

`run-pipeline` validates raw data, rebuilds DuckDB, trains models, evaluates the experiment, scores locations, refreshes monitoring, exports BI tables, and writes the readiness audit.

You can still run individual stages when debugging:

```powershell
python -m urban_commerce.cli build-warehouse
python -m urban_commerce.cli train-forecast
python -m urban_commerce.cli train-growth
python -m urban_commerce.cli evaluate-experiment
python -m urban_commerce.cli score-locations
python -m urban_commerce.cli run-monitoring
python -m urban_commerce.cli export-bi-tables
python -m urban_commerce.cli write-data-checklist
python -m urban_commerce.cli write-business-report
python -m urban_commerce.cli write-business-metrics
python -m urban_commerce.cli audit-readiness
```

For a small fixture smoke test:

```powershell
python -m urban_commerce.cli --raw-root tests/fixtures/raw --db-path data/processed/fixture.duckdb build-warehouse --m5-item-limit 3
```

For a full fixture-backed demo without downloading Kaggle or Airbnb data:

```powershell
python -m urban_commerce.cli run-demo
```

This writes demo outputs to `data/processed/urban_commerce_demo.duckdb`,
`reports/demo/`, `models/demo/`, and `data/exports/demo/` without overwriting the
default real-data workspace.

Validate raw files before rebuilding the warehouse:

```powershell
python -m urban_commerce.cli write-data-checklist
python -m urban_commerce.cli validate-raw-data
```

These write:

- `reports/raw_data_download_checklist.md`
- `reports/raw_data_download_checklist.json`
- `reports/raw_data_validation_report.md`
- `reports/raw_data_validation_report.json`

Generate OSM POI features after adding Inside Airbnb Bangkok listings:

```powershell
python -m urban_commerce.cli fetch-osm-poi-features --max-neighbourhoods 25
```

Run the full pipeline with smaller local settings:

```powershell
python -m urban_commerce.cli run-pipeline --m5-item-limit 500 --forecast-horizon 28 --max-series 20
```

## Run the API

```powershell
uvicorn urban_commerce.api.main:app --reload
```

Endpoints:

- `GET /health`
- `POST /predict/demand`
- `POST /predict/churn`
- `POST /score/location`
- `GET /metrics/model`

The metrics endpoint returns the raw metric list plus `model_metrics`,
`data_quality_metrics`, and a summary count block from `model_monitoring_metrics`.

Demand requests can use a stored forecast row:

```json
{"item_id": "FOODS_1_001", "store_id": "CA_1", "date": "2016-02-10"}
```

If no stored row exists, provide lag/rolling/price features for an artifact-backed fallback:

```json
{
  "item_id": "FOODS_1_001",
  "store_id": "CA_1",
  "date": "2016-03-01",
  "lag_1": 10,
  "lag_7": 12,
  "rolling_mean_7": 11,
  "sell_price": 4.5
}
```

Churn requests can use a known customer score:

```json
{"customer_id": "customer_123"}
```

Or provide RFM features for artifact-backed scoring:

```json
{
  "recency_days": 45,
  "tenure_days": 120,
  "order_count": 3,
  "monetary_value": 450,
  "avg_order_value": 150
}
```

Location scoring accepts either a known neighborhood:

```json
{"neighbourhood": "Sukhumvit"}
```

Or coordinates, which return the nearest scored neighborhood plus distance:

```json
{"latitude": 13.73, "longitude": 100.56}
```

## Run the Dashboard

```powershell
streamlit run streamlit_app/app.py
```

Dashboard pages:

- Executive Overview
- Demand Forecasting
- User Growth
- Experimentation
- Location Intelligence

Dashboard screenshot:

![Executive Overview](dashboards/streamlit_executive_overview.png)

## CI and Docker

GitHub Actions runs lint and tests on push and pull requests:

```powershell
python -m ruff check .
python -m pytest
```

After Docker is installed, run the local services with:

```powershell
docker compose up --build
```

If your Docker Desktop install exposes standalone Compose instead, use:

```powershell
docker-compose up --build
```

The Compose stack exposes FastAPI at `http://127.0.0.1:8000` and Streamlit at
`http://127.0.0.1:8501`, with service health checks for both containers.
The image also includes the source manifest, SQL metric pack, and reviewer notebook so
CLI validation and report commands have their supporting project artifacts available.

After Docker Desktop is installed, include Docker runtime verification in the readiness
audit:

```powershell
python -m urban_commerce.cli audit-readiness --check-docker-runtime
```

## Export BI-Ready Tables

```powershell
python -m urban_commerce.cli export-bi-tables
```

The command writes CSV files and a manifest under `data/exports/bi/`. These exports are intended for Power BI, Tableau, spreadsheet review, and dashboard mockups.

To export a specific subset:

```powershell
python -m urban_commerce.cli export-bi-tables --tables model_forecast_output model_churn_scores
```

## Generate Business Summary

```powershell
python -m urban_commerce.cli write-business-report
```

This writes `reports/business_summary.md` and `reports/business_summary.json` from the current DuckDB model outputs. Use it after running the model commands so the README, dashboard, and interview talking points stay aligned with actual results.

## Reproduce Business Metrics in SQL

```powershell
python -m urban_commerce.cli write-business-metrics
```

This executes the named SQL queries in `sql/business_metrics.sql` and writes:

- `reports/business_metrics_report.md`
- `reports/business_metrics_report.json`

Use this when you want to prove that headline metrics can be reproduced directly from DuckDB without relying on notebook-only logic.

## Notebook Walkthrough

Open `notebooks/01_portfolio_walkthrough.ipynb` for a compact, output-free tour of the
DuckDB tables, reusable SQL metrics, forecasting outputs, growth analytics,
experimentation decision, location scores, and monitoring signals.

## Reproduce Metrics and Reports

After raw files are in place, run:

```powershell
python -m urban_commerce.cli run-pipeline --m5-item-limit 500 --forecast-horizon 28 --max-series 20
python -m urban_commerce.cli write-business-report
python -m urban_commerce.cli audit-readiness
```

For the final portfolio pass, use the PowerShell runner:

```powershell
.\scripts\finalize_portfolio.ps1
```

When API, Streamlit, and Docker Desktop are available, include runtime checks:

```powershell
.\scripts\finalize_portfolio.ps1 -CheckRuntimeUrls -CheckDockerRuntime
```

Important generated reports:

- `reports/data_quality_report.md`
- `reports/business_metrics_report.md`
- `reports/experiment_report.md`
- `reports/business_summary.md`
- `reports/portfolio_readiness_report.md`

The current generated report outputs have been refreshed from the real raw datasets in this local workspace. Raw data, DuckDB files, exports, and model artifacts remain ignored by Git.

## Audit Portfolio Readiness

```powershell
python -m urban_commerce.cli audit-readiness
```

The audit writes:

- `reports/portfolio_readiness_report.md`
- `reports/portfolio_readiness_report.json`

When the local API and dashboard are running, include runtime checks:

```powershell
python -m urban_commerce.cli audit-readiness --api-url http://127.0.0.1:8000/health --dashboard-url http://127.0.0.1:8501
```

Use this report before publishing the portfolio repo. It checks source artifacts, real raw-data folders, DuckDB tables, model artifacts, BI exports, dashboard screenshots, and optional runtime health.

## Model Outputs

The pipeline writes BI/API-ready tables into DuckDB:

- `model_forecast_output`
- `model_churn_scores`
- `model_growth_feature_importance`
- `experiment_results`
- `model_location_scores`
- `model_monitoring_metrics`

The BI exporter also writes these and related dimension/fact tables as CSV files.

## Key Findings

Current real-data results from the local MVP run:

- Exponential smoothing is selected as the best demand model on the validation split, with 105.3% MAPE and 560 forecast rows stored in DuckDB.
- Forecast outputs include safety stock, reorder point, forecast bands, and stockout-risk flags.
- Growth scoring produced 87,008 customer scores, with average churn probability of 97.6% and RFM feature-importance explanations.
- The A/B test decision is `ship`, with 0.8% absolute uplift and p-value reported as 0.0000.
- Bangkok location scoring ranks Khlong Toei as the top opportunity in the current run.
- OSM POI features currently use a zero-count fallback cache because Overpass was rate-limited/timed out during local setup.

## Tests

```powershell
pytest
```

The tests use tiny fixture CSVs under `tests/fixtures/raw/` so the warehouse, experiment, location, monitoring, and CLI paths can be tested without full raw downloads.

## Limitations

- M5 loading defaults to an item limit for local MVP speed. Increase `--m5-item-limit` for deeper modeling.
- Airbnb listings are a proxy for neighborhood demand, not a complete real-estate market dataset.
- OSM features are cached as `data/raw/osm/poi_features.csv`. The optional Overpass command includes neighbourhood limits and request sleeps; use conservative settings.
- Docker runtime has been verified locally with Docker Desktop and Compose. The current Docker stack mounts local generated data and model artifacts for portfolio demo use.
- Cloud deployment, PySpark, Airflow/Prefect, and MLflow are intentionally out of MVP scope.

## Interview Talking Points

- The warehouse separates raw ingestion from curated analytics tables so SQL, APIs, dashboards, and models reuse the same data contract.
- Forecasting compares simple baselines against a lag-feature ML model and stores both metrics and inventory recommendations.
- Growth modeling uses a time-based holdout to reduce leakage when predicting repeat purchase and stores feature-importance explanations for business review.
- The A/B module turns variant-level conversions into a business decision with uplift, confidence interval, and p-value.
- Monitoring is SQL-backed, making model quality, data freshness, prediction volume, and simple feature drift queryable.

## Resume Bullets

- Built an end-to-end Python and SQL ML platform integrating retail, marketplace, experiment, and Bangkok location datasets for demand forecasting, growth analytics, and location intelligence.
- Developed demand forecasting outputs with baseline, statistical, and XGBoost-style models, evaluated with MAPE, MAE, RMSE, and bias.
- Designed cohort retention, funnel metrics, repeat-purchase/churn scoring, and A/B testing with uplift, confidence intervals, and statistical significance.
- Built Bangkok neighborhood opportunity scoring using listing behavior and cached OpenStreetMap POI features.
- Exposed model outputs through FastAPI, Streamlit, DuckDB tables, and SQL-backed monitoring metrics.

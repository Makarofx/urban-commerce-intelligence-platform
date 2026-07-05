# Urban Commerce Intelligence Platform - Project Requirements Prompt

## Purpose

Build one portfolio project that closes the resume gaps for these target companies, in priority order:

1. SCG - Data Scientist, Data Analytics & AI Engineering
2. CP Axtra - Senior Data Scientist / Data Scientist
3. LINE MAN Wongnai - Junior/Senior Data Scientist, User Growth
4. AP Thailand - Data Scientist

The project must prove that I can build an end-to-end business machine learning system, not only a notebook. It should include data ingestion, SQL modeling, forecasting, user growth analytics, A/B testing, location intelligence, dashboards, model evaluation, deployment, and monitoring.

## Project Name

Urban Commerce Intelligence Platform

## One-Line Resume Positioning

Built an end-to-end Python and SQL business ML platform for demand forecasting, user growth analytics, A/B test evaluation, and location intelligence, with automated ETL, model evaluation, Dockerized deployment, monitoring, and BI-ready outputs.

## Business Scenario

Assume a retail, marketplace, or property-tech company wants to:

- Forecast product/location demand for planning and inventory.
- Understand user growth, repeat purchase, churn, and funnel conversion.
- Evaluate marketing or product experiments with A/B testing.
- Score locations or neighborhoods for expansion, pricing, and opportunity.
- Deploy model outputs into reusable tables, APIs, and dashboards.

The project should be realistic enough to discuss in interviews for SCG, CP Axtra, LINE MAN Wongnai, and AP Thailand.

## Target Company Fit

### SCG

Required proof:

- Predictive ML models for business problems.
- Data preparation and analytics-ready datasets.
- Model evaluation, deployment, and monitoring.
- Clear business impact and stakeholder-facing explanation.

Project modules that answer SCG:

- End-to-end ML pipeline.
- Feature engineering and model comparison.
- FastAPI endpoint for predictions.
- Model monitoring table and dashboard.
- Business summary report with recommended actions.

### CP Axtra

Required proof:

- Demand forecasting.
- Python, SQL, Power BI or Tableau.
- MAPE, MAE, RMSE model evaluation.
- Production forecast outputs.
- Optional: LightGBM, XGBoost, PySpark, MLflow, scheduling.

Project modules that answer CP Axtra:

- Daily or weekly demand forecasting by product, store, or location.
- Forecast model comparison: statistical baseline, Prophet/ARIMA, LightGBM/XGBoost.
- Forecast output table with next-period demand, safety stock, reorder point, and confidence band.
- BI dashboard showing forecast accuracy, top demand drivers, and risk items.

### LINE MAN Wongnai

Required proof:

- User growth analytics.
- Predictive models for decision making.
- A/B test design and evaluation.
- Data visualization and presentation to business stakeholders.
- Production model deployment.

Project modules that answer LINE MAN Wongnai:

- Cohort retention analysis.
- Funnel conversion analysis.
- Repeat-purchase or churn prediction.
- A/B test evaluator with uplift, p-value, confidence interval, and sample-size note.
- Customer or merchant scoring model.

### AP Thailand

Required proof:

- Automated data collection, APIs, websites, databases, or third-party platforms.
- ETL pipeline development.
- Data warehouse or cloud-style data solution.
- Machine learning for valuation, recommendation, search, or location intelligence.
- Tableau/Power BI dashboard.
- Optional: Docker, Git, CI/CD, geospatial data, LLM/NLP.

Project modules that answer AP Thailand:

- Bangkok location intelligence using property/listing and neighborhood data.
- Rental or listing price prediction.
- Neighborhood opportunity scoring.
- POI enrichment from OpenStreetMap.
- Recommendation module for top neighborhoods or locations.

## Recommended Data Sources

Use this minimum set if possible:

1. M5 Forecasting Accuracy - Walmart sales forecasting
   - URL: https://www.kaggle.com/competitions/m5-forecasting-accuracy/data
   - Use for: CP Axtra demand forecasting, inventory-style forecast outputs, MAPE/MAE/RMSE, LightGBM/XGBoost.
   - Notes: Strongest dataset for retail forecasting. Kaggle login may be required.

2. Olist Brazilian E-Commerce Public Dataset
   - URL: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
   - Use for: user growth, repeat purchase, funnel/proxy lifecycle analysis, customer/seller/location analytics.
   - Notes: Good marketplace-style dataset. Useful for LINE MAN Wongnai positioning.

3. Marketing A/B Testing Dataset
   - URL: https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing
   - Use for: A/B test evaluation, conversion uplift, statistical significance, campaign impact.
   - Notes: If this dataset is unavailable, simulate an experiment from Olist customers and clearly label it as a synthetic experiment layer.

4. Inside Airbnb - Bangkok
   - URL: https://insideairbnb.com/get-the-data/
   - Use for: AP Thailand location intelligence, listing price prediction, Bangkok neighborhood analysis, availability, reviews, geospatial features.
   - Recommended files: Bangkok listings.csv.gz, calendar.csv.gz, reviews.csv.gz, neighbourhoods.geojson.
   - Notes: Inside Airbnb provides Bangkok data and states the data is CC BY 4.0.

5. OpenStreetMap Overpass API
   - URL: https://wiki.openstreetmap.org/wiki/Overpass_API
   - Use for: POI enrichment around Bangkok neighborhoods, distance to transit/retail/food/parks, location scoring.
   - Notes: Use small queries. Add attribution in the README and dashboard.

6. UCI Online Retail
   - URL: https://archive.ics.uci.edu/dataset/352/online+retail
   - Use for: fallback transaction dataset if Kaggle access is blocked.
   - Notes: 541,909 transaction rows, CC BY 4.0, no Kaggle login needed.

Backup data source:

- Corporacion Favorita Grocery Sales Forecasting
  - URL: https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting/data
  - Use for: retail demand forecasting alternative to M5.

## Core Deliverables

Create a GitHub-ready repository with:

- `README.md`
- `requirements.txt` or `pyproject.toml`
- `docker-compose.yml`
- `.env.example`
- `data/README.md`
- `src/ingestion/`
- `src/features/`
- `src/models/`
- `src/api/`
- `src/monitoring/`
- `notebooks/`
- `sql/`
- `dashboards/`
- `reports/`
- `tests/`

Do not commit raw datasets if licensing or size is an issue. Instead, provide download instructions and sample schemas.

## Suggested Tech Stack

Required:

- Python
- SQL
- Pandas
- scikit-learn
- LightGBM or XGBoost
- Prophet or statsmodels
- FastAPI
- Docker
- GitHub Actions
- Power BI or Tableau export-ready tables

Recommended:

- DuckDB or PostgreSQL
- MLflow
- Airflow or Prefect
- GeoPandas
- Shapely
- Folium or Plotly
- Great Expectations or custom data-quality checks

Optional, only if time allows:

- PySpark
- Streamlit dashboard
- Cloud deployment to Render, Railway, or a small VM

## Data Model Requirements

Design analytics-ready tables such as:

- `dim_date`
- `dim_product`
- `dim_customer`
- `dim_location`
- `dim_store_or_merchant`
- `fact_orders`
- `fact_order_items`
- `fact_daily_demand`
- `fact_user_events`
- `fact_experiments`
- `fact_property_listings`
- `fact_poi_features`
- `model_forecast_output`
- `model_churn_scores`
- `model_location_scores`
- `model_monitoring_metrics`

## Module 1 - Data Ingestion and Warehouse

Build scripts that:

- Download or read raw data from local files.
- Validate required columns.
- Clean missing values and invalid records.
- Normalize dates, prices, locations, and IDs.
- Load curated tables into DuckDB or PostgreSQL.
- Generate a data-quality report.

Acceptance criteria:

- One command can rebuild the local database.
- SQL queries can reproduce key business metrics.
- Data-quality checks fail clearly when required fields are missing.

## Module 2 - Demand Forecasting

Build a forecasting pipeline that:

- Aggregates demand by product/store/date or product/location/date.
- Creates lag features, rolling averages, calendar features, price/promotion features if available.
- Trains at least three models:
  - naive or moving-average baseline
  - statistical time-series model
  - LightGBM or XGBoost regression model
- Evaluates MAPE, MAE, RMSE, and bias.
- Produces forecast outputs for the next 28 days or 8 weeks.
- Creates inventory-style recommendations:
  - safety stock
  - reorder point
  - high-risk stockout items

Acceptance criteria:

- Forecast metrics are saved to `model_monitoring_metrics`.
- Forecast output is saved to `model_forecast_output`.
- A short model-selection explanation is written in the report.

## Module 3 - User Growth Analytics

Build growth analytics that:

- Defines activation, repeat purchase, retention, and churn.
- Creates cohort retention tables.
- Creates funnel conversion metrics.
- Builds an RFM or lifecycle segmentation model.
- Builds a churn or repeat-purchase prediction model.
- Explains top features driving churn/repeat purchase.

Acceptance criteria:

- Cohort table can be exported to BI.
- Churn or repeat-purchase model has validation metrics.
- Output customer scores are saved to `model_churn_scores`.

## Module 4 - A/B Test Evaluation

Build an experiment analysis module that:

- Reads experiment user-level data.
- Calculates conversion rate by variant.
- Calculates absolute uplift and relative uplift.
- Runs a two-proportion z-test or equivalent.
- Produces confidence intervals.
- Adds a plain-English decision:
  - ship
  - do not ship
  - inconclusive

Acceptance criteria:

- The module works on a real A/B dataset or a clearly labeled synthetic experiment layer.
- The report explains sample size limitations and business interpretation.

## Module 5 - Location Intelligence

Build a location intelligence module that:

- Uses Bangkok listing, neighborhood, and geospatial data.
- Enriches locations with POI counts or distances from OpenStreetMap.
- Builds price prediction or opportunity scoring.
- Scores neighborhoods by demand proxy, price, availability, review activity, and POI density.
- Recommends top neighborhoods or locations for expansion or investment.

Acceptance criteria:

- Outputs a ranked `model_location_scores` table.
- Includes a map visualization.
- Explains limitations of using Airbnb listings as a proxy for real estate market demand.

## Module 6 - API and Monitoring

Build a small FastAPI service with endpoints:

- `GET /health`
- `POST /predict/demand`
- `POST /predict/churn`
- `POST /score/location`
- `GET /metrics/model`

Build monitoring outputs:

- forecast error trend
- data freshness
- missing-value rate
- model input drift or feature distribution change
- prediction volume

Acceptance criteria:

- API runs locally in Docker.
- API returns sample predictions from saved models.
- Monitoring data is queryable from SQL.

## Dashboard Requirements

Create dashboard-ready tables and at least one dashboard mockup or actual dashboard.

Dashboard pages:

1. Executive Overview
   - revenue/demand trend
   - forecast accuracy
   - growth metrics
   - top location opportunities

2. Demand Forecasting
   - actual vs forecast
   - MAPE/MAE/RMSE
   - high-risk items
   - reorder recommendations

3. User Growth
   - cohort retention
   - funnel conversion
   - churn risk segments
   - repeat purchase segments

4. Experimentation
   - A/B conversion comparison
   - uplift
   - confidence interval
   - decision recommendation

5. Location Intelligence
   - Bangkok map
   - top neighborhoods
   - price prediction drivers
   - POI density

## README Requirements

The README must include:

- Business problem.
- Target companies and JD gaps addressed.
- Architecture diagram.
- Data sources and licenses.
- Setup instructions.
- How to run ETL.
- How to train models.
- How to run API.
- How to reproduce metrics.
- Dashboard screenshots.
- Key findings.
- Limitations.
- Resume bullet suggestions.

## Interview Talking Points

Prepare answers for:

- Why did you choose this project?
- How did you design the data model?
- How did you prevent data leakage?
- Why did one forecast model perform better?
- How would you deploy this in production?
- How would you monitor model drift?
- How would you design an A/B test for LINE MAN Wongnai?
- How would you adapt this for AP Thailand property valuation?
- How would you scale this with PySpark or cloud infrastructure?

## Resume Bullets After Completion

Use bullets like:

- Built an end-to-end Python and SQL ML platform integrating retail, customer, experiment, and Bangkok location datasets for demand forecasting, user growth analytics, and location intelligence.
- Developed demand forecasting models using LightGBM/XGBoost, Prophet/statistical baselines, and lag-based feature engineering; evaluated with MAPE, MAE, RMSE, and generated BI-ready forecast outputs.
- Designed user growth analytics including cohort retention, funnel conversion, repeat-purchase/churn prediction, and A/B test evaluation with uplift, confidence intervals, and statistical significance.
- Built Bangkok location scoring using listing, neighborhood, and OpenStreetMap POI features to support expansion, pricing, and recommendation decisions.
- Deployed model outputs through a Dockerized FastAPI service with SQL-backed monitoring for data freshness, prediction volume, forecast error, and feature drift.

## Minimum Viable Version

If time is limited, build this version first:

1. Use UCI Online Retail or Olist for transaction and customer behavior.
2. Use M5 or Favorita for demand forecasting.
3. Use Marketing A/B Testing for experiment analysis.
4. Use Inside Airbnb Bangkok for location intelligence.
5. Store curated tables in DuckDB.
6. Train one baseline and one LightGBM/XGBoost model.
7. Build one FastAPI service.
8. Export BI-ready CSV files.
9. Write a polished README with screenshots and business findings.

## Definition of Done

The project is done when:

- A recruiter can understand the business value within 60 seconds.
- A hiring manager can see direct evidence for SCG, CP Axtra, LINE MAN Wongnai, and AP Thailand requirements.
- The repository can be run locally from documented commands.
- The README includes data sources, model results, dashboards, and limitations.
- The resume can include 3 to 5 honest project bullets without exaggeration.

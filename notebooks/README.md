# Notebooks

This folder contains lightweight portfolio walkthrough notebooks. The main application logic
lives in `src/urban_commerce/`; notebooks are kept as reviewer-friendly entry points rather
than the source of truth for the pipeline.

## Available Notebooks

- `01_portfolio_walkthrough.ipynb` - connects to the local DuckDB database, checks curated
  tables, runs reusable SQL business metrics, and previews model outputs for forecasting,
  user growth, experimentation, and Bangkok location intelligence.

## Before Opening

Run the local pipeline or use the fixture-backed outputs already generated during development:

```powershell
python -m urban_commerce.cli run-pipeline --m5-item-limit 500 --forecast-horizon 28 --max-series 20
python -m urban_commerce.cli write-business-metrics
```

Raw datasets are not stored in Git. If the notebook shows fixture-scale results, regenerate
the database after placing real files under `data/raw/`.


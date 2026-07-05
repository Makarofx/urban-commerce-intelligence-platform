# Data Instructions

Raw datasets are not committed. Download them manually and place files in the folders below.

The machine-readable source contract lives in:

```text
data/source_manifest.json
```

The readiness audit uses this manifest to check whether real raw files are present.

Generate the current download checklist from the manifest:

```powershell
python -m urban_commerce.cli write-data-checklist
```

This writes:

- `reports/raw_data_download_checklist.md`
- `reports/raw_data_download_checklist.json`

## Expected Folders

```text
data/raw/m5/
data/raw/olist/
data/raw/marketing_ab/
data/raw/inside_airbnb_bangkok/
data/raw/osm/
```

## Expected Files

### M5 Forecasting Accuracy

Place in `data/raw/m5/`:

- `sales_train_evaluation.csv` or `sales_train_validation.csv`
- `calendar.csv`
- `sell_prices.csv`

### Olist Brazilian E-Commerce

Place in `data/raw/olist/`:

- `olist_orders_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_customers_dataset.csv`
- `olist_products_dataset.csv`
- `olist_sellers_dataset.csv`

### Marketing A/B Testing

Place in `data/raw/marketing_ab/`:

- any single CSV containing `user_id`, `test_group`, and `converted`

The validator normalizes spaces, hyphens, slashes, and dots to underscores, so headers
such as `user id` or `test group` are accepted.

### Inside Airbnb Bangkok

Place in `data/raw/inside_airbnb_bangkok/`:

- `listings.csv` or `listings.csv.gz`

Optional future files:

- `calendar.csv.gz`
- `reviews.csv.gz`
- `neighbourhoods.geojson`

### OpenStreetMap POI Features

For MVP, use a cached CSV at:

- `data/raw/osm/poi_features.csv`

Required column:

- `neighbourhood`

Optional columns:

- `poi_count_total`
- `food_count`
- `retail_count`
- `transit_count`
- `park_count`

You can generate this file from Inside Airbnb listing centroids:

```powershell
python -m urban_commerce.cli fetch-osm-poi-features --max-neighbourhoods 25
```

The command expects `listings.csv` or `listings.csv.gz` under `data/raw/inside_airbnb_bangkok/`, queries Overpass around each neighborhood centroid, and writes `data/raw/osm/poi_features.csv`.

Start with a small `--max-neighbourhoods` value to respect Overpass API load, then increase gradually.

## Rebuild Warehouse

Validate downloaded raw files first:

```powershell
python -m urban_commerce.cli write-data-checklist
python -m urban_commerce.cli validate-raw-data
```

This checks required file groups and CSV headers, then writes:

- `reports/raw_data_validation_report.md`
- `reports/raw_data_validation_report.json`

Then rebuild the warehouse:

```powershell
python -m urban_commerce.cli build-warehouse
```

Use `--strict` when you want the command to fail unless every source dataset is present.

Or run the full project pipeline in one command:

```powershell
python -m urban_commerce.cli run-pipeline
```

## Audit Raw Data Readiness

```powershell
python -m urban_commerce.cli audit-readiness
```

When a dataset is missing, the report names the missing file group and the source URL.

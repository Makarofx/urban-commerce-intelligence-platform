# Raw Data Download Checklist

Generated at: `2026-07-05T06:35:13+00:00`

Use this checklist to close the real-data blocker. Raw datasets are downloaded manually, placed under `data/raw/...`, validated, and then excluded from Git.

Datasets ready: **5/5**

| Dataset | Status | Login | Raw Folder | Required Files | Source |
|---|---|---:|---|---|---|
| M5 Forecasting Accuracy | ready | yes | `data/raw/m5` | sales history (any of sales_train_evaluation.csv, sales_train_validation.csv); calendar (all of calendar.csv); sell prices (all of sell_prices.csv) | https://www.kaggle.com/competitions/m5-forecasting-accuracy/data |
| Olist Brazilian E-Commerce Public Dataset | ready | yes | `data/raw/olist` | orders (all of olist_orders_dataset.csv); customers (all of olist_customers_dataset.csv); order items (all of olist_order_items_dataset.csv) | https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce |
| Marketing A/B Testing Dataset | ready | yes | `data/raw/marketing_ab` | experiment csv (any of *.csv) | https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing |
| Inside Airbnb Bangkok | ready | no | `data/raw/inside_airbnb_bangkok` | listings (any of listings.csv, listings.csv.gz) | https://insideairbnb.com/get-the-data/ |
| OpenStreetMap POI Features | ready | no | `data/raw/osm` | cached POI features (all of poi_features.csv) | https://wiki.openstreetmap.org/wiki/Overpass_API |

## Dataset Details

### M5 Forecasting Accuracy

- Status: `ready`
- Source: https://www.kaggle.com/competitions/m5-forecasting-accuracy/data
- Place files under: `data/raw/m5`
- Login required: yes
- Used for: demand_forecasting, inventory_recommendations
- Missing now: all required files found
- Optional files: n/a
- Required columns: sales_train_evaluation.csv: id, item_id, dept_id, cat_id, store_id, state_id; sales_train_validation.csv: id, item_id, dept_id, cat_id, store_id, state_id; calendar.csv: d, date; sell_prices.csv: store_id, item_id, wm_yr_wk, sell_price
- Optional columns: n/a
- License note: Use Kaggle competition terms. Do not commit raw files.

### Olist Brazilian E-Commerce Public Dataset

- Status: `ready`
- Source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
- Place files under: `data/raw/olist`
- Login required: yes
- Used for: user_growth, retention, repeat_purchase_modeling
- Missing now: all required files found
- Optional files: olist_products_dataset.csv, olist_sellers_dataset.csv
- Required columns: olist_orders_dataset.csv: order_id, customer_id, order_status, order_purchase_timestamp; olist_customers_dataset.csv: customer_id, customer_unique_id; olist_order_items_dataset.csv: order_id, order_item_id, product_id, seller_id, price
- Optional columns: n/a
- License note: Use Kaggle dataset terms. Do not commit raw files.

### Marketing A/B Testing Dataset

- Status: `ready`
- Source: https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing
- Place files under: `data/raw/marketing_ab`
- Login required: yes
- Used for: experiment_evaluation, uplift_analysis
- Missing now: all required files found
- Optional files: n/a
- Required columns: *.csv: user_id, test_group, converted
- Optional columns: n/a
- License note: Use Kaggle dataset terms. Do not commit raw files.

### Inside Airbnb Bangkok

- Status: `ready`
- Source: https://insideairbnb.com/get-the-data/
- Place files under: `data/raw/inside_airbnb_bangkok`
- Login required: no
- Used for: location_intelligence, bangkok_listing_analysis
- Missing now: all required files found
- Optional files: calendar.csv.gz, reviews.csv.gz, neighbourhoods.geojson
- Required columns: listings.csv: id, latitude, longitude, price; listings.csv.gz: id, latitude, longitude, price
- Optional columns: n/a
- License note: Inside Airbnb states its data is CC BY 4.0. Include attribution.

### OpenStreetMap POI Features

- Status: `ready`
- Source: https://wiki.openstreetmap.org/wiki/Overpass_API
- Place files under: `data/raw/osm`
- Login required: no
- Used for: poi_enrichment, location_scoring
- Missing now: all required files found
- Optional files: n/a
- Required columns: poi_features.csv: neighbourhood
- Optional columns: poi_features.csv: poi_count_total, food_count, retail_count, transit_count, park_count
- License note: Use OpenStreetMap attribution. Cache small POI feature extracts.

## After Downloading

Run these commands from the repository root:

```powershell
python -m urban_commerce.cli validate-raw-data
python -m urban_commerce.cli run-pipeline --m5-item-limit 500 --forecast-horizon 28 --max-series 20
python -m urban_commerce.cli audit-readiness --api-url http://127.0.0.1:8000/health --dashboard-url http://127.0.0.1:8501
```

Keep raw files out of Git. The `.gitignore` keeps `data/raw/` contents untracked.

# Raw Data Validation Report

Generated at: `2026-07-05T06:35:14+00:00`

| Status | Count |
|---|---:|
| Passed | 20 |
| Warning | 1 |
| Failed | 0 |

| Dataset | Check | Status | Detail |
|---|---|---:|---|
| m5 | required_files:sales history | passed | Found sales history (any of sales_train_evaluation.csv, sales_train_validation.csv). |
| m5 | required_files:calendar | passed | Found calendar (all of calendar.csv). |
| m5 | required_files:sell prices | passed | Found sell prices (all of sell_prices.csv). |
| m5 | columns:data/raw/m5/sales_train_evaluation.csv | passed | Required columns present in data/raw/m5/sales_train_evaluation.csv. |
| m5 | columns:data/raw/m5/sales_train_validation.csv | passed | Required columns present in data/raw/m5/sales_train_validation.csv. |
| m5 | columns:data/raw/m5/calendar.csv | passed | Required columns present in data/raw/m5/calendar.csv. |
| m5 | columns:data/raw/m5/sell_prices.csv | passed | Required columns present in data/raw/m5/sell_prices.csv. |
| olist | required_files:orders | passed | Found orders (all of olist_orders_dataset.csv). |
| olist | required_files:customers | passed | Found customers (all of olist_customers_dataset.csv). |
| olist | required_files:order items | passed | Found order items (all of olist_order_items_dataset.csv). |
| olist | optional_files | passed | Optional files found: olist_products_dataset.csv, olist_sellers_dataset.csv. |
| olist | columns:data/raw/olist/olist_orders_dataset.csv | passed | Required columns present in data/raw/olist/olist_orders_dataset.csv. |
| olist | columns:data/raw/olist/olist_customers_dataset.csv | passed | Required columns present in data/raw/olist/olist_customers_dataset.csv. |
| olist | columns:data/raw/olist/olist_order_items_dataset.csv | passed | Required columns present in data/raw/olist/olist_order_items_dataset.csv. |
| marketing_ab | required_files:experiment csv | passed | Found experiment csv (any of *.csv). |
| marketing_ab | columns:data/raw/marketing_ab/marketing_AB.csv | passed | Required columns present in data/raw/marketing_ab/marketing_AB.csv. |
| inside_airbnb_bangkok | required_files:listings | passed | Found listings (any of listings.csv, listings.csv.gz). |
| inside_airbnb_bangkok | optional_files | warning | No optional files found; MVP can still run. |
| inside_airbnb_bangkok | columns:data/raw/inside_airbnb_bangkok/listings.csv | passed | Required columns present in data/raw/inside_airbnb_bangkok/listings.csv. |
| osm | required_files:cached POI features | passed | Found cached POI features (all of poi_features.csv). |
| osm | columns:data/raw/osm/poi_features.csv | passed | Required columns present in data/raw/osm/poi_features.csv. |

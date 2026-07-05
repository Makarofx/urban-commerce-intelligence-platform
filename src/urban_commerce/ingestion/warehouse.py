"""Build the curated DuckDB warehouse from manually downloaded raw datasets."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from urban_commerce.ingestion.schemas import (
    AIRBNB_REQUIRED,
    CURATED_COLUMNS,
    M5_REQUIRED_CALENDAR_COLUMNS,
    M5_REQUIRED_PRICE_COLUMNS,
    M5_REQUIRED_SALES_COLUMNS,
    MARKETING_AB_REQUIRED,
    OLIST_REQUIRED,
)
from urban_commerce.utils.duckdb import connect
from urban_commerce.utils.validation import (
    DataValidationError,
    ValidationResult,
    first_existing_file,
    normalize_columns,
    require_columns,
    safe_read_csv,
)

WAREHOUSE_QUALITY_TABLES = [
    "dim_date",
    "dim_product",
    "dim_customer",
    "dim_location",
    "dim_store_or_merchant",
    "fact_orders",
    "fact_order_items",
    "fact_daily_demand",
    "fact_user_events",
    "fact_experiments",
    "fact_property_listings",
    "fact_poi_features",
]


@dataclass(frozen=True)
class WarehouseBuildResult:
    summary: str
    db_path: Path
    report_path: Path
    validations: list[ValidationResult]


def _pd():
    try:
        import pandas as pd
    except ModuleNotFoundError as exc:
        raise DataValidationError(
            "pandas is required for ingestion. Install the project with "
            '`pip install -e ".[dev]"` inside Python 3.11.'
        ) from exc
    return pd


def _empty_table(table_name: str):
    pd = _pd()
    return pd.DataFrame(columns=CURATED_COLUMNS[table_name])


def _empty_tables() -> dict[str, object]:
    return {table_name: _empty_table(table_name) for table_name in CURATED_COLUMNS}


def _slug(value: object) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "_", str(value).strip().lower()).strip("_")
    return text or "unknown"


def _append(tables: dict[str, object], table_name: str, frame) -> None:
    pd = _pd()
    if frame is None or frame.empty:
        return
    expected = CURATED_COLUMNS[table_name]
    normalized = frame.copy()
    for column in expected:
        if column not in normalized.columns:
            normalized[column] = None
    tables[table_name] = pd.concat([tables[table_name], normalized[expected]], ignore_index=True)


def _coerce_numeric(frame, columns: list[str]):
    pd = _pd()
    frame = frame.copy()
    for column in columns:
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def _load_m5(raw_root: Path, tables: dict[str, object], m5_item_limit: int) -> ValidationResult:
    pd = _pd()
    m5_dir = raw_root / "m5"
    sales_path = first_existing_file(
        m5_dir, ["sales_train_evaluation.csv", "sales_train_validation.csv"]
    )
    calendar_path = first_existing_file(m5_dir, ["calendar.csv"])
    price_path = first_existing_file(m5_dir, ["sell_prices.csv"])

    if not sales_path and not calendar_path:
        return ValidationResult("m5", "skipped", "No M5 files found.", 0)
    if not sales_path or not calendar_path:
        raise DataValidationError("M5 requires both a sales file and calendar.csv in data/raw/m5/.")

    sales = normalize_columns(safe_read_csv(sales_path))
    calendar = normalize_columns(safe_read_csv(calendar_path))
    require_columns(sales, M5_REQUIRED_SALES_COLUMNS, "M5 sales")
    require_columns(calendar, M5_REQUIRED_CALENDAR_COLUMNS, "M5 calendar")

    d_columns = [column for column in sales.columns if re.fullmatch(r"d_\d+", column)]
    if not d_columns:
        raise DataValidationError("M5 sales file has no daily demand columns such as d_1.")

    if m5_item_limit and m5_item_limit > 0:
        sales = sales.head(m5_item_limit)

    calendar["date"] = pd.to_datetime(calendar["date"], errors="coerce")
    id_columns = [
        column
        for column in ["id", "item_id", "dept_id", "cat_id", "store_id", "state_id"]
        if column in sales.columns
    ]
    long = sales.melt(
        id_vars=id_columns,
        value_vars=d_columns,
        var_name="d",
        value_name="demand",
    )
    long["demand"] = pd.to_numeric(long["demand"], errors="coerce").fillna(0)

    calendar_cols = [
        column
        for column in ["d", "date", "wm_yr_wk", "event_name_1", "event_type_1"]
        if column in calendar.columns
    ]
    daily = long.merge(calendar[calendar_cols], on="d", how="left")
    daily["sell_price"] = None
    if price_path:
        prices = normalize_columns(safe_read_csv(price_path))
        require_columns(prices, M5_REQUIRED_PRICE_COLUMNS, "M5 sell prices")
        prices = _coerce_numeric(prices, ["sell_price"])
        daily = daily.drop(columns=["sell_price"]).merge(
            prices[["store_id", "item_id", "wm_yr_wk", "sell_price"]],
            on=["store_id", "item_id", "wm_yr_wk"],
            how="left",
        )

    daily["series_id"] = daily["item_id"].astype(str) + "__" + daily["store_id"].astype(str)
    _append(
        tables,
        "fact_daily_demand",
        pd.DataFrame(
            {
                "date": daily["date"],
                "series_id": daily["series_id"],
                "item_id": daily["item_id"],
                "store_id": daily["store_id"],
                "demand": daily["demand"],
                "sell_price": daily["sell_price"],
                "event_name": daily.get("event_name_1"),
                "event_type": daily.get("event_type_1"),
                "source_system": "m5",
            }
        ),
    )
    _append(
        tables,
        "dim_product",
        sales[["item_id", "cat_id", "dept_id"]]
        .drop_duplicates()
        .rename(columns={"item_id": "product_id", "cat_id": "category", "dept_id": "subcategory"})
        .assign(product_name=lambda frame: frame["product_id"], source_system="m5"),
    )
    _append(
        tables,
        "dim_store_or_merchant",
        sales[["store_id", "state_id"]]
        .drop_duplicates()
        .rename(columns={"store_id": "merchant_id", "state_id": "state"})
        .assign(
            merchant_name=lambda frame: frame["merchant_id"],
            merchant_type="store",
            city=None,
            source_system="m5",
        ),
    )
    return ValidationResult("m5", "loaded", f"Loaded {sales_path.name}.", len(daily))


def _load_olist(raw_root: Path, tables: dict[str, object]) -> ValidationResult:
    pd = _pd()
    olist_dir = raw_root / "olist"
    paths = {
        "orders": first_existing_file(olist_dir, ["olist_orders_dataset.csv"]),
        "customers": first_existing_file(olist_dir, ["olist_customers_dataset.csv"]),
        "order_items": first_existing_file(olist_dir, ["olist_order_items_dataset.csv"]),
        "products": first_existing_file(olist_dir, ["olist_products_dataset.csv"]),
        "sellers": first_existing_file(olist_dir, ["olist_sellers_dataset.csv"]),
    }
    if not any(paths.values()):
        return ValidationResult("olist", "skipped", "No Olist files found.", 0)
    missing_core = [name for name in ["orders", "customers", "order_items"] if paths[name] is None]
    if missing_core:
        raise DataValidationError(
            "Olist requires orders, customers, and order_items files. Missing: "
            + ", ".join(missing_core)
        )

    orders = normalize_columns(safe_read_csv(paths["orders"]))
    customers = normalize_columns(safe_read_csv(paths["customers"]))
    order_items = normalize_columns(safe_read_csv(paths["order_items"]))
    require_columns(orders, OLIST_REQUIRED["orders"], "Olist orders")
    require_columns(customers, OLIST_REQUIRED["customers"], "Olist customers")
    require_columns(order_items, OLIST_REQUIRED["order_items"], "Olist order items")

    order_customer = orders.merge(customers, on="customer_id", how="left")
    order_customer["order_ts"] = pd.to_datetime(
        order_customer["order_purchase_timestamp"], errors="coerce"
    )
    order_customer["order_date"] = order_customer["order_ts"].dt.date

    _append(
        tables,
        "dim_customer",
        order_customer[
            [
                "customer_unique_id",
                "customer_id",
                "customer_city",
                "customer_state",
            ]
        ]
        .drop_duplicates()
        .rename(
            columns={
                "customer_unique_id": "customer_id",
                "customer_id": "source_customer_id",
                "customer_city": "city",
                "customer_state": "state",
            }
        )
        .assign(source_system="olist"),
    )
    _append(
        tables,
        "fact_orders",
        order_customer[
            [
                "order_id",
                "customer_unique_id",
                "customer_id",
                "order_status",
                "order_ts",
                "order_date",
                "customer_city",
                "customer_state",
            ]
        ]
        .rename(
            columns={
                "customer_unique_id": "customer_id",
                "customer_id": "source_customer_id",
                "customer_city": "city",
                "customer_state": "state",
            }
        )
        .assign(source_system="olist"),
    )
    order_items = _coerce_numeric(order_items, ["price", "freight_value"])
    _append(
        tables,
        "fact_order_items",
        order_items[
            ["order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"]
        ]
        .rename(columns={"seller_id": "merchant_id"})
        .assign(source_system="olist"),
    )

    if paths["products"]:
        products = normalize_columns(safe_read_csv(paths["products"]))
        product_category = (
            products["product_category_name"]
            if "product_category_name" in products.columns
            else None
        )
        _append(
            tables,
            "dim_product",
            pd.DataFrame(
                {
                    "product_id": products["product_id"],
                    "product_name": products["product_id"],
                    "category": product_category,
                    "subcategory": None,
                    "source_system": "olist",
                }
            ).drop_duplicates(),
        )
    else:
        _append(
            tables,
            "dim_product",
            order_items[["product_id"]]
            .drop_duplicates()
            .assign(
                product_name=lambda frame: frame["product_id"],
                category=None,
                subcategory=None,
                source_system="olist",
            ),
        )

    if paths["sellers"]:
        sellers = normalize_columns(safe_read_csv(paths["sellers"]))
        _append(
            tables,
            "dim_store_or_merchant",
            pd.DataFrame(
                {
                    "merchant_id": sellers["seller_id"],
                    "merchant_name": sellers["seller_id"],
                    "merchant_type": "seller",
                    "city": sellers.get("seller_city"),
                    "state": sellers.get("seller_state"),
                    "source_system": "olist",
                }
            ).drop_duplicates(),
        )
    else:
        _append(
            tables,
            "dim_store_or_merchant",
            order_items[["seller_id"]]
            .drop_duplicates()
            .rename(columns={"seller_id": "merchant_id"})
            .assign(
                merchant_name=lambda frame: frame["merchant_id"],
                merchant_type="seller",
                city=None,
                state=None,
                source_system="olist",
            ),
        )

    locations = customers[["customer_city", "customer_state"]].dropna().drop_duplicates()
    if not locations.empty:
        _append(
            tables,
            "dim_location",
            pd.DataFrame(
                {
                    "location_id": [
                        f"br_{_slug(state)}_{_slug(city)}"
                        for city, state in zip(
                            locations["customer_city"], locations["customer_state"], strict=True
                        )
                    ],
                    "location_name": locations["customer_city"],
                    "city": locations["customer_city"],
                    "state": locations["customer_state"],
                    "country": "Brazil",
                    "latitude": None,
                    "longitude": None,
                    "source_system": "olist",
                }
            ),
        )

    user_events = order_customer[
        ["order_id", "customer_unique_id", "order_ts", "order_date"]
    ].copy()
    user_events["event_id"] = "olist_order__" + user_events["order_id"].astype(str)
    _append(
        tables,
        "fact_user_events",
        user_events.rename(
            columns={
                "customer_unique_id": "customer_id",
                "order_ts": "event_ts",
                "order_date": "event_date",
            }
        ).assign(event_name="order_created", source_system="olist"),
    )
    return ValidationResult("olist", "loaded", "Loaded Olist marketplace tables.", len(orders))


def _load_marketing_ab(raw_root: Path, tables: dict[str, object]) -> ValidationResult:
    marketing_dir = raw_root / "marketing_ab"
    csv_files = sorted(marketing_dir.glob("*.csv"))
    if not csv_files:
        return ValidationResult("marketing_ab", "skipped", "No marketing A/B CSV found.", 0)
    frame = normalize_columns(safe_read_csv(csv_files[0]))
    if "test_group" not in frame.columns and "test_group_" in frame.columns:
        frame = frame.rename(columns={"test_group_": "test_group"})
    require_columns(frame, MARKETING_AB_REQUIRED, "Marketing A/B")
    frame["converted"] = frame["converted"].astype(str).str.lower().isin(["true", "1", "yes"])
    _append(
        tables,
        "fact_experiments",
        frame.rename(
            columns={
                "test_group": "variant",
                "most_ads_day": "most_ads_day",
                "most_ads_hour": "most_ads_hour",
            }
        ).assign(experiment_id="marketing_ab", source_system="marketing_ab"),
    )
    return ValidationResult("marketing_ab", "loaded", f"Loaded {csv_files[0].name}.", len(frame))


def _load_airbnb(raw_root: Path, tables: dict[str, object]) -> ValidationResult:
    pd = _pd()
    airbnb_dir = raw_root / "inside_airbnb_bangkok"
    listing_candidates = list(airbnb_dir.glob("listings*.csv")) + list(
        airbnb_dir.glob("listings*.csv.gz")
    )
    if not listing_candidates:
        return ValidationResult("inside_airbnb_bangkok", "skipped", "No listings CSV found.", 0)

    listings = normalize_columns(safe_read_csv(sorted(listing_candidates)[0], low_memory=False))
    if "neighbourhood_cleansed" in listings.columns and "neighbourhood" not in listings.columns:
        listings = listings.rename(columns={"neighbourhood_cleansed": "neighbourhood"})
    require_columns(listings, AIRBNB_REQUIRED, "Inside Airbnb Bangkok listings")

    listings["price"] = (
        listings["price"]
        .astype(str)
        .str.replace("$", "", regex=False)
        .str.replace(",", "", regex=False)
    )
    listings = _coerce_numeric(
        listings,
        [
            "price",
            "latitude",
            "longitude",
            "minimum_nights",
            "availability_365",
            "number_of_reviews",
            "reviews_per_month",
        ],
    )
    _append(
        tables,
        "fact_property_listings",
        pd.DataFrame(
            {
                "listing_id": listings["id"],
                "listing_name": listings["name"] if "name" in listings.columns else listings["id"],
                "neighbourhood": listings["neighbourhood"]
                if "neighbourhood" in listings.columns
                else "Bangkok",
                "latitude": listings["latitude"],
                "longitude": listings["longitude"],
                "room_type": listings["room_type"] if "room_type" in listings.columns else None,
                "price": listings["price"],
                "minimum_nights": listings["minimum_nights"]
                if "minimum_nights" in listings.columns
                else None,
                "availability_365": listings["availability_365"]
                if "availability_365" in listings.columns
                else None,
                "number_of_reviews": listings["number_of_reviews"]
                if "number_of_reviews" in listings.columns
                else None,
                "reviews_per_month": listings["reviews_per_month"]
                if "reviews_per_month" in listings.columns
                else None,
                "source_system": "inside_airbnb_bangkok",
            }
        ),
    )
    neighborhoods = listings.dropna(subset=["latitude", "longitude"]).copy()
    if "neighbourhood" not in neighborhoods.columns:
        neighborhoods["neighbourhood"] = "Bangkok"
    location_frame = (
        neighborhoods.groupby("neighbourhood", dropna=False)
        .agg(latitude=("latitude", "mean"), longitude=("longitude", "mean"))
        .reset_index()
    )
    _append(
        tables,
        "dim_location",
        pd.DataFrame(
            {
                "location_id": "th_bangkok_" + location_frame["neighbourhood"].map(_slug),
                "location_name": location_frame["neighbourhood"],
                "city": "Bangkok",
                "state": "Bangkok",
                "country": "Thailand",
                "latitude": location_frame["latitude"],
                "longitude": location_frame["longitude"],
                "source_system": "inside_airbnb_bangkok",
            }
        ),
    )
    return ValidationResult(
        "inside_airbnb_bangkok", "loaded", "Loaded Bangkok listing data.", len(listings)
    )


def _load_osm(raw_root: Path, tables: dict[str, object]) -> ValidationResult:
    pd = _pd()
    osm_dir = raw_root / "osm"
    path = first_existing_file(osm_dir, ["poi_features.csv"])
    if not path:
        return ValidationResult("osm", "skipped", "No cached OSM POI features found.", 0)
    frame = normalize_columns(safe_read_csv(path))
    if "neighborhood" in frame.columns and "neighbourhood" not in frame.columns:
        frame = frame.rename(columns={"neighborhood": "neighbourhood"})
    require_columns(frame, {"neighbourhood"}, "OSM POI features")
    for column in ["poi_count_total", "food_count", "retail_count", "transit_count", "park_count"]:
        if column not in frame.columns:
            frame[column] = 0
    frame = _coerce_numeric(
        frame, ["poi_count_total", "food_count", "retail_count", "transit_count", "park_count"]
    )
    _append(
        tables,
        "fact_poi_features",
        pd.DataFrame(
            {
                "neighbourhood": frame["neighbourhood"],
                "poi_count_total": frame["poi_count_total"],
                "food_count": frame["food_count"],
                "retail_count": frame["retail_count"],
                "transit_count": frame["transit_count"],
                "park_count": frame["park_count"],
                "source_system": "osm",
            }
        ),
    )
    return ValidationResult("osm", "loaded", f"Loaded {path.name}.", len(frame))


def _build_dim_date(tables: dict[str, object]) -> None:
    pd = _pd()
    date_series = []
    for table_name, column_name in [
        ("fact_daily_demand", "date"),
        ("fact_orders", "order_date"),
        ("fact_user_events", "event_date"),
    ]:
        frame = tables[table_name]
        if column_name in frame.columns and not frame.empty:
            date_series.append(pd.to_datetime(frame[column_name], errors="coerce"))
    if not date_series:
        return
    dates = pd.concat(date_series).dropna().drop_duplicates().sort_values()
    if dates.empty:
        return
    dim_date = pd.DataFrame({"date": dates})
    iso = dim_date["date"].dt.isocalendar()
    dim_date["year"] = dim_date["date"].dt.year
    dim_date["month"] = dim_date["date"].dt.month
    dim_date["day"] = dim_date["date"].dt.day
    dim_date["day_of_week"] = dim_date["date"].dt.dayofweek
    dim_date["week_of_year"] = iso.week.astype(int)
    dim_date["is_weekend"] = dim_date["day_of_week"].isin([5, 6])
    tables["dim_date"] = dim_date[CURATED_COLUMNS["dim_date"]]


def _write_tables(db_path: Path, tables: dict[str, object]) -> None:
    con = connect(db_path)
    try:
        for table_name, frame in tables.items():
            con.register("frame_to_write", frame)
            con.execute(f"create or replace table {table_name} as select * from frame_to_write")
            con.unregister("frame_to_write")
    finally:
        con.close()


def _table_quality_rows(tables: dict[str, object]) -> list[dict[str, object]]:
    rows = []
    for table_name in WAREHOUSE_QUALITY_TABLES:
        frame = tables[table_name]
        row_count = len(frame)
        column_count = len(frame.columns)
        total_cells = row_count * max(column_count, 1)
        missing_cells = int(frame.isna().sum().sum()) if row_count else 0
        rows.append(
            {
                "table_name": table_name,
                "rows": row_count,
                "columns": column_count,
                "missing_cells": missing_cells,
                "missing_value_rate": missing_cells / total_cells if total_cells else 0.0,
            }
        )
    return rows


def _write_quality_report(
    report_dir: Path,
    validations: list[ValidationResult],
    db_path: Path,
    raw_root: Path,
    tables: dict[str, object],
) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "data_quality_report.md"
    generated_at = datetime.now(UTC).isoformat(timespec="seconds")
    lines = [
        "# Data Quality Report",
        "",
        f"Generated at: `{generated_at}`",
        "",
        f"Raw root: `{raw_root}`",
        f"DuckDB path: `{db_path}`",
        "",
        "## Dataset Validation",
        "",
        "| Dataset | Status | Rows | Detail |",
        "|---|---:|---:|---|",
    ]
    for validation in validations:
        lines.append(
            f"| {validation.dataset} | {validation.status} | {validation.row_count} | "
            f"{validation.detail.replace('|', '/')} |"
        )
    lines.extend(
        [
            "",
            "Datasets with `skipped` status were not found in `data/raw/` and were not loaded.",
            "Datasets with `loaded` status passed required-column validation.",
            "",
            "## Curated Warehouse Table Health",
            "",
            "| Table | Rows | Columns | Missing Cells | Missing Value Rate |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for row in _table_quality_rows(tables):
        lines.append(
            f"| {row['table_name']} | {row['rows']} | {row['columns']} | "
            f"{row['missing_cells']} | {row['missing_value_rate']:.4f} |"
        )
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def _assert_loaded(validations: list[ValidationResult], strict: bool) -> None:
    loaded = [validation for validation in validations if validation.status == "loaded"]
    if not loaded:
        raise DataValidationError(
            "No recognized raw datasets were loaded. Place downloaded files under data/raw/ "
            "or use tests/fixtures/raw for a smoke run."
        )
    if strict:
        skipped = [
            validation.dataset for validation in validations if validation.status == "skipped"
        ]
        if skipped:
            raise DataValidationError(
                "Strict warehouse build requires every source dataset. Skipped: "
                + ", ".join(skipped)
            )


def build_warehouse(
    raw_root: Path,
    db_path: Path,
    report_dir: Path,
    strict: bool = False,
    m5_item_limit: int = 500,
) -> WarehouseBuildResult:
    """Build curated DuckDB tables from available raw source folders."""

    raw_root.mkdir(parents=True, exist_ok=True)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    tables = _empty_tables()
    validations = [
        _load_m5(raw_root, tables, m5_item_limit=m5_item_limit),
        _load_olist(raw_root, tables),
        _load_marketing_ab(raw_root, tables),
        _load_airbnb(raw_root, tables),
        _load_osm(raw_root, tables),
    ]
    _assert_loaded(validations, strict=strict)
    _build_dim_date(tables)
    _write_tables(db_path, tables)
    report_path = _write_quality_report(report_dir, validations, db_path, raw_root, tables)
    loaded_names = ", ".join(v.dataset for v in validations if v.status == "loaded")
    return WarehouseBuildResult(
        summary=f"Warehouse built at {db_path}. Loaded datasets: {loaded_names}.",
        db_path=db_path,
        report_path=report_path,
        validations=validations,
    )

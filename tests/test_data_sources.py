from urban_commerce.data_sources import (
    evaluate_required_group,
    file_pattern_exists,
    load_data_sources,
)


def test_load_data_sources_manifest():
    sources = load_data_sources()
    source_ids = {source.id for source in sources}

    assert {"m5", "olist", "marketing_ab", "inside_airbnb_bangkok", "osm"} <= source_ids
    assert all(source.required_file_groups for source in sources)
    assert all(source.required_columns for source in sources)
    assert all(source.source_url.startswith("https://") for source in sources)


def test_manifest_documents_public_required_columns():
    sources = {source.id: source for source in load_data_sources()}

    assert {
        "id",
        "item_id",
        "dept_id",
        "cat_id",
        "store_id",
        "state_id",
    } <= set(sources["m5"].required_columns["sales_train_evaluation.csv"])
    assert {
        "order_id",
        "customer_id",
        "order_status",
        "order_purchase_timestamp",
    } <= set(sources["olist"].required_columns["olist_orders_dataset.csv"])
    assert {"user_id", "test_group", "converted"} <= set(
        sources["marketing_ab"].required_columns["*.csv"]
    )
    assert {"id", "latitude", "longitude", "price"} <= set(
        sources["inside_airbnb_bangkok"].required_columns["listings.csv"]
    )
    assert "neighbourhood" in sources["osm"].required_columns["poi_features.csv"]


def test_file_group_evaluation_supports_exact_files_and_patterns(tmp_path):
    (tmp_path / "calendar.csv").write_text("d,date\n", encoding="utf-8")
    (tmp_path / "marketing_AB.csv").write_text("user_id,test_group,converted\n", encoding="utf-8")
    sources = {source.id: source for source in load_data_sources()}
    calendar_group = next(
        group for group in sources["m5"].required_file_groups if group.name == "calendar"
    )
    marketing_group = sources["marketing_ab"].required_file_groups[0]

    assert file_pattern_exists(tmp_path, "calendar.csv")
    assert file_pattern_exists(tmp_path, "*.csv")
    assert evaluate_required_group(tmp_path, calendar_group)
    assert evaluate_required_group(tmp_path, marketing_group)

from pathlib import Path

from urban_commerce.ingestion import osm

FIXTURE_LISTINGS = (
    Path(__file__).parent / "fixtures" / "raw" / "inside_airbnb_bangkok" / "listings.csv"
)


def test_build_overpass_query_contains_coordinates_and_categories():
    query = osm.build_overpass_query(latitude=13.736, longitude=100.561, radius_meters=750)

    assert "around:750,13.736000,100.561000" in query
    assert '"shop"' in query
    assert '"railway"="station"' in query
    assert "restaurant|cafe|fast_food" in query


def test_count_poi_categories_deduplicates_and_classifies():
    payload = {
        "elements": [
            {"type": "node", "id": 1, "tags": {"amenity": "restaurant"}},
            {"type": "node", "id": 1, "tags": {"amenity": "restaurant"}},
            {"type": "way", "id": 2, "tags": {"shop": "supermarket"}},
            {"type": "node", "id": 3, "tags": {"highway": "bus_stop"}},
            {"type": "node", "id": 4, "tags": {"leisure": "park"}},
        ]
    }

    counts = osm.count_poi_categories(payload)

    assert counts["poi_count_total"] == 4
    assert counts["food_count"] == 1
    assert counts["retail_count"] == 1
    assert counts["transit_count"] == 1
    assert counts["park_count"] == 1


def test_fetch_osm_poi_features_writes_expected_csv(tmp_path, monkeypatch):
    def fake_fetch(*args, **kwargs):
        return {
            "elements": [
                {"type": "node", "id": 1, "tags": {"amenity": "cafe"}},
                {"type": "node", "id": 2, "tags": {"shop": "mall"}},
            ]
        }

    monkeypatch.setattr(osm, "fetch_overpass_json", fake_fetch)
    output_path = tmp_path / "poi_features.csv"

    result = osm.fetch_osm_poi_features(
        raw_root=tmp_path,
        listings_path=FIXTURE_LISTINGS,
        output_path=output_path,
        max_neighbourhoods=2,
        sleep_seconds=0,
    )

    assert result.rows_written == 2
    assert output_path.exists()
    text = output_path.read_text(encoding="utf-8")
    assert "neighbourhood,poi_count_total,food_count,retail_count,transit_count,park_count" in text

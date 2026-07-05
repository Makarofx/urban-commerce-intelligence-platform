"""OpenStreetMap POI feature generation via Overpass."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from urban_commerce.utils.validation import normalize_columns, safe_read_csv

DEFAULT_OVERPASS_URL = "https://overpass-api.de/api/interpreter"

FOOD_AMENITIES = {"restaurant", "cafe", "fast_food", "food_court", "bar", "pub"}
TRANSIT_AMENITIES = {"bus_station", "ferry_terminal"}
PARK_LEISURE = {"park", "garden", "playground"}


@dataclass(frozen=True)
class OsmFetchResult:
    output_path: Path
    neighbourhoods: int
    rows_written: int

    def __str__(self) -> str:
        return (
            f"OSM POI features written to {self.output_path}. "
            f"Neighbourhoods: {self.neighbourhoods}; rows: {self.rows_written}."
        )


def _pd():
    try:
        import pandas as pd
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "pandas is required for OSM feature generation. "
            'Install the project with `pip install -e ".[dev]"`.'
        ) from exc
    return pd


def _find_listings_path(raw_root: Path) -> Path | None:
    airbnb_dir = raw_root / "inside_airbnb_bangkok"
    candidates = sorted(airbnb_dir.glob("listings*.csv")) + sorted(
        airbnb_dir.glob("listings*.csv.gz")
    )
    return candidates[0] if candidates else None


def load_neighbourhood_centroids(listings_path: Path, max_neighbourhoods: int | None = None):
    """Load neighborhood centroids from Inside Airbnb-style listing data."""

    pd = _pd()
    listings = normalize_columns(safe_read_csv(listings_path, low_memory=False))
    if "neighbourhood_cleansed" in listings.columns and "neighbourhood" not in listings.columns:
        listings = listings.rename(columns={"neighbourhood_cleansed": "neighbourhood"})
    required = {"neighbourhood", "latitude", "longitude"}
    missing = sorted(required - set(listings.columns))
    if missing:
        raise ValueError(f"Listings file is missing required columns: {', '.join(missing)}.")
    listings["latitude"] = pd.to_numeric(listings["latitude"], errors="coerce")
    listings["longitude"] = pd.to_numeric(listings["longitude"], errors="coerce")
    centroids = (
        listings.dropna(subset=["neighbourhood", "latitude", "longitude"])
        .groupby("neighbourhood", as_index=False)
        .agg(latitude=("latitude", "mean"), longitude=("longitude", "mean"))
        .sort_values("neighbourhood")
    )
    if max_neighbourhoods:
        centroids = centroids.head(max_neighbourhoods)
    if centroids.empty:
        raise ValueError("No valid neighbourhood centroids found in listings file.")
    return centroids


def build_overpass_query(latitude: float, longitude: float, radius_meters: int) -> str:
    """Build a compact Overpass query for the POI categories used by location scoring."""

    lat = f"{float(latitude):.6f}"
    lon = f"{float(longitude):.6f}"
    radius = int(radius_meters)
    return f"""
[out:json][timeout:25];
(
  nwr(around:{radius},{lat},{lon})["amenity"~"restaurant|cafe|fast_food|food_court|bar|pub"];
  nwr(around:{radius},{lat},{lon})["shop"];
  nwr(around:{radius},{lat},{lon})["public_transport"];
  nwr(around:{radius},{lat},{lon})["railway"="station"];
  nwr(around:{radius},{lat},{lon})["highway"="bus_stop"];
  nwr(around:{radius},{lat},{lon})["amenity"~"bus_station|ferry_terminal"];
  nwr(around:{radius},{lat},{lon})["leisure"~"park|garden|playground"];
);
out center tags;
""".strip()


def fetch_overpass_json(
    query: str,
    overpass_url: str = DEFAULT_OVERPASS_URL,
    timeout_seconds: int = 60,
) -> dict[str, Any]:
    payload = urllib.parse.urlencode({"data": query}).encode("utf-8")
    request = urllib.request.Request(
        overpass_url,
        data=payload,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "urban-commerce-intelligence-platform/0.1",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
        return json.loads(response.read().decode("utf-8"))


def classify_poi(tags: dict[str, Any]) -> set[str]:
    categories = set()
    amenity = str(tags.get("amenity", "")).lower()
    leisure = str(tags.get("leisure", "")).lower()
    if amenity in FOOD_AMENITIES:
        categories.add("food")
    if tags.get("shop"):
        categories.add("retail")
    if (
        tags.get("public_transport")
        or tags.get("railway") == "station"
        or tags.get("highway") == "bus_stop"
        or amenity in TRANSIT_AMENITIES
    ):
        categories.add("transit")
    if leisure in PARK_LEISURE:
        categories.add("park")
    return categories


def count_poi_categories(overpass_payload: dict[str, Any]) -> dict[str, int]:
    elements = overpass_payload.get("elements", [])
    seen_ids = set()
    counts = {
        "poi_count_total": 0,
        "food_count": 0,
        "retail_count": 0,
        "transit_count": 0,
        "park_count": 0,
    }
    for element in elements:
        element_id = (element.get("type"), element.get("id"))
        if element_id in seen_ids:
            continue
        seen_ids.add(element_id)
        counts["poi_count_total"] += 1
        categories = classify_poi(element.get("tags", {}))
        for category in categories:
            counts[f"{category}_count"] += 1
    return counts


def fetch_osm_poi_features(
    raw_root: Path,
    listings_path: Path | None = None,
    output_path: Path | None = None,
    radius_meters: int = 1000,
    max_neighbourhoods: int | None = None,
    overpass_url: str = DEFAULT_OVERPASS_URL,
    timeout_seconds: int = 60,
    sleep_seconds: float = 1.0,
) -> OsmFetchResult:
    """Fetch OSM POI counts around listing-derived neighborhood centroids."""

    pd = _pd()
    listings_path = listings_path or _find_listings_path(raw_root)
    if listings_path is None:
        raise ValueError(
            "No Inside Airbnb listings file found. Provide --listings-path or place "
            "listings.csv/listings.csv.gz under data/raw/inside_airbnb_bangkok."
        )
    output_path = output_path or raw_root / "osm" / "poi_features.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    centroids = load_neighbourhood_centroids(listings_path, max_neighbourhoods=max_neighbourhoods)

    rows = []
    for index, row in centroids.iterrows():
        query = build_overpass_query(row["latitude"], row["longitude"], radius_meters)
        payload = fetch_overpass_json(
            query,
            overpass_url=overpass_url,
            timeout_seconds=timeout_seconds,
        )
        counts = count_poi_categories(payload)
        rows.append({"neighbourhood": row["neighbourhood"], **counts})
        if sleep_seconds > 0 and index != centroids.index[-1]:
            time.sleep(sleep_seconds)

    output = pd.DataFrame(rows)
    output.to_csv(output_path, index=False)
    return OsmFetchResult(
        output_path=output_path,
        neighbourhoods=len(centroids),
        rows_written=len(output),
    )

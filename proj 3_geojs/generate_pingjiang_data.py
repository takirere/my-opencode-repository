#!/usr/bin/env python3
"""
generate_pingjiang_data.py

Install dependencies first:
    pip install osmnx geopandas networkx shapely pyproj fiona

This script downloads real OSM data for Suzhou Pingjiang historic area,
calculates Space Syntax-style integration (via closeness centrality), and
exports three GeoJSON files in WGS84 (EPSG:4326):

    - roads.json
    - waterways.json
    - buildings.json
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Dict, Tuple

import geopandas as gpd
import networkx as nx
import osmnx as ox
import pandas as pd


# -----------------------------------------------------------------------------
# 1) Bounding box constants (easy to tweak)
# -----------------------------------------------------------------------------
BBOX_NORTH = 31.320
BBOX_SOUTH = 31.305
BBOX_EAST = 120.635
BBOX_WEST = 120.620


# -----------------------------------------------------------------------------
# 2) Output filenames
# -----------------------------------------------------------------------------
ROADS_FILENAME = "roads.json"
WATERWAYS_FILENAME = "waterways.json"
BUILDINGS_FILENAME = "buildings.json"

DEFAULT_NAME_BY_TYPE = {
    "bridge": "未知桥梁",
    "historic": "未知古迹",
    "shop": "未知商铺",
}

# Optional Overpass endpoints (OSM data source) for fallback retries.
# OSMnx expects API base URL ending with /api.
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api",
    "https://overpass.kumi.systems/api",
]

# Request timeout seconds for each Overpass query.
OVERPASS_TIMEOUT = 240


def ensure_wgs84(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Ensure GeoDataFrame uses EPSG:4326."""
    if gdf.empty:
        if gdf.crs is None:
            gdf = gdf.set_crs(epsg=4326, allow_override=True)
        return gdf

    if gdf.crs is None:
        gdf = gdf.set_crs(epsg=4326, allow_override=True)
    elif gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs(epsg=4326)

    return gdf


def graph_from_bbox_compat(
    north: float,
    south: float,
    east: float,
    west: float,
    network_type: str = "walk",
): 
    """Version-compatible wrapper for osmnx.graph_from_bbox."""
    try:
        # OSMnx v1 style
        return ox.graph_from_bbox(
            north=north,
            south=south,
            east=east,
            west=west,
            network_type=network_type,
            simplify=True,
        )
    except TypeError:
        # OSMnx v2 accepts bbox tuple in (west, south, east, north)
        return ox.graph_from_bbox(
            bbox=(west, south, east, north),
            network_type=network_type,
            simplify=True,
        )


def features_from_bbox_compat(
    north: float,
    south: float,
    east: float,
    west: float,
    tags: Dict,
) -> gpd.GeoDataFrame:
    """Version-compatible wrapper for osmnx.features_from_bbox."""
    try:
        # OSMnx v1 style
        return ox.features_from_bbox(
            north=north,
            south=south,
            east=east,
            west=west,
            tags=tags,
        )
    except TypeError:
        # OSMnx v2 accepts bbox tuple in (west, south, east, north)
        return ox.features_from_bbox(
            bbox=(west, south, east, north),
            tags=tags,
        )


def graph_to_undirected_compat(graph):
    """Convert OSMnx graph to undirected graph (version-compatible)."""
    if hasattr(ox, "convert") and hasattr(ox.convert, "to_undirected"):
        return ox.convert.to_undirected(graph)
    return ox.utils_graph.get_undirected(graph)


def graph_to_edges_gdf_compat(graph) -> gpd.GeoDataFrame:
    """Convert graph to edge GeoDataFrame (version-compatible)."""
    if hasattr(ox, "graph_to_gdfs"):
        return ox.graph_to_gdfs(graph, nodes=False, fill_edge_geometry=True)
    return ox.convert.graph_to_gdfs(graph, nodes=False, fill_edge_geometry=True)


def normalize_0_1(series):
    """Min-max normalize a numeric Series to [0, 1]."""
    s = series.fillna(0.0)
    min_v = float(s.min())
    max_v = float(s.max())
    if max_v - min_v == 0:
        return s * 0.0
    return (s - min_v) / (max_v - min_v)


def run_with_overpass_fallback(
    task_name: str,
    fetch_callable,
    allow_no_match: bool = False,
    empty_result=None,
):
    """Run an OSM fetch function with multiple Overpass endpoints and retries."""
    errors = []
    retries_per_endpoint = 2

    for endpoint in OVERPASS_ENDPOINTS:
        ox.settings.overpass_url = endpoint
        ox.settings.requests_timeout = OVERPASS_TIMEOUT
        ox.settings.overpass_rate_limit = False
        ox.settings.use_cache = True

        for attempt in range(1, retries_per_endpoint + 1):
            try:
                print(f"{task_name} -> endpoint={endpoint}, attempt={attempt}")
                return fetch_callable()
            except Exception as exc:  # pragma: no cover (network-dependent)
                if allow_no_match and "No matching features" in str(exc):
                    print(f"{task_name}: no matching features, exporting empty result.")
                    return empty_result

                err_text = f"endpoint={endpoint}, attempt={attempt}, error={exc}"
                errors.append(err_text)
                print(f"{task_name} failed: {err_text}")
                if attempt < retries_per_endpoint:
                    time.sleep(2)

    raise RuntimeError(
        f"All Overpass endpoints failed for {task_name}. "
        f"Collected errors: {' | '.join(errors)}"
    )


def export_roads(output_dir: Path, bbox: Tuple[float, float, float, float]) -> None:
    """Download walk network, compute integration, map to edges, export roads.json."""
    north, south, east, west = bbox

    print("[1/3] Downloading walk network...")
    graph = run_with_overpass_fallback(
        task_name="[1/3] walk network",
        fetch_callable=lambda: graph_from_bbox_compat(
            north=north,
            south=south,
            east=east,
            west=west,
            network_type="walk",
        ),
    )

    print("[1/3] Converting to undirected graph...")
    undirected_graph = graph_to_undirected_compat(graph)

    print("[1/3] Calculating node closeness centrality (Integration)...")
    node_integration = nx.closeness_centrality(undirected_graph)

    print("[1/3] Mapping node integration to edges...")
    edges = graph_to_edges_gdf_compat(undirected_graph).reset_index()
    edges = ensure_wgs84(edges)

    edges["integration"] = (
        edges.apply(
            lambda row: (node_integration.get(row["u"], 0.0) + node_integration.get(row["v"], 0.0)) / 2.0,
            axis=1,
        )
        .fillna(0.0)
        .astype(float)
    )

    edges["integration"] = normalize_0_1(edges["integration"]).fillna(0.0)

    # Keep only front-end friendly columns
    roads_out = edges[["geometry", "integration"]].copy()
    roads_out = roads_out[roads_out.geometry.notna()].copy()
    roads_out = roads_out[~roads_out.geometry.is_empty].copy()
    roads_out = ensure_wgs84(roads_out)

    roads_path = output_dir / ROADS_FILENAME
    roads_out.to_file(roads_path, driver="GeoJSON")
    print(f"[1/3] Exported: {roads_path}")


def export_waterways(output_dir: Path, bbox: Tuple[float, float, float, float]) -> None:
    """Download water features and export waterways.json (geometry only)."""
    north, south, east, west = bbox

    print("[2/3] Downloading waterways...")
    tags = {"waterway": True, "natural": "water"}
    waterways = run_with_overpass_fallback(
        task_name="[2/3] waterways",
        fetch_callable=lambda: features_from_bbox_compat(
            north=north,
            south=south,
            east=east,
            west=west,
            tags=tags,
        ),
        allow_no_match=True,
        empty_result=gpd.GeoDataFrame(geometry=[], crs="EPSG:4326"),
    )

    if waterways.empty:
        waterways_out = gpd.GeoDataFrame(geometry=[], crs="EPSG:4326")
    else:
        waterways_out = waterways[["geometry"]].copy()
        waterways_out = waterways_out[waterways_out.geometry.notna()].copy()
        waterways_out = waterways_out[~waterways_out.geometry.is_empty].copy()

        # Keep linear/polygonal water geometries (drop points to reduce noise)
        allowed = {
            "LineString",
            "MultiLineString",
            "Polygon",
            "MultiPolygon",
        }
        waterways_out = waterways_out[waterways_out.geometry.geom_type.isin(allowed)].copy()
        waterways_out = ensure_wgs84(waterways_out)

    waterways_path = output_dir / WATERWAYS_FILENAME
    waterways_out.to_file(waterways_path, driver="GeoJSON")
    print(f"[2/3] Exported: {waterways_path}")


def polygons_to_centroids(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Convert Polygon/MultiPolygon geometries to centroids (as points)."""
    if gdf.empty:
        return gdf

    gdf = ensure_wgs84(gdf)
    poly_mask = gdf.geometry.geom_type.isin(["Polygon", "MultiPolygon"])
    if not poly_mask.any():
        return gdf

    # Compute centroids in projected CRS to avoid geographic centroid distortion.
    projected = gdf.to_crs(epsg=3857)
    projected.loc[poly_mask, "geometry"] = projected.loc[poly_mask, "geometry"].centroid
    return projected.to_crs(epsg=4326)


def empty_poi_gdf() -> gpd.GeoDataFrame:
    """Create an empty GeoDataFrame with standardized POI schema."""
    return gpd.GeoDataFrame(columns=["type", "name", "geometry"], geometry="geometry", crs="EPSG:4326")


def prepare_poi_category(raw: gpd.GeoDataFrame, poi_type: str) -> gpd.GeoDataFrame:
    """Keep only type/name/geometry fields for one POI category."""
    if raw.empty:
        return empty_poi_gdf()

    cols = ["geometry"]
    if "name" in raw.columns:
        cols.append("name")

    out = raw[cols].copy()
    if "name" not in out.columns:
        out["name"] = None

    out["type"] = poi_type
    out = out[["type", "name", "geometry"]]
    out = gpd.GeoDataFrame(out, geometry="geometry", crs=raw.crs)
    out = out[out.geometry.notna()].copy()
    out = out[~out.geometry.is_empty].copy()
    return out


def fill_default_names(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Fill missing/blank names by type-specific Chinese defaults."""
    if gdf.empty:
        return gdf

    out = gdf.copy()
    out["name"] = out["name"].astype(str).str.strip()
    invalid_name = out["name"].isin(["", "nan", "NaN", "None", "null"])
    fallback = out["type"].map(DEFAULT_NAME_BY_TYPE).fillna("未知地点")
    out.loc[invalid_name, "name"] = fallback[invalid_name]
    return out


def export_buildings(output_dir: Path, bbox: Tuple[float, float, float, float]) -> None:
    """Download bridge/historic/shop POIs and export buildings.json."""
    north, south, east, west = bbox

    print("[3/3] Downloading bridges...")
    bridges = run_with_overpass_fallback(
        task_name="[3/3] bridges",
        fetch_callable=lambda: features_from_bbox_compat(
            north=north,
            south=south,
            east=east,
            west=west,
            tags={"bridge": "yes"},
        ),
        allow_no_match=True,
        empty_result=empty_poi_gdf(),
    )

    print("[3/3] Downloading historic/tourism POIs...")
    historic = run_with_overpass_fallback(
        task_name="[3/3] historic",
        fetch_callable=lambda: features_from_bbox_compat(
            north=north,
            south=south,
            east=east,
            west=west,
            tags={"historic": True, "tourism": ["museum", "attraction", "viewpoint"]},
        ),
        allow_no_match=True,
        empty_result=empty_poi_gdf(),
    )

    print("[3/3] Downloading shop/amenity POIs...")
    shops = run_with_overpass_fallback(
        task_name="[3/3] shops",
        fetch_callable=lambda: features_from_bbox_compat(
            north=north,
            south=south,
            east=east,
            west=west,
            tags={"amenity": ["cafe", "restaurant", "fast_food", "bar"], "shop": True},
        ),
        allow_no_match=True,
        empty_result=empty_poi_gdf(),
    )

    frames = []

    bridge_out = prepare_poi_category(bridges, poi_type="bridge")
    if not bridge_out.empty:
        frames.append(bridge_out)

    historic_out = prepare_poi_category(historic, poi_type="historic")
    if not historic_out.empty:
        frames.append(historic_out)

    shop_out = prepare_poi_category(shops, poi_type="shop")
    if not shop_out.empty:
        frames.append(shop_out)

    if not frames:
        out = empty_poi_gdf()
    else:
        out = gpd.GeoDataFrame(
            pd.concat(frames, ignore_index=True),
            geometry="geometry",
        )
        out = out[out.geometry.notna()].copy()
        out = out[~out.geometry.is_empty].copy()
        out = polygons_to_centroids(out)
        out = ensure_wgs84(out)
        out["type"] = out["type"].fillna("historic").astype(str)
        out = fill_default_names(out)
        out = out[["type", "name", "geometry"]].copy()

    buildings_path = output_dir / BUILDINGS_FILENAME
    out.to_file(buildings_path, driver="GeoJSON")
    print(f"[3/3] Exported: {buildings_path}")


def main() -> None:
    output_dir = Path.cwd()
    output_dir.mkdir(parents=True, exist_ok=True)

    bbox = (BBOX_NORTH, BBOX_SOUTH, BBOX_EAST, BBOX_WEST)

    print("Generating Pingjiang datasets with bbox:")
    print(f"  north={BBOX_NORTH}, south={BBOX_SOUTH}, east={BBOX_EAST}, west={BBOX_WEST}")

    export_roads(output_dir=output_dir, bbox=bbox)
    export_waterways(output_dir=output_dir, bbox=bbox)
    export_buildings(output_dir=output_dir, bbox=bbox)

    print("Done. GeoJSON files are ready:")
    print(f"  - {output_dir / ROADS_FILENAME}")
    print(f"  - {output_dir / WATERWAYS_FILENAME}")
    print(f"  - {output_dir / BUILDINGS_FILENAME}")


if __name__ == "__main__":
    main()

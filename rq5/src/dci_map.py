"""
Map-match per-second DCI points onto OpenStreetMap road/cycleway segments
and build an interactive Folium comfort map.

Matching (Task 2 upgrade)
-------------------------
Per ride, in time order:
  1. Filter by speed and optional horizontalAccuracy
  2. Estimate travel heading from consecutive GPS (fallback: Location.bearing)
  3. Top-K OSM edge candidates within a search radius (metric CRS EPSG:25832)
  4. Score by distance + heading alignment + light same-edge continuity
  5. Slice the chosen parent edge into fixed-length sub-segments (default 20 m)

Aggregation (anti-dominance)
----------------------------
For each sub-segment:
  1. mean within (userId, uploadId)   — ride-level
  2. mean of ride means within userId — user-level
  3. mean across users                — segment score

Usage (notebook):
    import dci_map as dm
    edges = dm.fetch_osm_edges(bbox, cache_dir)
    matched = dm.match_points_topk(dci_df, edges)
    seg = dm.aggregate_subsegments(matched)
    fmap = dm.comfort_map(seg, edges, matched=matched)
    fmap.save("maps/dci_segments.html")
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import folium
import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import STRtree
from shapely.geometry import LineString, Point
from shapely.ops import substring

# Metric CRS for Copenhagen / Denmark (metres)
METRIC_CRS = "EPSG:25832"

# Matching defaults
MAX_MATCH_M = 25.0          # search / hard distance radius (m)
TOP_K = 5
MAX_HORIZONTAL_ACCURACY_M = 15.0
SUBSEG_LEN_M = 20.0         # in {10, 20, 25}
MIN_STEP_M = 1.0            # below this, heading from GPS step is unreliable
CONTINUITY_GAP_S = 5.0
CONTINUITY_GAP_M = 40.0
W_DIST = 1.0
W_HEADING = 0.8
W_CONTINUITY = 0.25
HEADING_FOLD_90 = True      # True: bidirectional; False: fold to [0,180]

# Coverage thresholds
MIN_OBS = 3
MIN_RIDES = 1

# Highway tags kept as candidate riding surface
CUSTOM_FILTER = (
    '["highway"~"cycleway|path|footway|residential|tertiary|secondary|'
    'primary|unclassified|living_street|service|track"]'
)

# Continuous comfort colour scale: low (rough/red) → high (smooth/blue-green)
COMFORT_STOPS = [
    (0.0, "#c0392b"),
    (0.35, "#e67e22"),
    (0.55, "#f1c40f"),
    (0.75, "#27ae60"),
    (1.0, "#1a5276"),
]
LOW_COVERAGE_COLOR = "#9e9e9e"
UNMATCHED_COLOR = "#bbbbbb"


# ---------------------------------------------------------------------------
# OSM fetch + cache
# ---------------------------------------------------------------------------

def bbox_from_points(df, pad_deg=0.002):
    """(north, south, east, west) padded around lat/lon columns."""
    lat = df["latitude"].dropna()
    lon = df["longitude"].dropna()
    return (
        float(lat.max()) + pad_deg,
        float(lat.min()) - pad_deg,
        float(lon.max()) + pad_deg,
        float(lon.min()) - pad_deg,
    )


def _bbox_key(bbox):
    n, s, e, w = bbox
    raw = f"{n:.5f}_{s:.5f}_{e:.5f}_{w:.5f}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def load_cykeldata_edges(
    shp_path,
    status_keep=("Eksisterende",),
    bbox=None,
):
    """
    Load Copenhagen cycle infrastructure shapefile as matching targets.

    Normalises to the same columns used by OSM edges:
      edge_id, osmid, name, highway, geometry, length_m
    plus original attrs: status, kategori, under_kate, rute_nr, kommune.

    status_keep: keep only these statuses (default: existing infrastructure).
    bbox: optional (north, south, east, west) to clip features.
    """
    shp_path = Path(shp_path)
    gdf = gpd.read_file(shp_path)
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")
    else:
        gdf = gdf.to_crs("EPSG:4326")

    if status_keep is not None and "status" in gdf.columns:
        gdf = gdf[gdf["status"].isin(list(status_keep))].copy()

    if bbox is not None:
        north, south, east, west = bbox
        # coarse bbox filter
        minx, miny, maxx, maxy = gdf.total_bounds
        gdf = gdf.cx[west:east, south:north].copy()

    gdf = gdf[gdf.geometry.notna()].copy()
    gdf["edge_id"] = gdf["id"].map(lambda x: f"cykel_{x}")
    gdf["osmid"] = gdf["id"].astype(str)
    gdf["name"] = gdf["rutenavn"] if "rutenavn" in gdf.columns else None
    gdf["highway"] = gdf["kategori"] if "kategori" in gdf.columns else None

    metric = gdf.to_crs(METRIC_CRS)
    gdf["length_m"] = metric.length.to_numpy()

    keep = [
        "edge_id", "osmid", "name", "highway", "geometry", "length_m",
        "status", "kategori", "under_kate", "rute_nr", "kommune",
    ]
    keep = [c for c in keep if c in gdf.columns or c == "geometry"]
    # always keep required
    for c in ("edge_id", "osmid", "name", "highway", "length_m"):
        if c not in gdf.columns:
            gdf[c] = None
    out = gdf[[c for c in [
        "edge_id", "osmid", "name", "highway", "geometry", "length_m",
        "status", "kategori", "under_kate", "rute_nr", "kommune",
    ] if c in gdf.columns]].reset_index(drop=True)
    return out


def fetch_osm_edges(bbox, cache_dir, custom_filter=CUSTOM_FILTER, force=False):
    """
    Download OSM graph edges for bbox=(north, south, east, west).
    Cached as GeoJSON under cache_dir so Overpass is not hit repeatedly.
    Returns GeoDataFrame in EPSG:4326 with columns: edge_id, osmid, name,
    highway, geometry (LineString), length_m.
    """
    import osmnx as ox

    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = _bbox_key(bbox)
    cache_path = cache_dir / f"osm_edges_{key}.geojson"
    meta_path = cache_dir / f"osm_edges_{key}.json"

    if cache_path.exists() and not force:
        edges = gpd.read_file(cache_path)
        return edges

    north, south, east, west = bbox
    G = ox.graph_from_bbox(
        bbox=(west, south, east, north),  # osmnx 2.x: (left, bottom, right, top)
        custom_filter=custom_filter,
        simplify=True,
        retain_all=True,
    )
    edges = ox.graph_to_gdfs(G, nodes=False, edges=True).reset_index()
    # One row per undirected geometric edge; keep useful attributes.
    edges["edge_id"] = (
        edges["u"].astype(str) + "_" + edges["v"].astype(str) + "_"
        + edges["key"].astype(str)
    )

    def _first_str(x):
        if isinstance(x, list):
            return str(x[0]) if x else None
        if x is None or (isinstance(x, float) and np.isnan(x)):
            return None
        return str(x)

    for col in ("name", "highway", "osmid"):
        if col not in edges.columns:
            edges[col] = None
        else:
            edges[col] = edges[col].map(_first_str)

    # Project to metric CRS for length, keep WGS84 geometry for maps.
    metric = edges.to_crs(edges.estimate_utm_crs())
    edges = edges[["edge_id", "osmid", "name", "highway", "geometry"]].copy()
    edges["length_m"] = metric.length.to_numpy()
    edges = edges[edges.geometry.notna()].copy()
    edges = edges[edges.geometry.geom_type.isin(["LineString", "MultiLineString"])]
    edges = edges.reset_index(drop=True)

    edges.to_file(cache_path, driver="GeoJSON")
    meta_path.write_text(json.dumps({
        "bbox": {"north": north, "south": south, "east": east, "west": west},
        "n_edges": len(edges),
        "filter": custom_filter,
    }, indent=2))
    return edges


# ---------------------------------------------------------------------------
# GPS filters, heading, top-K matching, sub-segments
# ---------------------------------------------------------------------------

def edges_metric(edges, crs=METRIC_CRS):
    """Copy of edges projected to metric CRS with LineString geometries only."""
    em = edges.to_crs(crs).reset_index(drop=True).copy()
    # Explode MultiLineString → keep longest part as the riding geometry proxy
    rows = []
    for _, r in em.iterrows():
        g = r.geometry
        if g is None or g.is_empty:
            continue
        if g.geom_type == "MultiLineString":
            g = max(g.geoms, key=lambda x: x.length)
        if g.geom_type != "LineString" or g.length <= 0:
            continue
        rec = r.to_dict()
        rec["geometry"] = g
        rec["length_m"] = float(g.length)
        rows.append(rec)
    return gpd.GeoDataFrame(rows, crs=crs)


def filter_points_for_matching(
    points,
    min_speed_kmh=5.0,
    max_speed_kmh=40.0,
    max_horizontal_accuracy_m=MAX_HORIZONTAL_ACCURACY_M,
):
    """
    Keep points with valid lat/lon and speed in [min, max].
    If horizontalAccuracy is present, drop fixes worse than the threshold.
    Returns (kept_df, drop_counts dict).
    """
    pts = points.copy()
    n0 = len(pts)
    drops = {"input": n0, "no_gps": 0, "speed": 0, "horizontalAccuracy": 0, "kept": 0}

    gps_ok = pts["latitude"].notna() & pts["longitude"].notna()
    drops["no_gps"] = int((~gps_ok).sum())
    pts = pts[gps_ok]

    speed_ok = pts["speed_kmh"].between(min_speed_kmh, max_speed_kmh, inclusive="both")
    drops["speed"] = int((~speed_ok).sum())
    pts = pts[speed_ok]

    if "horizontalAccuracy" in pts.columns and max_horizontal_accuracy_m is not None:
        # Keep rows with missing accuracy (older tables) OR accuracy <= threshold
        acc = pts["horizontalAccuracy"]
        acc_ok = acc.isna() | (acc <= max_horizontal_accuracy_m)
        drops["horizontalAccuracy"] = int((~acc_ok).sum())
        pts = pts[acc_ok]
    drops["kept"] = int(len(pts))
    return pts.reset_index(drop=True), drops


def _bearing_deg(lon1, lat1, lon2, lat2):
    """Forward azimuth in degrees [0, 360) from point 1 → 2 (WGS84 approx)."""
    φ1, φ2 = math.radians(lat1), math.radians(lat2)
    Δλ = math.radians(lon2 - lon1)
    x = math.sin(Δλ) * math.cos(φ2)
    y = math.cos(φ1) * math.sin(φ2) - math.sin(φ1) * math.cos(φ2) * math.cos(Δλ)
    return (math.degrees(math.atan2(x, y)) + 360.0) % 360.0


def _haversine_m(lon1, lat1, lon2, lat2):
    r = 6371000.0
    φ1, φ2 = math.radians(lat1), math.radians(lat2)
    Δφ = φ2 - φ1
    Δλ = math.radians(lon2 - lon1)
    a = math.sin(Δφ / 2) ** 2 + math.cos(φ1) * math.cos(φ2) * math.sin(Δλ / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def add_travel_heading(points, min_step_m=MIN_STEP_M):
    """
    Per-ride chronological travel heading (degrees) and step distance (m).
    Prefer consecutive GPS displacement; fall back to Location.bearing.
    """
    out = points.copy()
    out["travel_heading_deg"] = np.nan
    out["step_m"] = np.nan
    out["heading_source"] = None

    if "t_sec" not in out.columns:
        out["t_sec"] = np.arange(len(out))

    pieces = []
    for _, ride in out.groupby("uploadId", sort=False):
        r = ride.sort_values("t_sec").copy()
        lat = r["latitude"].to_numpy(float)
        lon = r["longitude"].to_numpy(float)
        heading = np.full(len(r), np.nan)
        step = np.full(len(r), np.nan)
        source = np.array([None] * len(r), dtype=object)
        bearing = (
            r["bearing"].to_numpy(float) if "bearing" in r.columns
            else np.full(len(r), np.nan)
        )

        for i in range(len(r)):
            # Prefer forward step; else backward step
            d_fwd = d_back = np.nan
            h_fwd = h_back = np.nan
            if i + 1 < len(r):
                d_fwd = _haversine_m(lon[i], lat[i], lon[i + 1], lat[i + 1])
                if d_fwd >= min_step_m:
                    h_fwd = _bearing_deg(lon[i], lat[i], lon[i + 1], lat[i + 1])
            if i - 1 >= 0:
                d_back = _haversine_m(lon[i - 1], lat[i - 1], lon[i], lat[i])
                if d_back >= min_step_m:
                    h_back = _bearing_deg(lon[i - 1], lat[i - 1], lon[i], lat[i])

            if np.isfinite(h_fwd):
                heading[i] = h_fwd
                step[i] = d_fwd
                source[i] = "gps_fwd"
            elif np.isfinite(h_back):
                heading[i] = h_back
                step[i] = d_back
                source[i] = "gps_back"
            elif np.isfinite(bearing[i]):
                heading[i] = float(bearing[i]) % 360.0
                step[i] = d_fwd if np.isfinite(d_fwd) else (d_back if np.isfinite(d_back) else np.nan)
                source[i] = "loc_bearing"

        r["travel_heading_deg"] = heading
        r["step_m"] = step
        r["heading_source"] = source
        pieces.append(r)

    return pd.concat(pieces, ignore_index=True) if pieces else out


def _angle_diff_deg(a, b, fold_90=HEADING_FOLD_90):
    """Smallest angular difference; optionally fold into [0, 90] for bidirectional edges."""
    if not (np.isfinite(a) and np.isfinite(b)):
        return np.nan
    d = abs((a - b + 180.0) % 360.0 - 180.0)  # [0, 180]
    if fold_90:
        d = min(d, 180.0 - d)
    return float(d)


def _edge_tangent_deg(line: LineString, along_m: float, eps=1.0):
    """Local tangent bearing (degrees) of `line` near chainage `along_m`."""
    L = line.length
    a0 = max(0.0, min(L, along_m) - eps)
    a1 = max(0.0, min(L, along_m) + eps)
    if a1 <= a0:
        a1 = min(L, a0 + 1e-3)
    p0 = line.interpolate(a0)
    p1 = line.interpolate(a1)
    # Projected CRS: x easting, y northing → atan2(dx, dy) like navigation bearing
    dx, dy = p1.x - p0.x, p1.y - p0.y
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return np.nan
    return (math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0


def match_points_topk(
    points,
    edges,
    k=TOP_K,
    max_match_m=MAX_MATCH_M,
    max_horizontal_accuracy_m=MAX_HORIZONTAL_ACCURACY_M,
    subseg_len_m=SUBSEG_LEN_M,
    w_dist=W_DIST,
    w_heading=W_HEADING,
    w_continuity=W_CONTINUITY,
    fold_heading_90=HEADING_FOLD_90,
    crs=METRIC_CRS,
):
    """
    Per-ride top-K edge matching with heading + continuity, then 10–25 m sub-segments.

    Returns (matched_df, filter_drops). Diagnostic columns include:
      osm_edge_id, dist_to_edge_m, heading_diff_deg, prev_edge_same,
      along_m, subseg_idx, subseg_id, match_cost, matched
    Also sets edge_id / match_dist_m aliases for older callers.
    """
    filtered, drops = filter_points_for_matching(
        points, max_horizontal_accuracy_m=max_horizontal_accuracy_m,
    )
    filtered = add_travel_heading(filtered)

    empty_cols = {
        "osm_edge_id": pd.NA, "edge_id": pd.NA, "dist_to_edge_m": np.nan,
        "match_dist_m": np.nan, "heading_diff_deg": np.nan, "prev_edge_same": False,
        "along_m": np.nan, "subseg_idx": pd.NA, "subseg_id": pd.NA,
        "match_cost": np.nan, "matched": False, "edge_tangent_deg": np.nan,
    }
    if filtered.empty:
        out = filtered.copy()
        for c, v in empty_cols.items():
            out[c] = v
        return out, drops

    em = edges_metric(edges, crs=crs)
    geoms = list(em.geometry)
    edge_ids = em["edge_id"].to_numpy()
    tree = STRtree(geoms)

    gpts = gpd.GeoDataFrame(
        filtered,
        geometry=[Point(xy) for xy in zip(filtered["longitude"], filtered["latitude"])],
        crs="EPSG:4326",
    ).to_crs(crs)

    results = []
    for upload_id, ride in gpts.groupby("uploadId", sort=False):
        ride = ride.sort_values("t_sec")
        prev_edge = None
        prev_t = None
        prev_pt = None

        for idx, row in ride.iterrows():
            pt = row.geometry
            # Candidate indices within radius
            cand_idx = tree.query(pt.buffer(max_match_m), predicate="intersects")
            if len(cand_idx) == 0:
                # Fallback: nearest whatever exists, still may fail distance gate
                cand_idx = tree.query_nearest(pt, return_distance=False)
                cand_idx = np.atleast_1d(cand_idx)

            # Rank by distance first, keep top-K within radius, then score.
            dist_ranked = []
            for ci in np.unique(np.asarray(cand_idx, dtype=int)):
                line = geoms[int(ci)]
                dist = float(pt.distance(line))
                if dist <= max_match_m:
                    dist_ranked.append((dist, int(ci)))
            dist_ranked.sort(key=lambda x: x[0])
            dist_ranked = dist_ranked[: max(1, int(k))]

            cands = []
            for dist, ci in dist_ranked:
                line = geoms[ci]
                along = float(line.project(pt))
                tang = _edge_tangent_deg(line, along)
                hdg = row.get("travel_heading_deg", np.nan)
                moving = (
                    pd.notna(row.get("speed_kmh")) and float(row["speed_kmh"]) >= 5.0
                    and pd.notna(row.get("step_m")) and float(row["step_m"]) >= MIN_STEP_M
                )
                if moving and np.isfinite(hdg) and np.isfinite(tang):
                    hdiff = _angle_diff_deg(hdg, tang, fold_90=fold_heading_90)
                else:
                    hdiff = 0.0  # do not penalise when stationary / unknown

                same = prev_edge is not None and edge_ids[ci] == prev_edge
                gap_ok = False
                if same and prev_t is not None and prev_pt is not None:
                    dt = abs(float(row["t_sec"]) - float(prev_t))
                    dd = float(pt.distance(prev_pt))
                    gap_ok = (dt <= CONTINUITY_GAP_S) or (dd <= CONTINUITY_GAP_M)
                cont = 1.0 if (same and gap_ok) else 0.0

                cost = (
                    w_dist * (dist / max_match_m)
                    + w_heading * (hdiff / (90.0 if fold_heading_90 else 180.0))
                    - w_continuity * cont
                )
                cands.append((cost, dist, hdiff, along, tang, cont, ci))

            rec = row.drop(labels=["geometry"]).to_dict()
            if not cands:
                rec.update({
                    "osm_edge_id": pd.NA, "edge_id": pd.NA,
                    "dist_to_edge_m": np.nan, "match_dist_m": np.nan,
                    "heading_diff_deg": np.nan, "prev_edge_same": False,
                    "along_m": np.nan, "subseg_idx": pd.NA, "subseg_id": pd.NA,
                    "match_cost": np.nan, "matched": False, "edge_tangent_deg": np.nan,
                })
                results.append(rec)
                prev_edge = None
                prev_t = row["t_sec"]
                prev_pt = pt
                continue

            cands.sort(key=lambda x: x[0])
            cost, dist, hdiff, along, tang, cont, ci = cands[0]
            eid = edge_ids[ci]
            sub_i = int(along // subseg_len_m)
            rec.update({
                "osm_edge_id": eid,
                "edge_id": eid,
                "dist_to_edge_m": dist,
                "match_dist_m": dist,
                "heading_diff_deg": hdiff,
                "prev_edge_same": bool(cont > 0),
                "along_m": along,
                "subseg_idx": sub_i,
                "subseg_id": f"{eid}#{sub_i}",
                "match_cost": float(cost),
                "matched": True,
                "edge_tangent_deg": tang,
            })
            results.append(rec)
            prev_edge = eid
            prev_t = row["t_sec"]
            prev_pt = pt

    matched = pd.DataFrame(results)
    return matched, drops


def match_points_to_edges(points, edges, max_match_m=MAX_MATCH_M):
    """Backward-compatible nearest-edge snap (no heading). Prefer match_points_topk. """
    pts = points.dropna(subset=["latitude", "longitude"]).copy()
    if pts.empty:
        pts["edge_id"] = pd.NA
        pts["match_dist_m"] = np.nan
        pts["matched"] = False
        return pts

    em = edges_metric(edges)
    gpts = gpd.GeoDataFrame(
        pts.reset_index(drop=True),
        geometry=[Point(xy) for xy in zip(pts["longitude"], pts["latitude"])],
        crs="EPSG:4326",
    ).to_crs(em.crs)

    joined = gpd.sjoin_nearest(
        gpts, em[["edge_id", "geometry"]], how="left",
        distance_col="match_dist_m", max_distance=max_match_m,
    )
    joined = joined.sort_values("match_dist_m").groupby(joined.index, sort=False).first()
    out = pts.reset_index(drop=True).copy()
    out["edge_id"] = joined.reindex(out.index)["edge_id"].to_numpy()
    out["match_dist_m"] = joined.reindex(out.index)["match_dist_m"].to_numpy(dtype=float)
    out["matched"] = out["edge_id"].notna() & (out["match_dist_m"] <= max_match_m)
    out.loc[~out["matched"], "edge_id"] = pd.NA
    return out


def compare_matchers(nearest_df, topk_df):
    """Brief before/after diagnostics: heading mismatch & edge-switch rates."""
    def _switch_rate(df, edge_col="edge_id"):
        if df.empty or edge_col not in df.columns:
            return np.nan
        switches, n = 0, 0
        for _, ride in df.sort_values("t_sec").groupby("uploadId", sort=False):
            e = ride[edge_col].to_numpy()
            if len(e) < 2:
                continue
            valid = pd.notna(e[:-1]) & pd.notna(e[1:])
            switches += int(np.sum((e[:-1] != e[1:]) & valid))
            n += int(valid.sum())
        return switches / n if n else np.nan

    nearest_ok = nearest_df[nearest_df.get("matched", False)] if "matched" in nearest_df else nearest_df
    topk_ok = topk_df[topk_df["matched"]] if "matched" in topk_df else topk_df

    out = {
        "nearest_n": int(len(nearest_ok)),
        "topk_n": int(len(topk_ok)),
        "nearest_edge_switch_rate": _switch_rate(nearest_ok, "edge_id"),
        "topk_edge_switch_rate": _switch_rate(topk_ok, "osm_edge_id"),
    }
    if "heading_diff_deg" in topk_ok.columns:
        hd = topk_ok["heading_diff_deg"].dropna()
        out["topk_mean_heading_diff_deg"] = float(hd.mean()) if len(hd) else np.nan
        out["topk_pct_heading_diff_gt_45"] = float((hd > 45).mean()) if len(hd) else np.nan
        out["topk_pct_heading_diff_gt_60"] = float((hd > 60).mean()) if len(hd) else np.nan
    if "prev_edge_same" in topk_ok.columns:
        out["topk_continuity_hit_rate"] = float(topk_ok["prev_edge_same"].mean())
    return out


# ---------------------------------------------------------------------------
# Balanced sub-segment aggregation
# ---------------------------------------------------------------------------

def aggregate_subsegments(
    matched,
    value_cols=("dci_raw", "dci_star"),
    min_obs=MIN_OBS,
    min_rides=MIN_RIDES,
    id_col="subseg_id",
):
    """
    Balanced comfort scores per sub-segment (or parent edge if id_col='edge_id').
    ride mean → user mean → cross-user mean.
    """
    ok = matched[matched["matched"]].copy()
    if ok.empty or id_col not in ok.columns:
        return pd.DataFrame()

    dist_col = "dist_to_edge_m" if "dist_to_edge_m" in ok.columns else "match_dist_m"
    rows = []
    for sid, g in ok.groupby(id_col, sort=False):
        if pd.isna(sid):
            continue
        ride = (
            g.groupby(["userId", "uploadId"], observed=True)[list(value_cols)]
            .mean().reset_index()
        )
        user = (
            ride.groupby("userId", observed=True)[list(value_cols)]
            .mean().reset_index()
        )
        rec = {
            id_col: sid,
            "edge_id": g["osm_edge_id"].iloc[0] if "osm_edge_id" in g.columns else g.get("edge_id", pd.Series([pd.NA])).iloc[0],
            "subseg_idx": int(g["subseg_idx"].iloc[0]) if "subseg_idx" in g.columns and pd.notna(g["subseg_idx"].iloc[0]) else pd.NA,
            "n_obs": int(len(g)),
            "n_rides": int(g["uploadId"].nunique()),
            "n_users": int(g["userId"].nunique()),
            "mean_match_dist_m": float(g[dist_col].mean()) if dist_col in g.columns else np.nan,
            "mean_heading_diff_deg": float(g["heading_diff_deg"].mean()) if "heading_diff_deg" in g.columns else np.nan,
            "stretches": ",".join(sorted(g["stretch"].astype(str).unique())) if "stretch" in g.columns else "",
            "surfaces": ",".join(sorted(g["surface"].astype(str).unique())) if "surface" in g.columns else "",
        }
        for col in value_cols:
            rec[col] = float(user[col].mean())
            rec[f"{col}_ride_mean"] = float(ride[col].mean())
        rec["low_coverage"] = rec["n_obs"] < min_obs or rec["n_rides"] < min_rides
        rows.append(rec)
    return pd.DataFrame(rows)


def aggregate_segments(matched, value_cols=("dci_raw", "dci_star"), min_obs=MIN_OBS, min_rides=MIN_RIDES):
    """Parent OSM-edge aggregation (full edge, not 10–25 m slices)."""
    df = matched.copy()
    if "matched" not in df.columns and "edge_id" in df.columns:
        df["matched"] = df["edge_id"].notna()
    if "osm_edge_id" not in df.columns and "edge_id" in df.columns:
        df["osm_edge_id"] = df["edge_id"]
    elif "edge_id" not in df.columns and "osm_edge_id" in df.columns:
        df["edge_id"] = df["osm_edge_id"]
    seg = aggregate_subsegments(
        df, value_cols=value_cols, min_obs=min_obs, min_rides=min_rides, id_col="edge_id",
    )
    # Normalise id column name used by comfort_map / CSV consumers
    if "edge_id" in seg.columns and "subseg_id" not in seg.columns:
        seg["subseg_id"] = pd.NA
        seg["subseg_idx"] = pd.NA
    return seg


def subsegment_geometries(seg, edges, subseg_len_m=SUBSEG_LEN_M, crs=METRIC_CRS):
    """Build WGS84 LineString geometry for each subseg_id in `seg`."""
    em = edges_metric(edges, crs=crs).set_index("edge_id")
    rows = []
    for _, r in seg.iterrows():
        eid = r.get("edge_id")
        if eid not in em.index:
            continue
        line = em.loc[eid, "geometry"]
        idx = r.get("subseg_idx", 0)
        if pd.isna(idx):
            idx = 0
        idx = int(idx)
        a0 = idx * subseg_len_m
        a1 = min((idx + 1) * subseg_len_m, line.length)
        if a1 <= a0:
            continue
        geom_m = substring(line, a0, a1)
        if geom_m is None or geom_m.is_empty:
            continue
        rows.append({**r.to_dict(), "geometry": geom_m})
    if not rows:
        return gpd.GeoDataFrame(columns=list(seg.columns) + ["geometry"], crs=crs)
    gdf = gpd.GeoDataFrame(rows, crs=crs).to_crs("EPSG:4326")
    return gdf


def summarise_matching(matched, seg):
    n = len(matched)
    n_m = int(matched["matched"].sum()) if n and "matched" in matched.columns else 0
    id_col = "subseg_id" if seg is not None and "subseg_id" in getattr(seg, "columns", []) else "edge_id"
    return {
        "points_total": n,
        "points_matched": n_m,
        "points_unmatched": n - n_m,
        "match_rate": n_m / n if n else 0.0,
        "segments_with_data": int(len(seg)) if seg is not None else 0,
        "segments_low_coverage": int(seg["low_coverage"].sum()) if seg is not None and len(seg) and "low_coverage" in seg.columns else 0,
        "users": int(matched.loc[matched["matched"], "userId"].nunique()) if n_m else 0,
        "rides": int(matched.loc[matched["matched"], "uploadId"].nunique()) if n_m else 0,
        "id_col": id_col,
    }


# ---------------------------------------------------------------------------
# Folium map
# ---------------------------------------------------------------------------

def _lerp_color(t, stops=COMFORT_STOPS):
    t = float(np.clip(t, 0.0, 1.0))
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            u = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
            rgb0 = np.array([int(c0[i:i + 2], 16) for i in (1, 3, 5)])
            rgb1 = np.array([int(c1[i:i + 2], 16) for i in (1, 3, 5)])
            rgb = (rgb0 + u * (rgb1 - rgb0)).astype(int)
            return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
    return stops[-1][1]


def _popup_html(row, edge_attrs=None):
    edge_attrs = edge_attrs or {}
    name = edge_attrs.get("name") or "(unnamed)"
    hwy = edge_attrs.get("highway") or edge_attrs.get("kategori") or "?"
    status = edge_attrs.get("status")
    sid = getattr(row, "subseg_id", None)
    lines = [
        f"<b>{name}</b> <small>({hwy})</small>",
        f"status: {status}" if status else None,
        f"subseg: <code>{sid}</code>" if pd.notna(sid) else None,
        f"edge: <code>{row.edge_id}</code>",
        f"DCI* = {row.dci_star:.3f}" if pd.notna(getattr(row, "dci_star", np.nan)) else "DCI* = —",
        f"Raw DCI = {row.dci_raw:.3f}" if pd.notna(getattr(row, "dci_raw", np.nan)) else "Raw DCI = —",
        f"users={row.n_users}, rides={row.n_rides}, obs={row.n_obs}",
        f"mean heading Δ = {row.mean_heading_diff_deg:.1f}°"
        if pd.notna(getattr(row, "mean_heading_diff_deg", np.nan)) else None,
        f"stretches: {row.stretches}" if getattr(row, "stretches", None) else None,
        f"mean match dist: {row.mean_match_dist_m:.1f} m"
        if pd.notna(getattr(row, "mean_match_dist_m", np.nan)) else None,
    ]
    if getattr(row, "low_coverage", False):
        lines.append("<i>low coverage</i>")
    return "<br>".join(b for b in lines if b)


def _legend_html():
    swatches = "".join(
        f'<span style="display:inline-block;width:18px;height:10px;background:{c};'
        f'margin-right:2px"></span>'
        for _, c in COMFORT_STOPS
    )
    return (
        '<div style="position:fixed;bottom:24px;left:12px;z-index:9999;background:white;'
        'padding:8px 10px;border:1px solid #ccc;border-radius:4px;font:12px sans-serif;'
        'box-shadow:0 1px 4px rgba(0,0,0,.15)">'
        "<b>Segment comfort</b><br>"
        f'{swatches}<br>'
        '<span style="float:left">rough 0</span>'
        '<span style="float:right">smooth 1</span><br style="clear:both">'
        f'<div style="margin-top:6px">'
        f'<span style="display:inline-block;width:18px;height:6px;background:{LOW_COVERAGE_COLOR};'
        f'margin-right:6px;vertical-align:middle"></span>low coverage</div>'
        "</div>"
    )


def points_map(
    points,
    value_col="dci_star",
    max_points=8000,
    radius=3,
    sample_seed=0,
):
    """
    Folium map of georeferenced DCI points (lat/lon CircleMarkers).
    Coloured by `value_col` (default DCI*). Optional random subsample for speed.
    """
    pts = points.dropna(subset=["latitude", "longitude", value_col]).copy()
    if pts.empty:
        raise ValueError("No points with lat/lon and comfort value to plot.")
    if len(pts) > max_points:
        pts = pts.sample(max_points, random_state=sample_seed)

    fmap = folium.Map(
        location=[pts["latitude"].mean(), pts["longitude"].mean()],
        zoom_start=14,
        tiles="Esri.WorldStreetMap",
        control_scale=True,
    )
    layer = folium.FeatureGroup(name=f"GPS points ({value_col})", show=True)

    for _, row in pts.iterrows():
        val = float(row[value_col])
        color = _lerp_color(val)
        tip_bits = [
            f"<b>{value_col} = {val:.3f}</b>",
            f"raw DCI = {row.dci_raw:.3f}" if "dci_raw" in pts.columns and pd.notna(row.get("dci_raw")) else None,
            f"speed = {row.speed_kmh:.1f} km/h" if "speed_kmh" in pts.columns and pd.notna(row.get("speed_kmh")) else None,
            f"user = {row.userId}" if "userId" in pts.columns else None,
            f"ride = {str(row.uploadId)[:8]}…" if "uploadId" in pts.columns else None,
            f"t = {row.t_sec:.0f} s" if "t_sec" in pts.columns and pd.notna(row.get("t_sec")) else None,
        ]
        tip = "<br>".join(b for b in tip_bits if b)
        folium.CircleMarker(
            location=(row["latitude"], row["longitude"]),
            radius=radius,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.85,
            weight=0.5,
            tooltip=folium.Tooltip(tip, sticky=True),
            popup=folium.Popup(tip, max_width=280),
        ).add_to(layer)

    layer.add_to(fmap)
    folium.LayerControl(collapsed=False).add_to(fmap)
    fmap.get_root().html.add_child(folium.Element(_legend_html()))
    fmap.fit_bounds([
        [pts["latitude"].min(), pts["longitude"].min()],
        [pts["latitude"].max(), pts["longitude"].max()],
    ])
    return fmap



def comfort_map(
    seg,
    edges,
    value_col="dci_star",
    line_weight=6,
    show_unmatched_edges=False,
    subseg_len_m=SUBSEG_LEN_M,
    draw_subsegments=None,
    unmatched_points=None,
    unmatched_radius=3,
    show_network=False,
    network_name="Cycle network (.shp)",
    network_color="#5dade2",
    network_weight=2,
    network_opacity=0.45,
    include_raw_layer=True,
    initial_layers=None,
):
    """
    Compact Folium comfort map using GeoJSON layers (browser-friendly).

    All overlays are ON by default and listed in the layer control so they can
    be toggled. Uses one GeoJSON per layer instead of thousands of PolyLine
    objects, which keeps the HTML small enough for a normal browser.

    initial_layers: None = turn all built overlays on; or an iterable of layer
    name prefixes to enable (e.g. ("DCI*", "cykeldata")).
    """
    if seg is None or seg.empty:
        raise ValueError("No aggregated segments to plot.")

    if draw_subsegments is None:
        draw_subsegments = (
            "subseg_id" in seg.columns and seg["subseg_id"].notna().any()
        )
    if draw_subsegments:
        gdf = subsegment_geometries(seg, edges, subseg_len_m=subseg_len_m)
    else:
        edge_geoms = edges.set_index("edge_id")
        rows = []
        for _, r in seg.iterrows():
            if r.edge_id not in edge_geoms.index:
                continue
            rows.append({**r.to_dict(), "geometry": edge_geoms.loc[r.edge_id, "geometry"]})
        gdf = gpd.GeoDataFrame(rows, crs=edges.crs)
        if gdf.crs and str(gdf.crs).upper() != "EPSG:4326":
            gdf = gdf.to_crs("EPSG:4326")

    if gdf.empty:
        raise ValueError("No drawable segment geometries.")

    # Attach useful attrs for tooltips
    edge_attrs_tbl = edges.set_index("edge_id") if "edge_id" in edges.columns else None
    for c in ("name", "highway", "kategori", "status", "under_kate", "rute_nr", "length_m"):
        if edge_attrs_tbl is not None and c in edge_attrs_tbl.columns and c not in gdf.columns:
            gdf[c] = gdf["edge_id"].map(edge_attrs_tbl[c])

    # Lightweight properties only (avoid huge HTML)
    prop_cols = [c for c in [
        "edge_id", "subseg_id", "dci_star", "dci_raw", "n_users", "n_rides", "n_obs",
        "mean_heading_diff_deg", "mean_match_dist_m", "low_coverage",
        "name", "highway", "kategori", "status",
    ] if c in gdf.columns]
    gdf_plot = gdf[prop_cols + ["geometry"]].copy()
    for c in ("dci_star", "dci_raw", "mean_heading_diff_deg", "mean_match_dist_m"):
        if c in gdf_plot.columns:
            gdf_plot[c] = pd.to_numeric(gdf_plot[c], errors="coerce").round(3)
    if "low_coverage" in gdf_plot.columns:
        gdf_plot["low_coverage"] = gdf_plot["low_coverage"].astype(bool)

    try:
        union = gdf_plot.geometry.union_all()
    except AttributeError:
        union = gdf_plot.geometry.unary_union
    cent = union.centroid

    # Default: every overlay on. Pass initial_layers=() for basemap-only.
    if initial_layers is None:
        enable_all = True
        initial = set()
    else:
        enable_all = False
        initial = set(initial_layers)

    def _on(label: str) -> bool:
        if enable_all:
            return True
        return any(label.startswith(x) or x in label for x in initial)

    fmap = folium.Map(
        location=[cent.y, cent.x],
        zoom_start=13,
        tiles="Esri.WorldStreetMap",
        control_scale=True,
        prefer_canvas=True,
    )

    def _comfort_style(col):
        def style_fn(feature):
            props = feature.get("properties", {})
            low = bool(props.get("low_coverage", False))
            val = props.get(col, None)
            try:
                val = float(val)
            except (TypeError, ValueError):
                val = None
            color = LOW_COVERAGE_COLOR if low or val is None else _lerp_color(val)
            return {
                "color": color,
                "weight": line_weight,
                "opacity": 0.9,
            }
        return style_fn

    tooltip_fields = [c for c in [
        "name", "highway", "dci_star", "dci_raw", "n_users", "n_rides", "n_obs",
        "mean_heading_diff_deg", "subseg_id", "edge_id", "low_coverage",
    ] if c in gdf_plot.columns]
    tooltip_aliases = {
        "name": "name",
        "highway": "type",
        "dci_star": "DCI*",
        "dci_raw": "Raw DCI",
        "n_users": "users",
        "n_rides": "rides",
        "n_obs": "obs",
        "mean_heading_diff_deg": "heading Δ°",
        "subseg_id": "subseg",
        "edge_id": "edge",
        "low_coverage": "low cov.",
    }

    def _add_geojson_layer(name, data, style_fn=None, point_style=None):
        fg = folium.FeatureGroup(name=name, show=_on(name))
        kwargs = {
            "data": data,
            "name": name,
            "tooltip": folium.GeoJsonTooltip(
                fields=tooltip_fields,
                aliases=[tooltip_aliases.get(f, f) for f in tooltip_fields],
                sticky=True,
            ) if tooltip_fields and point_style is None else None,
        }
        if style_fn is not None:
            kwargs["style_function"] = style_fn
        if point_style is not None:
            kwargs["marker"] = point_style
            kwargs["tooltip"] = folium.GeoJsonTooltip(
                fields=[c for c in ["dci_star", "dci_raw", "speed_kmh", "userId"] if c in data.columns]
                if hasattr(data, "columns") else [],
                sticky=True,
            )
        # Drop None tooltip
        if kwargs.get("tooltip") is None:
            kwargs.pop("tooltip", None)
        folium.GeoJson(**{k: v for k, v in kwargs.items() if v is not None}).add_to(fg)
        fg.add_to(fmap)
        return fg

    # --- network underlay ---
    if show_network:
        net = edges.copy()
        if net.crs is not None and str(net.crs).upper() != "EPSG:4326":
            net = net.to_crs("EPSG:4326")
        # Light simplify for smaller payload
        try:
            net = net.to_crs(METRIC_CRS)
            net["geometry"] = net.geometry.simplify(1.0, preserve_topology=True)
            net = net.to_crs("EPSG:4326")
        except Exception:
            pass
        keep_net = [c for c in ["edge_id", "name", "highway", "kategori", "status", "geometry"] if c in net.columns]
        net = net[keep_net]
        net_label = f"{network_name} (n={len(net)})"

        def net_style(_):
            return {
                "color": network_color,
                "weight": network_weight,
                "opacity": network_opacity,
            }

        fg = folium.FeatureGroup(name=net_label, show=_on(net_label) or _on(network_name))
        folium.GeoJson(
            net,
            style_function=net_style,
            tooltip=folium.GeoJsonTooltip(
                fields=[c for c in ["name", "highway", "status"] if c in net.columns],
                sticky=True,
            ),
        ).add_to(fg)
        fg.add_to(fmap)

    # --- DCI* / Raw DCI ---
    dci_name = "DCI* (balanced)"
    fg = folium.FeatureGroup(name=dci_name, show=_on(dci_name))
    folium.GeoJson(
        gdf_plot,
        style_function=_comfort_style("dci_star"),
        tooltip=folium.GeoJsonTooltip(
            fields=tooltip_fields,
            aliases=[tooltip_aliases.get(f, f) for f in tooltip_fields],
            sticky=True,
        ),
    ).add_to(fg)
    fg.add_to(fmap)

    if include_raw_layer and "dci_raw" in gdf_plot.columns:
        raw_name = "Raw DCI (balanced)"
        fg = folium.FeatureGroup(name=raw_name, show=_on(raw_name))
        folium.GeoJson(
            gdf_plot,
            style_function=_comfort_style("dci_raw"),
            tooltip=folium.GeoJsonTooltip(
                fields=tooltip_fields,
                aliases=[tooltip_aliases.get(f, f) for f in tooltip_fields],
                sticky=True,
            ),
        ).add_to(fg)
        fg.add_to(fmap)

    # --- low coverage ---
    if "low_coverage" in gdf_plot.columns and gdf_plot["low_coverage"].any():
        low = gdf_plot[gdf_plot["low_coverage"]].copy()
        low_name = f"Low coverage (n={len(low)})"
        fg = folium.FeatureGroup(name=low_name, show=_on("Low coverage"))
        folium.GeoJson(
            low,
            style_function=lambda _: {
                "color": LOW_COVERAGE_COLOR, "weight": line_weight, "opacity": 0.75,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=[c for c in ["subseg_id", "edge_id", "n_obs", "dci_star"] if c in low.columns],
                sticky=True,
            ),
        ).add_to(fg)
        fg.add_to(fmap)

    # --- unmatched GPS points ---
    if unmatched_points is not None and len(unmatched_points):
        up = unmatched_points.dropna(subset=["latitude", "longitude"]).copy()
        if "matched" in up.columns:
            m = up["matched"]
            if m.dtype != bool:
                m = m.astype(str).str.lower().isin(["true", "1"])
            up = up.loc[~m]
        up_name = f"Unmatched points (n={len(up)})"
        if len(up):
            pts = gpd.GeoDataFrame(
                up,
                geometry=[Point(xy) for xy in zip(up["longitude"], up["latitude"])],
                crs="EPSG:4326",
            )
            keep_p = [c for c in [
                "dci_star", "dci_raw", "speed_kmh", "horizontalAccuracy", "userId", "uploadId", "geometry",
            ] if c in pts.columns]
            pts = pts[keep_p]
            for c in ("dci_star", "dci_raw", "speed_kmh", "horizontalAccuracy"):
                if c in pts.columns:
                    pts[c] = pd.to_numeric(pts[c], errors="coerce").round(2)

            fg = folium.FeatureGroup(name=up_name, show=_on("Unmatched points") or _on(up_name))
            folium.GeoJson(
                pts,
                marker=folium.CircleMarker(
                    radius=unmatched_radius,
                    color="#c2185b",
                    fill=True,
                    fill_color="#c2185b",
                    fill_opacity=0.75,
                    weight=0.5,
                ),
                tooltip=folium.GeoJsonTooltip(
                    fields=[c for c in ["dci_star", "dci_raw", "speed_kmh", "horizontalAccuracy", "userId"] if c in pts.columns],
                    aliases=["DCI*", "Raw DCI", "speed", "HA m", "user"],
                    sticky=True,
                ),
            ).add_to(fg)
            fg.add_to(fmap)

    if show_unmatched_edges:
        # optional: edges with no DCI — skip by default for size; keep hook
        pass

    folium.LayerControl(collapsed=False).add_to(fmap)

    legend = _legend_html()
    extras = []
    if show_network:
        extras.append(
            f'<div style="margin-top:6px">'
            f'<span style="display:inline-block;width:18px;height:6px;background:{network_color};'
            f'margin-right:6px;vertical-align:middle"></span>{network_name}</div>'
        )
    if unmatched_points is not None and len(unmatched_points):
        extras.append(
            '<div style="margin-top:6px">'
            '<span style="display:inline-block;width:10px;height:10px;border-radius:50%;'
            'background:#c2185b;margin-right:6px;vertical-align:middle"></span>'
            "unmatched GPS</div>"
        )
    extras.append(
        '<div style="margin-top:8px;color:#555"><i>Toggle layers at top-right</i></div>'
    )
    legend = legend.replace("</div>", "".join(extras) + "</div>", 1)
    fmap.get_root().html.add_child(folium.Element(legend))

    minx, miny, maxx, maxy = gdf_plot.total_bounds
    if unmatched_points is not None and len(unmatched_points):
        up = unmatched_points.dropna(subset=["latitude", "longitude"])
        if "matched" in up.columns:
            m = up["matched"]
            if m.dtype != bool:
                m = m.astype(str).str.lower().isin(["true", "1"])
            up = up.loc[~m]
        if len(up):
            minx = min(minx, float(up["longitude"].min()))
            maxx = max(maxx, float(up["longitude"].max()))
            miny = min(miny, float(up["latitude"].min()))
            maxy = max(maxy, float(up["latitude"].max()))
    fmap.fit_bounds([[miny, minx], [maxy, maxx]])
    return fmap

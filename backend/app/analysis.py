"""
Live 3-layer MCDA Weighted Overlay, Planar EPSG:32648 Buffer + Overlay Impact,
and Cross-Section Analysis serving the single-stack CesiumJS frontend.
"""

from __future__ import annotations

import base64
import io
import json
import time
from typing import Any

import duckdb
import geopandas as gpd
import numpy as np
from PIL import Image
from pyproj import Transformer
from shapely.ops import unary_union

from app.data_loader import N1_OUT, TraLengData
from shared.grid_contract import UTM_SRID, WGS84_SRID


def compute_ahp_cr_3(weights: dict[str, float]) -> float:
    vals = np.array(
        [max(weights["slope"], 1e-4), max(weights["lithology"], 1e-4), max(weights["rain"], 1e-4)],
        dtype=np.float64,
    )
    vals /= vals.sum()
    mat = np.clip(vals[:, None] / vals[None, :], 1.0 / 9.0, 9.0)
    lmax = float(np.max(np.linalg.eigvals(mat).real))
    ci = max(0.0, (lmax - 3.0) / 2.0)
    return round(ci / 0.58, 4)


def compute_lsi_3layer(
    data: TraLengData,
    period: str,
    weights: dict[str, float],
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, float], float, float]:
    total = max(weights["slope"] + weights["lithology"] + weights["rain"], 1e-6)
    norm_w = {k: round(weights[k] / total, 4) for k in ("slope", "lithology", "rain")}
    cr = compute_ahp_cr_3(norm_w)

    if period == "molave":
        rain_score = data.rain_molave_score
        rain_mm = data.rain_molave_mm
    elif period == "dry":
        rain_score = data.rain_dry_score
        rain_mm = data.rain_dry_mm
    else:
        rain_score = data.mock_rain_score
        rain_mm = rain_score.astype(np.float32) * 45.0

    lsi = (
        norm_w["slope"] * data.slope_score.astype(np.float32)
        + norm_w["lithology"] * data.lithology_score.astype(np.float32)
        + norm_w["rain"] * rain_score.astype(np.float32)
    )
    lsi = np.clip(lsi, 1.0, 5.0).astype(np.float32)
    return lsi, rain_score, rain_mm, norm_w, cr, round(float(rain_mm.mean()), 1)


def render_lsi_png_wgs84(lsi: np.ndarray, data: TraLengData) -> str:
    """Reproject UTM LSI grid to clean WGS84 RGBA PNG so Cesium Rectangle/mesh UV aligns with zero skew."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_bounds
    from rasterio.warp import reproject

    min_lon, min_lat, max_lon, max_lat = data.n1_meta["bbox_wgs84"]
    out_h, out_w = 256, 256
    dst = np.zeros((out_h, out_w), dtype=np.float32)
    reproject(
        source=lsi,
        destination=dst,
        src_transform=data.grid["transform"],
        src_crs=data.grid["crs"],
        dst_transform=from_bounds(min_lon, min_lat, max_lon, max_lat, out_w, out_h),
        dst_crs=f"EPSG:{WGS84_SRID}",
        resampling=Resampling.bilinear,
        src_nodata=0.0,
        dst_nodata=1.0,
    )

    # Normalize [1..5] -> [0..1]
    t_norm = np.clip((dst - 1.0) / 4.0, 0.0, 1.0)
    rgba = np.zeros((out_h, out_w, 4), dtype=np.uint8)
    c0 = np.array([16, 185, 129], dtype=np.float32)   # Low < 2.2
    c1 = np.array([245, 158, 11], dtype=np.float32)   # Moderate 2.2-3.0
    c2 = np.array([249, 115, 22], dtype=np.float32)   # High 3.0-3.8
    c3 = np.array([239, 68, 68], dtype=np.float32)    # Very high >= 3.8

    rgb = np.zeros((out_h, out_w, 3), dtype=np.float32)
    m1 = dst < 2.2
    m2 = (dst >= 2.2) & (dst < 3.0)
    m3 = (dst >= 3.0) & (dst < 3.8)
    m4 = dst >= 3.8

    f1 = np.clip((dst - 1.0) / 1.2, 0.0, 1.0)[..., None]
    f2 = np.clip((dst - 2.2) / 0.8, 0.0, 1.0)[..., None]
    f3 = np.clip((dst - 3.0) / 0.8, 0.0, 1.0)[..., None]
    f4 = np.clip((dst - 3.8) / 1.2, 0.0, 1.0)[..., None]

    rgb[m1] = (c0 * (1.0 - f1 * 0.5) + c1 * (f1 * 0.5))[m1]
    rgb[m2] = (c1 * (1.0 - f2) + c2 * f2)[m2]
    rgb[m3] = (c2 * (1.0 - f3) + c3 * f3)[m3]
    rgb[m4] = (c3 * (0.9 + 0.1 * f4))[m4]

    alpha = np.where(dst < 2.2, 75, np.clip(115 + 115 * t_norm, 115, 225))
    rgba[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    rgba[..., 3] = alpha.astype(np.uint8)

    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def analyze_impact(data: TraLengData, lsi: np.ndarray, period: str, buffer_meters: float, mean_rain_mm: float) -> dict[str, Any]:
    classes = np.zeros(lsi.shape, dtype=np.uint8)
    classes[(lsi >= 2.2) & (lsi < 3.0)] = 1
    classes[(lsi >= 3.0) & (lsi < 3.8)] = 2
    classes[lsi >= 3.8] = 3

    defs = [
        ("Thấp", "LSI < 2.2", "#10b981"),
        ("Trung bình", "2.2 ≤ LSI < 3.0", "#f59e0b"),
        ("Cao", "3.0 ≤ LSI < 3.8", "#f97316"),
        ("Rất cao", "LSI ≥ 3.8", "#ef4444"),
    ]
    total_px = lsi.size
    class_stats = []
    for idx, (label_vi, rule, color) in enumerate(defs):
        cnt = int(np.sum(classes == idx))
        class_stats.append({
            "tier": idx,
            "label_vi": label_vi,
            "rule": rule,
            "color": color,
            "pixels": cnt,
            "area_km2": round(cnt * data.pixel_area_km2, 3),
            "percent": round(100.0 * cnt / total_px, 2),
        })

    # Planar EPSG:32648 Buffer + Overlay impact via DuckDB/GeoPandas on Người 1's GPKG outputs
    t0 = time.perf_counter()
    water_buf = unary_union([g.buffer(buffer_meters) for g in data.waterways.geometry]) if len(data.waterways) else None
    road_buf = unary_union([g.buffer(buffer_meters * 0.6) for g in data.roads.geometry[:200]]) if len(data.roads) else None
    combined_buf = unary_union([g for g in (water_buf, road_buf) if g is not None])

    building_risks = []
    exposed_buildings = 0
    exposed_vol_m3 = 0.0

    for _, b in data.buildings.iterrows():
        cx, cy = b.geometry.centroid.x, b.geometry.centroid.y
        r, c = data.sample_utm_rc(cx, cy)
        val = float(lsi[r, c])
        in_buf = bool(combined_buf is not None and combined_buf.intersects(b.geometry))
        tier = 3 if val >= 3.8 else (2 if val >= 3.0 else (1 if val >= 2.2 else 0))
        if in_buf and val >= 2.8:
            exposed_buildings += 1
            exposed_vol_m3 += float(b.geometry.area) * float(b["height_m"])
        building_risks.append({"osm_id": int(b["osm_id"]), "lsi": round(val, 2), "tier": tier, "in_buffer": in_buf})

    exposed_road_km = 0.0
    if len(data.roads) > 0:
        for _, rd_row in data.roads.iterrows():
            cx, cy = rd_row.geometry.centroid.x, rd_row.geometry.centroid.y
            r, c = data.sample_utm_rc(cx, cy)
            if float(lsi[r, c]) >= 3.0:
                exposed_road_km += float(rd_row.geometry.length) / 1000.0

    buffer_geojson: dict[str, Any] = {"type": "FeatureCollection", "features": []}
    if combined_buf is not None and not combined_buf.is_empty:
        buf_gdf = gpd.GeoDataFrame(
            [{"buffer_meters": buffer_meters, "crs": f"EPSG:{UTM_SRID}"}],
            geometry=[combined_buf.simplify(25.0)],
            crs=f"EPSG:{UTM_SRID}",
        ).to_crs(epsg=WGS84_SRID)
        buffer_geojson = json.loads(buf_gdf.to_json())

    query_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    if period == "molave" or mean_rain_mm >= 200.0:
        alert = {
            "level": 4,
            "label_vi": "Cấp 4 – Khẩn cấp (Bão Molave)",
            "color": "#ef4444",
            "advice_vi": "Lượng mưa 3 ngày > 250 mm bão hòa sườn dốc Trà Leng. Khuyến nghị sơ tán dân khỏi các vùng LSI ≥ 3.0 và vùng đệm Sông Leng.",
        }
    elif mean_rain_mm >= 100.0:
        alert = {
            "level": 3,
            "label_vi": "Cấp 3 – Nguy hiểm cao",
            "color": "#f97316",
            "advice_vi": "Mưa lớn kết hợp đá phong hóa mạnh, theo dõi chặt tuyến ĐH3 và Thôn 1 Trà Leng.",
        }
    elif mean_rain_mm >= 40.0:
        alert = {
            "level": 2,
            "label_vi": "Cấp 2 – Cảnh báo",
            "color": "#f59e0b",
            "advice_vi": "Mưa trung bình (kịch bản mẫu/theo dõi). Cần kiểm tra thoát nước mái taluy.",
        }
    else:
        alert = {
            "level": 1,
            "label_vi": "Cấp 1 – An toàn / Ít mưa",
            "color": "#10b981",
            "advice_vi": "Kỳ ít mưa (< 25 mm / 3 ngày). Duy trì giám sát nền địa chất đới đứt gãy.",
        }

    ogc_sql = f"""-- IE402 Ch7 & Ch8: OGC ST_DWithin + ST_Intersects + ST_Volume trên EPSG:32648
SELECT COUNT(DISTINCT b.building_id) AS exposed_buildings,
       ROUND(SUM(ST_Volume(ST_MakeSolid(b.geom_3d)))::numeric, 1) AS exposed_volume_m3
FROM buildings_3d b
WHERE (EXISTS (SELECT 1 FROM waterways w WHERE ST_DWithin(b.geom_2d, w.geom, {buffer_meters}))
    OR EXISTS (SELECT 1 FROM roads_3d r WHERE ST_DWithin(b.geom_2d, ST_Force2D(r.geom), {buffer_meters * 0.6})))
  AND EXISTS (SELECT 1 FROM terrain_tin t WHERE t.slope_deg >= 20.0 AND ST_Intersects(b.geom_2d, ST_Force2D(t.geom)));"""

    return {
        "class_stats": class_stats,
        "high_risk_area_km2": round(class_stats[2]["area_km2"] + class_stats[3]["area_km2"], 3),
        "building_risks": building_risks,
        "buffer_geojson": buffer_geojson,
        "spatial_impact": {
            "total_buildings": int(len(data.buildings)),
            "exposed_buildings": exposed_buildings,
            "exposed_volume_m3": round(exposed_vol_m3, 1),
            "exposed_road_km": round(exposed_road_km, 2),
            "query_ms": query_ms,
            "sql": ogc_sql,
        },
        "alert": alert,
    }


def sample_custom_cross_section(
    data: TraLengData,
    lsi: np.ndarray,
    start_lon: float,
    start_lat: float,
    end_lon: float,
    end_lat: float,
    samples: int = 70,
) -> list[dict[str, Any]]:
    to_utm = Transformer.from_crs(f"EPSG:{WGS84_SRID}", f"EPSG:{UTM_SRID}", always_xy=True)
    x0, y0 = to_utm.transform(start_lon, start_lat)
    x1, y1 = to_utm.transform(end_lon, end_lat)
    xs = np.linspace(x0, x1, samples)
    ys = np.linspace(y0, y1, samples)
    dists = np.hypot(xs - x0, ys - y0)

    out = []
    for i in range(samples):
        r, c = data.sample_utm_rc(float(xs[i]), float(ys[i]))
        out.append({
            "dist_m": round(float(dists[i]), 1),
            "elev_m": round(float(data.dem[r, c]), 1),
            "slope_deg": round(float(data.slope_deg[r, c]), 1),
            "lsi": round(float(lsi[r, c]), 2),
        })
    return out

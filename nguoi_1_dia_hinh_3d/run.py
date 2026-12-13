"""
NGƯỜI 1 – ĐỊA HÌNH 3D (Trà Leng, Nam Trà My, Quảng Nam)

Cấu trúc thư mục:
  - inputs/ : Dữ liệu thô tải về lưu cục bộ (copernicus_dem_raw_wgs84.tif, overture_*_raw.gpkg)
              để Người 1 kiểm tra/chỉnh sửa trực tiếp trong QGIS mà không cần mạng.
              Truyền `--refresh` nếu muốn tải lại từ AWS/Overture.
  - config.json : Ngưỡng điểm độ dốc (1–5), số đỉnh TIN, tuyến mặt cắt Trà Leng A->B.
  - outputs/ : DEM chuẩn EPSG:32648 (30m), Độ dốc, Điểm độ dốc (1–5), TIN 2.5D, Công trình/Đường/Sông,
               Mặt cắt Trà Leng (.png/.csv/.gpkg) và dự án QGIS 3D (.qgs).
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import duckdb
import geopandas as gpd
import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.warp import reproject
from rasterio.windows import from_bounds as win_from_bounds
from scipy.ndimage import distance_transform_edt
from scipy.spatial import Delaunay
from shapely import wkb as shapely_wkb
from shapely.geometry import LineString, Polygon

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from shared.grid_contract import (  # noqa: E402
    COPERNICUS_TILE,
    UTM_SRID,
    WGS84_SRID,
    compute_master_utm_grid,
    reclassify_by_bins,
    save_utm_geotiff,
)
from shared.qgis_builder import write_qgis_project  # noqa: E402

MODULE_DIR = Path(__file__).resolve().parent
IN_DIR = MODULE_DIR / "inputs"
OUT_DIR = MODULE_DIR / "outputs"


def fetch_and_warp_dem(cfg: dict, grid: dict, refresh: bool = False) -> np.ndarray:
    raw_dem_path = IN_DIR / "copernicus_dem_raw_wgs84.tif"
    min_lon, min_lat, max_lon, max_lat = cfg["bbox_wgs84"]

    if refresh or not raw_dem_path.exists():
        url = f"/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{COPERNICUS_TILE}_DEM/Copernicus_DSM_COG_10_{COPERNICUS_TILE}_DEM.tif"
        # Pad window slightly so UTM rotation never clips boundary pixels
        pad = 0.008
        with rasterio.open(url) as src:
            win = win_from_bounds(max(108.0005, min_lon - pad), min_lat - pad, max_lon + pad, max_lat + pad, src.transform)
            arr = src.read(1, window=win).astype(np.float32)
            w_transform = src.window_transform(win)
            prof = {
                "driver": "GTiff",
                "height": arr.shape[0],
                "width": arr.shape[1],
                "count": 1,
                "dtype": "float32",
                "crs": src.crs,
                "transform": w_transform,
                "compress": "DEFLATE",
            }
            with rasterio.open(raw_dem_path, "w", **prof) as dst_raw:
                dst_raw.write(arr, 1)

    dst = np.zeros((grid["height"], grid["width"]), dtype=np.float32)
    with rasterio.open(raw_dem_path) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=dst,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=grid["transform"],
            dst_crs=grid["crs"],
            resampling=Resampling.bilinear,
            src_nodata=-9999.0,
            dst_nodata=0.0,
        )
    if np.any(dst <= 1.0):
        valid = dst > 1.0
        if np.any(valid):
            _, idx = distance_transform_edt(~valid, return_indices=True)
            dst = dst[tuple(idx)]
    return dst


def compute_slope_deg(dem: np.ndarray, pixel_m: float) -> np.ndarray:
    dz_dy, dz_dx = np.gradient(dem.astype(np.float64), pixel_m, pixel_m)
    slope_rad = np.arctan(np.hypot(dz_dx, dz_dy))
    return np.degrees(slope_rad).astype(np.float32)


def build_tin_utm(dem: np.ndarray, slope_deg: np.ndarray, grid: dict, target_verts: int) -> tuple[gpd.GeoDataFrame, dict]:
    h, w = dem.shape
    tr = grid["transform"]
    pts_rc = set()

    for k in range(25):
        f = k / 24.0
        pts_rc.add((int(round(f * (h - 1))), 0))
        pts_rc.add((int(round(f * (h - 1))), w - 1))
        pts_rc.add((0, int(round(f * (w - 1)))))
        pts_rc.add((h - 1, int(round(f * (w - 1)))))

    for r in np.linspace(4, h - 5, 24, dtype=int):
        for c in np.linspace(4, w - 5, 24, dtype=int):
            pts_rc.add((int(r), int(c)))

    rng = np.random.default_rng(42)
    weights = (slope_deg.ravel().astype(np.float64) + 3.0) ** 1.4
    weights /= weights.sum()
    needed = max(200, target_verts - len(pts_rc))
    for idx in rng.choice(h * w, size=needed, replace=False, p=weights):
        r, c = divmod(int(idx), w)
        pts_rc.add((r, c))

    pts_list = sorted(pts_rc)
    to_wgs = Transformer.from_crs(f"EPSG:{UTM_SRID}", f"EPSG:{WGS84_SRID}", always_xy=True)

    utm_xy, verts_wgs = [], []
    for r, c in pts_list:
        x, y = tr * (c + 0.5, r + 0.5)
        z = float(dem[r, c])
        lon, lat = to_wgs.transform(x, y)
        utm_xy.append([float(x), float(y), z])
        verts_wgs.append([round(float(lon), 6), round(float(lat), 6), round(z, 2)])

    tri = Delaunay(np.array(utm_xy)[:, :2])
    polys, slopes, elevs, tris_json = [], [], [], []
    for s in tri.simplices:
        i0, i1, i2 = int(s[0]), int(s[1]), int(s[2])
        p0, p1, p2 = np.array(utm_xy[i0]), np.array(utm_xy[i1]), np.array(utm_xy[i2])
        normal = np.cross(p1 - p0, p2 - p0)
        nlen = np.linalg.norm(normal)
        if nlen < 1e-6:
            continue
        if normal[2] < 0:
            normal = -normal
        tri_slope = float(np.degrees(np.arccos(np.clip(normal[2] / nlen, 0.0, 1.0))))
        tri_elev = float((p0[2] + p1[2] + p2[2]) / 3.0)
        polys.append(Polygon([tuple(p0), tuple(p1), tuple(p2), tuple(p0)]))
        slopes.append(round(tri_slope, 2))
        elevs.append(round(tri_elev, 1))
        tris_json.append({"idx": [i0, i1, i2], "slope": round(tri_slope, 2), "elev": round(tri_elev, 1)})

    tin_gdf = gpd.GeoDataFrame({"slope_deg": slopes, "mean_elev_m": elevs}, geometry=polys, crs=f"EPSG:{UTM_SRID}")
    tin_json = {"vertex_count": len(verts_wgs), "triangle_count": len(tris_json), "vertices": verts_wgs, "triangles": tris_json}
    return tin_gdf, tin_json


def fetch_or_load_vectors_utm(
    bbox_wgs84: list[float], dem: np.ndarray, grid: dict, refresh: bool = False
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame, gpd.GeoDataFrame]:
    raw_bld = IN_DIR / "overture_buildings_raw.gpkg"
    raw_rd = IN_DIR / "overture_roads_raw.gpkg"
    raw_wt = IN_DIR / "overture_waterways_raw.gpkg"

    min_lon, min_lat, max_lon, max_lat = bbox_wgs84
    if refresh or not (raw_bld.exists() and raw_rd.exists() and raw_wt.exists()):
        release = "2026-11-18.0"
        con = duckdb.connect(":memory:")
        con.execute("INSTALL spatial; LOAD spatial; INSTALL httpfs; LOAD httpfs;")
        con.execute("SET s3_region='us-west-2';")

        bld_q = f"""
        SELECT names.primary AS name, COALESCE(class, subtype, 'yes') AS btype, height, num_floors, ST_AsWKB(geometry)
        FROM read_parquet('s3://overturemaps-us-west-2/release/{release}/theme=buildings/type=building/*', hive_partitioning=1)
        WHERE bbox.xmax >= {min_lon} AND bbox.xmin <= {max_lon} AND bbox.ymax >= {min_lat} AND bbox.ymin <= {max_lat}
        ORDER BY ST_Area(geometry) DESC LIMIT 1200;
        """
        bld_raw = []
        for idx, (bname, btype, bheight, bfloors, wkb_bytes) in enumerate(con.execute(bld_q).fetchall()):
            geom = shapely_wkb.loads(bytes(wkb_bytes))
            if geom.geom_type == "MultiPolygon":
                geom = max(geom.geoms, key=lambda g: g.area)
            if geom.geom_type != "Polygon" or geom.is_empty:
                continue
            h_m = float(bheight) if bheight is not None else (float(bfloors) * 3.2 if bfloors is not None else 6.8)
            bld_raw.append({
                "osm_id": idx + 1,
                "name": bname or f"Công trình #{idx + 1}",
                "building_type": str(btype),
                "height_m": round(float(np.clip(h_m, 3.5, 40.0)), 2),
                "geometry": geom,
            })
        gpd.GeoDataFrame(bld_raw, crs=f"EPSG:{WGS84_SRID}").to_file(raw_bld, driver="GPKG")

        road_q = f"""
        SELECT names.primary AS name, class AS hclass, ST_AsWKB(geometry)
        FROM read_parquet('s3://overturemaps-us-west-2/release/{release}/theme=transportation/type=segment/*', hive_partitioning=1)
        WHERE bbox.xmax >= {min_lon} AND bbox.xmin <= {max_lon} AND bbox.ymax >= {min_lat} AND bbox.ymin <= {max_lat}
          AND subtype = 'road' AND class IN ('motorway','trunk','primary','secondary','tertiary','unclassified','residential')
        LIMIT 1000;
        """
        rd_raw = []
        for rname, hclass, wkb_bytes in con.execute(road_q).fetchall():
            geom = shapely_wkb.loads(bytes(wkb_bytes))
            lines = list(geom.geoms) if geom.geom_type == "MultiLineString" else ([geom] if geom.geom_type == "LineString" else [])
            for ls in lines:
                if len(ls.coords) >= 2:
                    rd_raw.append({"osm_id": len(rd_raw) + 1, "name": rname or f"Tuyến {hclass}", "highway_class": str(hclass), "geometry": ls})
        gpd.GeoDataFrame(rd_raw, crs=f"EPSG:{WGS84_SRID}").to_file(raw_rd, driver="GPKG")

        water_q = f"""
        SELECT names.primary AS name, COALESCE(class, subtype, 'stream') AS wclass, ST_AsWKB(geometry)
        FROM read_parquet('s3://overturemaps-us-west-2/release/{release}/theme=base/type=water/*', hive_partitioning=1)
        WHERE bbox.xmax >= {min_lon} AND bbox.xmin <= {max_lon} AND bbox.ymax >= {min_lat} AND bbox.ymin <= {max_lat}
        LIMIT 400;
        """
        wt_raw = []
        for wname, wclass, wkb_bytes in con.execute(water_q).fetchall():
            geom = shapely_wkb.loads(bytes(wkb_bytes))
            lines = []
            if geom.geom_type == "LineString":
                lines = [geom]
            elif geom.geom_type == "MultiLineString":
                lines = list(geom.geoms)
            elif geom.geom_type == "Polygon":
                lines = [LineString(geom.exterior.coords)]
            elif geom.geom_type == "MultiPolygon":
                lines = [LineString(p.exterior.coords) for p in geom.geoms]
            for ls in lines:
                if len(ls.coords) >= 2:
                    wt_raw.append({
                        "osm_id": len(wt_raw) + 1,
                        "name": wname or f"Sông/Suối #{len(wt_raw) + 1}",
                        "waterway_class": str(wclass),
                        "geometry": LineString([(c[0], c[1]) for c in ls.coords]),
                    })
        gpd.GeoDataFrame(wt_raw, crs=f"EPSG:{WGS84_SRID}").to_file(raw_wt, driver="GPKG")
        con.close()

    # Load from local inputs/ and project onto EPSG:32648 with DEM Z elevations
    inv_tr = ~grid["transform"]
    h, w = dem.shape

    def sample_z_utm(x: float, y: float) -> float:
        col, row = inv_tr * (x, y)
        return float(dem[int(np.clip(round(row), 0, h - 1)), int(np.clip(round(col), 0, w - 1))])

    bld_utm = gpd.read_file(raw_bld).to_crs(epsg=UTM_SRID)
    bld_utm["lod_level"] = "LOD1"
    bld_utm["base_elev_m"] = [round(sample_z_utm(g.centroid.x, g.centroid.y), 2) for g in bld_utm.geometry]

    rd_utm = gpd.read_file(raw_rd).to_crs(epsg=UTM_SRID)
    rd_3d_geoms = [
        LineString([(c[0], c[1], round(sample_z_utm(c[0], c[1]), 2)) for c in g.coords])
        for g in rd_utm.geometry
    ]
    rd_utm = rd_utm.set_geometry(rd_3d_geoms)

    wt_utm = gpd.read_file(raw_wt).to_crs(epsg=UTM_SRID)
    return bld_utm, rd_utm, wt_utm


def generate_tra_leng_cross_section(cfg: dict, dem: np.ndarray, slope_deg: np.ndarray, grid: dict) -> dict:
    cs = cfg["cross_section_tra_leng"]
    to_utm = Transformer.from_crs(f"EPSG:{WGS84_SRID}", f"EPSG:{UTM_SRID}", always_xy=True)
    x0, y0 = to_utm.transform(cs["start_lon"], cs["start_lat"])
    x1, y1 = to_utm.transform(cs["end_lon"], cs["end_lat"])
    lx, ly = to_utm.transform(cs["landslide_lon"], cs["landslide_lat"])

    inv_tr = ~grid["transform"]
    h, w = dem.shape
    n = int(cs["samples"])
    xs = np.linspace(x0, x1, n)
    ys = np.linspace(y0, y1, n)
    dists = np.hypot(xs - x0, ys - y0)

    rows = []
    for i in range(n):
        col, row = inv_tr * (xs[i], ys[i])
        ri = int(np.clip(round(row), 0, h - 1))
        ci = int(np.clip(round(col), 0, w - 1))
        rows.append({
            "dist_m": round(float(dists[i]), 1),
            "utm_x": round(float(xs[i]), 1),
            "utm_y": round(float(ys[i]), 1),
            "elev_m": round(float(dem[ri, ci]), 1),
            "slope_deg": round(float(slope_deg[ri, ci]), 1),
        })

    line_vec = np.array([x1 - x0, y1 - y0])
    ls_dist = float(np.dot(np.array([lx - x0, ly - y0]), line_vec) / np.linalg.norm(line_vec))

    line_gdf = gpd.GeoDataFrame(
        [{"name": cs["name"], "length_m": round(float(dists[-1]), 1)}],
        geometry=[LineString([(x0, y0), (x1, y1)])],
        crs=f"EPSG:{UTM_SRID}",
    )
    line_gdf.to_file(OUT_DIR / "tra_leng_cross_section_line.gpkg", driver="GPKG")

    with open(OUT_DIR / "tra_leng_cross_section.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["dist_m", "utm_x", "utm_y", "elev_m", "slope_deg"])
        writer.writeheader()
        writer.writerows(rows)

    d_vals = [r["dist_m"] for r in rows]
    e_vals = [r["elev_m"] for r in rows]
    s_vals = [r["slope_deg"] for r in rows]

    fig, ax1 = plt.subplots(figsize=(10, 4.8), dpi=160)
    ax1.fill_between(d_vals, min(e_vals) - 40, e_vals, color="#0ea5e9", alpha=0.22)
    ax1.plot(d_vals, e_vals, color="#0284c7", linewidth=2.4, label="Cao độ địa hình DEM (m)")
    ax1.set_xlabel("Khoảng cách dọc mặt cắt A → B (m)", fontsize=10)
    ax1.set_ylabel("Cao độ (m)", color="#0284c7", fontsize=10)
    ax1.tick_params(axis="y", labelcolor="#0284c7")
    ax1.grid(True, linestyle="--", alpha=0.35)

    ax2 = ax1.twinx()
    ax2.plot(d_vals, s_vals, color="#f97316", linewidth=1.8, linestyle="--", label="Độ dốc (°)")
    ax2.set_ylabel("Độ dốc (°)", color="#ea580c", fontsize=10)
    ax2.tick_params(axis="y", labelcolor="#ea580c")

    ax1.axvline(ls_dist, color="#dc2626", linestyle=":", linewidth=2.0)
    idx_near = int(np.argmin(np.abs(np.array(d_vals) - ls_dist)))
    ax1.scatter([d_vals[idx_near]], [e_vals[idx_near]], color="#dc2626", s=65, zorder=5)
    ax1.annotate(
        f"Vết sạt lở Thôn 1 Trà Leng\n(28/10/2020 · {e_vals[idx_near]:.0f}m · {s_vals[idx_near]:.1f}°)",
        xy=(d_vals[idx_near], e_vals[idx_near]),
        xytext=(d_vals[idx_near] + 150, e_vals[idx_near] + 65),
        arrowprops=dict(arrowstyle="->", color="#dc2626"),
        fontsize=8.5,
        fontweight="bold",
        color="#991b1b",
        bbox=dict(boxstyle="round,pad=0.3", fc="#fee2e2", ec="#ef4444"),
    )

    plt.title(cs["name"], fontsize=11.5, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "tra_leng_cross_section.png")
    plt.close(fig)

    return {"profile": rows, "landslide_dist_m": round(ls_dist, 1), "line_wgs84": [[cs["start_lon"], cs["start_lat"]], [cs["end_lon"], cs["end_lat"]]]}


def main(refresh: bool = False) -> None:
    IN_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((MODULE_DIR / "config.json").read_text(encoding="utf-8"))
    grid = compute_master_utm_grid(cfg["bbox_wgs84"], cfg["pixel_size_m"])

    print("[Người 1] 1/5 Nạp DEM (inputs/copernicus_dem_raw_wgs84.tif) & chuẩn hóa EPSG:32648 (30m)...", flush=True)
    dem = fetch_and_warp_dem(cfg, grid, refresh=refresh)
    save_utm_geotiff(OUT_DIR / "dem_tra_leng_utm48n.tif", dem, grid, "float32")

    print("[Người 1] 2/5 Tính độ dốc (°) & phân cấp raster điểm độ dốc (1–5)...", flush=True)
    slope_deg = compute_slope_deg(dem, cfg["pixel_size_m"])
    slope_score = reclassify_by_bins(slope_deg, cfg["slope_score_bins_deg"])
    save_utm_geotiff(OUT_DIR / "slope_deg_utm48n.tif", slope_deg, grid, "float32")
    save_utm_geotiff(OUT_DIR / "slope_score_utm48n.tif", slope_score, grid, "uint8", nodata=0)

    print("[Người 1] 3/5 Dựng mô hình TIN 2.5D & nạp công trình/đường/sông từ inputs/...", flush=True)
    tin_gdf, tin_json = build_tin_utm(dem, slope_deg, grid, cfg["tin_target_vertices"])
    tin_gdf.to_file(OUT_DIR / "tin_tra_leng.gpkg", driver="GPKG")
    (OUT_DIR / "tin_tra_leng.json").write_text(json.dumps(tin_json), encoding="utf-8")

    bld_gdf, road_gdf, water_gdf = fetch_or_load_vectors_utm(cfg["bbox_wgs84"], dem, grid, refresh=refresh)
    bld_gdf.to_file(OUT_DIR / "buildings_3d_lod1.gpkg", driver="GPKG")
    road_gdf.to_file(OUT_DIR / "roads_3d.gpkg", driver="GPKG")
    water_gdf.to_file(OUT_DIR / "waterways.gpkg", driver="GPKG")

    print("[Người 1] 4/5 Vẽ mặt cắt địa hình qua sườn trượt Thôn 1 – Trà Leng...", flush=True)
    cs_meta = generate_tra_leng_cross_section(cfg, dem, slope_deg, grid)

    print("[Người 1] 5/5 Xuất dự án QGIS 3D (.qgs) & metadata...", flush=True)
    write_qgis_project(
        OUT_DIR / "tra_leng_3d_qgis.qgs",
        "IE402 – Người 1: Địa hình 3D & Mặt cắt Trà Leng",
        grid["bounds_utm"],
        layers=[
            {"id": "dem_tra_leng", "name": "DEM Trà Leng (30m EPSG:32648)", "path": "./dem_tra_leng_utm48n.tif", "kind": "raster", "visible": True, "ramp": "dem"},
            {"id": "slope_score", "name": "Điểm Độ dốc (1–5)", "path": "./slope_score_utm48n.tif", "kind": "raster", "visible": True, "ramp": "score5"},
            {"id": "tin_tra_leng", "name": "Lưới tam giác TIN 2.5D", "path": "./tin_tra_leng.gpkg", "kind": "vector", "geom_type": "Polygon", "visible": False},
            {"id": "waterways", "name": "Mạng lưới sông suối", "path": "./waterways.gpkg", "kind": "vector", "geom_type": "Line", "visible": True},
            {"id": "roads_3d", "name": "Mạng lưới giao thông 3D", "path": "./roads_3d.gpkg", "kind": "vector", "geom_type": "Line", "visible": True},
            {"id": "buildings_3d", "name": "Công trình 3D (LOD1)", "path": "./buildings_3d_lod1.gpkg", "kind": "vector", "geom_type": "Polygon", "visible": True},
            {"id": "cs_line", "name": "Tuyến mặt cắt Trà Leng (A-B)", "path": "./tra_leng_cross_section_line.gpkg", "kind": "vector", "geom_type": "Line", "visible": True},
        ],
        dem_layer_id="dem_tra_leng",
    )

    summary = {
        "study_area": cfg["study_area"],
        "crs": grid["crs"],
        "width": grid["width"],
        "height": grid["height"],
        "pixel_size_m": grid["pixel_size_m"],
        "bbox_wgs84": grid["bbox_wgs84"],
        "bounds_utm": grid["bounds_utm"],
        "elev_min_m": round(float(dem.min()), 1),
        "elev_max_m": round(float(dem.max()), 1),
        "elev_mean_m": round(float(dem.mean()), 1),
        "slope_max_deg": round(float(slope_deg.max()), 1),
        "slope_mean_deg": round(float(slope_deg.mean()), 1),
        "tin_vertices": tin_json["vertex_count"],
        "tin_triangles": tin_json["triangle_count"],
        "buildings_count": int(len(bld_gdf)),
        "roads_count": int(len(road_gdf)),
        "waterways_count": int(len(water_gdf)),
        "cross_section": cs_meta,
    }
    (OUT_DIR / "metadata.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Người 1] Hoàn thành! Elev {summary['elev_min_m']}–{summary['elev_max_m']}m | TIN {summary['tin_triangles']} tris | Grid {grid['width']}x{grid['height']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="Tải lại DEM và vector từ Internet")
    args = parser.parse_args()
    main(refresh=args.refresh)

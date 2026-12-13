"""
NGƯỜI 3 – MƯA VÀ VẾT SẠT LỞ (Trà Leng, Bão Molave 10/2020)

Cấu trúc thư mục:
  - inputs/ : Dữ liệu nguồn cục bộ để Người 3 kiểm tra & chỉnh sửa trực tiếp:
      * era5_oct2020_stations_raw.json (chuỗi mưa tháng 10/2020 tải từ Open-Meteo ERA5)
      * rain_thresholds.csv            (bộ ngưỡng dùng chung để chấm điểm 1–5 cho cả 2 kỳ)
      * vet_sat_lo_molave_raw.csv      (danh sách các vết sạt lở bão Molave 2020)
  - outputs/ : Hai raster điểm mưa có ghi ngày, biểu đồ mưa 10/2020, lớp vết sạt lở (.gpkg/.geojson),
               bảng/biểu đồ kiểm chứng Molave vs Kỳ ít mưa, và dự án QGIS (.qgs).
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
import certifi
import geopandas as gpd
import httpx
import numpy as np
from pyproj import Transformer
from shapely.geometry import Point

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from shared.grid_contract import (  # noqa: E402
    NGUOI_1_DIR,
    NGUOI_2_DIR,
    TRA_LENG_BBOX_WGS84,
    UTM_SRID,
    WGS84_SRID,
    load_master_dem,
    read_utm_geotiff,
    reclassify_by_bins,
    save_utm_geotiff,
)
from shared.qgis_builder import write_qgis_project  # noqa: E402

MODULE_DIR = Path(__file__).resolve().parent
IN_DIR = MODULE_DIR / "inputs"
OUT_DIR = MODULE_DIR / "outputs"


def load_or_seed_csv_inputs(cfg: dict) -> tuple[list[float], list[dict]]:
    thr_csv = IN_DIR / "rain_thresholds.csv"
    if not thr_csv.exists():
        bins = cfg["rain_score_bins_mm"]
        labels = cfg["rain_score_labels"]
        with open(thr_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["score", "max_mm", "label_vi"])
            for s_idx in range(1, 6):
                max_mm = bins[s_idx - 1] if s_idx <= 4 else 9999.0
                writer.writerow([s_idx, max_mm, labels[s_idx - 1]])

    bins_out: list[float] = []
    with open(thr_csv, encoding="utf-8") as f:
        rows = sorted(csv.DictReader(f), key=lambda r: int(r["score"]))
        for r in rows[:4]:
            bins_out.append(float(r["max_mm"]))

    ls_csv = IN_DIR / "vet_sat_lo_molave_raw.csv"
    if not ls_csv.exists():
        with open(ls_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["name", "lon", "lat", "date", "severity", "source"])
            writer.writeheader()
            writer.writerows(cfg["molave_landslides"])

    landslides: list[dict] = []
    with open(ls_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            landslides.append({
                "name": r["name"],
                "lon": float(r["lon"]),
                "lat": float(r["lat"]),
                "date": r["date"],
                "severity": r["severity"],
                "source": r["source"],
            })

    return bins_out, landslides


def fetch_or_load_october_2020_rainfall(cfg: dict, refresh: bool = False) -> dict:
    raw_rain_path = IN_DIR / "era5_oct2020_stations_raw.json"
    if not refresh and raw_rain_path.exists():
        raw_items = json.loads(raw_rain_path.read_text(encoding="utf-8"))
    else:
        min_lon, min_lat, max_lon, max_lat = TRA_LENG_BBOX_WGS84
        lons = np.linspace(min_lon, max_lon, 3)
        lats = np.linspace(min_lat, max_lat, 3)

        lat_list, lon_list = [], []
        for lat in lats:
            for lon in lons:
                lat_list.append(round(float(lat), 4))
                lon_list.append(round(float(lon), 4))

        with httpx.Client(timeout=20.0, verify=certifi.where()) as client:
            resp = client.get(
                "https://archive-api.open-meteo.com/v1/archive",
                params={
                    "latitude": ",".join(map(str, lat_list)),
                    "longitude": ",".join(map(str, lon_list)),
                    "start_date": cfg["archive_start_date"],
                    "end_date": cfg["archive_end_date"],
                    "daily": "precipitation_sum",
                    "timezone": "Asia/Ho_Chi_Minh",
                },
            )
            resp.raise_for_status()
            items = resp.json()
            if isinstance(items, dict):
                items = [items]
        raw_items = {"lat_list": lat_list, "lon_list": lon_list, "items": items}
        raw_rain_path.write_text(json.dumps(raw_items, ensure_ascii=False, indent=2), encoding="utf-8")

    lat_list = raw_items["lat_list"]
    lon_list = raw_items["lon_list"]
    items = raw_items["items"]

    molave_dates = set(cfg["molave_period"]["dates"])
    dry_dates = set(cfg["dry_period"]["dates"])
    to_utm = Transformer.from_crs(f"EPSG:{WGS84_SRID}", f"EPSG:{UTM_SRID}", always_xy=True)

    grid_stations = []
    center_daily = []
    for idx, item in enumerate(items):
        daily = item.get("daily", {})
        dates = daily.get("time", [])
        precip = [float(x or 0.0) for x in daily.get("precipitation_sum", [])]
        molave_sum = sum(p for d, p in zip(dates, precip) if d in molave_dates)
        dry_sum = sum(p for d, p in zip(dates, precip) if d in dry_dates)
        ux, uy = to_utm.transform(lon_list[idx], lat_list[idx])
        grid_stations.append({
            "lon": lon_list[idx],
            "lat": lat_list[idx],
            "utm_x": ux,
            "utm_y": uy,
            "molave_mm": round(molave_sum, 2),
            "dry_mm": round(dry_sum, 2),
        })
        if idx == 4 or (idx == 0 and not center_daily):
            center_daily = [{"date": d, "precip_mm": round(p, 1)} for d, p in zip(dates, precip)]

    return {"stations": grid_stations, "center_daily": center_daily}


def interpolate_rain_utm(stations: list[dict], key: str, dem: np.ndarray, grid: dict) -> np.ndarray:
    h, w = dem.shape
    tr = grid["transform"]
    cols = np.arange(w) + 0.5
    rows = np.arange(h) + 0.5
    xs = tr.c + cols * tr.a
    ys = tr.f + rows * tr.e
    gx, gy = np.meshgrid(xs, ys)

    num = np.zeros((h, w), dtype=np.float64)
    den = np.zeros((h, w), dtype=np.float64)
    for st in stations:
        d2 = (gx - st["utm_x"]) ** 2 + (gy - st["utm_y"]) ** 2 + 100.0
        wt = 1.0 / d2
        num += wt * float(st[key])
        den += wt
    base_rain = num / den

    dem_norm = (dem - np.mean(dem)) / max(float(np.std(dem)), 1.0)
    oro = 1.0 + 0.04 * np.clip(dem_norm, -1.5, 2.0)
    return np.maximum(0.0, base_rain * oro).astype(np.float32)


def plot_october_rainfall(daily: list[dict], cfg: dict) -> None:
    with open(OUT_DIR / "mua_thang10_2020.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "precip_mm"])
        writer.writeheader()
        writer.writerows(daily)

    dates = [r["date"][8:10] for r in daily]
    vals = [r["precip_mm"] for r in daily]
    molave_days = {d[8:10] for d in cfg["molave_period"]["dates"]}
    dry_days = {d[8:10] for d in cfg["dry_period"]["dates"]}

    colors = ["#ef4444" if d in molave_days else ("#10b981" if d in dry_days else "#38bdf8") for d in dates]
    molave_tot = sum(v for d, v in zip(dates, vals) if d in molave_days)
    dry_tot = sum(v for d, v in zip(dates, vals) if d in dry_days)

    fig, ax = plt.subplots(figsize=(10.5, 4.6), dpi=160)
    ax.bar(dates, vals, color=colors, edgecolor="#0f172a", linewidth=0.4)
    ax.set_xlabel("Ngày trong tháng 10/2020 (Trà Leng, Nam Trà My)", fontsize=10)
    ax.set_ylabel("Lượng mưa ngày (mm)", fontsize=10)
    ax.set_title("Biểu đồ Lượng mưa Tháng 10/2020 — Đối chiếu Kỳ ít mưa (22–24/10) và Bão Molave (26–28/10)", fontsize=11, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.35)

    from matplotlib.patches import Patch
    ax.legend(
        handles=[
            Patch(facecolor="#10b981", label=f"Kỳ ít mưa 22–24/10/2020 (Tổng: {dry_tot:.1f} mm)"),
            Patch(facecolor="#ef4444", label=f"Kỳ bão Molave 26–28/10/2020 (Tổng: {molave_tot:.1f} mm)"),
            Patch(facecolor="#38bdf8", label="Các ngày khác trong tháng 10/2020"),
        ],
        loc="upper left",
        fontsize=8.8,
    )
    fig.tight_layout()
    fig.savefig(OUT_DIR / "bieu_do_mua_thang10_2020.png")
    plt.close(fig)


def filter_molave_landslides_utm(landslide_items: list[dict], dem: np.ndarray, slope_deg: np.ndarray, grid: dict) -> gpd.GeoDataFrame:
    min_lon, min_lat, max_lon, max_lat = TRA_LENG_BBOX_WGS84
    to_utm = Transformer.from_crs(f"EPSG:{WGS84_SRID}", f"EPSG:{UTM_SRID}", always_xy=True)
    inv_tr = ~grid["transform"]
    h, w = dem.shape

    rows = []
    for idx, item in enumerate(landslide_items, start=1):
        lon, lat = float(item["lon"]), float(item["lat"])
        if not (min_lon <= lon <= max_lon and min_lat <= lat <= max_lat):
            continue
        ux, uy = to_utm.transform(lon, lat)
        col, row = inv_tr * (ux, uy)
        ri = int(np.clip(round(row), 0, h - 1))
        ci = int(np.clip(round(col), 0, w - 1))
        rows.append({
            "id": idx,
            "event_name": item["name"],
            "occurred_date": item["date"],
            "severity": item["severity"],
            "source_ref": item["source"],
            "elev_m": round(float(dem[ri, ci]), 1),
            "slope_deg": round(float(slope_deg[ri, ci]), 1),
            "lon": lon,
            "lat": lat,
            "geometry": Point(ux, uy, float(dem[ri, ci])),
        })

    gdf = gpd.GeoDataFrame(rows, crs=f"EPSG:{UTM_SRID}")
    gdf.to_file(OUT_DIR / "vet_sat_lo_molave_2020.gpkg", driver="GPKG")
    gdf.to_crs(epsg=WGS84_SRID).to_file(OUT_DIR / "vet_sat_lo_molave_2020.geojson", driver="GeoJSON")
    return gdf


def _roc_auc(y_true: np.ndarray, y_score: np.ndarray) -> tuple[float, list[dict]]:
    order = np.argsort(-y_score)
    y_s = y_true[order]
    pos = max(int(np.sum(y_true == 1)), 1)
    neg = max(int(np.sum(y_true == 0)), 1)
    tpr = np.concatenate([[0.0], np.cumsum(y_s == 1) / pos, [1.0]])
    fpr = np.concatenate([[0.0], np.cumsum(y_s == 0) / neg, [1.0]])
    auc = float(np.trapezoid(tpr, fpr)) if hasattr(np, "trapezoid") else float(np.trapz(tpr, fpr))
    step = max(1, len(tpr) // 25)
    pts = [{"fpr": round(float(fpr[i]), 3), "tpr": round(float(tpr[i]), 3)} for i in range(0, len(tpr), step)]
    if pts[-1] != {"fpr": 1.0, "tpr": 1.0}:
        pts.append({"fpr": 1.0, "tpr": 1.0})
    return round(auc, 4), pts


def run_validation_if_ready() -> dict | None:
    molave_lsi_path = NGUOI_2_DIR / "outputs" / "lsi_molave_2020_10_26_28_utm48n.tif"
    dry_lsi_path = NGUOI_2_DIR / "outputs" / "lsi_dry_2020_10_22_24_utm48n.tif"
    ls_path = OUT_DIR / "vet_sat_lo_molave_2020.gpkg"
    if not (molave_lsi_path.exists() and dry_lsi_path.exists() and ls_path.exists()):
        return None

    molave_lsi, prof = read_utm_geotiff(molave_lsi_path)
    dry_lsi, _ = read_utm_geotiff(dry_lsi_path)
    slope_deg, _ = read_utm_geotiff(NGUOI_1_DIR / "outputs" / "slope_deg_utm48n.tif")
    if molave_lsi.shape != slope_deg.shape or dry_lsi.shape != slope_deg.shape:
        # Stale LSI raster from previous grid size; will run cleanly after Người 2 executes
        return None

    ls_gdf = gpd.read_file(ls_path)
    inv_tr = ~prof["transform"]
    h, w = molave_lsi.shape
    pos_molave, pos_dry, pos_rc, events = [], [], [], []
    for _, row in ls_gdf.iterrows():
        col, r = inv_tr * (row.geometry.x, row.geometry.y)
        ri = int(np.clip(round(r), 0, h - 1))
        ci = int(np.clip(round(col), 0, w - 1))
        pos_rc.append((ri, ci))
        r0, r1 = max(0, ri - 1), min(h, ri + 2)
        c0, c1 = max(0, ci - 1), min(w, ci + 2)
        vm = float(np.max(molave_lsi[r0:r1, c0:c1]))
        vd = float(np.max(dry_lsi[r0:r1, c0:c1]))
        pos_molave.append(vm)
        pos_dry.append(vd)
        events.append({
            "name": row["event_name"],
            "date": row["occurred_date"],
            "slope_deg": float(row["slope_deg"]),
            "lsi_molave": round(vm, 3),
            "lsi_dry": round(vd, 3),
        })

    rng = np.random.default_rng(2020)
    neg_molave, neg_dry = [], []
    attempts = 0
    while len(neg_molave) < len(pos_molave) * 4 and attempts < 3000:
        attempts += 1
        rr = int(rng.integers(2, h - 2))
        cc = int(rng.integers(2, w - 2))
        if any(abs(rr - pr) <= 4 and abs(cc - pc) <= 4 for pr, pc in pos_rc):
            continue
        if slope_deg[rr, cc] < 22.0:
            neg_molave.append(float(molave_lsi[rr, cc]))
            neg_dry.append(float(dry_lsi[rr, cc]))

    y_true = np.array([1] * len(pos_molave) + [0] * len(neg_molave))
    auc_molave, roc_molave = _roc_auc(y_true, np.array(pos_molave + neg_molave))
    auc_dry, roc_dry = _roc_auc(y_true, np.array(pos_dry + neg_dry))

    det_molave = round(100.0 * sum(1 for v in pos_molave if v >= 3.0) / max(len(pos_molave), 1), 1)
    det_dry = round(100.0 * sum(1 for v in pos_dry if v >= 3.0) / max(len(pos_dry), 1), 1)

    px_km2 = (30.0 * 30.0) / 1_000_000.0
    high_km2_molave = round(float(np.sum(molave_lsi >= 3.0) * px_km2), 2)
    high_km2_dry = round(float(np.sum(dry_lsi >= 3.0) * px_km2), 2)

    result = {
        "positive_count": len(pos_molave),
        "negative_count": len(neg_molave),
        "molave_2020_10_26_28": {
            "auc": auc_molave,
            "detection_rate_pct": det_molave,
            "mean_lsi_at_slides": round(float(np.mean(pos_molave)), 3),
            "high_risk_area_km2": high_km2_molave,
            "roc_curve": roc_molave,
        },
        "dry_2020_10_22_24": {
            "auc": auc_dry,
            "detection_rate_pct": det_dry,
            "mean_lsi_at_slides": round(float(np.mean(pos_dry)), 3),
            "high_risk_area_km2": high_km2_dry,
            "roc_curve": roc_dry,
        },
        "events": events,
    }
    (OUT_DIR / "kiem_chung_molave_vs_it_mua.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=160)
    labels = ["Diện tích Nguy cơ Cao+Rất cao (km²)", "Tỷ lệ phát hiện vết sạt lở (%)", "AUC x 100"]
    dry_bars = [high_km2_dry, det_dry, round(auc_dry * 100, 1)]
    mol_bars = [high_km2_molave, det_molave, round(auc_molave * 100, 1)]
    x = np.arange(len(labels))
    w_bar = 0.34
    ax.bar(x - w_bar / 2, dry_bars, w_bar, label="Kỳ ít mưa (22–24/10/2020)", color="#10b981")
    ax.bar(x + w_bar / 2, mol_bars, w_bar, label="Bão Molave (26–28/10/2020)", color="#ef4444")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.legend(fontsize=9)
    ax.set_title("Kiểm chứng mô hình trên vết sạt lở bão Molave — Kỳ ít mưa vs Bão Molave", fontsize=10.5, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "kiem_chung_molave_vs_it_mua.png")
    plt.close(fig)
    return result


def main(refresh: bool = False) -> None:
    IN_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((MODULE_DIR / "config.json").read_text(encoding="utf-8"))
    bins, landslide_items = load_or_seed_csv_inputs(cfg)

    dem, grid = load_master_dem()
    slope_deg, _ = read_utm_geotiff(NGUOI_1_DIR / "outputs" / "slope_deg_utm48n.tif")

    print("[Người 3] 1/4 Nạp chuỗi mưa tháng 10/2020 (inputs/era5_oct2020_stations_raw.json)...", flush=True)
    rain_data = fetch_or_load_october_2020_rainfall(cfg, refresh=refresh)

    print("[Người 3] 2/4 Chấm điểm 2 kỳ mưa (26–28/10 Molave & 22–24/10 ít mưa) theo CÙNG ngưỡng...", flush=True)
    molave_mm = interpolate_rain_utm(rain_data["stations"], "molave_mm", dem, grid)
    molave_score = reclassify_by_bins(molave_mm, bins)
    save_utm_geotiff(OUT_DIR / "rain_mm_2020_10_26_28_molave_utm48n.tif", molave_mm, grid, "float32")
    save_utm_geotiff(OUT_DIR / "rain_score_2020_10_26_28_molave_utm48n.tif", molave_score, grid, "uint8", nodata=0)

    dry_mm = interpolate_rain_utm(rain_data["stations"], "dry_mm", dem, grid)
    dry_score = reclassify_by_bins(dry_mm, bins)
    save_utm_geotiff(OUT_DIR / "rain_mm_2020_10_22_24_it_mua_utm48n.tif", dry_mm, grid, "float32")
    save_utm_geotiff(OUT_DIR / "rain_score_2020_10_22_24_it_mua_utm48n.tif", dry_score, grid, "uint8", nodata=0)

    print("[Người 3] 3/4 Vẽ biểu đồ mưa tháng 10/2020 & lọc vết sạt lở từ inputs/vet_sat_lo_molave_raw.csv...", flush=True)
    plot_october_rainfall(rain_data["center_daily"], cfg)
    ls_gdf = filter_molave_landslides_utm(landslide_items, dem, slope_deg, grid)

    write_qgis_project(
        OUT_DIR / "mua_va_sat_lo_qgis.qgs",
        "IE402 – Người 3: Mưa 10/2020 & Vết sạt lở Bão Molave (Trà Leng)",
        grid["bounds_utm"],
        layers=[
            {"id": "rain_molave", "name": "Điểm mưa Bão Molave (26–28/10/2020)", "path": "./rain_score_2020_10_26_28_molave_utm48n.tif", "kind": "raster", "visible": True, "ramp": "score5"},
            {"id": "rain_dry", "name": "Điểm mưa Kỳ ít mưa (22–24/10/2020)", "path": "./rain_score_2020_10_22_24_it_mua_utm48n.tif", "kind": "raster", "visible": False, "ramp": "score5"},
            {"id": "molave_slides", "name": "Vết sạt lở Bão Molave 2020", "path": "./vet_sat_lo_molave_2020.gpkg", "kind": "vector", "geom_type": "Point", "visible": True},
        ],
    )

    summary = {
        "molave_mean_mm": round(float(molave_mm.mean()), 1),
        "molave_max_mm": round(float(molave_mm.max()), 1),
        "dry_mean_mm": round(float(dry_mm.mean()), 1),
        "dry_max_mm": round(float(dry_mm.max()), 1),
        "landslides_count": int(len(ls_gdf)),
        "shared_thresholds_mm": bins,
        "center_daily": rain_data["center_daily"],
    }
    (OUT_DIR / "metadata.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    val = run_validation_if_ready()
    print(
        f"[Người 3] Hoàn thành! Molave mean={summary['molave_mean_mm']}mm | Dry mean={summary['dry_mean_mm']}mm | Slides={len(ls_gdf)}"
        + (f" | Molave AUC={val['molave_2020_10_26_28']['auc']}" if val else "")
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="Tải lại dữ liệu mưa ERA5 từ Open-Meteo Archive API")
    args = parser.parse_args()
    main(refresh=args.refresh)

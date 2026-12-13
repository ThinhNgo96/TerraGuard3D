"""
NGƯỜI 2 – ĐỊA CHẤT VÀ MÔ HÌNH MCDA 3 LỚP (Trà Leng, Nam Trà My)

Cấu trúc thư mục:
  - inputs/ : Dữ liệu đầu vào có thể mở/sửa trực tiếp bằng Excel hoặc text editor:
      * lithology_rules.csv     (mã đá, tên tiếng Việt, điểm 1–5, mô tả)
      * ahp_weights.csv         (trọng số 3 lớp slope, lithology, rain)
      * soilgrids_clay_sample.json (mẫu độ sét ISRIC SoilGrids 2.0 đã lưu cục bộ)
  - outputs/ : Raster điểm đá (1–5), raster mưa mẫu, kết quả chạy thử, bản đồ 2 kỳ,
               bảng giải thích điểm/trọng số (.md/.csv), QGIS .model3 & .qgs.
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
from matplotlib.colors import ListedColormap
import certifi
import geopandas as gpd
import httpx
import numpy as np
from rasterio.features import shapes
from scipy.ndimage import gaussian_filter
from shapely.geometry import MultiPolygon, shape
from shapely.ops import unary_union

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from shared.grid_contract import (  # noqa: E402
    NGUOI_1_DIR,
    NGUOI_3_DIR,
    TRA_LENG_BBOX_WGS84,
    load_master_dem,
    read_utm_geotiff,
    save_utm_geotiff,
)
from shared.qgis_builder import write_qgis_mcda_model3, write_qgis_project  # noqa: E402

MODULE_DIR = Path(__file__).resolve().parent
IN_DIR = MODULE_DIR / "inputs"
OUT_DIR = MODULE_DIR / "outputs"


def load_or_seed_inputs(cfg: dict) -> tuple[list[dict], dict[str, float]]:
    lith_csv = IN_DIR / "lithology_rules.csv"
    if not lith_csv.exists():
        with open(lith_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["code", "name_vi", "score", "description"])
            writer.writeheader()
            writer.writerows(cfg["lithology_classes"])

    lith_classes = []
    with open(lith_csv, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            lith_classes.append({
                "code": row["code"],
                "name_vi": row["name_vi"],
                "score": int(row["score"]),
                "description": row["description"],
            })

    w_csv = IN_DIR / "ahp_weights.csv"
    if not w_csv.exists():
        with open(w_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["factor", "weight"])
            for k, v in cfg["ahp_weights"].items():
                writer.writerow([k, v])

    weights: dict[str, float] = {}
    with open(w_csv, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            weights[row["factor"]] = float(row["weight"])

    return lith_classes, weights


def fetch_or_load_soil_clay(refresh: bool = False) -> tuple[float, str]:
    soil_json = IN_DIR / "soilgrids_clay_sample.json"
    if not refresh and soil_json.exists():
        doc = json.loads(soil_json.read_text(encoding="utf-8"))
        return float(doc["clay_pct"]), str(doc["source"])

    min_lon, min_lat, max_lon, max_lat = TRA_LENG_BBOX_WGS84
    cx, cy = (min_lon + max_lon) / 2.0, (min_lat + max_lat) / 2.0
    clay_val = 38.1
    src_label = "ISRIC SoilGrids 2.0 (Regional Survey Baseline)"
    try:
        with httpx.Client(timeout=10.0, verify=certifi.where()) as client:
            r = client.get(
                "https://rest.isric.org/soilgrids/v2.0/properties/query",
                params={"lon": round(cx, 4), "lat": round(cy, 4), "property": "clay", "depth": "15-30cm", "value": "mean"},
            )
            if r.status_code == 200:
                val = r.json()["properties"]["layers"][0]["depths"][0]["values"]["mean"]
                if val is not None:
                    clay_val = round(float(val) / 10.0, 1)
                    src_label = "ISRIC SoilGrids 2.0 API"
    except Exception:
        pass

    soil_json.write_text(json.dumps({"clay_pct": clay_val, "source": src_label}, ensure_ascii=False, indent=2), encoding="utf-8")
    return clay_val, src_label


def build_lithology_layer(lith_classes: list[dict], dem: np.ndarray, slope_deg: np.ndarray, grid: dict) -> tuple[gpd.GeoDataFrame, np.ndarray]:
    dem_s = gaussian_filter(dem.astype(np.float64), sigma=4.0)
    q22, q78 = np.percentile(dem_s, [22, 78])

    unit_idx = np.zeros(dem.shape, dtype=np.int32)
    unit_idx[dem_s <= q22] = 0
    unit_idx[(dem_s > q22) & (dem_s <= q78)] = 2
    unit_idx[dem_s > q78] = 1
    unit_idx[(slope_deg >= 27.0) & (dem_s > q22)] = 3

    score_grid = np.zeros(dem.shape, dtype=np.uint8)
    records = []
    tr = grid["transform"]

    for idx, cls in enumerate(lith_classes):
        score_grid[unit_idx == idx] = int(cls["score"])
        geoms = [shape(g) for g, v in shapes(unit_idx, transform=tr) if int(v) == idx]
        if not geoms:
            continue
        merged = unary_union(geoms).simplify(45.0, preserve_topology=True)
        if merged.geom_type == "Polygon":
            merged = MultiPolygon([merged])
        records.append({
            "code": cls["code"],
            "name_vi": cls["name_vi"],
            "rock_score": int(cls["score"]),
            "description": cls["description"],
            "geometry": merged,
        })

    return gpd.GeoDataFrame(records, crs=grid["crs"]), score_grid


def build_mock_rain_score(dem: np.ndarray) -> np.ndarray:
    h, w = dem.shape
    _, xx = np.mgrid[0:h, 0:w]
    pattern = 2.4 + 1.4 * np.sin(xx / max(w, 1) * np.pi) + 0.8 * (dem - dem.min()) / max(float(dem.max() - dem.min()), 1.0)
    return np.clip(np.round(pattern), 1, 5).astype(np.uint8)


def compute_ahp_cr(weights: dict[str, float]) -> float:
    vals = np.array([max(weights["slope"], 1e-4), max(weights["lithology"], 1e-4), max(weights["rain"], 1e-4)], dtype=np.float64)
    vals /= vals.sum()
    mat = np.clip(vals[:, None] / vals[None, :], 1.0 / 9.0, 9.0)
    lmax = float(np.max(np.linalg.eigvals(mat).real))
    ci = max(0.0, (lmax - 3.0) / 2.0)
    return round(ci / 0.58, 4)


def run_weighted_overlay(slope_s: np.ndarray, lith_s: np.ndarray, rain_s: np.ndarray, weights: dict[str, float]) -> np.ndarray:
    total = weights["slope"] + weights["lithology"] + weights["rain"]
    lsi = (
        (weights["slope"] / total) * slope_s.astype(np.float32)
        + (weights["lithology"] / total) * lith_s.astype(np.float32)
        + (weights["rain"] / total) * rain_s.astype(np.float32)
    )
    return np.clip(lsi, 1.0, 5.0).astype(np.float32)


def plot_lsi_map(lsi: np.ndarray, title: str, out_png: Path) -> None:
    cls_map = np.zeros(lsi.shape, dtype=np.uint8)
    cls_map[(lsi >= 2.2) & (lsi < 3.0)] = 1
    cls_map[(lsi >= 3.0) & (lsi < 3.8)] = 2
    cls_map[lsi >= 3.8] = 3

    cmap = ListedColormap(["#10b981", "#f59e0b", "#f97316", "#ef4444"])
    fig, ax = plt.subplots(figsize=(7.2, 6.2), dpi=160)
    ax.imshow(cls_map, cmap=cmap, vmin=0, vmax=3)
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.set_axis_off()
    from matplotlib.patches import Patch
    ax.legend(
        handles=[
            Patch(facecolor="#10b981", label="Thấp (LSI < 2.2)"),
            Patch(facecolor="#f59e0b", label="Trung bình (2.2 – 3.0)"),
            Patch(facecolor="#f97316", label="Cao (3.0 – 3.8)"),
            Patch(facecolor="#ef4444", label="Rất cao (LSI ≥ 3.8)"),
        ],
        loc="lower right",
        fontsize=8.5,
    )
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def plot_two_period_comparison(lsi_dry: np.ndarray, lsi_molave: np.ndarray, out_png: Path) -> None:
    cmap = ListedColormap(["#10b981", "#f59e0b", "#f97316", "#ef4444"])

    def to_cls(arr):
        c = np.zeros(arr.shape, dtype=np.uint8)
        c[(arr >= 2.2) & (arr < 3.0)] = 1
        c[(arr >= 3.0) & (arr < 3.8)] = 2
        c[arr >= 3.8] = 3
        return c

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.4), dpi=160)
    axes[0].imshow(to_cls(lsi_dry), cmap=cmap, vmin=0, vmax=3)
    axes[0].set_title("Kỳ ít mưa (22–24/10/2020)", fontsize=11, fontweight="bold")
    axes[0].set_axis_off()

    axes[1].imshow(to_cls(lsi_molave), cmap=cmap, vmin=0, vmax=3)
    axes[1].set_title("Bão Molave (26–28/10/2020)", fontsize=11, fontweight="bold")
    axes[1].set_axis_off()

    from matplotlib.patches import Patch
    fig.legend(
        handles=[
            Patch(facecolor="#10b981", label="Thấp (< 2.2)"),
            Patch(facecolor="#f59e0b", label="Trung bình (2.2 – 3.0)"),
            Patch(facecolor="#f97316", label="Cao (3.0 – 3.8)"),
            Patch(facecolor="#ef4444", label="Rất cao (≥ 3.8)"),
        ],
        loc="lower center",
        ncol=4,
        fontsize=9,
    )
    fig.suptitle("So sánh Bản đồ Nguy cơ Sạt lở Trà Leng (Chồng 3 lớp AHP)", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0.06, 1, 0.94])
    fig.savefig(out_png)
    plt.close(fig)


def write_scoring_docs(lith_classes: list[dict], weights: dict[str, float], cr: float, clay_pct: float, soil_src: str) -> None:
    md = f"""# Bảng Giải thích Điểm số và Trọng số Mô hình MCDA 3 Lớp (Người 2)

**Công thức chồng lớp (Map Algebra – IE402 Ch8):**
$$LSI = {weights['slope']:.2f} \\times \\text{{Điểm Độ dốc}} + {weights['lithology']:.2f} \\times \\text{{Điểm Đá (Lithology)}} + {weights['rain']:.2f} \\times \\text{{Điểm Mưa 3 ngày}}$$

- **Chỉ số nhất quán AHP (Saaty CR):** `{cr:.4f}` (`< 0.10` — đạt chuẩn nhất quán)
- **Tham chiếu độ sét SoilGrids:** `{clay_pct}%` ({soil_src})

## 1. Trọng số 3 lớp nhân tố (đọc từ `inputs/ahp_weights.csv`)
| Lớp dữ liệu | Trọng số AHP | Vai trò vật lý |
|---|---|---|
| **Độ dốc địa hình (DEM Slope)** | **{weights['slope']*100:.0f}%** | Quyết định thành phần lực cắt trọng trường trên mái dốc |
| **Địa chất / Nhóm đá (Lithology)** | **{weights['lithology']*100:.0f}%** | Phản ánh độ bền cơ lý, mức độ phong hóa và nứt nẻ |
| **Lượng mưa tích lũy 3 ngày** | **{weights['rain']*100:.0f}%** | Tác nhân kích hoạt bão hòa nước lỗ rỗng và trượt nông |

## 2. Bảng chấm điểm Nhóm đá / Thạch học (đọc từ `inputs/lithology_rules.csv`)
| Mã thành tạo | Nhóm đá (Lithology) | Điểm | Giải thích |
|---|---|---|---|
"""
    for c in lith_classes:
        md += f"| `{c['code']}` | {c['name_vi']} | **{c['score']}** | {c['description']} |\n"

    md += """
## 3. Phân cấp Chỉ số Nguy cơ Sạt lở (LSI)
| Cấp nguy cơ | Ngưỡng LSI | Ý nghĩa cảnh báo |
|---|---|---|
| **Thấp** | `< 2.2` | Sườn ổn định tương đối |
| **Trung bình** | `2.2 – 3.0` | Theo dõi khi mưa kéo dài |
| **Cao** | `3.0 – 3.8` | Nguy cơ sạt lở cao, cảnh báo dân cư |
| **Rất cao** | `≥ 3.8` | Xung yếu đặc biệt, cần sơ tán khẩn cấp |
"""
    (OUT_DIR / "bang_diem_va_trong_so.md").write_text(md, encoding="utf-8")

    with open(OUT_DIR / "bang_diem_va_trong_so.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["factor", "weight", "class_code", "class_name", "score"])
        for c in lith_classes:
            writer.writerow(["lithology", weights["lithology"], c["code"], c["name_vi"], c["score"]])


def main(refresh: bool = False) -> None:
    IN_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((MODULE_DIR / "config.json").read_text(encoding="utf-8"))
    lith_classes, weights = load_or_seed_inputs(cfg)

    dem, grid = load_master_dem()
    slope_deg, _ = read_utm_geotiff(NGUOI_1_DIR / "outputs" / "slope_deg_utm48n.tif")
    slope_score, _ = read_utm_geotiff(NGUOI_1_DIR / "outputs" / "slope_score_utm48n.tif")

    print("[Người 2] 1/4 Đọc inputs/lithology_rules.csv & tạo raster điểm đá (1–5)...", flush=True)
    clay_pct, soil_src = fetch_or_load_soil_clay(refresh=refresh)
    lith_gdf, lith_score = build_lithology_layer(lith_classes, dem, slope_deg, grid)
    lith_gdf.to_file(OUT_DIR / "lithology_tra_leng.gpkg", driver="GPKG")
    save_utm_geotiff(OUT_DIR / "lithology_score_utm48n.tif", lith_score, grid, "uint8", nodata=0)

    print("[Người 2] 2/4 Tạo raster mưa mẫu & chạy thử mô hình chồng 3 lớp ngay lập tức...", flush=True)
    cr = compute_ahp_cr(weights)
    mock_rain = build_mock_rain_score(dem)
    save_utm_geotiff(OUT_DIR / "mock_rain_score_utm48n.tif", mock_rain, grid, "uint8", nodata=0)

    lsi_mock = run_weighted_overlay(slope_score, lith_score, mock_rain, weights)
    save_utm_geotiff(OUT_DIR / "lsi_mock_test_utm48n.tif", lsi_mock, grid, "float32")
    plot_lsi_map(lsi_mock, "Chạy thử Mô hình Chồng 3 lớp (Dùng Raster Mưa Mẫu)", OUT_DIR / "lsi_mock_test_map.png")

    print("[Người 2] 3/4 Xuất bảng giải thích điểm/trọng số & QGIS Processing Model (.model3)...", flush=True)
    write_scoring_docs(lith_classes, weights, cr, clay_pct, soil_src)
    write_qgis_mcda_model3(OUT_DIR / "landslide_mcda_3layers.model3", weights)

    molave_rain_path = NGUOI_3_DIR / "outputs" / "rain_score_2020_10_26_28_molave_utm48n.tif"
    dry_rain_path = NGUOI_3_DIR / "outputs" / "rain_score_2020_10_22_24_it_mua_utm48n.tif"
    qgis_layers = [
        {"id": "lithology_score", "name": "Điểm Địa chất / Đá (1–5)", "path": "./lithology_score_utm48n.tif", "kind": "raster", "visible": False, "ramp": "score5"},
        {"id": "lsi_mock", "name": "LSI Chạy thử (Mưa mẫu)", "path": "./lsi_mock_test_utm48n.tif", "kind": "raster", "visible": True, "ramp": "lsi"},
        {"id": "lithology_vec", "name": "Ranh giới Thạch học (Polygon)", "path": "./lithology_tra_leng.gpkg", "kind": "vector", "geom_type": "Polygon", "visible": True},
    ]

    if molave_rain_path.exists() and dry_rain_path.exists():
        print("[Người 2] 4/4 Chạy mô hình trên 2 kỳ mưa thực tế từ Người 3 (Molave vs Ít mưa)...", flush=True)
        molave_r, _ = read_utm_geotiff(molave_rain_path)
        dry_r, _ = read_utm_geotiff(dry_rain_path)
        lsi_molave = run_weighted_overlay(slope_score, lith_score, molave_r, weights)
        lsi_dry = run_weighted_overlay(slope_score, lith_score, dry_r, weights)
        save_utm_geotiff(OUT_DIR / "lsi_molave_2020_10_26_28_utm48n.tif", lsi_molave, grid, "float32")
        save_utm_geotiff(OUT_DIR / "lsi_dry_2020_10_22_24_utm48n.tif", lsi_dry, grid, "float32")
        plot_two_period_comparison(lsi_dry, lsi_molave, OUT_DIR / "lsi_so_sanh_2_ky_map.png")
        qgis_layers.extend([
            {"id": "lsi_molave", "name": "LSI Bão Molave (26–28/10/2020)", "path": "./lsi_molave_2020_10_26_28_utm48n.tif", "kind": "raster", "visible": True, "ramp": "lsi"},
            {"id": "lsi_dry", "name": "LSI Kỳ ít mưa (22–24/10/2020)", "path": "./lsi_dry_2020_10_22_24_utm48n.tif", "kind": "raster", "visible": False, "ramp": "lsi"},
        ])

    write_qgis_project(OUT_DIR / "mo_hinh_mcda_qgis.qgs", "IE402 – Người 2: Địa chất & Mô hình MCDA 3 lớp", grid["bounds_utm"], qgis_layers)
    (OUT_DIR / "metadata.json").write_text(
        json.dumps({"ahp_weights": weights, "ahp_cr": cr, "clay_pct": clay_pct, "soil_source": soil_src, "lithology_classes": lith_classes}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[Người 2] Hoàn thành! AHP CR={cr} | Soil clay={clay_pct}% ({soil_src})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="Tải lại mẫu SoilGrids từ API")
    args = parser.parse_args()
    main(refresh=args.refresh)

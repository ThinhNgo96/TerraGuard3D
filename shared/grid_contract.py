"""
Shared Spatial Grid Contract for TerraGuard 3D — Trà Leng (Nam Trà My, Quảng Nam).

Ensures Người 1 (Địa hình 3D), Người 2 (Địa chất & Mô hình), and Người 3 (Mưa & Vết sạt lở)
all produce rasters with the EXACT SAME CRS (EPSG:32648), pixel resolution (30m x 30m),
width, height, and affine transform so QGIS Raster Calculator & Python MCDA overlay align 1:1.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import certifi
import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.transform import from_origin

# Fix macOS Python 3.13 + GDAL /vsicurl/ SSL certificates & set bounded HTTP timeouts
CA_BUNDLE = certifi.where()
os.environ.setdefault("SSL_CERT_FILE", CA_BUNDLE)
os.environ.setdefault("CURL_CA_BUNDLE", CA_BUNDLE)
os.environ.setdefault("GDAL_HTTP_MULTIRANGE", "YES")
os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("VSI_CACHE", "TRUE")
os.environ.setdefault("GDAL_HTTP_TIMEOUT", "25")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "2")
os.environ.setdefault("GDAL_HTTP_RETRY_DELAY", "1")

ROOT_DIR = Path(__file__).resolve().parents[1]
NGUOI_1_DIR = ROOT_DIR / "nguoi_1_dia_hinh_3d"
NGUOI_2_DIR = ROOT_DIR / "nguoi_2_dia_chat_mo_hinh"
NGUOI_3_DIR = ROOT_DIR / "nguoi_3_mua_sat_lo"

# Trà Leng study extent (WGS84), strictly inside Copernicus GLO-30 tile N15_00_E108_00 (even after UTM rotation)
TRA_LENG_BBOX_WGS84 = [108.01, 15.16, 108.115, 15.26]
COPERNICUS_TILE = "N15_00_E108_00"
WGS84_SRID = 4326
UTM_SRID = 32648  # WGS 84 / UTM Zone 48N (metric planar meters)
PIXEL_SIZE_M = 30.0


def compute_master_utm_grid(
    bbox_wgs84: list[float] | None = None,
    pixel_size_m: float = PIXEL_SIZE_M,
) -> dict[str, Any]:
    """Compute aligned EPSG:32648 raster dimensions and affine transform from WGS84 bbox."""
    min_lon, min_lat, max_lon, max_lat = bbox_wgs84 or TRA_LENG_BBOX_WGS84
    tr = Transformer.from_crs(f"EPSG:{WGS84_SRID}", f"EPSG:{UTM_SRID}", always_xy=True)
    xs, ys = zip(
        tr.transform(min_lon, min_lat),
        tr.transform(max_lon, min_lat),
        tr.transform(max_lon, max_lat),
        tr.transform(min_lon, max_lat),
    )
    min_x = float(np.floor(min(xs) / pixel_size_m) * pixel_size_m)
    max_x = float(np.ceil(max(xs) / pixel_size_m) * pixel_size_m)
    min_y = float(np.floor(min(ys) / pixel_size_m) * pixel_size_m)
    max_y = float(np.ceil(max(ys) / pixel_size_m) * pixel_size_m)

    width = int(round((max_x - min_x) / pixel_size_m))
    height = int(round((max_y - min_y) / pixel_size_m))
    transform = from_origin(min_x, max_y, pixel_size_m, pixel_size_m)

    return {
        "crs": f"EPSG:{UTM_SRID}",
        "width": width,
        "height": height,
        "transform": transform,
        "bounds_utm": [min_x, min_y, max_x, max_y],
        "bbox_wgs84": [min_lon, min_lat, max_lon, max_lat],
        "pixel_size_m": pixel_size_m,
    }


def save_utm_geotiff(
    path: Path,
    array: np.ndarray,
    profile_ref: dict[str, Any],
    dtype: str = "float32",
    nodata: float | int | None = None,
) -> None:
    """Write a tiled, deflated GeoTIFF strictly matching the master EPSG:32648 profile."""
    path.parent.mkdir(parents=True, exist_ok=True)
    profile = {
        "driver": "GTiff",
        "height": int(profile_ref["height"]),
        "width": int(profile_ref["width"]),
        "count": 1,
        "dtype": dtype,
        "crs": profile_ref["crs"],
        "transform": profile_ref["transform"],
        "tiled": True,
        "blockxsize": 128,
        "blockysize": 128,
        "compress": "DEFLATE",
    }
    if nodata is not None:
        profile["nodata"] = nodata
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(array.astype(dtype), 1)


def read_utm_geotiff(path: Path) -> tuple[np.ndarray, dict[str, Any]]:
    with rasterio.open(path) as src:
        arr = src.read(1)
        prof = {
            "crs": str(src.crs),
            "width": src.width,
            "height": src.height,
            "transform": src.transform,
            "bounds_utm": [src.bounds.left, src.bounds.bottom, src.bounds.right, src.bounds.top],
        }
    return arr, prof


def load_master_dem() -> tuple[np.ndarray, dict[str, Any]]:
    dem_path = NGUOI_1_DIR / "outputs" / "dem_tra_leng_utm48n.tif"
    if not dem_path.exists():
        raise FileNotFoundError(
            f"Master DEM chưa tồn tại tại {dem_path}. Hãy chạy nguoi_1_dia_hinh_3d/run.py trước."
        )
    return read_utm_geotiff(dem_path)


def reclassify_by_bins(values: np.ndarray, upper_bounds: list[float]) -> np.ndarray:
    """
    Reclassify continuous array into integer scores 1..5 using 4 ascending upper bounds:
      v <= b0 -> 1
      b0 < v <= b1 -> 2
      b1 < v <= b2 -> 3
      b2 < v <= b3 -> 4
      v > b3 -> 5
    """
    out = np.ones(values.shape, dtype=np.uint8)
    for idx, bound in enumerate(upper_bounds, start=2):
        out[values > bound] = idx
    return out


class OutsideGridError(ValueError):
    """Tọa độ không thuộc ô nào trong khung DEM."""


def grid_cell(grid: dict[str, Any], x: float, y: float, *, boundary_vertex: bool = False) -> tuple[int, int]:
    """Ô chứa điểm trên lưới UTM hướng bắc. Gốc affine là góc trên trái của ô."""
    west, south, east, north = grid["bounds_utm"]
    if not (west <= x <= east and south <= y <= north):
        raise OutsideGridError("Điểm nằm ngoài phạm vi DEM Trà Leng.")
    if not boundary_vertex and (x == east or y == south):
        raise OutsideGridError("Điểm nằm ngoài phạm vi DEM Trà Leng.")
    # Chỉ đỉnh đường vừa cắt ở mép đông/nam được lấy cao độ ô sát biên.
    tr = grid["transform"]
    row = int((north - y) // -tr.e)
    col = int((x - west) // tr.a)
    return min(row, grid["height"] - 1), min(col, grid["width"] - 1)


LSI_CUTS = (2.2, 3.0, 3.8)
LSI_LABELS = ("Thấp", "Trung bình", "Cao", "Rất cao")


def lsi_classes(values):
    """Chuẩn hóa cả float32 và float64 trước khi so sánh ở các ngưỡng."""
    return np.digitize(np.round(np.asarray(values, dtype=float), 5), LSI_CUTS)

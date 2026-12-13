"""
Loads Trà Leng deliverables directly from the 3 modular team folders:
  - nguoi_1_dia_hinh_3d/outputs/
  - nguoi_2_dia_chat_mo_hinh/outputs/
  - nguoi_3_mua_sat_lo/outputs/
"""

from __future__ import annotations

import csv
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
N1_OUT = ROOT_DIR / "nguoi_1_dia_hinh_3d" / "outputs"
N2_OUT = ROOT_DIR / "nguoi_2_dia_chat_mo_hinh" / "outputs"
N3_OUT = ROOT_DIR / "nguoi_3_mua_sat_lo" / "outputs"

import sys
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from shared.grid_contract import WGS84_SRID, read_utm_geotiff  # noqa: E402


class TraLengData:
    def __init__(self) -> None:
        if not (N1_OUT / "metadata.json").exists():
            raise FileNotFoundError("Chưa có dữ liệu Trà Leng. Hãy chạy: backend/.venv/bin/python run_all.py")

        # Người 1 outputs
        self.n1_meta: dict[str, Any] = json.loads((N1_OUT / "metadata.json").read_text(encoding="utf-8"))
        self.dem, self.grid = read_utm_geotiff(N1_OUT / "dem_tra_leng_utm48n.tif")
        self.slope_deg, _ = read_utm_geotiff(N1_OUT / "slope_deg_utm48n.tif")
        self.slope_score, _ = read_utm_geotiff(N1_OUT / "slope_score_utm48n.tif")
        self.tin_json = json.loads((N1_OUT / "tin_tra_leng.json").read_text(encoding="utf-8"))
        self.buildings = gpd.read_file(N1_OUT / "buildings_3d_lod1.gpkg")
        self.roads = gpd.read_file(N1_OUT / "roads_3d.gpkg")
        self.waterways = gpd.read_file(N1_OUT / "waterways.gpkg")

        with open(N1_OUT / "tra_leng_cross_section.csv", encoding="utf-8") as f:
            self.cross_section_rows = [
                {k: float(v) for k, v in row.items()} for row in csv.DictReader(f)
            ]

        # Người 2 outputs
        self.n2_meta: dict[str, Any] = json.loads((N2_OUT / "metadata.json").read_text(encoding="utf-8"))
        self.lithology = gpd.read_file(N2_OUT / "lithology_tra_leng.gpkg")
        self.lithology_score, _ = read_utm_geotiff(N2_OUT / "lithology_score_utm48n.tif")
        self.mock_rain_score, _ = read_utm_geotiff(N2_OUT / "mock_rain_score_utm48n.tif")

        # Người 3 outputs
        self.n3_meta: dict[str, Any] = json.loads((N3_OUT / "metadata.json").read_text(encoding="utf-8"))
        self.rain_molave_mm, _ = read_utm_geotiff(N3_OUT / "rain_mm_2020_10_26_28_molave_utm48n.tif")
        self.rain_molave_score, _ = read_utm_geotiff(N3_OUT / "rain_score_2020_10_26_28_molave_utm48n.tif")
        self.rain_dry_mm, _ = read_utm_geotiff(N3_OUT / "rain_mm_2020_10_22_24_it_mua_utm48n.tif")
        self.rain_dry_score, _ = read_utm_geotiff(N3_OUT / "rain_score_2020_10_22_24_it_mua_utm48n.tif")
        self.landslides = gpd.read_file(N3_OUT / "vet_sat_lo_molave_2020.gpkg")

        val_path = N3_OUT / "kiem_chung_molave_vs_it_mua.json"
        self.validation = json.loads(val_path.read_text(encoding="utf-8")) if val_path.exists() else None

        # Precompute WGS84 versions for CesiumJS display
        self.buildings_wgs = self.buildings.to_crs(epsg=WGS84_SRID)
        self.roads_wgs = self.roads.to_crs(epsg=WGS84_SRID)
        self.waterways_wgs = self.waterways.to_crs(epsg=WGS84_SRID)
        self.lithology_wgs = self.lithology.to_crs(epsg=WGS84_SRID)
        self.landslides_wgs = self.landslides.to_crs(epsg=WGS84_SRID)

        self.pixel_area_km2 = (30.0 * 30.0) / 1_000_000.0

    def sample_utm_rc(self, utm_x: float, utm_y: float) -> tuple[int, int]:
        inv_tr = ~self.grid["transform"]
        col, row = inv_tr * (utm_x, utm_y)
        h, w = self.dem.shape
        return int(np.clip(round(row), 0, h - 1)), int(np.clip(round(col), 0, w - 1))


@lru_cache(maxsize=1)
def get_tra_leng_data() -> TraLengData:
    return TraLengData()

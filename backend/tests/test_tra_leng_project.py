from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import rasterio
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from app.main import app  # noqa: E402
from shared.grid_contract import NGUOI_1_DIR, NGUOI_2_DIR, NGUOI_3_DIR  # noqa: E402

client = TestClient(app)


def test_all_three_person_deliverables_exist():
    n1_in = NGUOI_1_DIR / "inputs"
    n2_in = NGUOI_2_DIR / "inputs"
    n3_in = NGUOI_3_DIR / "inputs"
    n1 = NGUOI_1_DIR / "outputs"
    n2 = NGUOI_2_DIR / "outputs"
    n3 = NGUOI_3_DIR / "outputs"

    for p in [
        n1_in / "copernicus_dem_raw_wgs84.tif",
        n1_in / "overture_buildings_raw.gpkg",
        n1_in / "overture_roads_raw.gpkg",
        n1_in / "overture_waterways_raw.gpkg",
        n2_in / "lithology_rules.csv",
        n2_in / "ahp_weights.csv",
        n2_in / "soilgrids_clay_sample.json",
        n3_in / "era5_oct2020_stations_raw.json",
        n3_in / "rain_thresholds.csv",
        n3_in / "vet_sat_lo_molave_raw.csv",
        n1 / "dem_tra_leng_utm48n.tif",
        n1 / "slope_deg_utm48n.tif",
        n1 / "slope_score_utm48n.tif",
        n1 / "tin_tra_leng.gpkg",
        n1 / "tin_tra_leng.json",
        n1 / "buildings_3d_lod1.gpkg",
        n1 / "roads_3d.gpkg",
        n1 / "waterways.gpkg",
        n1 / "tra_leng_cross_section.csv",
        n1 / "tra_leng_cross_section.png",
        n1 / "tra_leng_3d_qgis.qgs",
        n2 / "lithology_tra_leng.gpkg",
        n2 / "lithology_score_utm48n.tif",
        n2 / "mock_rain_score_utm48n.tif",
        n2 / "lsi_mock_test_utm48n.tif",
        n2 / "lsi_mock_test_map.png",
        n2 / "lsi_molave_2020_10_26_28_utm48n.tif",
        n2 / "lsi_dry_2020_10_22_24_utm48n.tif",
        n2 / "lsi_so_sanh_2_ky_map.png",
        n2 / "bang_diem_va_trong_so.md",
        n2 / "landslide_mcda_3layers.model3",
        n2 / "mo_hinh_mcda_qgis.qgs",
        n3 / "rain_mm_2020_10_26_28_molave_utm48n.tif",
        n3 / "rain_score_2020_10_26_28_molave_utm48n.tif",
        n3 / "rain_mm_2020_10_22_24_it_mua_utm48n.tif",
        n3 / "rain_score_2020_10_22_24_it_mua_utm48n.tif",
        n3 / "mua_thang10_2020.csv",
        n3 / "bieu_do_mua_thang10_2020.png",
        n3 / "vet_sat_lo_molave_2020.gpkg",
        n3 / "kiem_chung_molave_vs_it_mua.json",
        n3 / "kiem_chung_molave_vs_it_mua.png",
        n3 / "mua_va_sat_lo_qgis.qgs",
    ]:
        assert p.exists() and p.stat().st_size > 0, f"Missing or empty deliverable: {p}"


def test_master_utm48n_grid_alignment_across_all_3_people():
    rasters = [
        NGUOI_1_DIR / "outputs" / "dem_tra_leng_utm48n.tif",
        NGUOI_1_DIR / "outputs" / "slope_score_utm48n.tif",
        NGUOI_2_DIR / "outputs" / "lithology_score_utm48n.tif",
        NGUOI_2_DIR / "outputs" / "mock_rain_score_utm48n.tif",
        NGUOI_2_DIR / "outputs" / "lsi_molave_2020_10_26_28_utm48n.tif",
        NGUOI_3_DIR / "outputs" / "rain_score_2020_10_26_28_molave_utm48n.tif",
        NGUOI_3_DIR / "outputs" / "rain_score_2020_10_22_24_it_mua_utm48n.tif",
    ]
    profiles = []
    for r in rasters:
        with rasterio.open(r) as src:
            profiles.append((str(src.crs), src.width, src.height, tuple(src.transform)))
    ref = profiles[0]
    assert ref[0] == "EPSG:32648"
    for p in profiles[1:]:
        assert p == ref, f"Grid mismatch: {p} != {ref}"


def test_qgis_xml_files_valid():
    xml_files = [
        NGUOI_1_DIR / "outputs" / "tra_leng_3d_qgis.qgs",
        NGUOI_2_DIR / "outputs" / "mo_hinh_mcda_qgis.qgs",
        NGUOI_2_DIR / "outputs" / "landslide_mcda_3layers.model3",
        NGUOI_3_DIR / "outputs" / "mua_va_sat_lo_qgis.qgs",
    ]
    for xf in xml_files:
        root = ET.parse(xf).getroot()
        assert root is not None


def test_molave_vs_dry_physics_and_api():
    r_health = client.get("/api/health")
    assert r_health.status_code == 200

    r_bundle = client.get("/api/bundle")
    assert r_bundle.status_code == 200
    jb = r_bundle.json()
    assert jb["nguoi_1"]["tin"]["triangle_count"] > 500
    assert len(jb["nguoi_1"]["cross_section_rows"]) >= 40
    assert len(jb["nguoi_3"]["landslides"]["features"]) >= 8

    molave = client.post("/api/analyze", json={"period": "molave", "buffer_meters": 150}).json()
    dry = client.post("/api/analyze", json={"period": "dry", "buffer_meters": 150}).json()
    mock = client.post("/api/analyze", json={"period": "mock", "buffer_meters": 150}).json()

    assert molave["ahp_cr"] < 0.10
    assert molave["mean_lsi"] > dry["mean_lsi"]
    assert molave["high_risk_area_km2"] > dry["high_risk_area_km2"]
    assert molave["alert"]["level"] == 4
    assert dry["alert"]["level"] == 1
    assert mock["overlay_png_url"].startswith("data:image/png;base64,")

    val = jb["nguoi_3"]["validation"]
    assert val is not None
    assert val["molave_2020_10_26_28"]["auc"] >= 0.70

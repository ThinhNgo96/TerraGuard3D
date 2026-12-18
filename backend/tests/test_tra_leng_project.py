from __future__ import annotations

import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import geopandas as gpd
import numpy as np
import pytest
from rasterio.features import rasterize
from scipy.stats import rankdata
import rasterio
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from app.main import app  # noqa: E402
from shared.grid_contract import (  # noqa: E402
    NGUOI_1_DIR, NGUOI_2_DIR, NGUOI_3_DIR, OutsideGridError,
    compute_master_utm_grid, grid_cell, lsi_classes,
)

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
    assert len(jb["nguoi_3"]["landslides"]["features"]) == 115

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
    assert val["positive_count"] == 115
    for key, result in [("dry_2020_10_22_24", dry), ("molave_2020_10_26_28", molave)]:
        assert result["high_risk_area_km2"] == pytest.approx(val[key]["high_risk_area_km2"], abs=0.0005)


@pytest.mark.parametrize("period,key", [("dry", "dry_2020_10_22_24"), ("molave", "molave_2020_10_26_28")])
def test_inspect_and_auc_match_rasters(period, key):
    """Kiểm tra từng điểm bằng rasterio và tính AUC độc lập qua tổng hạng."""
    out = NGUOI_3_DIR / "outputs"
    sites = gpd.read_file(out / "vet_sat_lo_molave_2020.gpkg")
    source = gpd.read_file(NGUOI_3_DIR / "inputs/molave_trong_khung.gpkg")
    assert set(sites.id) == set(source.loc[source.Landslide == 1, "source_fid"])
    with rasterio.open(NGUOI_2_DIR / "outputs" / f"lsi_{key}_utm48n.tif") as src:
        pos = np.array([float(v[0]) for v in src.sample(zip(sites.geometry.x, sites.geometry.y))])
        mask = rasterize(source.make_valid(), out_shape=src.shape, transform=src.transform, all_touched=True)
        bg = src.read(1)[mask == 0]
    pos = pos.round(5)
    for pt, value in zip(sites.itertuples(), pos):
        response = client.get("/api/inspect", params={"period": period, "lon": pt.lon, "lat": pt.lat})
        assert response.status_code == 200
        info = response.json()
        assert info["lsi"] == value, pt.id
        assert info["elev_m"] == pytest.approx(pt.elev_m, abs=0.051)
        assert info["slope_deg"] == pytest.approx(pt.slope_deg, abs=0.051)
        tier = np.searchsorted([2.2, 3.0, 3.8], value, side="right")
        assert info["risk_label_vi"] == ["Thấp", "Trung bình", "Cao", "Rất cao"][tier]
    report = client.get("/api/bundle").json()["nguoi_3"]["validation"]
    n = len(pos)
    ranks = rankdata(np.concatenate([pos, bg.astype(float).round(5)]), method="average")
    auc = (ranks[:n].sum() - n * (n + 1) / 2) / (n * len(bg))
    assert report["negative_count"] == len(bg)
    assert report[key]["auc"] == pytest.approx(auc, abs=0.00005)
    assert report[key]["high_point_count"] == (pos >= 3).sum()
    assert report[key]["detection_rate_pct"] == round(100 * float((pos >= 3).mean()), 2)


def test_cell_edges_and_float32_thresholds():
    grid = compute_master_utm_grid()
    west, south, east, north = grid["bounds_utm"]
    assert grid_cell(grid, west + 29.9, north - 29.9) == (0, 0)
    assert grid_cell(grid, west + 30, north - 30) == (1, 1)
    assert grid_cell(grid, east, south, boundary_vertex=True) == (374, 381)
    for x, y in [(west - 1, north), (east, north), (west, south), (west, north + 1)]:
        with pytest.raises(OutsideGridError):
            grid_cell(grid, x, y)
    values = np.array([2.19, 2.2, 2.99, 3.0, 3.79, 3.8], dtype=np.float32)
    assert lsi_classes(values).tolist() == [0, 1, 1, 2, 2, 3]


def test_no_data_outside_dem():
    assert client.get("/api/inspect", params={"lon": 108, "lat": 14}).status_code == 422
    response = client.post("/api/cross-section", json={
        "start_lon": 108.05, "start_lat": 15.2, "end_lon": 108, "end_lat": 14,
    })
    assert response.status_code == 422


def test_section_matches_dem_and_api():
    out = NGUOI_1_DIR / "outputs"
    with (out / "tra_leng_cross_section.csv").open() as f:
        rows = list(csv.DictReader(f))
    a, b = client.get("/api/bundle").json()["nguoi_1"]["metadata"]["cross_section"]["line_wgs84"]
    profile = client.post("/api/cross-section", json={
        "start_lon": a[0], "start_lat": a[1], "end_lon": b[0], "end_lat": b[1], "samples": len(rows),
    }).json()["profile"]
    assert len(profile) == len(rows) == 80
    with rasterio.open(out / "dem_tra_leng_utm48n.tif") as src:
        heights = src.sample((float(row["utm_x"]), float(row["utm_y"])) for row in rows)
        for row, point, h in zip(rows, profile, heights):
            assert point["elev_m"] == float(row["elev_m"]) == round(float(h[0]), 1)
            assert point["slope_deg"] == float(row["slope_deg"])


def test_bundle_png_files():
    bundle = client.get("/api/bundle").json()
    urls = [url for part in bundle.values() for name, url in part.items() if name.endswith("_png_url")]
    assert len(urls) == 5
    for url in urls:
        response = client.get(url)
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/png"
        assert response.content.startswith(b"\x89PNG\r\n\x1a\n")


def test_lithology_polygons_match_all_cells():
    directory = NGUOI_2_DIR / "outputs"
    zones = gpd.read_file(directory / "lithology_tra_leng.gpkg")
    with rasterio.open(directory / "lithology_score_utm48n.tif") as src:
        assert zones.crs == src.crs
        scores = rasterize(zip(zones.geometry, zones.rock_score), out_shape=src.shape, transform=src.transform)
        assert np.array_equal(scores, src.read(1))


def test_infrastructure_elevations_and_impact():
    directory = NGUOI_1_DIR / "outputs"
    houses = gpd.read_file(directory / "buildings_3d_lod1.gpkg")
    roads = gpd.read_file(directory / "roads_3d.gpkg")
    with rasterio.open(directory / "dem_tra_leng_utm48n.tif") as src:
        dem = src.read(1)
        for house in houses.itertuples():
            center = house.geometry.centroid
            assert house.base_elev_m == round(float(dem[src.index(center.x, center.y)]), 2)
        for road in roads.geometry:
            for x, y, z in road.coords:
                assert src.bounds.left <= x <= src.bounds.right
                assert src.bounds.bottom <= y <= src.bounds.top
                row, col = src.index(x, y)
                assert z == round(float(dem[min(row, src.height - 1), min(col, src.width - 1)]), 2)
    for period, buildings, km in [("dry", 9, 8.16), ("mock", 289, 25.46), ("molave", 709, 28.06)]:
        impact = client.post("/api/analyze", json={"period": period, "buffer_meters": 150}).json()["spatial_impact"]
        assert impact["exposed_buildings"] == buildings
        assert impact["exposed_road_km"] == km

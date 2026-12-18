"""Kiểm tra độc lập kết quả đã xuất cho bộ dữ liệu bàn giao."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nguoi_3_mua_sat_lo.doi_chieu import roc
from shared.grid_contract import reclassify_by_bins

module = ROOT / 'nguoi_3_mua_sat_lo'
out = module / 'outputs'
terrain = ROOT / 'nguoi_1_dia_hinh_3d/outputs'
model = ROOT / 'nguoi_2_dia_chat_mo_hinh/outputs'
daily = pd.read_csv(out/'mua_thang10_2020.csv')
assert daily.date.tolist() == pd.date_range('2020-10-01','2020-10-31').strftime('%Y-%m-%d').tolist()
assert np.isclose(daily.precip_mm.iloc[25:28].sum(), 289)
assert np.isclose(daily.precip_mm.iloc[21:24].sum(), .6)
bins = [25, 75, 150, 250]
assert reclassify_by_bins(np.array([0,25,26,75,76,150,151,250,251]),bins).tolist() == [1,1,2,2,3,3,4,4,5]
assert roc(np.array([3,3]),np.array([3,3]))[0] == .5
assert roc(np.array([4,5]),np.array([1,2]))[0] == 1
assert roc(np.array([1]),np.array([2]))[0] == 0
with rasterio.open(terrain/'dem_tra_leng_utm48n.tif') as src:
    grid = (src.shape,src.crs,src.transform)
    assert grid[0] == (375,382) and grid[1].to_epsg() == 32648
for path in out.glob('*.tif'):
    with rasterio.open(path) as src:
        assert (src.shape,src.crs,src.transform) == grid, path
        assert src.read_masks(1).all()
for path in out.glob('rain_mm*.tif'):
    with rasterio.open(path) as mm, rasterio.open(out/path.name.replace('_mm_', '_score_')) as score:
        assert np.array_equal(np.digitize(mm.read(1),bins,right=True)+1,score.read(1))
slides = gpd.read_file(out/'vet_molave_polygon.gpkg')
raw = gpd.read_file(module/'inputs/molave_trong_khung.gpkg')
sites = gpd.read_file(out/'vet_sat_lo_molave_2020.gpkg')
assert set(slides.source_fid) == set(raw.loc[raw.Landslide == 1, 'source_fid']) == set(sites.id)
assert slides.is_valid.all() and sites.has_z.all() and sites.within(slides.geometry).all()
results = json.loads((out/'kiem_chung_molave_vs_it_mua.json').read_text())
assert results['positive_count'] == len(slides) == 115
assert np.isclose(results['slide_union_m2'], slides.geometry.union_all().area)
table = pd.read_csv(out/'dien_tich_theo_cap.csv')
background = rasterize(raw.make_valid(),out_shape=grid[0],transform=grid[2],all_touched=True) == 0
for key, frame in table.groupby('ky'):
    assert np.isclose(frame.dien_tich_km2.sum(), 128.925)
    assert np.isclose(frame.dien_tich_vet_m2.sum(), results['slide_union_m2'])
    assert frame.so_diem.sum() == len(slides)
    assert np.isclose(frame.ty_le_vet_pct.iloc[2:].sum(),results[key]['slide_high_pct'],atol=.001)
    with rasterio.open(model/f'lsi_{key}_utm48n.tif') as src:
        pos = np.round(np.array(list(src.sample(zip(sites.geometry.x,sites.geometry.y)))).flatten(),4)
        bg = np.round(src.read(1)[background],4)
    # Tính lại AUC bằng cách so điểm từng cặp. Hai điểm bằng nhau được tính 0,5.
    auc = np.mean([(bg < v).mean() + .5*(bg == v).mean() for v in pos])
    assert np.isclose(auc,results[key]['auc'],atol=.00005)
    assert (pos >= 3).sum() == results[key]['high_point_count']
project = ET.parse(out/'mua_va_sat_lo_qgis.qgs')
for node in project.findall('.//maplayer/datasource'):
    assert (out/node.text).is_file(), node.text
print('Đạt: 31 ngày, hai lớp điểm, lưới DEM, đa giác, điểm Z, diện tích, AUC và đường dẫn QGIS.')

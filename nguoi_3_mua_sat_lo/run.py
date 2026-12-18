"""Phần mưa và sạt lở của TerraGuard3D. Chạy từ thư mục gốc hoặc qua run_all.py."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import rasterio

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from shared.grid_contract import NGUOI_1_DIR, NGUOI_2_DIR, compute_master_utm_grid
from shared.qgis_builder import write_qgis_project
from nguoi_3_mua_sat_lo import doi_chieu, hinh, mua

INPUT = HERE / 'inputs'
OUT = HERE / 'outputs'
GRID = compute_master_utm_grid()
TERRAIN = NGUOI_1_DIR / 'outputs'
MODEL = NGUOI_2_DIR / 'outputs'
LSI = {'dry': 'lsi_dry_2020_10_22_24_utm48n.tif', 'molave': 'lsi_molave_2020_10_26_28_utm48n.tif'}
KEYS = {'dry': 'dry_2020_10_22_24', 'molave': 'molave_2020_10_26_28'}


def read(path):
    with rasterio.open(path) as src:
        if (src.crs, src.transform, src.width, src.height) != (
                GRID['crs'], GRID['transform'], GRID['width'], GRID['height']):
            raise ValueError(f'Lệch lưới chuẩn Trà Leng: {path.name}')
        band = src.read(1, masked=True)
        if band.mask.any() or not np.isfinite(band).all():
            raise ValueError(f'Có ô thiếu trong khung tính: {path.name}')
        return band.data


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False), encoding='utf8')


def project(out):
    layers = [
        dict(id='molave_poly', name='Vết Molave từ S1', path='./vet_molave_polygon.gpkg',
             kind='vector', geom_type='Polygon', visible=True),
        dict(id='molave_sites', name='Điểm đại diện có cao độ', path='./vet_sat_lo_molave_2020.gpkg',
             kind='vector', geom_type='Point', visible=False)
    ]
    for key, label in [('molave','26–28/10'), ('dry','22–24/10')]:
        name = mua.PERIODS[key][0]
        for prefix, title in [('rain_score','Điểm mưa'), ('rain_mm','Tổng mưa (mm)'),
                              ('chirps_mm','CHIRPS (mm)')]:
            if prefix == 'chirps_mm' and not (out/f'{prefix}_{name}_utm48n.tif').exists():
                continue
            layers.append(dict(id=prefix+'_'+key, name=title+' '+label, kind='raster',
                               path=f'./{prefix}_{name}_utm48n.tif',
                               ramp='score5' if prefix=='rain_score' else None,
                               visible=key=='molave' and prefix=='rain_score'))
    write_qgis_project(out/'mua_va_sat_lo_qgis.qgs', 'Trà Leng, tháng 10/2020', GRID['bounds_utm'], layers)


def process(out, require_model):
    dem = read(TERRAIN/'dem_tra_leng_utm48n.tif')
    slope = read(TERRAIN/'slope_deg_utm48n.tif')
    daily, surfaces, meta = mua.make_rain(INPUT, out, dem, GRID)
    hinh.chart(daily, out)
    slides, points, indices, background = doi_chieu.get_slides(
        INPUT/'molave_trong_khung.gpkg', GRID, dem, slope)
    slides.to_file(out/'vet_molave_polygon.gpkg', index=False)
    points.to_file(out/'vet_sat_lo_molave_2020.gpkg', index=False)
    points.drop(columns='geometry').to_csv(out/'diem_dai_dien.csv', index=False)
    points.to_crs(4326).to_file(out/'vet_sat_lo_molave_2020.geojson', index=False)
    meta.update(landslides_count=len(slides), geometry_repairs=int(slides.repaired.sum()),
                study_area='Khung DEM Trà Leng', crs=GRID['crs'], bounds=GRID['bounds_utm'])
    dump(out/'metadata.json', meta)
    project(out)
    if not all((MODEL/name).exists() for name in LSI.values()):
        if require_model:
            raise FileNotFoundError('Thiếu bản đồ LSI của người 2.')
        return None

    slope_score = read(TERRAIN/'slope_score_utm48n.tif')
    rock = read(MODEL/'lithology_score_utm48n.tif')
    weight_path = NGUOI_2_DIR/'inputs/ahp_weights.csv'
    weights = pd.read_csv(weight_path).set_index('factor').weight.to_dict()
    if min(weights.values()) < 0 or not np.isclose(sum(weights.values()), 1):
        raise ValueError('Kiểm tra trọng số của mô hình.')
    overlap = doi_chieu.overlap_areas(slides, GRID)
    result = dict(positive_count=len(points), negative_count=int(background.sum()),
                  slide_union_m2=round(float(overlap.sum()), 3), weights=weights,
                  sample='One interior point per Landslide=1 polygon vs all pixels outside S1 features')
    tables, classes, at_sites = [], {}, {}
    for key, filename in LSI.items():
        lsi = read(MODEL/filename)
        score = read(out/f'rain_score_{mua.PERIODS[key][0]}_utm48n.tif')
        expected = weights['slope']*slope_score + weights['lithology']*rock + weights['rain']*score
        if not np.allclose(lsi, expected, atol=1e-5, rtol=0):
            if require_model:
                raise ValueError('LSI khác đầu vào. Chạy lại mô hình người 2 trước khi đối chiếu.')
            return None
        summary, table, classes[key] = doi_chieu.evaluate(lsi, indices, background, overlap, GRID['pixel_size_m']**2)
        result[KEYS[key]] = summary
        tables.append(table.assign(ky=KEYS[key]))
        at_sites[key] = lsi[indices].astype(float).round(3)
    events = pd.DataFrame({'name': points.event_name, 'date': points.occurred_date,
                           'slope_deg': points.slope_deg.astype(float).round(1),
                           'lsi_molave': at_sites['molave'], 'lsi_dry': at_sites['dry']})
    result['events'] = events.to_dict('records')
    events.to_csv(out/'doi_chieu_tung_vet.csv', index=False)
    pd.concat(tables).to_csv(out/'dien_tich_theo_cap.csv', index=False, float_format='%.6f')
    dump(out/'kiem_chung_molave_vs_it_mua.json', result)
    hinh.maps(dem, GRID, slides, surfaces, classes, out)
    return result


def publish(require_model):
    OUT.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=HERE) as folder:
        temp = Path(folder)
        result = process(temp, require_model)
        if result is None:
            for name in ['kiem_chung_molave_vs_it_mua.json', 'kiem_chung_molave_vs_it_mua.png',
                         'doi_chieu_tung_vet.csv', 'dien_tich_theo_cap.csv', 'ban_do_mua.png', 'chi_tiet_vet.png']:
                (OUT/name).unlink(missing_ok=True)
        for old in OUT.glob('chirps_*.tif'):
            if not (temp/old.name).exists():
                old.unlink()
        for path in temp.iterdir():
            path.replace(OUT/path.name)
    return result


def main():
    result = publish(require_model=False)
    if result is None:
        print('Đã xuất mưa và vết. Chạy người 2 rồi chạy lại phần đối chiếu.')
    else:
        print('Đã đối chiếu', result['positive_count'], 'vết. Kết quả trong', OUT)


def run_validation_if_ready():
    return publish(require_model=True)


if __name__ == '__main__':
    main()

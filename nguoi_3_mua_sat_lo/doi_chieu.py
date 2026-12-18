"""Đối chiếu đa giác kiểm kê với bản đồ LSI trên cùng lưới Trà Leng."""
import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from rasterio.features import rasterize
from rasterio.transform import rowcol

LEVELS = ["Thấp", "Trung bình", "Cao", "Rất cao"]
CUTS = [2.2, 3.0, 3.8]


def get_slides(path, grid, dem, slope):
    raw = gpd.read_file(path)
    if raw.crs != grid['crs'] or not raw.source_fid.is_unique:
        raise ValueError("Kiểm tra CRS và mã bản ghi S1.")
    selected = raw[raw.Landslide == 1].copy()
    selected['repaired'] = ~selected.is_valid
    frame = shapely.box(*grid['bounds_utm'])
    selected.geometry = selected.make_valid().intersection(frame)
    slides = selected.loc[selected.area > 0, ['source_fid', 'ID', 'repaired', 'geometry']].copy()
    if slides.empty or not slides.geom_type.isin(['Polygon', 'MultiPolygon']).all():
        raise ValueError("Kiểm tra hình học đa giác.")
    slides['area_m2'] = slides.area
    points = slides.representative_point()
    rows, cols = rowcol(grid['transform'], points.x, points.y)
    z = dem[rows, cols]
    geo = points.to_crs(4326)
    sites = gpd.GeoDataFrame({
        'id': slides.source_fid, 'event_name': 'Molave #' + slides.source_fid.astype(str),
        'occurred_date': '2020-10', 'source_ref': '10.1371/journal.pone.0308494.s002',
        'elev_m': z.round(1), 'slope_deg': slope[rows, cols].round(1),
        'lon': geo.x, 'lat': geo.y,
    }, geometry=gpd.points_from_xy(points.x, points.y, z), crs=slides.crs)
    # Những đối tượng mã 0 cũng được loại khỏi tập nền vì nhãn chưa rõ.
    mask = rasterize(raw.make_valid(), out_shape=dem.shape, transform=grid['transform'],
                     all_touched=True, dtype='uint8')
    return slides, sites, (rows, cols), mask == 0


def overlap_areas(slides, grid):
    # Tính diện tích thật ở mép từng pixel. Nhiều vết nhỏ hơn 900 m².
    union = slides.geometry.union_all()
    tr = grid['transform']
    hit = rasterize([union], transform=tr, out_shape=(grid['height'], grid['width']),
                    all_touched=True, dtype='uint8')
    r, c = np.nonzero(hit)
    left, top = tr * (c, r)
    cells = shapely.box(left, top + tr.e, left + tr.a, top)
    area = np.zeros_like(hit, dtype=float)
    area[r, c] = shapely.area(shapely.intersection(cells, union))
    if not np.isclose(area.sum(), union.area, atol=0.001, rtol=1e-8):
        raise ValueError('Tổng diện tích giao không khớp diện tích hợp các vết.')
    return area


def roc(positive, background):
    if not positive.size or not background.size:
        raise ValueError('Thiếu điểm vết hoặc ô nền.')
    levels = np.union1d(positive, background)
    def cumulative(values):
        counts = np.bincount(np.searchsorted(levels, values), minlength=len(levels))
        return np.r_[0, np.cumsum(counts[::-1]) / values.size]
    # Cộng các giá trị bằng điểm trong cùng một bước ROC.
    x, y = cumulative(background), cumulative(positive)
    auc = float(np.trapezoid(y, x))
    # Giao diện nhóm ghép hai đường theo chỉ số, nên lấy cùng trục FPR.
    axis = np.linspace(0, 1, 101)
    curve = [{'fpr': round(float(a), 2), 'tpr': round(float(b), 6)}
             for a, b in zip(axis, np.interp(axis, x, y))]
    return round(auc, 4), curve


def evaluate(lsi, indices, background, overlap, pixel_area):
    values = np.round(lsi.astype(float), 5)
    point_scores = values[indices]
    auc, curve = roc(point_scores, values[background])
    high = values >= 3
    classes = np.digitize(values, CUTS)
    table = []
    for number, name in enumerate(LEVELS):
        cells = classes == number
        table.append({
            'cap': name, 'so_o': int(cells.sum()), 'dien_tich_km2': cells.sum()*pixel_area/1e6,
            'ty_le_khung_pct': cells.mean()*100, 'dien_tich_vet_m2': overlap[cells].sum(),
            'ty_le_vet_pct': 100*overlap[cells].sum()/overlap.sum(),
            'so_diem': int(np.sum(np.digitize(point_scores, CUTS) == number))
        })
    summary = {
        'auc': auc, 'roc_curve': curve, 'mean_lsi_at_slides': round(float(point_scores.mean()), 3),
        'detection_rate_pct': round(float((point_scores >= 3).mean()*100), 2),
        'high_point_count': int((point_scores >= 3).sum()),
        'high_risk_area_km2': round(float(high.sum()*pixel_area/1e6), 4),
        'high_area_pct': round(float(high.mean()*100), 3),
        'slide_high_area_m2': round(float(overlap[high].sum()), 3),
        'slide_high_pct': round(float(overlap[high].sum()/overlap.sum()*100), 3)
    }
    return summary, pd.DataFrame(table), classes

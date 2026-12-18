"""Tái tạo đúng lớp mưa nhóm dùng và tính thêm mưa CHIRPS độc lập."""
import json
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from shared.grid_contract import reclassify_by_bins, save_utm_geotiff

DAYS = pd.date_range('2020-10-01', '2020-10-31').strftime('%Y-%m-%d').tolist()
PERIODS = {'dry': ('2020_10_22_24_it_mua', slice(21, 24)),
           'molave': ('2020_10_26_28_molave', slice(25, 28))}


def load_weather(path):
    raw = json.loads(path.read_text(encoding='utf-8'))
    records = []
    series = []
    projection = Transformer.from_crs(4326, 32648, always_xy=True)
    for lon, lat, item in zip(raw['lon_list'], raw['lat_list'], raw['items'], strict=True):
        if item['daily']['time'] != DAYS or item['daily_units']['precipitation_sum'] != 'mm':
            raise ValueError('Chuỗi mưa cần 31 ngày theo thứ tự và đơn vị mm.')
        values = np.asarray(item['daily']['precipitation_sum'], dtype=float)
        if item['utc_offset_seconds'] != 25200 or values.shape != (31,) or not np.isfinite(values).all() or np.any(values < 0):
            raise ValueError('Ngày bị thiếu, lượng mưa âm hoặc sai múi giờ UTC+7.')
        x, y = projection.transform(lon, lat)
        record = dict(lon=lon, lat=lat, lon_api=item['longitude'], lat_api=item['latitude'],
                      utm_x=x, utm_y=y)
        for key, (_, period) in PERIODS.items():
            record[key + '_mm'] = round(float(values[period].sum()), 2)
        records.append(record)
        series.append(values)
    if len(series) != 9:
        raise ValueError('Cần 9 vị trí truy vấn của nhóm.')
    unique = {}
    for record, values in zip(records, series):
        key = (record['lon_api'], record['lat_api'])
        if key in unique and not np.array_equal(unique[key], values):
            raise ValueError("Hai chuỗi khác nhau ở cùng vị trí trả về.")
        unique[key] = values
    return records, series[4], np.mean(list(unique.values()), axis=0)


# Công thức IDW và hiệu chỉnh địa hình của TerraGuard3D (5a8c6c2), giữ để tái lập LSI.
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



def chirps_on_grid(path, grid):
    # Lấy giá trị ô CHIRPS chứa tâm từng ô DEM. Không tạo thêm biến thiên theo độ cao.
    rows, cols = np.indices((grid['height'], grid['width']))
    xs, ys = grid['transform'] * (cols + 0.5, rows + 0.5)
    with rasterio.open(path) as src:
        if list(src.descriptions) != DAYS:
            raise ValueError('Kiểm tra ngày các kênh CHIRPS.')
        lon, lat = Transformer.from_crs(grid['crs'], src.crs, always_xy=True).transform(xs, ys)
        c, r = ~src.transform * (lon, lat)
        if c.min() < 0 or r.min() < 0 or c.max() >= src.width or r.max() >= src.height:
            raise ValueError('CHIRPS chưa phủ hết lưới DEM.')
        data = src.read(masked=True)
        if data.mask.any() or not np.isfinite(data).all() or data.min() < 0:
            raise ValueError('Kiểm tra NoData trong CHIRPS.')
        return data.data.astype(float)[:, r.astype(int), c.astype(int)]


def make_rain(inputs, out, dem, grid):
    rules = pd.read_csv(inputs / 'rain_thresholds.csv')
    bins = rules.max_mm.iloc[:4].astype(float).tolist()
    if rules.score.tolist() != [1, 2, 3, 4, 5] or not np.all(np.diff(bins) > 0):
        raise ValueError('Sai thứ tự bảng điểm mưa.')
    records, center, mean_unique = load_weather(inputs / 'era5_oct2020_stations_raw.json')
    pd.DataFrame(records).to_csv(out / 'vi_tri_truy_van.csv', index=False)
    source = inputs / 'chirps_2020_10.tif'
    chirps = chirps_on_grid(source, grid) if source.exists() else None
    daily = pd.DataFrame({'date': DAYS, 'precip_mm': center, 'mean_unique_mm': mean_unique})
    daily.to_csv(out / 'mua_thang10_2020.csv', index=False, float_format='%.4f')
    meta = {'shared_thresholds_mm': bins, 'center_daily': daily[['date','precip_mm']].to_dict('records'),
            'source': 'Open-Meteo Archive, UTC+7, 9 queries, IDW and DEM adjustment from TerraGuard3D',
            'distinct_locations': len({(r['lon_api'],r['lat_api']) for r in records})}
    surfaces = {}
    for key, (name, period) in PERIODS.items():
        mm = interpolate_rain_utm(records, key + '_mm', dem, grid)
        surfaces[key] = mm
        score = reclassify_by_bins(mm, bins)
        save_utm_geotiff(out / f'rain_mm_{name}_utm48n.tif', mm, grid, 'float32', -9999)
        save_utm_geotiff(out / f'rain_score_{name}_utm48n.tif', score, grid, 'uint8', 0)
        meta[key+'_mean_mm'] = round(float(mm.mean()), 1)
        meta[key+'_max_mm'] = round(float(mm.max()), 1)
        if chirps is not None:
            check = chirps[period].sum(axis=0).astype('float32')
            save_utm_geotiff(out / f'chirps_mm_{name}_utm48n.tif', check, grid, 'float32', -9999)
            save_utm_geotiff(out / f'chirps_score_{name}_utm48n.tif', reclassify_by_bins(check, bins), grid, 'uint8', 0)
            meta[key+'_chirps_mm'] = round(float(check.mean()), 2)
        meta[key+'_unique_mean_mm'] = round(float(mean_unique[period].sum()), 2)
        meta[key+'_center_mm'] = round(float(center[period].sum()), 1)
        meta[key+'_score_counts'] = np.bincount(score.ravel(), minlength=6)[1:].tolist()
    return daily, surfaces, meta

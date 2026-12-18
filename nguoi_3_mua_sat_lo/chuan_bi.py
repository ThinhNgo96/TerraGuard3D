"""Cắt từ S1 Data (ZIP của PLOS) và ảnh CHIRPS v2 khi cần dựng lại inputs."""
import argparse
import gzip
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.io import MemoryFile
from rasterio.warp import transform_bounds
from rasterio.windows import Window, from_bounds

INPUT = Path(__file__).resolve().parent / 'inputs'


def inventory(archive, dem):
    path = f"/vsizip/{archive.resolve()}/Final_total/Molave_landslides.shp"
    data = gpd.read_file(path, engine="pyogrio", bbox=tuple(dem.bounds), fid_as_index=True)
    if data.crs != dem.crs or data.empty:
        raise ValueError("Kiểm tra hệ tọa độ hoặc tên lớp Molave.")
    # Giữ cả các bản ghi chưa có mã 1 để kiểm tra được bước lọc.
    data.index.name = 'source_fid'
    data.reset_index().drop(columns='geometry').to_csv(INPUT / 'vet_sat_lo_molave_raw.csv', index=False)
    data.reset_index().to_file(INPUT / 'molave_trong_khung.gpkg', driver='GPKG', index=False)


def rainfall(folder, dem):
    bbox = transform_bounds(dem.crs, 'EPSG:4326', *dem.bounds)
    stack = []
    for i in range(1, 32):
        name = f'chirps-v2.0.2020.10.{i:02}.tif.gz'
        with gzip.open(folder / name) as stream, MemoryFile(stream.read()) as mem, mem.open() as src:
            window = from_bounds(*bbox, transform=src.transform)
            left, top = int(window.col_off), int(window.row_off)
            width = int(np.ceil(window.col_off + window.width)) - left
            height = int(np.ceil(window.row_off + window.height)) - top
            window = Window(left, top, width, height)
            transform = src.window_transform(window)
            if src.crs.to_epsg() != 4326 or (stack and transform != origin):
                raise ValueError(f'Lưới sai ở {name}')
            origin = transform
            band = src.read(1, window=window, masked=True)
            if band.mask.any() or not np.isfinite(band).all() or band.min() < 0:
                raise ValueError(f'Thiếu lượng mưa ở {name}')
            stack.append(band.data)
    with rasterio.open(INPUT / 'chirps_2020_10.tif', 'w', driver='GTiff', crs='EPSG:4326',
                       transform=origin, width=width, height=height, count=31, dtype='float32') as dst:
        dst.write(np.stack(stack))
        for i in range(1, 32):
            dst.set_band_description(i, f'2020-10-{i:02}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', type=Path, help='Tệp S1 Data của Das và cộng sự')
    parser.add_argument('--chirps', type=Path, help='Thư mục 31 tệp .tif.gz tháng 10/2020')
    args = parser.parse_args()
    with rasterio.open(INPUT.parents[1] / 'nguoi_1_dia_hinh_3d/outputs/dem_tra_leng_utm48n.tif') as dem:
        if args.zip:
            inventory(args.zip, dem)
        if args.chirps:
            rainfall(args.chirps, dem)

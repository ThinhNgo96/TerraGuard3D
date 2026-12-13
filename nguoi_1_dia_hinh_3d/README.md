# Người 1 – Địa hình 3D (Trà Leng, Nam Trà My)

## Dữ liệu đầu vào (`inputs/`)
- `inputs/copernicus_dem_raw_wgs84.tif`: Dữ liệu DEM thô tải từ Copernicus GLO-30 (tự động đọc cục bộ để chạy lại offline).
- `inputs/overture_buildings_raw.gpkg`, `overture_roads_raw.gpkg`, `overture_waterways_raw.gpkg`: Dữ liệu nền công trình, đường giao thông, sông suối khu vực Trà Leng.
- `config.json`: Ngưỡng phân cấp điểm độ dốc (1–5) và tọa độ tuyến mặt cắt A→B.

## Sản phẩm bàn giao (`outputs/`)
1. `dem_tra_leng_utm48n.tif` — Master DEM (`EPSG:32648`, 30m × 30m) làm lưới chuẩn cho Người 2 & Người 3.
2. `slope_deg_utm48n.tif` & `slope_score_utm48n.tif` — Độ dốc (°) và raster điểm độ dốc (`1–5`).
3. `tin_tra_leng.gpkg`, `buildings_3d_lod1.gpkg`, `roads_3d.gpkg`, `waterways.gpkg`.
4. `tra_leng_cross_section.png`, `.csv`, `.gpkg` — Mặt cắt địa hình qua vết sạt lở Thôn 1 Trà Leng.
5. `tra_leng_3d_qgis.qgs` — Dự án QGIS 3D mở trực tiếp (`Project → New 3D Map View`).

## Cách tự chỉnh sửa & chạy lại
```bash
backend/.venv/bin/python nguoi_1_dia_hinh_3d/run.py            # Chạy từ inputs/ cục bộ (nhanh, offline)
backend/.venv/bin/python nguoi_1_dia_hinh_3d/run.py --refresh  # Tải lại nguồn từ Internet
```

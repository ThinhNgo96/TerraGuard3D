# Người 3 – Mưa và Vết sạt lở (Trà Leng, Bão Molave 10/2020)

## Dữ liệu đầu vào (`inputs/`) — Chỉnh sửa trực tiếp bằng Excel / Text Editor
- `inputs/era5_oct2020_stations_raw.json`: Chuỗi lượng mưa tháng 10/2020 lưu cục bộ (tải từ Open-Meteo ERA5 Archive).
- `inputs/rain_thresholds.csv`: Bộ ngưỡng dùng chung để chấm điểm `1–5` cho cả 2 kỳ mưa.
- `inputs/vet_sat_lo_molave_raw.csv`: Danh sách tọa độ và mô tả các vết sạt lở do Bão Molave (có thể thêm/sửa dòng trực tiếp).

## Sản phẩm bàn giao (`outputs/`)
1. `rain_mm_2020_10_26_28_molave_utm48n.tif` & `rain_score_2020_10_26_28_molave_utm48n.tif`.
2. `rain_mm_2020_10_22_24_it_mua_utm48n.tif` & `rain_score_2020_10_22_24_it_mua_utm48n.tif`.
3. `bieu_do_mua_thang10_2020.png` & `mua_thang10_2020.csv`.
4. `vet_sat_lo_molave_2020.gpkg` & `.geojson`.
5. `kiem_chung_molave_vs_it_mua.json` & `.png` — Kiểm chứng ROC-AUC và đối chiếu 2 kỳ mưa.
6. `mua_va_sat_lo_qgis.qgs` — Dự án QGIS của Người 3.

## Cách tự chỉnh sửa & chạy lại
```bash
backend/.venv/bin/python nguoi_3_mua_sat_lo/run.py            # Chạy từ inputs/ cục bộ
backend/.venv/bin/python nguoi_3_mua_sat_lo/run.py --refresh  # Tải lại mưa ERA5 từ API
```

# Người 2 – Địa chất và Mô hình MCDA 3 Lớp (Trà Leng, Nam Trà My)

Ranh giới thạch học được mô phỏng từ DEM và độ dốc. Tên nhóm đá là quy ước cho đồ án, chưa được xác minh bằng bản đồ khảo sát.

## Dữ liệu đầu vào (`inputs/`) — Chỉnh sửa trực tiếp bằng Excel / Text Editor
- `inputs/lithology_rules.csv`: Bảng phân loại nhóm đá (`Q_al`, `PR_kd`, `PZ_bg`, `FZ_tm`) và điểm số `1–5`.
- `inputs/ahp_weights.csv`: Trọng số 3 lớp nhân tố (`slope`, `lithology`, `rain`).
- `inputs/soilgrids_clay_sample.json`: Mẫu độ sét lưu cục bộ từ ISRIC SoilGrids 2.0.

## Sản phẩm bàn giao (`outputs/`)
1. `lithology_tra_leng.gpkg` & `lithology_score_utm48n.tif` — Ranh giới thạch học và raster điểm đá (`1–5`).
2. `mock_rain_score_utm48n.tif`, `lsi_mock_test_utm48n.tif`, `lsi_mock_test_map.png` — Raster mưa mẫu và kết quả chạy thử ngay lập tức.
3. `bang_diem_va_trong_so.md` & `.csv` — Bảng giải thích điểm số, trọng số và tỷ số nhất quán AHP (`CR < 0.10`).
4. `landslide_mcda_3layers.model3` & `mo_hinh_mcda_qgis.qgs` — Mô hình QGIS Graphical Modeler 3 lớp và dự án QGIS.
5. `lsi_molave_2020_10_26_28_utm48n.tif`, `lsi_dry_2020_10_22_24_utm48n.tif`, `lsi_so_sanh_2_ky_map.png` — Bản đồ kết quả & so sánh 2 kỳ mưa từ Người 3.

## Cách tự chỉnh sửa & chạy lại
- Mở `inputs/lithology_rules.csv` hoặc `inputs/ahp_weights.csv` để đổi điểm/trọng số, sau đó chạy:
```bash
backend/.venv/bin/python nguoi_2_dia_chat_mo_hinh/run.py
```

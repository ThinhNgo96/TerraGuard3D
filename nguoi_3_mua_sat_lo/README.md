# Mưa và sạt lở ở Trà Leng

[Xem phần báo cáo và bốn hình](BAO_CAO.md). Mở `outputs/mua_va_sat_lo_qgis.qgs` để xem các lớp hoặc chạy `python nguoi_3_mua_sat_lo/run.py` từ thư mục gốc.

- `mua.py` đọc mưa ngày, tính IDW theo quy trình nhóm và xuất GeoTIFF.
- `chuan_bi.py` trích dữ liệu đầu vào từ phụ lục S1. Bản cắt đã nằm trong `inputs`.
- `doi_chieu.py` tính phần giao đa giác, tỷ lệ theo điểm và AUC.
- `hinh.py` vẽ biểu đồ, hai bản đồ so sánh và hình cận cảnh.
- `run.py` kiểm tra lưới với DEM và đối chiếu LSI trước khi xuất số liệu.
- Chạy `python nguoi_3_mua_sat_lo/kiem_tra.py` từ thư mục gốc để kiểm tra kết quả với DEM của người 1 và hai bản đồ LSI của người 2.

Trong WebGIS, mỗi vết là một điểm Z đại diện. Khi tính diện tích dùng `outputs/vet_molave_polygon.gpkg`. Bản này giữ 115 đa giác có mã Landslide bằng 1 trong S1. Đọc mục 3 của báo cáo trước khi so sánh với bản mẫu 10 điểm.

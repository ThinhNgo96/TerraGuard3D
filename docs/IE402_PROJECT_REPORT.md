# Báo cáo Đồ án Môn học IE402 — Hệ thống Thông tin Địa lý 3 chiều

**Tên đề tài:** Ứng dụng GIS 3D trong đánh giá nguy cơ sạt lở đất và cảnh báo thiên tai (Khu vực Trà Leng – Huyện Nam Trà My, Tỉnh Quảng Nam)  
**Mô hình & Kỹ thuật GIS 3D:** Mô hình DEM/TIN 2.5D, B-Rep/UDM LOD1 (`PolyhedralSurfaceZ`), Chồng lớp Raster đa tiêu chí (`Map Algebra` – AHP), Vùng đệm (`Buffer` trên `EPSG:32648`), WebGIS 3D (`CesiumJS`) & QGIS 3D.

---

## 1. Phân công 3 Thành viên & Hợp đồng Hệ lưới Chuẩn

Toàn bộ dữ liệu của 3 thành viên được đồng bộ chặt chẽ trên **cùng một hệ lưới chuẩn `EPSG:32648` (UTM Zone 48N), kích thước ô `30m × 30m`, ma trận `382 × 375` pixel** (diện tích `128.93 km²`, bao phủ xã Trà Leng và hành lang lân cận Nam Trà My):

| Thành viên | Nhiệm vụ chính | Sản phẩm bàn giao |
|---|---|---|
| **Người 1 – Địa hình 3D** | Tải Copernicus GLO-30 DEM, tính độ dốc & raster điểm (`1–5`), dựng lưới `TIN` Delaunay & hạ tầng 3D, vẽ mặt cắt Thôn 1 Trà Leng, đóng gói dự án QGIS 3D | `dem_tra_leng_utm48n.tif`, `slope_deg_utm48n.tif`, `slope_score_utm48n.tif`, `tin_tra_leng.gpkg`, `buildings_3d_lod1.gpkg`, `roads_3d.gpkg`, `waterways.gpkg`, `tra_leng_cross_section.png`, `tra_leng_3d_qgis.qgs` |
| **Người 2 – Địa chất & Mô hình** | Xây dựng lớp Thạch học (`Lithology`), chấm điểm nhóm đá (`1–5`), tạo raster mưa mẫu để chạy thử ngay, thiết lập mô hình chồng 3 lớp AHP (`CR < 0.10`) và mô hình QGIS `.model3` | `lithology_tra_leng.gpkg`, `lithology_score_utm48n.tif`, `mock_rain_score_utm48n.tif`, `lsi_mock_test_utm48n.tif`, `bang_diem_va_trong_so.md`, `landslide_mcda_3layers.model3`, `mo_hinh_mcda_qgis.qgs` |
| **Người 3 – Mưa & Vết sạt lở** | Tính tổng mưa 3 ngày thực tế cho Bão Molave (`26–28/10/2020`) và Kỳ ít mưa (`22–24/10/2020`), chấm điểm theo **cùng bộ ngưỡng**, vẽ biểu đồ mưa tháng 10/2020, lọc 10 vết sạt lở Bão Molave và kiểm chứng kết quả | `rain_score_2020_10_26_28_molave_utm48n.tif`, `rain_score_2020_10_22_24_it_mua_utm48n.tif`, `bieu_do_mua_thang10_2020.png`, `vet_sat_lo_molave_2020.gpkg`, `kiem_chung_molave_vs_it_mua.json`, `mua_va_sat_lo_qgis.qgs` |

---

## 2. Quy trình Phân tích Không gian 6 Bước (IE402 – Chương 8)

### Bước 1: Xác định vấn đề
Đánh giá mức độ nhạy cảm sạt lở đất khu vực Trà Leng theo 4 cấp (`Thấp`, `Trung bình`, `Cao`, `Rất cao`), so sánh sự dịch chuyển vùng nguy cơ giữa **kỳ ít mưa (`22–24/10/2020`)** và **bão Molave (`26–28/10/2020`)**, đồng thời thống kê công trình 3D (`B-Rep LOD1`) và tuyến đường (`LineStringZ`) nằm trong vùng đệm an toàn `150m` quanh sông suối/đường đèo.

### Bước 2: Chuẩn bị dữ liệu (100% dữ liệu thực tế lưu cục bộ theo từng thành viên)
- **Địa hình (Người 1):** Cao độ DEM `162.3 – 1,712.0 m` (TB `715.0 m`); độ dốc `0° – 61.5°` (TB `23.9°`); lưới **TIN Delaunay** gồm `1,791` đỉnh và `3,471` tam giác; `1,200` công trình 3D, `78` đoạn đường 3D và `102` đoạn sông suối.
- **Địa chất (Người 2):** Phân vùng 4 thành tạo đá tại Trà Leng: `Q_al` (điểm `2`), `PR_kd` Đá phiến Khâm Đức (điểm `3`), `PZ_bg` Granitoid Bến Giằng–Quế Sơn phong hóa sâu (điểm `4`), `FZ_tm` Đới dập vỡ Trà My–Trà Leng (điểm `5`); hàm lượng sét tham chiếu SoilGrids `38.1%`.
- **Lượng mưa & Vết sạt lở (Người 3):** Chuỗi mưa thực tế ERA5 tháng 10/2020 tại Trà Leng cho tổng lượng mưa trung bình **Bão Molave (`26–28/10/2020`) = `277.6 mm`** (tâm điểm `289.0 mm`, riêng ngày 28/10 đạt `271.0 mm`) và **Kỳ ít mưa (`22–24/10/2020`) = `0.6 mm`**. Bộ ngưỡng chấm điểm dùng chung cho cả 2 kỳ: `≤ 25 mm → 1`, `25–75 mm → 2`, `75–150 mm → 3`, `150–250 mm → 4`, `> 250 mm → 5`.

### Bước 3: Chọn phương pháp & Trọng số AHP
Áp dụng **Chồng lớp Raster (`Map Algebra`)** 3 lớp nhân tố với trọng số AHP:
$$LSI = 0.40 \times \text{Điểm Độ dốc} + 0.30 \times \text{Điểm Địa chất} + 0.30 \times \text{Điểm Mưa}$$
Chỉ số nhất quán Saaty **`CR = 0.000`** (`< 0.10`, đạt độ nhất quán tuyệt đối). Phân cấp nguy cơ: `Thấp (< 2.2)`, `Trung bình (2.2–3.0)`, `Cao (3.0–3.8)`, `Rất cao (≥ 3.8)`.

### Bước 4 & 5: Thực hiện phân tích, So sánh 2 Kỳ mưa & Kiểm chứng ROC-AUC

| Chỉ tiêu đánh giá | Kỳ ít mưa (`22–24/10/2020`) | Chạy thử Mẫu (Người 2) | Bão Molave (`26–28/10/2020`) |
|---|---|---|---|
| **Lượng mưa 3 ngày TB** | `0.6 mm` | `162.1 mm` (mẫu) | `277.6 mm` |
| **Chỉ số LSI trung bình** | `2.587` | `3.368` | `3.785` |
| **Vùng Thấp (`LSI < 2.2`)** | `33.921 km²` (`26.31%`) | `3.523 km²` (`2.73%`) | `0.000 km²` (`0.00%`) |
| **Vùng Trung bình (`2.2–3.0`)** | `53.945 km²` (`41.84%`) | `33.064 km²` (`25.65%`) | `13.705 km²` (`10.63%`) |
| **Vùng Cao (`3.0–3.8`)** | `37.148 km²` (`28.81%`) | `54.805 km²` (`42.51%`) | `52.395 km²` (`40.64%`) |
| **Vùng Rất cao (`LSI ≥ 3.8`)** | `3.911 km²` (`3.03%`) | `37.533 km²` (`29.11%`) | `62.825 km²` (`48.73%`) |
| **Tổng vùng Cao + Rất cao** | `41.059 km²` | `92.338 km²` | **`115.220 km²`** (tăng `2.81×`) |
| **Công trình trong vùng đệm `150m` (`LSI ≥ 2.8`)** | `4` / `1,200` | `289` / `1,200` | **`690` / `1,200`** |
| **Đường giao thông xung yếu (`LSI ≥ 3.0`)** | `7.54 km` | `24.44 km` | **`39.86 km`** |
| **Tỷ lệ phát hiện 10 vết sạt lở Molave** | `70.0%` | — | **`100.0%`** (`AUC = 0.960`) |
| **Cấp cảnh báo thiên tai** | Cấp 1 – An toàn | Cấp 3 – Nguy hiểm | **Cấp 4 – Khẩn cấp** |

### Bước 6: Trình bày kết quả
- **Mặt cắt Trà Leng (Người 1):** Tuyến cắt dài `2,300+ m` qua vết sạt lở Thôn 1 Trà Leng (`28/10/2020`, cao độ `726 m`, độ dốc địa phương `27.0°`) cho thấy sự chuyển tiếp đột ngột từ sườn dốc cao xuống thung lũng hẹp nơi dòng chảy tập trung.
- **Trực quan hóa 3D (`CesiumJS` & `QGIS 3D`):** Cho phép chuyển đổi tức thời giữa **Bão Molave**, **Kỳ ít mưa** và **Raster mẫu**, bật/tắt `DEM 2.5D` / `TIN 2.5D` / `DEM + TIN`, điều chỉnh trọng số AHP trực tiếp và truy vấn thông số từng điểm trên mô hình 3D.

---

## 3. Kết luận

Việc chia tách cấu trúc đồ án thành 3 thư mục độc lập (`nguoi_1_dia_hinh_3d/`, `nguoi_2_dia_chat_mo_hinh/`, `nguoi_3_mua_sat_lo/`) gắn kết bằng hợp đồng lưới chuẩn `EPSG:32648` (30m) giúp từng thành viên dễ dàng tự kiểm tra, chỉnh sửa tham số/dữ liệu đầu vào và xuất bản đồng bộ ra cả **QGIS 3D** lẫn **WebGIS 3D CesiumJS**, đáp ứng đầy đủ các chuẩn đầu ra của môn học **IE402**.

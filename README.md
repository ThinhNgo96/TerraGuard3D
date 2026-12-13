# TerraGuard 3D — Trà Leng (Nam Trà My, Quảng Nam)

Đồ án môn **IE402 – Hệ thống Thông tin Địa lý 3 chiều** (UIT – ĐHQG TP.HCM):
- **Tên đề tài:** *Ứng dụng GIS 3D trong đánh giá nguy cơ sạt lở đất và cảnh báo thiên tai.*
- **Yêu cầu chính:** *Phân tích độ dốc, địa chất, lượng mưa để xác định vùng nguy cơ sạt lở.*
- **Mô hình & kỹ thuật GIS 3D:** *Mô hình DEM/TIN, B-Rep/UDM LOD1, phân tích không gian đa tiêu chí (AHP Weighted Overlay), vùng đệm (Buffer) trên hệ tọa độ phẳng `EPSG:32648`, và WebGIS 3D (`CesiumJS` + `FastAPI` + `PostGIS`).*

---

## 1. Cấu trúc 3 Phần việc Độc lập theo Thành viên

Mỗi thành viên có thư mục riêng gồm `inputs/` (dữ liệu nguồn cục bộ để tự kiểm tra/chỉnh sửa), `config.json`, `run.py`, `README.md` và `outputs/` (GeoTIFF `EPSG:32648` 30m, `.gpkg`, `.qgs`, biểu đồ `.png`):

| Thành viên | Thư mục | Nhiệm vụ & Bàn giao chính |
|---|---|---|
| **Người 1 – Địa hình 3D** | [nguoi_1_dia_hinh_3d](file:///Users/thinh.ngo/Workspace/personal/TerraGuard3D/nguoi_1_dia_hinh_3d/README.md) | Master DEM (`dem_tra_leng_utm48n.tif`), Độ dốc & Raster điểm độ dốc (`1–5`), TIN 2.5D Delaunay (`tin_tra_leng.gpkg`), Công trình 3D LOD1 / Đường 3D / Sông suối, Mặt cắt Trà Leng (`tra_leng_cross_section.png/.csv`), Dự án QGIS 3D (`tra_leng_3d_qgis.qgs`). |
| **Người 2 – Địa chất & Mô hình** | [nguoi_2_dia_chat_mo_hinh](file:///Users/thinh.ngo/Workspace/personal/TerraGuard3D/nguoi_2_dia_chat_mo_hinh/README.md) | Lớp Lithology (`lithology_tra_leng.gpkg`) & Raster điểm đá (`1–5`), Raster mưa mẫu (`mock_rain_score_utm48n.tif`) chạy thử ngay, Mô hình QGIS 3 lớp (`landslide_mcda_3layers.model3`), Bảng giải thích điểm/trọng số (`bang_diem_va_trong_so.md`), Bản đồ 2 kỳ mưa. |
| **Người 3 – Mưa & Vết sạt lở** | [nguoi_3_mua_sat_lo](file:///Users/thinh.ngo/Workspace/personal/TerraGuard3D/nguoi_3_mua_sat_lo/README.md) | Hai raster điểm mưa cùng ngưỡng (`26–28/10/2020` Bão Molave vs `22–24/10/2020` Kỳ ít mưa), Biểu đồ mưa 10/2020 (`bieu_do_mua_thang10_2020.png`), Lớp vết sạt lở Molave (`vet_sat_lo_molave_2020.gpkg`), Kiểm chứng ROC-AUC & Dự án QGIS (`mua_va_sat_lo_qgis.qgs`). |

Tất cả các lớp raster của 3 thành viên dùng chung hệ lưới chuẩn trong [shared/grid_contract.py](file:///Users/thinh.ngo/Workspace/personal/TerraGuard3D/shared/grid_contract.py): **`EPSG:32648`, 30m × 30m, kích thước `382 × 375` pixel**.

---

## 2. Chạy Pipeline 3 Người & Kiểm thử

```bash
# Chạy toàn bộ quy trình Người 1 -> Người 3 -> Người 2 -> Kiểm chứng (dùng inputs/ cục bộ)
PYTHONUNBUFFERED=1 backend/.venv/bin/python run_all.py

# Hoặc chạy từng phần riêng lẻ:
backend/.venv/bin/python nguoi_1_dia_hinh_3d/run.py
backend/.venv/bin/python nguoi_2_dia_chat_mo_hinh/run.py
backend/.venv/bin/python nguoi_3_mua_sat_lo/run.py

# Chạy bộ kiểm thử tự động (4 tests: file bàn giao, khớp lưới EPSG:32648, XML QGIS, API)
backend/.venv/bin/pytest backend/tests/test_tra_leng_project.py -v
```

---

## 3. Khởi chạy Giao diện WebGIS 3D (CesiumJS + FastAPI) & PostGIS

```bash
# (Tùy chọn) Bật CSDL PostgreSQL 17 + PostGIS 3.5 + SFCGAL theo IE402 Chương 7
docker compose up -d

# Terminal 1: Backend FastAPI (Port 8000)
backend/.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000

# Terminal 2: Frontend React + CesiumJS (Port 5173)
cd frontend && pnpm dev --host 127.0.0.1 --port 5173
```

Mở trình duyệt tại `http://127.0.0.1:5173`.

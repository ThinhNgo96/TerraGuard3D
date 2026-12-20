# TerraGuard 3D — Trà Leng (Nam Trà My, Quảng Nam)

Đồ án môn **IE402 – Hệ thống Thông tin Địa lý 3 chiều** (UIT – ĐHQG TP.HCM):
- **Tên đề tài:** *Ứng dụng GIS 3D trong đánh giá nguy cơ sạt lở đất và cảnh báo thiên tai.*
- **Yêu cầu chính:** *Phân tích độ dốc, địa chất, lượng mưa để xác định vùng nguy cơ sạt lở.*
- **Mô hình & kỹ thuật GIS 3D:** *Mô hình DEM/TIN, B-Rep/UDM LOD1, phân tích không gian đa tiêu chí (AHP Weighted Overlay), vùng đệm (Buffer) trên hệ tọa độ phẳng `EPSG:32648`, và WebGIS 3D (`CesiumJS` + `FastAPI` + `PostGIS`).*

---

## 1. Cấu trúc 3 Phần việc Độc lập theo Thành viên

Mỗi thành viên có thư mục riêng gồm `inputs/` (dữ liệu nguồn cục bộ để tự kiểm tra/chỉnh sửa), `run.py`, `README.md` và `outputs/` (GeoTIFF `EPSG:32648` 30m, `.gpkg`, `.qgs`, biểu đồ `.png`). Người 1 và Người 2 lưu tham số trong `config.json`; Người 3 cấu hình ngưỡng tại `inputs/rain_thresholds.csv` và tách các bước xử lý thành các module Python:

| Thành viên | Thư mục | Nhiệm vụ & Bàn giao chính |
|---|---|---|
| **Người 1 – Địa hình 3D** | [nguoi_1_dia_hinh_3d](nguoi_1_dia_hinh_3d/README.md) | Master DEM (`dem_tra_leng_utm48n.tif`), Độ dốc & Raster điểm độ dốc (`1–5`), TIN 2.5D Delaunay (`tin_tra_leng.gpkg`), Công trình 3D LOD1 / Đường 3D / Sông suối, Mặt cắt Trà Leng (`tra_leng_cross_section.png/.csv`), Dự án QGIS 3D (`tra_leng_3d_qgis.qgs`). |
| **Người 2 – Địa chất & Mô hình** | [nguoi_2_dia_chat_mo_hinh](nguoi_2_dia_chat_mo_hinh/README.md) | Lớp thạch học mô phỏng (`lithology_tra_leng.gpkg`) & Raster điểm đá (`1–5`), Raster mưa mẫu (`mock_rain_score_utm48n.tif`) chạy thử ngay, Mô hình QGIS 3 lớp (`landslide_mcda_3layers.model3`), Bảng giải thích điểm/trọng số (`bang_diem_va_trong_so.md`), Bản đồ 2 kỳ mưa. |
| **Người 3 – Mưa & Vết sạt lở** | [nguoi_3_mua_sat_lo](nguoi_3_mua_sat_lo/README.md) | Hai raster điểm mưa cùng ngưỡng (`26–28/10/2020` Bão Molave vs `22–24/10/2020` Kỳ ít mưa), Biểu đồ mưa 10/2020 (`bieu_do_mua_thang10_2020.png`), 115 vết sạt lở Molave (`vet_sat_lo_molave_2020.gpkg`), Kiểm chứng ROC-AUC & Dự án QGIS (`mua_va_sat_lo_qgis.qgs`). |

Tất cả các lớp raster của 3 thành viên dùng chung hệ lưới chuẩn trong [shared/grid_contract.py](shared/grid_contract.py): **`EPSG:32648`, 30m × 30m, kích thước `382 × 375` pixel**.

---

## 2. Chạy và kiểm tra

[Báo cáo chung](docs/IE402_PROJECT_REPORT.md) · [Thiết kế PostGIS](docs/IE402_DATABASE_DESIGN.md) · [Đối chiếu 115 vết Molave](nguoi_3_mua_sat_lo/BAO_CAO.md)

Từ thư mục gốc, dùng Python 3.11 và pnpm 10. Lần chạy đầu cần cài thư viện. Các bước tính GIS sử dụng dữ liệu cục bộ.

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
backend/.venv/bin/python run_all.py
backend/.venv/bin/python nguoi_3_mua_sat_lo/kiem_tra.py
backend/.venv/bin/python -m pytest backend/tests -q
```

Thứ tự chạy là địa hình → mưa và vết → mô hình → kiểm chứng. Chạy lại FastAPI sau khi tạo lại dữ liệu vì máy chủ lưu dữ liệu trong bộ nhớ.

Bộ kiểm thử đối chiếu phép tính với raster và tính AUC độc lập bằng tổng hạng. Để kiểm tra riêng mục tiêu AUC ≥ 0,70, chạy `backend/.venv/bin/python run_all.py --require-auc`. Với dữ liệu hiện tại, lệnh này trả mã lỗi vì AUC Molave là 0,563. Các cấp trên WebGIS minh họa kịch bản lịch sử.

## 3. Mở WebGIS

Chạy ở hai cửa sổ terminal từ thư mục gốc.

```bash
backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm build
pnpm dev --host 127.0.0.1 --port 5173
```

Mở [WebGIS](http://127.0.0.1:5173). Vite chuyển tiếp cả `/api` và `/static-outputs` đến FastAPI. Nền ảnh vệ tinh cần mạng. Trên cửa sổ hẹp, dùng nút **Lớp & trọng số** hoặc **Kết quả** để mở từng bảng.

## 4. Thử PostGIS (tùy chọn)

Xem [cách tạo cơ sở dữ liệu và nạp các lớp GIS](docs/IE402_DATABASE_DESIGN.md#4-nạp-dữ-liệu-và-chạy-truy-vấn). WebGIS vẫn chạy trực tiếp từ các tệp trong `outputs`.

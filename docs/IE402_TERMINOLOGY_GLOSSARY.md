# Bảng Thuật ngữ Chuẩn hóa IE402 — Ánh xạ vào Đồ án Trà Leng (3 Thành viên)

Đối chiếu chặt chẽ thuật ngữ trong [IE402.pdf](file:///Users/thinh.ngo/Workspace/personal/TerraGuard3D/references/IE402.pdf) và hệ thống bài giảng `IE402_Chuong1..8.pptx`:

| Chương IE402 | Thuật ngữ chuẩn bài giảng | Áp dụng cụ thể trong TerraGuard 3D (Trà Leng) | Thành phần / Tập tin |
|---|---|---|---|
| **Chương 1 & 1_TT** | **GIS 3D** `(x, y, z)`, **Mô hình trường (Field-based / Raster)**, **Mô hình đối tượng (Object-based / Vector)** | Độ cao DEM, độ dốc, điểm đá, điểm mưa biểu diễn bằng **Raster**; ranh giới thạch học, đường, sông, vết sạt lở biểu diễn bằng **Vector** | `dem_tra_leng_utm48n.tif`, `lithology_tra_leng.gpkg` |
| **Chương 1_TT & 6** | **DEM (Raster 2.5D)** và **TIN (Triangulated Irregular Network – lưới tam giác bất quy tắc, Delaunay)** | **Người 1** tạo cả hai mô hình: `DEM 30m` và lưới `TIN 2.5D` (`3,471` tam giác Delaunay) cho phép bật/tắt so sánh trực tiếp | `nguoi_1_dia_hinh_3d/run.py`, `tin_tra_leng.gpkg` |
| **Chương 3 & 5** | **Họ mô hình B-Rep / UDM (`PolyhedralSurfaceZ`, LOD1)** | Công trình khu vực Trà Leng (`1,200` đối tượng) được dựng khối 3D với cao độ nền từ DEM và chiều cao tầng | `buildings_3d_lod1.gpkg`, `sql/01_schema_postgis.sql` |
| **Chương 6** | **Bài toán có chiều thời gian (`Snapshot`)** | So sánh 2 trạng thái thời gian cùng tháng 10/2020: **Snapshot Kỳ ít mưa (`22–24/10/2020`)** và **Snapshot Bão Molave (`26–28/10/2020`)** | `nguoi_3_mua_sat_lo/`, `TopBar.tsx` |
| **Chương 7** | **3 mức thiết kế CSDL** (`Mức quan niệm` → `Mức logic` → `Mức vật lý`) & **4 thành phần dữ liệu** (`Hình học`, `Thuộc tính`, `Topology`, `Metadata`) | Hiện thực đầy đủ trên PostgreSQL 17 + PostGIS 3.5 + SFCGAL với chỉ mục **R-Tree (`GiST`)** và **4 nhóm hàm OGC `ST_*`** | `docs/IE402_DATABASE_DESIGN.md`, `sql/01_schema_postgis.sql` |
| **Chương 7** | **Kiến trúc WebGIS 3D 3 lớp**: Trình bày (`CesiumJS`) → Nghiệp vụ (`FastAPI`) → Dữ liệu (`PostGIS` / `GeoPackage/GeoTIFF`) | Một ngăn xếp WebGIS 3D thống nhất, có thêm bản mở trực tiếp trên **QGIS 3D** cho 3 thành viên | `frontend/src/components/viewers/CesiumViewer.tsx` |
| **Chương 8** | **Quy trình phân tích không gian 6 bước**; **Vùng đệm (`Buffer`) trên hệ tọa độ phẳng (`EPSG:32648`)**; **Chồng lớp Raster (`Map Algebra` – phân tích đa tiêu chí có trọng số)** | Chồng 3 lớp điểm `Độ dốc (40%) + Địa chất (30%) + Mưa (30%)`, kiểm tra `CR < 0.10`, tính `Buffer` theo mét quanh Sông Leng/đường đèo, kiểm chứng ROC-AUC với 10 vết sạt lở Molave | `nguoi_2_dia_chat_mo_hinh/`, `backend/app/analysis.py` |

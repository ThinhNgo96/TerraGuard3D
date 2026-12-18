# Thiết kế Cơ sở Dữ liệu Không gian 3D — Khu vực Trà Leng (IE402 – Chương 7)

Thiết kế tuân thủ quy trình 3 mức trong bài giảng **IE402 Chương 7** (*Mức quan niệm → Mức logic → Mức vật lý*) và bao gồm đủ **4 thành phần dữ liệu** (`Hình học`, `Thuộc tính`, `Topology`, `Metadata`).

---

## 1. Mức Quan niệm (Conceptual Model — Sơ đồ ER)

```mermaid
erDiagram
    TERRAIN_TIN ||--o{ BUILDING_3D : "giao cắt 3D"
    WATERWAY ||--o{ BUILDING_3D : "vùng đệm Buffer"
    ROAD_3D ||--o{ BUILDING_3D : "vùng đệm Buffer"
    LITHOLOGY_ZONE ||--o{ MOLAVE_LANDSLIDE : "chứa vết sạt lở"
    RAINFALL_SNAPSHOT ||--o{ ALERT_EVENT : "kích hoạt cảnh báo"

    TERRAIN_TIN {
        bigint tri_id PK
        float slope_deg
        float mean_elev_m
    }
    BUILDING_3D {
        bigint building_id PK
        string name
        string lod_level
        float base_elev_m
        float height_m
        string surface_type
    }
    LITHOLOGY_ZONE {
        bigint lith_id PK
        string code
        string name_vi
        int rock_score
    }
    RAINFALL_SNAPSHOT {
        int snapshot_id PK
        string period_code
        date start_date
        date end_date
        float mean_rain_mm
    }
    MOLAVE_LANDSLIDE {
        int landslide_id PK
        string event_name
        string occurred_month
        date occurred_date
        float elev_m
        float slope_deg
    }
```

---

## 2. Mức Logic (Logical Model — Phân bổ theo 3 Thành viên)

- **Người 1 (Địa hình 3D):**
  - `DEM Raster 2.5D` (`dem_tra_leng_utm48n.tif`), `slope_deg_utm48n.tif`, `slope_score_utm48n.tif` (điểm `1–5`).
  - `terrain_tin`: mô hình **TIN 2.5D** (Delaunay, `PolygonZ`).
  - `buildings_3d`: mô hình **B-Rep / UDM (LOD1)** (`geom_2d` kiểu `Polygon`, `geom_3d` kiểu `PolyhedralSurfaceZ` với ngữ nghĩa `WallSurface/RoofSurface`).
  - `roads_3d` (`LineStringZ`), `waterways` (`LineString`).
- **Người 2 (Địa chất & Mô hình MCDA):**
  - `lithology_zones` (`MultiPolygon`, `rock_score` `1–5`).
  - Lưới **LSI** đầu ra của phép **Chồng lớp Raster (`Map Algebra`)** 3 lớp.
- **Người 3 (Mưa & Vết sạt lở — Chiều thời gian `Snapshot`):**
  - `rainfall_snapshots`: trạng thái mưa 3 ngày cho `molave_2020_10_26_28` và `dry_2020_10_22_24`.
  - `molave_landslides` (`PointZ`): 115 điểm đại diện từ kiểm kê Molave. Cột `occurred_month` lưu `2020-10`. Chỉ điền `occurred_date` khi biết ngày cụ thể.
- **Thành phần Metadata (`dataset_metadata`):** Ghi rõ `owner_role`, `data_model`, `srid=32648`, `spatial_res_m=30.0`, `lod_level`, `source_name`.

---

## 3. Mức Vật lý (Physical Model — PostgreSQL 17 + PostGIS 3.5 + SFCGAL)

Xem đầy đủ DDL tại [01_schema_postgis.sql](../sql/01_schema_postgis.sql) và các câu truy vấn **OGC `ST_*`** tại [02_spatial_queries.sql](../sql/02_spatial_queries.sql):
- **Hệ tọa độ phân tích bắt buộc (`EPSG:32648` — UTM Zone 48N, mét):** Toàn bộ phép đo khoảng cách `ST_DWithin`, vùng đệm `ST_Buffer`, diện tích `ST_Area`, thể tích `ST_Volume` và độ dốc thực hiện trên hệ tọa độ phẳng.
- **Chỉ mục không gian R-Tree (`GiST`):** Tạo chỉ mục `USING GIST` trên toàn bộ các cột hình học (`terrain_tin`, `buildings_3d`, `roads_3d`, `waterways`, `lithology_zones`, `molave_landslides`).

## 4. Nạp dữ liệu và chạy truy vấn

Chạy từ gốc repo sau khi đã chạy `run_all.py`. Các lệnh dưới đây dùng tài khoản và tên database mặc định của Compose. Cổng trên máy là 5432, có thể đặt `POSTGIS_PORT` nếu đã có PostgreSQL cục bộ.

```bash
docker compose up -d --wait
backend/.venv/bin/python sql/load_data.py | docker compose exec -T postgis psql -X -U terraguard -d terraguard3d -v ON_ERROR_STOP=1
docker compose exec -T postgis psql -X -U terraguard -d terraguard3d -v ON_ERROR_STOP=1 -v buffer_meters=150 < sql/02_spatial_queries.sql
```

Với volume cũ, hãy chạy lại schema trước bước nạp để thêm cột tháng và giữ ngày chính xác của dữ liệu cũ nếu có.

```bash
docker compose exec -T postgis psql -X -U terraguard -d terraguard3d -v ON_ERROR_STOP=1 -1 < sql/01_schema_postgis.sql
```

Bước nạp dữ liệu dùng một giao dịch và dừng nếu một trong bảy bảng đích đã có dữ liệu. Để chạy trên bộ dữ liệu mới mà vẫn giữ bộ cũ, dùng một tên dự án Compose riêng và cổng khác. Ví dụ, đặt `export COMPOSE_PROJECT_NAME=traleng_demo POSTGIS_PORT=55432` trước các lệnh trên.

Bản chạy thử tạo 3.471 tam giác, 1.200 khối công trình, 79 đoạn đường, 106 đoạn thủy văn, 4 nhóm thạch học mô phỏng, 115 điểm Z và 2 kỳ mưa. Mặt bằng công trình được đùn theo chiều cao rồi dịch đến cao độ nền. Ngày cụ thể của 115 vết được để trống vì nguồn chỉ xác định tháng.

Ở mức mặc định 150 m cho thủy văn và 90 m cho đường, truy vấn đầu trả 150 công trình giao tam giác dốc từ 20°. Truy vấn giao cắt 3D trả 2 cặp công trình và tam giác. Truy vấn thạch học trả 46 điểm ở FZ_tm, 44 ở PZ_bg, 13 ở Q_al và 12 ở PR_kd. Các kết quả này minh họa phép toán PostGIS. Thống kê WebGIS tính riêng theo LSI của kỳ mưa được chọn.

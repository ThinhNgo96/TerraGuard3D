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
  - `molave_landslides` (`PointZ`): 10 vết sạt lở thực tế do Bão Molave.
- **Thành phần Metadata (`dataset_metadata`):** Ghi rõ `owner_role`, `data_model`, `srid=32648`, `spatial_res_m=30.0`, `lod_level`, `source_name`.

---

## 3. Mức Vật lý (Physical Model — PostgreSQL 17 + PostGIS 3.5 + SFCGAL)

Xem đầy đủ DDL tại [01_schema_postgis.sql](file:///Users/thinh.ngo/Workspace/personal/TerraGuard3D/sql/01_schema_postgis.sql) và các câu truy vấn **OGC `ST_*`** tại [02_spatial_queries.sql](file:///Users/thinh.ngo/Workspace/personal/TerraGuard3D/sql/02_spatial_queries.sql):
- **Hệ tọa độ phân tích bắt buộc (`EPSG:32648` — UTM Zone 48N, mét):** Toàn bộ phép đo khoảng cách `ST_DWithin`, vùng đệm `ST_Buffer`, diện tích `ST_Area`, thể tích `ST_Volume` và độ dốc thực hiện trên hệ tọa độ phẳng.
- **Chỉ mục không gian R-Tree (`GiST`):** Tạo chỉ mục `USING GIST` trên toàn bộ các cột hình học (`terrain_tin`, `buildings_3d`, `roads_3d`, `waterways`, `lithology_zones`, `molave_landslides`).

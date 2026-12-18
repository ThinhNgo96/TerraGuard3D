-- ============================================================================
-- TerraGuard 3D (Trà Leng, Nam Trà My) — IE402 Physical PostGIS Schema
-- Target DBMS: PostgreSQL 17 + PostGIS 3.5 + SFCGAL + PostGIS Raster
-- CRS: EPSG:32648 (WGS 84 / UTM Zone 48N - đơn vị mét)
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_sfcgal;
CREATE EXTENSION IF NOT EXISTS postgis_raster;

-- 1. Metadata (Thành phần dữ liệu thứ 4 - IE402 Ch7 Slide 7)
CREATE TABLE IF NOT EXISTS dataset_metadata (
    dataset_id      SERIAL PRIMARY KEY,
    owner_role      VARCHAR(32) NOT NULL, -- 'Nguoi_1' | 'Nguoi_2' | 'Nguoi_3'
    layer_name      VARCHAR(64) NOT NULL UNIQUE,
    data_model      VARCHAR(64) NOT NULL, -- 'DEM Raster 2.5D', 'TIN 2.5D', 'B-Rep UDM', 'Vector Polygon', 'PointZ'
    srid            INT NOT NULL DEFAULT 32648,
    lod_level       VARCHAR(16) DEFAULT 'N/A',
    spatial_res_m   DOUBLE PRECISION,
    source_name     TEXT NOT NULL,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Người 1 — Lưới tam giác TIN 2.5D (Delaunay)
CREATE TABLE IF NOT EXISTS terrain_tin (
    tri_id          BIGSERIAL PRIMARY KEY,
    geom            geometry(PolygonZ, 32648) NOT NULL,
    slope_deg       DOUBLE PRECISION NOT NULL,
    mean_elev_m     DOUBLE PRECISION NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_terrain_tin_geom ON terrain_tin USING GIST (geom);

-- 3. Người 1 — Công trình 3D (Mô hình B-Rep / UDM PolyhedralSurfaceZ LOD1)
CREATE TABLE IF NOT EXISTS buildings_3d (
    building_id     BIGSERIAL PRIMARY KEY,
    osm_id          BIGINT,
    name            TEXT,
    building_type   VARCHAR(64),
    lod_level       VARCHAR(16) NOT NULL DEFAULT 'LOD1',
    base_elev_m     DOUBLE PRECISION NOT NULL,
    height_m        DOUBLE PRECISION NOT NULL,
    surface_type    VARCHAR(32) NOT NULL DEFAULT 'WallSurface/RoofSurface',
    geom_2d         geometry(Polygon, 32648) NOT NULL,
    geom_3d         geometry(PolyhedralSurfaceZ, 32648) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_buildings_3d_geom2d ON buildings_3d USING GIST (geom_2d);
CREATE INDEX IF NOT EXISTS idx_buildings_3d_geom3d ON buildings_3d USING GIST (geom_3d);

-- 4. Người 1 — Đường giao thông 3D & Sông suối
CREATE TABLE IF NOT EXISTS roads_3d (
    road_id         BIGSERIAL PRIMARY KEY,
    osm_id          BIGINT,
    name            TEXT,
    highway_class   VARCHAR(32),
    geom            geometry(LineStringZ, 32648) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_roads_3d_geom ON roads_3d USING GIST (geom);

CREATE TABLE IF NOT EXISTS waterways (
    waterway_id     BIGSERIAL PRIMARY KEY,
    osm_id          BIGINT,
    name            TEXT,
    waterway_class  VARCHAR(32),
    geom            geometry(LineString, 32648) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_waterways_geom ON waterways USING GIST (geom);

-- 5. Người 2 — Vùng Địa chất / Thạch học (Lithology)
CREATE TABLE IF NOT EXISTS lithology_zones (
    lith_id         BIGSERIAL PRIMARY KEY,
    code            VARCHAR(16) NOT NULL,
    name_vi         TEXT NOT NULL,
    rock_score      INT NOT NULL CHECK (rock_score BETWEEN 1 AND 5),
    geom            geometry(MultiPolygon, 32648) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_lithology_zones_geom ON lithology_zones USING GIST (geom);

-- 6. Người 3 — Mưa 2 kỳ (Snapshot) & Vết sạt lở Bão Molave (PointZ)
CREATE TABLE IF NOT EXISTS rainfall_snapshots (
    snapshot_id     SERIAL PRIMARY KEY,
    period_code     VARCHAR(32) NOT NULL UNIQUE, -- 'molave_2020_10_26_28' | 'dry_2020_10_22_24'
    label_vi        TEXT NOT NULL,
    start_date      DATE NOT NULL,
    end_date        DATE NOT NULL,
    mean_rain_mm    DOUBLE PRECISION NOT NULL,
    max_rain_mm     DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS molave_landslides (
    landslide_id    SERIAL PRIMARY KEY,
    event_name      TEXT NOT NULL,
    occurred_date   DATE,
    severity        VARCHAR(64),
    elev_m          DOUBLE PRECISION NOT NULL,
    slope_deg       DOUBLE PRECISION NOT NULL,
    geom            geometry(PointZ, 32648) NOT NULL
);
-- Dùng được cho cả database đã tạo từ bản 10 điểm.
ALTER TABLE molave_landslides ADD COLUMN IF NOT EXISTS occurred_month VARCHAR(7);
ALTER TABLE molave_landslides ALTER COLUMN occurred_date DROP NOT NULL;
ALTER TABLE molave_landslides DROP CONSTRAINT IF EXISTS molave_time_precision;
ALTER TABLE molave_landslides ADD CONSTRAINT molave_time_precision CHECK (
    (occurred_date IS NOT NULL OR occurred_month IS NOT NULL)
    AND (occurred_month IS NULL OR occurred_month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$')
    AND (occurred_date IS NULL OR occurred_month IS NULL
         OR to_char(occurred_date, 'YYYY-MM') = occurred_month)
);
CREATE INDEX IF NOT EXISTS idx_molave_landslides_geom ON molave_landslides USING GIST (geom);

CREATE TABLE IF NOT EXISTS alert_events (
    event_id        BIGSERIAL PRIMARY KEY,
    triggered_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    period_code     VARCHAR(32) NOT NULL,
    alert_level     INT NOT NULL CHECK (alert_level BETWEEN 1 AND 4),
    high_risk_km2   DOUBLE PRECISION NOT NULL,
    exposed_buildings INT NOT NULL
);

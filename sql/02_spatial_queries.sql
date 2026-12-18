-- Chạy bằng psql. Có thể truyền -v buffer_meters=... khi cần đổi khoảng cách.
\if :{?buffer_meters}
\else
  \set buffer_meters 150
\endif

-- ============================================================================
-- TerraGuard 3D (Trà Leng) — Truy vấn Không gian OGC ST_* (IE402 Ch7 & Ch8)
-- Thực hiện trên hệ tọa độ phẳng EPSG:32648 (đơn vị mét).
-- ============================================================================

-- [1] Vùng đệm (Buffer) + Chồng lớp (Overlay): Tìm công trình 3D gần Sông Leng/đường đèo trên sườn dốc >= 20°
SELECT
    b.building_id,
    b.name,
    b.height_m,
    ROUND(ST_Area(b.geom_2d)::numeric, 1) AS dien_tich_m2,
    ROUND(ST_Volume(ST_MakeSolid(b.geom_3d))::numeric, 1) AS the_tich_m3
FROM buildings_3d b
WHERE (
    EXISTS (SELECT 1 FROM waterways w WHERE ST_DWithin(b.geom_2d, w.geom, :'buffer_meters'::double precision))
    OR EXISTS (SELECT 1 FROM roads_3d r WHERE ST_DWithin(b.geom_2d, ST_Force2D(r.geom), :'buffer_meters'::double precision * 0.6))
)
AND EXISTS (
    SELECT 1 FROM terrain_tin t WHERE t.slope_deg >= 20.0 AND ST_Intersects(b.geom_2d, ST_Force2D(t.geom))
);

-- [2] Giao cắt không gian 3D thực thụ (SFCGAL ST_3DIntersects) giữa TIN sườn dốc >= 30° và khối nhà B-Rep
SELECT b.building_id, b.name, t.tri_id, ROUND(t.slope_deg::numeric, 2) AS do_doc_deg
FROM buildings_3d b
JOIN terrain_tin t ON t.slope_deg >= 30.0 AND ST_3DIntersects(b.geom_3d, t.geom);

-- [3] Chồng lớp Vector vết sạt lở Bão Molave với ranh giới Địa chất (Lithology)
SELECT l.code, l.name_vi, l.rock_score, COUNT(m.landslide_id) AS so_vet_sat_lo
FROM lithology_zones l
LEFT JOIN molave_landslides m ON ST_Within(ST_Force2D(m.geom), l.geom)
GROUP BY l.code, l.name_vi, l.rock_score
ORDER BY so_vet_sat_lo DESC;

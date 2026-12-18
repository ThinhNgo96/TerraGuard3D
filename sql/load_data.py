"""Xuất dữ liệu của ba người thành luồng COPY cho psql, chỉ nạp vào bảng trống."""
import csv
import json
import sys
from pathlib import Path

import geopandas as gpd

ROOT = Path(__file__).resolve().parents[1]
TERRAIN = ROOT / "nguoi_1_dia_hinh_3d/outputs"
MODEL = ROOT / "nguoi_2_dia_chat_mo_hinh/outputs"
RAIN = ROOT / "nguoi_3_mua_sat_lo/outputs"


def copy_rows(table, columns, rows):
    print(f"COPY {table} ({columns}) FROM STDIN WITH (FORMAT csv);")
    writer = csv.writer(sys.stdout, quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writerows(rows)
    print(r"\.")


def features(folder, name, fields):
    frame = gpd.read_file(folder / name)
    if frame.crs.to_epsg() != 32648 or not frame.is_valid.all():
        raise ValueError(f"Kiểm tra hình học hoặc hệ tọa độ của {name}")
    for row in frame.itertuples(index=False):
        yield [*(getattr(row, key) for key in fields.split()), "SRID=32648;" + row.geometry.wkt]


def main():
    print(r"\set ON_ERROR_STOP on")
    print("BEGIN;")
    tables = ["terrain_tin", "roads_3d", "waterways", "buildings_3d", "lithology_zones",
              "molave_landslides", "rainfall_snapshots"]
    print("LOCK TABLE " + ", ".join(tables) + " IN SHARE ROW EXCLUSIVE MODE;")
    for table in tables:
        print(f"""DO $$ BEGIN IF EXISTS (SELECT FROM {table}) THEN
            RAISE EXCEPTION 'Bảng {table} đã có dữ liệu. Hãy dùng database trống.';
            END IF; END $$;""")
    copy_rows("terrain_tin", "slope_deg,mean_elev_m,geom",
              features(TERRAIN, "tin_tra_leng.gpkg", "slope_deg mean_elev_m"))
    copy_rows("roads_3d", "osm_id,name,highway_class,geom",
              features(TERRAIN, "roads_3d.gpkg", "osm_id name highway_class"))
    copy_rows("waterways", "osm_id,name,waterway_class,geom",
              features(TERRAIN, "waterways.gpkg", "osm_id name waterway_class"))
    print("""CREATE TEMP TABLE footprints (osm_id bigint, name text, building_type text,
        base_elev_m float, height_m float, geom geometry(Polygon,32648)) ON COMMIT DROP;""")
    copy_rows("footprints", "osm_id,name,building_type,base_elev_m,height_m,geom",
              features(TERRAIN, "buildings_3d_lod1.gpkg", "osm_id name building_type base_elev_m height_m"))
    print("""INSERT INTO buildings_3d (osm_id,name,building_type,base_elev_m,height_m,geom_2d,geom_3d)
        SELECT osm_id,name,building_type,base_elev_m,height_m,geom,
               ST_Translate(ST_Extrude(geom,0,0,height_m),0,0,base_elev_m)
        FROM footprints;""")
    copy_rows("lithology_zones", "code,name_vi,rock_score,geom",
              features(MODEL, "lithology_tra_leng.gpkg", "code name_vi rock_score"))
    # S1 chỉ xác định tháng. Để trống occurred_date thay vì gán ngày 28 cho mọi vết.
    copy_rows("molave_landslides", "event_name,occurred_month,elev_m,slope_deg,geom",
              features(RAIN, "vet_sat_lo_molave_2020.gpkg", "event_name occurred_date elev_m slope_deg"))
    meta = json.loads((RAIN / "metadata.json").read_text(encoding="utf-8"))
    periods = [("dry", "Ít mưa", 22, 24), ("molave", "Molave", 26, 28)]
    copy_rows("rainfall_snapshots", "period_code,label_vi,start_date,end_date,mean_rain_mm,max_rain_mm",
              ((f"{key}_2020_10_{start}_{end}", label, f"2020-10-{start}", f"2020-10-{end}",
                meta[key + "_mean_mm"], meta[key + "_max_mm"]) for key, label, start, end in periods))
    print("COMMIT;")


if __name__ == "__main__":
    main()

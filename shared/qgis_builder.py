"""
Valid QGIS 3.34 Project (.qgs) and Processing Model (.model3) XML Generators.
Allows each teammate (Người 1, Người 2, Người 3) to open their deliverables directly
in QGIS Desktop (including 3D Map View & Processing Graphical Modeler).
"""

from __future__ import annotations

import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


def _indent_xml(elem: ET.Element, level: int = 0) -> None:
    i = "\n" + level * "  "
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = i + "  "
        if not elem.tail or not elem.tail.strip():
            elem.tail = i
        for child in elem:
            _indent_xml(child, level + 1)
        if not elem[-1].tail or not elem[-1].tail.strip():
            elem[-1].tail = i
    else:
        if level and (not elem.tail or not elem.tail.strip()):
            elem.tail = i


def write_qgis_project(
    qgs_path: Path,
    title: str,
    bounds_utm: list[float],
    layers: list[dict[str, Any]],
    dem_layer_id: str | None = None,
) -> None:
    """
    Generate a clean QGIS 3.34 .qgs XML project in EPSG:32648 with relative paths.
    Each entry in `layers` has:
      - id: str
      - name: str
      - path: str (relative to qgs_path directory, e.g., './dem_tra_leng_utm48n.tif')
      - kind: 'raster' | 'vector'
      - geom_type: 'Point' | 'Line' | 'Polygon' (for vector)
      - visible: bool
      - ramp: 'dem' | 'score5' | 'lsi' | None (for raster)
      - color: str (hex for vector)
    """
    xmin, ymin, xmax, ymax = bounds_utm

    qgis = ET.Element("qgis", {"projectname": title, "version": "3.34.0-Prizren"})
    ET.SubElement(qgis, "homePath", {"path": ""})
    ET.SubElement(qgis, "title").text = title

    # Project CRS EPSG:32648
    proj_crs = ET.SubElement(qgis, "projectCrs")
    srs = ET.SubElement(proj_crs, "spatialrefsys", {"nativeFormat": "Wkt"})
    ET.SubElement(srs, "authid").text = "EPSG:32648"
    ET.SubElement(srs, "description").text = "WGS 84 / UTM zone 48N"
    ET.SubElement(srs, "srid").text = "32648"

    # Map canvas extent
    mc = ET.SubElement(qgis, "mapcanvas", {"annotationsVisible": "1", "name": "theMapCanvas"})
    ET.SubElement(mc, "units").text = "meters"
    ext = ET.SubElement(mc, "extent")
    ET.SubElement(ext, "xmin").text = str(xmin)
    ET.SubElement(ext, "ymin").text = str(ymin)
    ET.SubElement(ext, "xmax").text = str(xmax)
    ET.SubElement(ext, "ymax").text = str(ymax)
    ET.SubElement(mc, "destinationsrs").append(ET.fromstring('<spatialrefsys><authid>EPSG:32648</authid></spatialrefsys>'))

    # Layer tree
    tree = ET.SubElement(qgis, "layer-tree-group")
    ET.SubElement(tree, "customproperties")

    maplayers = ET.SubElement(qgis, "projectlayers")

    for lyr in layers:
        lid = lyr["id"]
        checked = "Qt::Checked" if lyr.get("visible", True) else "Qt::Unchecked"
        lt = ET.SubElement(
            tree,
            "layer-tree-layer",
            {
                "id": lid,
                "name": lyr["name"],
                "checked": checked,
                "expanded": "1",
                "source": lyr["path"],
                "providerKey": "gdal" if lyr["kind"] == "raster" else "ogr",
            },
        )
        ET.SubElement(lt, "customproperties")

        if lyr["kind"] == "raster":
            ml = ET.SubElement(maplayers, "maplayer", {"type": "raster", "autoRefreshEnabled": "0"})
            ET.SubElement(ml, "id").text = lid
            ET.SubElement(ml, "datasource").text = lyr["path"]
            ET.SubElement(ml, "layername").text = lyr["name"]
            ET.SubElement(ml, "provider").text = "gdal"
            srs_el = ET.SubElement(ml, "srs")
            s_el = ET.SubElement(srs_el, "spatialrefsys")
            ET.SubElement(s_el, "authid").text = "EPSG:32648"
            pipe = ET.SubElement(ml, "pipe")
            ramp = lyr.get("ramp")
            if ramp in ("score5", "lsi"):
                rr = ET.SubElement(
                    pipe,
                    "rasterrenderer",
                    {"type": "singlebandpseudocolor", "band": "1", "opacity": "0.85", "classificationMin": "1", "classificationMax": "5"},
                )
                shader = ET.SubElement(rr, "rastershader")
                crs = ET.SubElement(shader, "colorrampshader", {"colorRampType": "INTERPOLATED", "minimumValue": "1", "maximumValue": "5"})
                stops = [
                    ("1", "#10b981", "1 - Rất thấp"),
                    ("2", "#84cc16", "2 - Thấp"),
                    ("3", "#f59e0b", "3 - Trung bình"),
                    ("4", "#f97316", "4 - Cao"),
                    ("5", "#ef4444", "5 - Rất cao"),
                ]
                for val, col, lbl in stops:
                    ET.SubElement(crs, "item", {"value": val, "color": col, "label": lbl, "alpha": "255"})
            else:
                ET.SubElement(pipe, "rasterrenderer", {"type": "singlebandgray", "grayBand": "1", "opacity": "1"})
        else:
            ml = ET.SubElement(
                maplayers,
                "maplayer",
                {"type": "vector", "geometry": lyr.get("geom_type", "Polygon"), "autoRefreshEnabled": "0"},
            )
            ET.SubElement(ml, "id").text = lid
            ET.SubElement(ml, "datasource").text = lyr["path"]
            ET.SubElement(ml, "layername").text = lyr["name"]
            ET.SubElement(ml, "provider", {"encoding": "UTF-8"}).text = "ogr"
            srs_el = ET.SubElement(ml, "srs")
            s_el = ET.SubElement(srs_el, "spatialrefsys")
            ET.SubElement(s_el, "authid").text = "EPSG:32648"

    # QGIS 3D Elevation & Terrain reference
    if dem_layer_id:
        elev_cfg = ET.SubElement(qgis, "elevation-settings")
        ET.SubElement(elev_cfg, "terrain-type").text = "dem"
        ET.SubElement(elev_cfg, "dem-layer").text = dem_layer_id
        ET.SubElement(elev_cfg, "vertical-scale").text = "1.5"

    # Relative paths setting
    props = ET.SubElement(qgis, "properties")
    paths = ET.SubElement(props, "Paths")
    ET.SubElement(paths, "Absolute", {"type": "bool"}).text = "false"

    _indent_xml(qgis)
    qgs_path.parent.mkdir(parents=True, exist_ok=True)
    tree_out = ET.ElementTree(qgis)
    tree_out.write(qgs_path, encoding="utf-8", xml_declaration=True)


def write_qgis_mcda_model3(model_path: Path, weights: dict[str, float]) -> None:
    """
    Generate a valid QGIS 3.34 Processing Model (.model3) combining 3 score rasters:
      A = slope_score (w_slope)
      B = lithology_score (w_lithology)
      C = rain_score (w_rain)
    via gdal:rastercalculator: A*w1 + B*w2 + C*w3
    """
    ws = round(float(weights["slope"]), 4)
    wl = round(float(weights["lithology"]), 4)
    wr = round(float(weights["rain"]), 4)
    formula = f"A*{ws} + B*{wl} + C*{wr}"

    model = ET.Element("Option", {"type": "Map"})
    ET.SubElement(model, "Option", {"type": "QString", "name": "model_name", "value": "Landslide_MCDA_3_Layers_TraLeng"})
    ET.SubElement(model, "Option", {"type": "QString", "name": "model_group", "value": "IE402_GIS_3D"})

    # Parameter definitions (3 raster inputs)
    pdefs = ET.SubElement(model, "Option", {"type": "Map", "name": "parameterDefinitions"})
    for pname, desc in [
        ("slope_score", "Raster điểm Độ dốc (1-5)"),
        ("lithology_score", "Raster điểm Địa chất / Đá (1-5)"),
        ("rain_score", "Raster điểm Lượng mưa 3 ngày (1-5)"),
    ]:
        p = ET.SubElement(pdefs, "Option", {"type": "Map", "name": pname})
        ET.SubElement(p, "Option", {"type": "QString", "name": "name", "value": pname})
        ET.SubElement(p, "Option", {"type": "QString", "name": "description", "value": desc})
        ET.SubElement(p, "Option", {"type": "QString", "name": "parameter_type", "value": "raster"})

    # Child algorithm: gdal:rastercalculator
    children = ET.SubElement(model, "Option", {"type": "Map", "name": "children"})
    alg = ET.SubElement(children, "Option", {"type": "Map", "name": "gdal:rastercalculator_1"})
    ET.SubElement(alg, "Option", {"type": "bool", "name": "active", "value": "true"})
    ET.SubElement(alg, "Option", {"type": "QString", "name": "alg_id", "value": "gdal:rastercalculator"})
    ET.SubElement(alg, "Option", {"type": "QString", "name": "component_description", "value": f"Chồng lớp AHP 3 nhân tố ({formula})"})
    ET.SubElement(alg, "Option", {"type": "QString", "name": "id", "value": "gdal:rastercalculator_1"})

    params = ET.SubElement(alg, "Option", {"type": "Map", "name": "params"})
    for key, ref_param in [("INPUT_A", "slope_score"), ("INPUT_B", "lithology_score"), ("INPUT_C", "rain_score")]:
        lst = ET.SubElement(params, "Option", {"type": "List", "name": key})
        item = ET.SubElement(lst, "Option", {"type": "Map"})
        ET.SubElement(item, "Option", {"type": "int", "name": "source", "value": "0"})
        ET.SubElement(item, "Option", {"type": "QString", "name": "parameter_name", "value": ref_param})

    for key, static_val in [("BAND_A", "1"), ("BAND_B", "1"), ("BAND_C", "1"), ("FORMULA", formula)]:
        lst = ET.SubElement(params, "Option", {"type": "List", "name": key})
        item = ET.SubElement(lst, "Option", {"type": "Map"})
        ET.SubElement(item, "Option", {"type": "int", "name": "source", "value": "2"})
        ET.SubElement(item, "Option", {"type": "QString", "name": "static_value", "value": static_val})

    outs = ET.SubElement(alg, "Option", {"type": "Map", "name": "outputs"})
    out_m = ET.SubElement(outs, "Option", {"type": "Map", "name": "lsi_output"})
    ET.SubElement(out_m, "Option", {"type": "QString", "name": "child_id", "value": "gdal:rastercalculator_1"})
    ET.SubElement(out_m, "Option", {"type": "QString", "name": "output_name", "value": "OUTPUT"})
    ET.SubElement(out_m, "Option", {"type": "QString", "name": "description", "value": "Bản đồ Chỉ số Nguy cơ Sạt lở (LSI)"})

    _indent_xml(model)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(model).write(model_path, encoding="utf-8", xml_declaration=True)

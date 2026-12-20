from __future__ import annotations

import json
import time
from typing import Any, Literal

import numpy as np
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.transform import from_bounds
from rasterio.warp import reproject

from app.analysis import analyze_impact, compute_lsi_3layer, render_lsi_png_wgs84, sample_custom_cross_section
from app.data_loader import N1_OUT, N2_OUT, N3_OUT, get_tra_leng_data
from shared.grid_contract import LSI_LABELS, OutsideGridError, UTM_SRID, WGS84_SRID, lsi_classes

app = FastAPI(
    title="TerraGuard 3D — Trà Leng (IE402 GIS 3D)",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for mount_name, folder in [
    ("nguoi1", N1_OUT),
    ("nguoi2", N2_OUT),
    ("nguoi3", N3_OUT),
]:
    folder.mkdir(parents=True, exist_ok=True)
    app.mount(f"/static-outputs/{mount_name}", StaticFiles(directory=str(folder)), name=mount_name)


@app.exception_handler(OutsideGridError)
async def outside_grid(request, exc):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


class Weights3Input(BaseModel):
    slope: float = Field(0.40, ge=0.0, le=1.0)
    lithology: float = Field(0.30, ge=0.0, le=1.0)
    rain: float = Field(0.30, ge=0.0, le=1.0)


class AnalyzeRequest(BaseModel):
    period: Literal["molave", "dry", "mock"] = "molave"
    weights: Weights3Input = Field(default_factory=Weights3Input)
    buffer_meters: float = Field(150.0, ge=25.0, le=500.0)


class CrossSectionRequest(BaseModel):
    period: Literal["molave", "dry", "mock"] = "molave"
    weights: Weights3Input = Field(default_factory=Weights3Input)
    start_lon: float
    start_lat: float
    end_lon: float
    end_lat: float
    samples: int = Field(70, ge=15, le=150)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "study_area": "Trà Leng – Nam Trà My"}


@app.get("/api/bundle")
def get_bundle() -> dict[str, Any]:
    try:
        data = get_tra_leng_data()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    # Reproject DEM onto clean 96x96 WGS84 mesh for CesiumJS 3D surface
    min_lon, min_lat, max_lon, max_lat = data.n1_meta["bbox_wgs84"]
    dem_wgs = np.zeros((96, 96), dtype=np.float32)
    reproject(
        source=data.dem,
        destination=dem_wgs,
        src_transform=data.grid["transform"],
        src_crs=data.grid["crs"],
        dst_transform=from_bounds(min_lon, min_lat, max_lon, max_lat, 96, 96),
        dst_crs=f"EPSG:{WGS84_SRID}",
        resampling=Resampling.bilinear,
        src_nodata=0.0,
        dst_nodata=float(data.dem.min()),
    )

    return {
        "nguoi_1": {
            "metadata": data.n1_meta,
            "dem_mesh": {
                "rows": 96,
                "cols": 96,
                "bbox": data.n1_meta["bbox_wgs84"],
                "elevations": np.round(dem_wgs, 1).tolist(),
            },
            "tin": data.tin_json,
            "buildings": json.loads(data.buildings_wgs.to_json()),
            "roads": json.loads(data.roads_wgs.to_json()),
            "waterways": json.loads(data.waterways_wgs.to_json()),
            "cross_section_rows": data.cross_section_rows,
            "cross_section_png_url": "/static-outputs/nguoi1/tra_leng_cross_section.png",
        },
        "nguoi_2": {
            "metadata": data.n2_meta,
            "lithology": json.loads(data.lithology_wgs.to_json()),
            "mock_map_png_url": "/static-outputs/nguoi2/lsi_mock_test_map.png",
            "compare_map_png_url": "/static-outputs/nguoi2/lsi_so_sanh_2_ky_map.png",
        },
        "nguoi_3": {
            "metadata": data.n3_meta,
            "landslides": json.loads(data.landslides_wgs.to_json()),
            "validation": data.validation,
            "rain_chart_png_url": "/static-outputs/nguoi3/bieu_do_mua_thang10_2020.png",
            "validation_chart_png_url": "/static-outputs/nguoi3/kiem_chung_molave_vs_it_mua.png",
        },
    }


@app.post("/api/analyze")
def analyze(req: AnalyzeRequest) -> dict[str, Any]:
    data = get_tra_leng_data()
    t0 = time.perf_counter()
    lsi, _, _, norm_w, cr, mean_rain = compute_lsi_3layer(data, req.period, req.weights.model_dump())
    overlay_url = render_lsi_png_wgs84(lsi, data)
    impact = analyze_impact(data, lsi, req.period, req.buffer_meters, mean_rain)

    return {
        "period": req.period,
        "mean_rain_mm": mean_rain,
        "weights": norm_w,
        "ahp_cr": cr,
        "ahp_cr_valid": cr < 0.10,
        "mean_lsi": round(float(lsi.mean()), 3),
        "max_lsi": round(float(lsi.max()), 3),
        "overlay_png_url": overlay_url,
        **impact,
        "compute_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


@app.get("/api/inspect")
def inspect_point(
    lon: float = Query(...),
    lat: float = Query(...),
    period: Literal["molave", "dry", "mock"] = Query("molave"),
    w_slope: float = Query(0.40),
    w_lithology: float = Query(0.30),
    w_rain: float = Query(0.30),
) -> dict[str, Any]:
    data = get_tra_leng_data()
    to_utm = Transformer.from_crs(f"EPSG:{WGS84_SRID}", f"EPSG:{UTM_SRID}", always_xy=True)
    ux, uy = to_utm.transform(lon, lat)
    r, c = data.sample_utm_rc(ux, uy)

    lsi, rain_score, rain_mm, _, _, _ = compute_lsi_3layer(
        data, period, {"slope": w_slope, "lithology": w_lithology, "rain": w_rain}
    )

    # Dùng đúng mã của ô thạch học đã tham gia tính LSI.
    rock = int(data.lithology_score[r, c])
    unit = next(
        (item for item in data.n2_meta["lithology_classes"] if item["score"] == rock),
        {"code": "N/A", "name_vi": "Không xác định"},
    )
    val_lsi = round(float(lsi[r, c]), 5)
    risk_label = LSI_LABELS[lsi_classes(val_lsi)]
    return {
        "lon": round(lon, 6),
        "lat": round(lat, 6),
        "elev_m": round(float(data.dem[r, c]), 1),
        "slope_deg": round(float(data.slope_deg[r, c]), 1),
        "slope_score": int(data.slope_score[r, c]),
        "lithology_code": unit["code"],
        "lithology_vi": unit["name_vi"],
        "lithology_score": int(data.lithology_score[r, c]),
        "rain_mm": round(float(rain_mm[r, c]), 1),
        "rain_score": int(rain_score[r, c]),
        "lsi": val_lsi,
        "risk_label_vi": risk_label,
    }


@app.post("/api/cross-section")
def cross_section(req: CrossSectionRequest) -> dict[str, Any]:
    data = get_tra_leng_data()
    lsi, _, _, _, _, _ = compute_lsi_3layer(data, req.period, req.weights.model_dump())
    profile = sample_custom_cross_section(
        data, lsi, req.start_lon, req.start_lat, req.end_lon, req.end_lat, req.samples
    )
    return {"period": req.period, "profile": profile}

export type RainPeriod = "molave" | "dry" | "mock";

export interface Weights3 {
  slope: number;
  lithology: number;
  rain: number;
}

export interface LayerVisibility {
  riskOverlay: boolean;
  tinWireframe: boolean;
  buildings3d: boolean;
  bufferZones: boolean;
  roads: boolean;
  waterways: boolean;
  lithology: boolean;
  landslides: boolean;
  crossSectionLine: boolean;
}

export interface CrossSectionRow {
  dist_m: number;
  utm_x?: number;
  utm_y?: number;
  elev_m: number;
  slope_deg: number;
  lsi?: number;
}

export interface BundleResponse {
  nguoi_1: {
    metadata: {
      study_area: string;
      crs: string;
      width: number;
      height: number;
      pixel_size_m: number;
      bbox_wgs84: [number, number, number, number];
      elev_min_m: number;
      elev_max_m: number;
      elev_mean_m: number;
      slope_max_deg: number;
      slope_mean_deg: number;
      tin_vertices: number;
      tin_triangles: number;
      buildings_count: number;
      roads_count: number;
      waterways_count: number;
      cross_section: {
        landslide_dist_m: number;
        line_wgs84: [[number, number], [number, number]];
      };
    };
    dem_mesh: {
      rows: number;
      cols: number;
      bbox: [number, number, number, number];
      elevations: number[][];
    };
    tin: {
      vertex_count: number;
      triangle_count: number;
      vertices: [number, number, number][];
      triangles: { idx: [number, number, number]; slope: number; elev: number }[];
    };
    buildings: GeoJSON.FeatureCollection;
    roads: GeoJSON.FeatureCollection;
    waterways: GeoJSON.FeatureCollection;
    cross_section_rows: CrossSectionRow[];
    cross_section_png_url: string;
  };
  nguoi_2: {
    metadata: {
      ahp_weights: Weights3;
      ahp_cr: number;
      clay_pct: number;
      soil_source: string;
      lithology_classes: {
        code: string;
        name_vi: string;
        score: number;
        description: string;
      }[];
    };
    lithology: GeoJSON.FeatureCollection;
    mock_map_png_url: string;
    compare_map_png_url: string;
  };
  nguoi_3: {
    metadata: {
      molave_mean_mm: number;
      molave_max_mm: number;
      dry_mean_mm: number;
      dry_max_mm: number;
      landslides_count: number;
      shared_thresholds_mm: number[];
      center_daily: { date: string; precip_mm: number }[];
    };
    landslides: GeoJSON.FeatureCollection;
    validation: {
      positive_count: number;
      negative_count: number;
      molave_2020_10_26_28: {
        auc: number;
        detection_rate_pct: number;
        mean_lsi_at_slides: number;
        high_risk_area_km2: number;
        roc_curve: { fpr: number; tpr: number }[];
      };
      dry_2020_10_22_24: {
        auc: number;
        detection_rate_pct: number;
        mean_lsi_at_slides: number;
        high_risk_area_km2: number;
        roc_curve: { fpr: number; tpr: number }[];
      };
      events: {
        name: string;
        date: string;
        slope_deg: number;
        lsi_molave: number;
        lsi_dry: number;
      }[];
    } | null;
    rain_chart_png_url: string;
    validation_chart_png_url: string;
  };
}

export interface ClassStat {
  tier: number;
  label_vi: string;
  rule: string;
  color: string;
  pixels: number;
  area_km2: number;
  percent: number;
}

export interface AnalyzeResponse {
  period: RainPeriod;
  mean_rain_mm: number;
  weights: Weights3;
  ahp_cr: number;
  ahp_cr_valid: boolean;
  mean_lsi: number;
  max_lsi: number;
  overlay_png_url: string;
  class_stats: ClassStat[];
  high_risk_area_km2: number;
  building_risks: { osm_id: number; lsi: number; tier: number; in_buffer: boolean }[];
  buffer_geojson: GeoJSON.FeatureCollection;
  spatial_impact: {
    total_buildings: number;
    exposed_buildings: number;
    exposed_volume_m3: number;
    exposed_road_km: number;
    query_ms: number;
    sql: string;
  };
  alert: {
    level: number;
    label_vi: string;
    color: string;
    advice_vi: string;
  };
  compute_ms: number;
}

export interface PointInspectResponse {
  lon: number;
  lat: number;
  elev_m: number;
  slope_deg: number;
  slope_score: number;
  lithology_code: string;
  lithology_vi: string;
  lithology_score: number;
  rain_mm: number;
  rain_score: number;
  lsi: number;
  risk_label_vi: string;
}

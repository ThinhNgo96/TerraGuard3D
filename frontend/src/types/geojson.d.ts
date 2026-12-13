declare namespace GeoJSON {
  export interface Point {
    type: "Point";
    coordinates: number[];
  }
  export interface LineString {
    type: "LineString";
    coordinates: number[][];
  }
  export interface Polygon {
    type: "Polygon";
    coordinates: number[][][];
  }
  export interface MultiPolygon {
    type: "MultiPolygon";
    coordinates: number[][][][];
  }
  export type Geometry = Point | LineString | Polygon | MultiPolygon | { type: string; coordinates: any };
  export interface Feature<G = Geometry> {
    type: "Feature";
    geometry: G;
    properties: Record<string, any> | null;
  }
  export interface FeatureCollection<G = Geometry> {
    type: "FeatureCollection";
    features: Feature<G>[];
  }
}

import React, { useEffect, useRef } from "react";
import * as Cesium from "cesium";
import "cesium/Build/Cesium/Widgets/widgets.css";
import type { AnalyzeResponse, BundleResponse, LayerVisibility } from "../../types/gis";

interface CesiumViewerProps {
  bundle: BundleResponse | null;
  analyze: AnalyzeResponse | null;
  layers: LayerVisibility;
  exaggeration: number;
  onMapClick: (lon: number, lat: number) => void;
  onFpsUpdate?: (fps: number) => void;
}

export const CesiumViewer: React.FC<CesiumViewerProps> = ({
  bundle,
  analyze,
  layers,
  exaggeration,
  onMapClick,
  onFpsUpdate,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const viewerRef = useRef<Cesium.Viewer | null>(null);
  const terrainPrimRef = useRef<Cesium.Primitive | null>(null);
  const tinColRef = useRef<Cesium.PolylineCollection | null>(null);
  const dsVectorsRef = useRef<Cesium.CustomDataSource | null>(null);
  const dsBuildingsRef = useRef<Cesium.CustomDataSource | null>(null);
  const flownOnceRef = useRef<boolean>(false);
  const onMapClickRef = useRef(onMapClick);
  onMapClickRef.current = onMapClick;

  useEffect(() => {
    if (!containerRef.current || viewerRef.current) return;

    const esriImagery = new Cesium.UrlTemplateImageryProvider({
      url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
      maximumLevel: 18,
    });

    const viewer = new Cesium.Viewer(containerRef.current, {
      baseLayer: new Cesium.ImageryLayer(esriImagery),
      baseLayerPicker: false,
      geocoder: false,
      homeButton: false,
      sceneModePicker: false,
      navigationHelpButton: false,
      animation: false,
      timeline: false,
      fullscreenButton: false,
      infoBox: false,
      selectionIndicator: false,
    });

    viewer.scene.globe.depthTestAgainstTerrain = false;
    if (viewer.scene.skyAtmosphere) viewer.scene.skyAtmosphere.show = true;
    viewer.scene.backgroundColor = Cesium.Color.fromCssColorString("#0B0F19");

    const dsVec = new Cesium.CustomDataSource("vectors");
    const dsBld = new Cesium.CustomDataSource("buildings");
    viewer.dataSources.add(dsVec);
    viewer.dataSources.add(dsBld);
    dsVectorsRef.current = dsVec;
    dsBuildingsRef.current = dsBld;

    const tinCol = new Cesium.PolylineCollection();
    viewer.scene.primitives.add(tinCol);
    tinColRef.current = tinCol;

    const handler = new Cesium.ScreenSpaceEventHandler(viewer.scene.canvas);
    handler.setInputAction((movement: { position: Cesium.Cartesian2 }) => {
      // Chọn đúng tọa độ điểm Z kể cả khi bấm vào mép ký hiệu hoặc nhãn.
      const picked = viewer.scene.pick(movement.position);
      if (picked?.id instanceof Cesium.Entity && picked.id.point && picked.id.position) {
        const position = picked.id.position.getValue(viewer.clock.currentTime);
        if (position) {
          const pt = Cesium.Cartographic.fromCartesian(position);
          onMapClickRef.current(Cesium.Math.toDegrees(pt.longitude), Cesium.Math.toDegrees(pt.latitude));
          return;
        }
      }
      const ray = viewer.camera.getPickRay(movement.position);
      let cartesian: Cesium.Cartesian3 | undefined = viewer.scene.pickPosition(movement.position);
      if (!cartesian && ray) {
        cartesian = viewer.scene.globe.pick(ray, viewer.scene);
      }
      if (cartesian) {
        const carto = Cesium.Cartographic.fromCartesian(cartesian);
        onMapClickRef.current(Cesium.Math.toDegrees(carto.longitude), Cesium.Math.toDegrees(carto.latitude));
      }
    }, Cesium.ScreenSpaceEventType.LEFT_CLICK);

    let frames = 0;
    let lastTs = performance.now();
    const removeTick = viewer.scene.postRender.addEventListener(() => {
      frames++;
      const now = performance.now();
      if (now - lastTs >= 1000) {
        onFpsUpdate?.(Math.round((frames * 1000) / (now - lastTs)));
        frames = 0;
        lastTs = now;
      }
    });

    viewerRef.current = viewer;
    return () => {
      removeTick();
      handler.destroy();
      viewer.destroy();
      viewerRef.current = null;
    };
  }, []);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !bundle || flownOnceRef.current) return;
    flownOnceRef.current = true;
    viewer.camera.flyTo({
      destination: Cesium.Cartesian3.fromDegrees(108.055, 15.135, 9200),
      orientation: {
        heading: Cesium.Math.toRadians(0),
        pitch: Cesium.Math.toRadians(-38),
        roll: 0,
      },
      duration: 1.0,
    });
  }, [bundle]);

  // Ground-anchored DEM 3D surface mesh + Draped 3-Layer MCDA Risk Overlay
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !bundle) return;

    if (terrainPrimRef.current) {
      viewer.scene.primitives.remove(terrainPrimRef.current);
      terrainPrimRef.current = null;
    }

    const { rows, cols, bbox, elevations } = bundle.nguoi_1.dem_mesh;
    const [minLon, minLat, maxLon, maxLat] = bbox;
    const minElev = bundle.nguoi_1.metadata.elev_min_m;

    const positions = new Float64Array(rows * cols * 3);
    const sts = new Float32Array(rows * cols * 2);

    let pIdx = 0;
    let uvIdx = 0;
    for (let r = 0; r < rows; r++) {
      const vFrac = r / (rows - 1);
      const lat = maxLat - vFrac * (maxLat - minLat);
      for (let c = 0; c < cols; c++) {
        const uFrac = c / (cols - 1);
        const lon = minLon + uFrac * (maxLon - minLon);
        const z = Math.max(0, (elevations[r][c] - minElev) * exaggeration) + 2.0;
        const cart = Cesium.Cartesian3.fromDegrees(lon, lat, z);
        positions[pIdx++] = cart.x;
        positions[pIdx++] = cart.y;
        positions[pIdx++] = cart.z;
        sts[uvIdx++] = uFrac;
        sts[uvIdx++] = 1.0 - vFrac;
      }
    }

    const indices = new Uint32Array((rows - 1) * (cols - 1) * 6);
    let idx = 0;
    for (let r = 0; r < rows - 1; r++) {
      for (let c = 0; c < cols - 1; c++) {
        const tl = r * cols + c;
        const tr = tl + 1;
        const bl = (r + 1) * cols + c;
        const br = bl + 1;
        indices[idx++] = tl;
        indices[idx++] = bl;
        indices[idx++] = tr;
        indices[idx++] = tr;
        indices[idx++] = bl;
        indices[idx++] = br;
      }
    }

    const geom = new Cesium.Geometry({
      attributes: {
        position: new Cesium.GeometryAttribute({
          componentDatatype: Cesium.ComponentDatatype.DOUBLE,
          componentsPerAttribute: 3,
          values: positions,
        }),
        st: new Cesium.GeometryAttribute({
          componentDatatype: Cesium.ComponentDatatype.FLOAT,
          componentsPerAttribute: 2,
          values: sts,
        }),
      } as any,
      indices,
      primitiveType: Cesium.PrimitiveType.TRIANGLES,
      boundingSphere: Cesium.BoundingSphere.fromVertices(Array.from(positions)),
    });
    Cesium.GeometryPipeline.computeNormal(geom);

    const imageSrc = layers.riskOverlay && analyze?.overlay_png_url ? analyze.overlay_png_url : undefined;
    const appearance = imageSrc
      ? new Cesium.MaterialAppearance({
          material: new Cesium.Material({ fabric: { type: "Image", uniforms: { image: imageSrc } } }),
          translucent: true,
          flat: false,
        })
      : new Cesium.PerInstanceColorAppearance({ translucent: true, flat: false });

    const prim = new Cesium.Primitive({
      geometryInstances: new Cesium.GeometryInstance({
        geometry: geom,
        attributes: imageSrc
          ? undefined
          : { color: Cesium.ColorGeometryInstanceAttribute.fromColor(Cesium.Color.fromCssColorString("#334155").withAlpha(0.45)) },
      }),
      appearance,
      asynchronous: false,
    });

    viewer.scene.primitives.add(prim);
    terrainPrimRef.current = prim;
  }, [bundle, analyze?.overlay_png_url, layers.riskOverlay, exaggeration]);

  const sampleMeshZ = (lon: number, lat: number): number => {
    if (!bundle) return 2;
    const { rows, cols, bbox, elevations } = bundle.nguoi_1.dem_mesh;
    const [minLon, minLat, maxLon, maxLat] = bbox;
    const minElev = bundle.nguoi_1.metadata.elev_min_m;
    const c = Math.min(cols - 1, Math.max(0, Math.round(((lon - minLon) / (maxLon - minLon)) * (cols - 1))));
    const r = Math.min(rows - 1, Math.max(0, Math.round(((maxLat - lat) / (maxLat - minLat)) * (rows - 1))));
    return Math.max(0, (elevations[r][c] - minElev) * exaggeration) + 4.0;
  };

  // Delaunay TIN 2.5D Wireframe
  useEffect(() => {
    const col = tinColRef.current;
    if (!col || !bundle) return;
    col.removeAll();
    if (!layers.tinWireframe) return;

    const { vertices, triangles } = bundle.nguoi_1.tin;
    const minElev = bundle.nguoi_1.metadata.elev_min_m;
    const vertsCart = vertices.map(([lon, lat, z]) =>
      Cesium.Cartesian3.fromDegrees(lon, lat, Math.max(0, (z - minElev) * exaggeration) + 7.0)
    );

    const step = Math.max(1, Math.floor(triangles.length / 1800));
    for (let i = 0; i < triangles.length; i += step) {
      const tri = triangles[i];
      const [a, b, c] = tri.idx;
      const color =
        tri.slope >= 30
          ? Cesium.Color.fromCssColorString("#ef4444").withAlpha(0.65)
          : tri.slope >= 20
            ? Cesium.Color.fromCssColorString("#f59e0b").withAlpha(0.5)
            : Cesium.Color.fromCssColorString("#22d3ee").withAlpha(0.35);
      col.add({
        positions: [vertsCart[a], vertsCart[b], vertsCart[c], vertsCart[a]],
        width: 1.0,
        material: Cesium.Material.fromType("Color", { color }),
      });
    }
  }, [bundle, layers.tinWireframe, exaggeration]);

  // 3D Buildings (B-Rep / UDM LOD1)
  useEffect(() => {
    const ds = dsBuildingsRef.current;
    if (!ds || !bundle) return;
    ds.entities.removeAll();
    if (!layers.buildings3d) return;

    const riskMap = new Map<number, number>();
    if (analyze?.building_risks) {
      for (const b of analyze.building_risks) riskMap.set(b.osm_id, b.tier);
    }

    const tierColors = [
      Cesium.Color.fromCssColorString("#10b981").withAlpha(0.85),
      Cesium.Color.fromCssColorString("#f59e0b").withAlpha(0.88),
      Cesium.Color.fromCssColorString("#f97316").withAlpha(0.92),
      Cesium.Color.fromCssColorString("#ef4444").withAlpha(0.95),
    ];

    for (const feat of bundle.nguoi_1.buildings.features) {
      const geom = feat.geometry as GeoJSON.Polygon;
      if (!geom?.coordinates?.[0]) continue;
      const props = (feat.properties || {}) as Record<string, any>;
      const ring = geom.coordinates[0];
      const baseZ = (props.base_elev_m - bundle.nguoi_1.metadata.elev_min_m) * exaggeration + 4;
      const heightM = Number(props.height_m || 7) * exaggeration;
      const tier = riskMap.get(Number(props.osm_id)) ?? 0;
      const flatDeg: number[] = [];
      for (const pt of ring) flatDeg.push(pt[0], pt[1]);

      ds.entities.add({
        polygon: {
          hierarchy: Cesium.Cartesian3.fromDegreesArray(flatDeg),
          height: baseZ,
          extrudedHeight: baseZ + heightM,
          material: tierColors[tier] || tierColors[0],
        },
      });
    }
  }, [bundle, analyze?.building_risks, layers.buildings3d, exaggeration]);

  // Vectors: Roads, Waterways, Buffers, Lithology, Molave Landslides, Cross-Section Line A->B
  useEffect(() => {
    const ds = dsVectorsRef.current;
    if (!ds || !bundle) return;
    ds.entities.removeAll();

    const minElev = bundle.nguoi_1.metadata.elev_min_m;
    const elevScale = (z: number) => Math.max(0, (z - minElev) * exaggeration) + 9.0;

    if (layers.lithology && bundle.nguoi_2.lithology?.features?.length) {
      for (const feat of bundle.nguoi_2.lithology.features) {
        const geom = feat.geometry;
        const polys =
          geom.type === "Polygon" ? [geom.coordinates] : geom.type === "MultiPolygon" ? geom.coordinates : [];
        for (const poly of polys) {
          const ring = poly[0];
          if (!ring || ring.length < 3) continue;
          const flat: number[] = [];
          for (const p of ring) flat.push(p[0], p[1]);
          ds.entities.add({
            polygon: {
              hierarchy: Cesium.Cartesian3.fromDegreesArray(flat),
              height: 4,
              material: Cesium.Color.fromCssColorString("#8b5cf6").withAlpha(0.18),
              outline: true,
              outlineColor: Cesium.Color.fromCssColorString("#a78bfa").withAlpha(0.75),
            },
          });
        }
      }
    }

    if (layers.bufferZones && analyze?.buffer_geojson?.features?.length) {
      for (const feat of analyze.buffer_geojson.features) {
        const geom = feat.geometry;
        const polys =
          geom.type === "Polygon" ? [geom.coordinates] : geom.type === "MultiPolygon" ? geom.coordinates : [];
        for (const poly of polys) {
          const ring = poly[0];
          if (!ring || ring.length < 3) continue;
          const flat: number[] = [];
          for (const p of ring) flat.push(p[0], p[1]);
          ds.entities.add({
            polygon: {
              hierarchy: Cesium.Cartesian3.fromDegreesArray(flat),
              height: 6,
              material: Cesium.Color.fromCssColorString("#fbbf24").withAlpha(0.22),
              outline: true,
              outlineColor: Cesium.Color.fromCssColorString("#f59e0b").withAlpha(0.85),
            },
          });
        }
      }
    }

    if (layers.waterways) {
      for (const feat of bundle.nguoi_1.waterways.features) {
        const g = feat.geometry as GeoJSON.LineString;
        if (!g?.coordinates?.length) continue;
        const pts = g.coordinates.map((c) => Cesium.Cartesian3.fromDegrees(c[0], c[1], sampleMeshZ(c[0], c[1]) + 6));
        ds.entities.add({
          polyline: { positions: pts, width: 2.2, material: Cesium.Color.fromCssColorString("#38bdf8").withAlpha(0.88) },
        });
      }
    }

    if (layers.roads) {
      for (const feat of bundle.nguoi_1.roads.features) {
        const g = feat.geometry as GeoJSON.LineString;
        if (!g?.coordinates?.length) continue;
        const pts = g.coordinates.map((c) => Cesium.Cartesian3.fromDegrees(c[0], c[1], elevScale(c[2] ?? minElev)));
        ds.entities.add({
          polyline: { positions: pts, width: 1.6, material: Cesium.Color.fromCssColorString("#e2e8f0").withAlpha(0.75) },
        });
      }
    }

    if (layers.crossSectionLine && bundle.nguoi_1.metadata.cross_section?.line_wgs84) {
      const [a, b] = bundle.nguoi_1.metadata.cross_section.line_wgs84;
      const pts: Cesium.Cartesian3[] = [];
      for (let i = 0; i <= 25; i++) {
        const f = i / 25;
        const lon = a[0] + f * (b[0] - a[0]);
        const lat = a[1] + f * (b[1] - a[1]);
        pts.push(Cesium.Cartesian3.fromDegrees(lon, lat, sampleMeshZ(lon, lat) + 22));
      }
      ds.entities.add({
        polyline: {
          positions: pts,
          width: 4,
          material: Cesium.Color.fromCssColorString("#facc15"),
        },
      });
    }

    if (layers.landslides) {
      for (const feat of bundle.nguoi_3.landslides.features) {
        const g = feat.geometry as GeoJSON.Point;
        const props = (feat.properties || {}) as Record<string, any>;
        const [lon, lat, z] = g.coordinates;
        const dispZ = z != null ? elevScale(z) + 14 : sampleMeshZ(lon, lat) + 14;
        ds.entities.add({
          position: Cesium.Cartesian3.fromDegrees(lon, lat, dispZ),
          point: {
            pixelSize: 10,
            color: Cesium.Color.fromCssColorString("#ef4444"),
            outlineColor: Cesium.Color.WHITE,
            outlineWidth: 2,
            disableDepthTestDistance: Number.POSITIVE_INFINITY,
          },
          label: {
            text: String(props.event_name || "Vết sạt lở"),
            font: "11px Inter, sans-serif",
            fillColor: Cesium.Color.WHITE,
            showBackground: true,
            backgroundColor: Cesium.Color.fromCssColorString("#0f172a").withAlpha(0.82),
            pixelOffset: new Cesium.Cartesian2(0, -16),
            distanceDisplayCondition: new Cesium.DistanceDisplayCondition(0, 2200),
            disableDepthTestDistance: Number.POSITIVE_INFINITY,
          },
        });
      }
    }
  }, [bundle, analyze?.buffer_geojson, layers, exaggeration]);

  return (
    <div className="relative w-full h-full">
      <div ref={containerRef} className="w-full h-full" />
      <div className="pointer-events-none absolute top-3 left-3 px-2.5 py-1.5 rounded-lg bg-slate-950/85 border border-cyan-500/40 backdrop-blur text-[11px] flex items-center gap-2">
        <span className="w-2 h-2 rounded-full bg-cyan-400" />
        <span className="font-semibold text-cyan-200">
          WebGIS 3D Trà Leng · CesiumJS (DEM / TIN / B-Rep / Buffer EPSG:32648)
        </span>
      </div>
    </div>
  );
};

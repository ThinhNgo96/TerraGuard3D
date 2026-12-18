import React from "react";
import { AlertTriangle, CheckCircle2, Compass, Eye, Grid, Mountain, Ruler, Sliders } from "lucide-react";
import type { LayerVisibility, Weights3 } from "../types/gis";

interface ControlDrawerProps {
  weights: Weights3;
  onWeightChange: (k: keyof Weights3, val: number) => void;
  ahpCr: number;
  ahpCrValid: boolean;
  bufferMeters: number;
  onBufferMetersChange: (v: number) => void;
  exaggeration: number;
  onExaggerationChange: (v: number) => void;
  layers: LayerVisibility;
  onToggleLayer: (k: keyof LayerVisibility) => void;
  onTerrainModelChange: (mode: "dem" | "tin" | "both") => void;
  onShowTraLengCrossSection: () => void;
  crossSectionPickMode: boolean;
  onToggleCrossSectionPickMode: () => void;
}

const LAYER_ITEMS: { key: keyof LayerVisibility; label: string; tag: string }[] = [
  { key: "riskOverlay", label: "Bản đồ Nguy cơ 3 lớp (Raster)", tag: "DEM" },
  { key: "tinWireframe", label: "Lưới tam giác địa hình (Delaunay)", tag: "TIN" },
  { key: "buildings3d", label: "Công trình 3D (PolyhedralSurfaceZ)", tag: "B-Rep/UDM" },
  { key: "bufferZones", label: "Vùng đệm phân tích (EPSG:32648)", tag: "BUFFER" },
  { key: "roads", label: "Mạng lưới giao thông 3D", tag: "VECTOR 3D" },
  { key: "waterways", label: "Mạng lưới thủy văn", tag: "VECTOR 2D" },
  { key: "lithology", label: "Thạch học mô phỏng", tag: "POLYGON" },
  { key: "landslides", label: "Vết sạt lở Bão Molave 2020", tag: "POINT Z" },
  { key: "crossSectionLine", label: "Tuyến mặt cắt Trà Leng (A→B)", tag: "LINE A-B" },
];

const WEIGHT_ITEMS: { key: keyof Weights3; label: string; owner: string }[] = [
  { key: "slope", label: "Điểm Độ dốc địa hình", owner: "N1" },
  { key: "lithology", label: "Điểm Địa chất / Nhóm đá", owner: "N2" },
  { key: "rain", label: "Điểm Lượng mưa 3 ngày", owner: "N3" },
];

export const ControlDrawer: React.FC<ControlDrawerProps> = ({
  weights,
  onWeightChange,
  ahpCr,
  ahpCrValid,
  bufferMeters,
  onBufferMetersChange,
  exaggeration,
  onExaggerationChange,
  layers,
  onToggleLayer,
  onTerrainModelChange,
  onShowTraLengCrossSection,
  crossSectionPickMode,
  onToggleCrossSectionPickMode,
}) => {
  const activeTerrain: "dem" | "tin" | "both" | "none" =
    layers.riskOverlay && layers.tinWireframe
      ? "both"
      : layers.riskOverlay
        ? "dem"
        : layers.tinWireframe
          ? "tin"
          : "none";

  return (
    <aside className="w-[310px] max-w-screen shrink-0 h-full overflow-y-auto bg-[#0F1623]/92 backdrop-blur-md border-r border-slate-800 p-3 flex flex-col gap-3 z-20">
      {/* 1. Người 1: DEM/TIN Terrain & Cross-section */}
      <section className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5 space-y-2.5">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
            <Mountain className="w-3.5 h-3.5 text-cyan-400" />
            Người 1 · Địa hình 3D
          </span>
          <span className="text-[10px] font-mono text-cyan-300">DEM / TIN</span>
        </div>

        <div className="grid grid-cols-3 gap-1">
          {[
            { id: "dem" as const, label: "DEM 2.5D" },
            { id: "tin" as const, label: "TIN 2.5D" },
            { id: "both" as const, label: "DEM + TIN" },
          ].map((tm) => (
            <button
              key={tm.id}
              onClick={() => onTerrainModelChange(tm.id)}
              className={`py-1 rounded text-[10.5px] font-mono border cursor-pointer transition ${
                activeTerrain === tm.id
                  ? "bg-cyan-500/20 border-cyan-400 text-cyan-200 font-semibold"
                  : "bg-slate-950/60 border-slate-800 text-slate-400 hover:text-white"
              }`}
            >
              {tm.label}
            </button>
          ))}
        </div>

        <div>
          <div className="flex justify-between text-[11px] mb-0.5">
            <span className="text-slate-300 flex items-center gap-1">
              <Compass className="w-3 h-3 text-purple-400" />
              Phóng đại cao độ 3D
            </span>
            <span className="font-mono text-purple-300">{exaggeration.toFixed(1)}x</span>
          </div>
          <input
            type="range"
            min={1.0}
            max={3.0}
            step={0.1}
            value={exaggeration}
            onChange={(e) => onExaggerationChange(parseFloat(e.target.value))}
            className="w-full accent-purple-400 h-1.5 bg-slate-800 rounded-lg cursor-pointer"
          />
        </div>

        <div className="grid grid-cols-2 gap-1.5">
          <button
            onClick={onShowTraLengCrossSection}
            className="py-1.5 px-2 rounded-lg bg-cyan-500/15 hover:bg-cyan-500/25 border border-cyan-500/40 text-cyan-200 text-[11px] font-semibold cursor-pointer transition"
          >
            Mặt cắt Trà Leng
          </button>
          <button
            onClick={onToggleCrossSectionPickMode}
            className={`py-1.5 px-2 rounded-lg border text-[11px] font-semibold cursor-pointer transition ${
              crossSectionPickMode
                ? "bg-amber-500/25 border-amber-400 text-amber-200"
                : "bg-slate-950/60 border-slate-700 text-slate-300 hover:border-cyan-500/40"
            }`}
          >
            {crossSectionPickMode ? "Đang chọn 2 điểm..." : "Cắt tùy chọn"}
          </button>
        </div>
      </section>

      {/* 2. Người 2: 3-Layer MCDA AHP Weights */}
      <section className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5 space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
            <Sliders className="w-3.5 h-3.5 text-emerald-400" />
            Người 2 · Chồng 3 lớp AHP
          </span>
          <span
            className={`text-[10px] font-mono px-1.5 py-0.5 rounded flex items-center gap-1 ${
              ahpCrValid
                ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                : "bg-amber-500/15 text-amber-300 border border-amber-500/30"
            }`}
          >
            {ahpCrValid ? <CheckCircle2 className="w-3 h-3" /> : <AlertTriangle className="w-3 h-3" />}
            CR={ahpCr.toFixed(3)}
          </span>
        </div>

        {WEIGHT_ITEMS.map((item) => (
          <div key={item.key}>
            <div className="flex justify-between text-[11px] mb-0.5">
              <span className="text-slate-300">
                <span className="font-mono text-[10px] text-cyan-400 mr-1">[{item.owner}]</span>
                {item.label}
              </span>
              <span className="font-mono text-emerald-300">{(weights[item.key] * 100).toFixed(0)}%</span>
            </div>
            <input
              type="range"
              min={0.05}
              max={0.8}
              step={0.05}
              value={weights[item.key]}
              onChange={(e) => onWeightChange(item.key, parseFloat(e.target.value))}
              className="w-full accent-emerald-400 h-1.5 bg-slate-800 rounded-lg cursor-pointer"
            />
          </div>
        ))}

        <div className="pt-1.5 border-t border-slate-800/80">
          <div className="flex justify-between text-[11px] mb-0.5">
            <span className="text-slate-300 flex items-center gap-1">
              <Ruler className="w-3 h-3 text-amber-400" />
              Vùng đệm Buffer (EPSG:32648)
            </span>
            <span className="font-mono text-amber-300">{bufferMeters} m</span>
          </div>
          <input
            type="range"
            min={50}
            max={400}
            step={25}
            value={bufferMeters}
            onChange={(e) => onBufferMetersChange(parseInt(e.target.value, 10))}
            className="w-full accent-amber-400 h-1.5 bg-slate-800 rounded-lg cursor-pointer"
          />
        </div>
      </section>

      {/* 3. Layer Visibility */}
      <section className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5">
        <div className="flex items-center justify-between mb-2">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
            <Eye className="w-3.5 h-3.5 text-emerald-400" />
            Lớp Dữ liệu GIS 3D
          </span>
          <Grid className="w-3.5 h-3.5 text-slate-500" />
        </div>
        <div className="space-y-1">
          {LAYER_ITEMS.map((item) => (
            <label
              key={item.key}
              className="flex items-center justify-between px-2 py-1.5 rounded-lg hover:bg-slate-800/60 cursor-pointer transition"
            >
              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={layers[item.key]}
                  onChange={() => onToggleLayer(item.key)}
                  className="rounded accent-cyan-400 w-3.5 h-3.5 cursor-pointer"
                />
                <span className="text-[11.5px] text-slate-200">{item.label}</span>
              </div>
              <span className="text-[9.5px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                {item.tag}
              </span>
            </label>
          ))}
        </div>
      </section>
    </aside>
  );
};

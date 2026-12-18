import React, { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api/client";
import { ControlDrawer } from "./components/ControlDrawer";
import { PointInspectModal } from "./components/PointInspectModal";
import { TeamTabsDrawer } from "./components/TeamTabsDrawer";
import { TopBar } from "./components/TopBar";
import { CesiumViewer } from "./components/viewers/CesiumViewer";
import type {
  AnalyzeResponse,
  BundleResponse,
  CrossSectionRow,
  LayerVisibility,
  PointInspectResponse,
  RainPeriod,
  Weights3,
} from "./types/gis";

const DEFAULT_LAYERS: LayerVisibility = {
  riskOverlay: true,
  tinWireframe: false,
  buildings3d: true,
  bufferZones: true,
  roads: true,
  waterways: true,
  lithology: false,
  landslides: true,
  crossSectionLine: true,
};

const DEFAULT_WEIGHTS: Weights3 = {
  slope: 0.4,
  lithology: 0.3,
  rain: 0.3,
};

export function App() {
  const [panel, setPanel] = useState<"layers" | "results" | null>(null);
  const [period, setPeriod] = useState<RainPeriod>("molave");
  const [weights, setWeights] = useState<Weights3>(DEFAULT_WEIGHTS);
  const [bufferMeters, setBufferMeters] = useState<number>(150);
  const [exaggeration, setExaggeration] = useState<number>(1.5);
  const [layers, setLayers] = useState<LayerVisibility>(DEFAULT_LAYERS);

  const [bundle, setBundle] = useState<BundleResponse | null>(null);
  const [analyze, setAnalyze] = useState<AnalyzeResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [fps, setFps] = useState<number>(60);

  const [inspectPoint, setInspectPoint] = useState<PointInspectResponse | null>(null);
  const [crossSection, setCrossSection] = useState<CrossSectionRow[] | null>(null);
  const [crossSectionTitle, setCrossSectionTitle] = useState<string>("");
  const [crossPickMode, setCrossPickMode] = useState<boolean>(false);
  const [crossStart, setCrossStart] = useState<[number, number] | null>(null);

  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    api
      .getBundle()
      .then((b) => setBundle(b))
      .catch((err) => setErrorMsg(String(err)));
  }, []);

  useEffect(() => {
    let current = true;
    if (timerRef.current) window.clearTimeout(timerRef.current);
    timerRef.current = window.setTimeout(() => {
      api
        .analyze({ period, weights, buffer_meters: bufferMeters })
        .then((res) => { if (current) setAnalyze(res); })
        .catch((err) => { if (current) setErrorMsg(String(err)); });
    }, 150);

    return () => {
      current = false;
      if (timerRef.current) window.clearTimeout(timerRef.current);
    };
  }, [period, weights, bufferMeters]);

  useEffect(() => {
    setInspectPoint(null);
    setErrorMsg(null);
    setCrossSection(null);
  }, [period, weights]);

  const handleWeightChange = (key: keyof Weights3, val: number) => {
    setWeights((prev) => ({ ...prev, [key]: val }));
  };

  const handleToggleLayer = (key: keyof LayerVisibility) => {
    setLayers((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handleTerrainModelChange = (mode: "dem" | "tin" | "both") => {
    setLayers((prev) => ({
      ...prev,
      riskOverlay: mode === "dem" || mode === "both",
      tinWireframe: mode === "tin" || mode === "both",
    }));
  };

  const handleShowTraLengCrossSection = () => {
    if (!bundle) return;
    setPanel(null);
    setCrossSectionTitle("Mặt cắt địa hình sườn trượt Thôn 1 – Trà Leng (28/10/2020)");
    setCrossSection(bundle.nguoi_1.cross_section_rows);
  };

  const handleMapClick = useCallback(
    async (lon: number, lat: number) => {
      setErrorMsg(null);
      if (crossPickMode) {
        if (!crossStart) {
          setCrossStart([lon, lat]);
          return;
        }
        try {
          const res = await api.crossSection({
            period,
            weights,
            start_lon: crossStart[0],
            start_lat: crossStart[1],
            end_lon: lon,
            end_lat: lat,
          });
          setCrossSectionTitle("Mặt cắt địa hình tùy chọn (2 điểm)");
          setCrossSection(res.profile);
        } catch (err) {
          setErrorMsg(String(err));
        } finally {
          setCrossStart(null);
          setCrossPickMode(false);
        }
        return;
      }

      try {
        const pt = await api.inspectPoint(lon, lat, period, weights);
        setInspectPoint(pt);
      } catch (err) {
        setInspectPoint(null);
        setErrorMsg(String(err));
      }
    },
    [crossPickMode, crossStart, period, weights]
  );

  return (
    <div className="w-screen h-screen flex flex-col bg-[#0B0F19] text-slate-100 overflow-hidden">
      <TopBar period={period} onPeriodChange={setPeriod} analyze={analyze} fps={fps} />

      <nav className="lg:hidden flex items-center justify-between gap-2 p-2 bg-slate-900 text-xs">
        <button className="text-cyan-300 px-2" aria-expanded={panel === "layers"}
          onClick={() => setPanel(panel === "layers" ? null : "layers")}>
          {panel === "layers" ? "Đóng lớp" : "Lớp & trọng số"}
        </button>
        <span className="text-slate-300">Trà Leng · Mô phỏng</span>
        <button className="text-cyan-300 px-2" aria-expanded={panel === "results"}
          onClick={() => setPanel(panel === "results" ? null : "results")}>
          {panel === "results" ? "Đóng kết quả" : "Kết quả"}
        </button>
      </nav>

      {errorMsg && (
        <div className="bg-rose-950/90 border-b border-rose-500/40 px-4 py-1.5 text-xs text-rose-200 flex justify-between">
          <span>Lỗi: {errorMsg}</span>
          <button onClick={() => setErrorMsg(null)} className="underline cursor-pointer">
            Đóng
          </button>
        </div>
      )}

      <div className="flex-1 min-h-0 flex relative">
        <div className={`lg:contents absolute inset-y-0 left-0 z-40 ${panel === "layers" ? "block" : "hidden"}`}>
          <ControlDrawer
            weights={weights}
            onWeightChange={handleWeightChange}
            ahpCr={analyze?.ahp_cr ?? 0}
            ahpCrValid={analyze?.ahp_cr_valid ?? true}
            bufferMeters={bufferMeters}
            onBufferMetersChange={setBufferMeters}
            exaggeration={exaggeration}
            onExaggerationChange={setExaggeration}
            layers={layers}
            onToggleLayer={handleToggleLayer}
            onTerrainModelChange={handleTerrainModelChange}
            onShowTraLengCrossSection={handleShowTraLengCrossSection}
            crossSectionPickMode={crossPickMode}
            onToggleCrossSectionPickMode={() => {
              setPanel(null);
              setCrossStart(null);
              setCrossPickMode((v) => !v);
            }}
          />
        </div>

        <main className="flex-1 min-w-0 h-full relative">
          <CesiumViewer
            bundle={bundle}
            analyze={analyze}
            layers={layers}
            exaggeration={exaggeration}
            onMapClick={handleMapClick}
            onFpsUpdate={setFps}
          />
          {crossPickMode && (
            <div className="pointer-events-none absolute top-14 left-1/2 -translate-x-1/2 px-3 py-1.5 rounded-full bg-amber-500/90 text-slate-950 text-xs font-semibold shadow-lg">
              {crossStart
                ? "Click điểm thứ 2 trên bản đồ 3D để vẽ mặt cắt"
                : "Click điểm thứ 1 trên bản đồ 3D để bắt đầu cắt"}
            </div>
          )}
        </main>

        <div className={`lg:contents absolute inset-y-0 right-0 z-40 ${panel === "results" ? "block" : "hidden"}`}>
          <TeamTabsDrawer bundle={bundle} analyze={analyze} />
        </div>

        <PointInspectModal
          point={inspectPoint}
          crossSection={crossSection}
          crossSectionTitle={crossSectionTitle}
          onClosePoint={() => setInspectPoint(null)}
          onCloseCrossSection={() => setCrossSection(null)}
        />
      </div>
    </div>
  );
}

export default App;

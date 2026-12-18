import React, { useState } from "react";
import { CloudRain, Code2, Layers, Mountain, ShieldAlert } from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { AnalyzeResponse, BundleResponse } from "../types/gis";

interface TeamTabsDrawerProps {
  bundle: BundleResponse | null;
  analyze: AnalyzeResponse | null;
}

type RoleTab = "nguoi1" | "nguoi2" | "nguoi3";

export const TeamTabsDrawer: React.FC<TeamTabsDrawerProps> = ({ bundle, analyze }) => {
  const [tab, setTab] = useState<RoleTab>("nguoi1");

  const dailyRainData = React.useMemo(() => {
    if (!bundle?.nguoi_3?.metadata?.center_daily) return [];
    return bundle.nguoi_3.metadata.center_daily.map((d) => {
      const day = d.date.slice(8, 10);
      const isMolave = ["26", "27", "28"].includes(day);
      const isDry = ["22", "23", "24"].includes(day);
      return {
        day,
        mm: d.precip_mm,
        fill: isMolave ? "#ef4444" : isDry ? "#10b981" : "#38bdf8",
      };
    });
  }, [bundle]);

  const rocData = React.useMemo(() => {
    const val = bundle?.nguoi_3?.validation;
    if (!val) return [];
    const m = val.molave_2020_10_26_28.roc_curve;
    const d = val.dry_2020_10_22_24.roc_curve;
    const len = Math.max(m.length, d.length);
    return Array.from({ length: len }, (_, i) => ({
      fpr: m[Math.min(i, m.length - 1)].fpr,
      molave: m[Math.min(i, m.length - 1)].tpr,
      dry: d[Math.min(i, d.length - 1)].tpr,
    }));
  }, [bundle]);

  return (
    <aside className="w-[375px] max-w-screen shrink-0 h-full overflow-y-auto bg-[#0F1623]/92 backdrop-blur-md border-l border-slate-800 flex flex-col z-20">
      {/* 3-Person Tabs */}
      <div className="grid grid-cols-3 border-b border-slate-800 bg-slate-950/70 p-1 gap-1 shrink-0">
        {[
          { id: "nguoi1" as RoleTab, label: "Người 1 · Địa hình", icon: <Mountain className="w-3.5 h-3.5" /> },
          { id: "nguoi2" as RoleTab, label: "Người 2 · Địa chất", icon: <Layers className="w-3.5 h-3.5" /> },
          { id: "nguoi3" as RoleTab, label: "Người 3 · Mưa & Sạt lở", icon: <CloudRain className="w-3.5 h-3.5" /> },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`py-2 px-1.5 rounded-lg text-[10.5px] font-semibold flex items-center justify-center gap-1 cursor-pointer transition ${
              tab === t.id
                ? "bg-cyan-500/20 text-cyan-200 border border-cyan-400/40"
                : "text-slate-400 hover:text-slate-200 border border-transparent"
            }`}
          >
            {t.icon}
            <span className="truncate">{t.label}</span>
          </button>
        ))}
      </div>

      <div className="p-3 space-y-3 flex-1 overflow-y-auto">
        {/* Alert Banner (always visible) */}
        {analyze && (
          <div
            className="rounded-xl p-2.5 border"
            style={{ backgroundColor: `${analyze.alert.color}15`, borderColor: `${analyze.alert.color}4D` }}
          >
            <div className="flex items-center justify-between text-xs font-bold" style={{ color: analyze.alert.color }}>
              <span className="flex items-center gap-1.5">
                <ShieldAlert className="w-4 h-4" />
                {analyze.alert.label_vi}
              </span>
              <span className="font-mono text-[10.5px]">LSI TB: {analyze.mean_lsi}</span>
            </div>
            <p className="text-[11px] text-slate-300 mt-1 leading-relaxed">{analyze.alert.advice_vi}</p>
          </div>
        )}

        {/* TAB 1: NGƯỜI 1 — ĐỊA HÌNH 3D & MẶT CẮT */}
        {tab === "nguoi1" && bundle && (
          <>
            <div className="grid grid-cols-2 gap-2">
              <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5">
                <div className="text-[10px] text-slate-400">Cao độ DEM Trà Leng</div>
                <div className="text-sm font-bold font-mono text-white mt-0.5">
                  {bundle.nguoi_1.metadata.elev_min_m} – {bundle.nguoi_1.metadata.elev_max_m} m
                </div>
              </div>
              <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5">
                <div className="text-[10px] text-slate-400">Độ dốc Max / Trung bình</div>
                <div className="text-sm font-bold font-mono text-amber-300 mt-0.5">
                  {bundle.nguoi_1.metadata.slope_max_deg}° / {bundle.nguoi_1.metadata.slope_mean_deg}°
                </div>
              </div>
              <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5">
                <div className="text-[10px] text-slate-400">Lưới TIN 2.5D (Delaunay)</div>
                <div className="text-sm font-bold font-mono text-cyan-300 mt-0.5">
                  {bundle.nguoi_1.metadata.tin_triangles} tam giác
                </div>
              </div>
              <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5">
                <div className="text-[10px] text-slate-400">Công trình 3D / Đường</div>
                <div className="text-sm font-bold font-mono text-emerald-300 mt-0.5">
                  {bundle.nguoi_1.metadata.buildings_count} / {bundle.nguoi_1.metadata.roads_count}
                </div>
              </div>
            </div>

            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5">
              <div className="text-[11px] font-semibold text-slate-200 mb-1.5">
                Mặt cắt sườn trượt Thôn 1 – Trà Leng (A→B)
              </div>
              <div className="h-36 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={bundle.nguoi_1.cross_section_rows}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="dist_m" tick={{ fontSize: 9, fill: "#94a3b8" }} tickFormatter={(v) => `${Math.round(v)}m`} />
                    <YAxis tick={{ fontSize: 9, fill: "#94a3b8" }} width={36} />
                    <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: "11px" }} />
                    <Area type="monotone" dataKey="elev_m" name="Cao độ (m)" stroke="#38bdf8" fill="#0284c7" fillOpacity={0.32} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
              <a
                href={bundle.nguoi_1.cross_section_png_url}
                target="_blank"
                rel="noreferrer"
                className="mt-2 inline-block text-[10.5px] text-cyan-300 underline"
              >
                Mở hình mặt cắt độ phân giải cao (.png)
              </a>
            </div>

            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5 text-[11px] text-slate-300 space-y-1">
              <div className="font-semibold text-white">Bàn giao QGIS 3D (Người 1):</div>
              <div className="font-mono text-[10px] text-slate-400">nguoi_1_dia_hinh_3d/outputs/</div>
              <ul className="list-disc pl-4 space-y-0.5 text-[10.5px]">
                <li>`dem_tra_leng_utm48n.tif` ({bundle.nguoi_1.metadata.width}×{bundle.nguoi_1.metadata.height}, 30m)</li>
                <li>`slope_score_utm48n.tif` (Raster điểm độ dốc 1–5)</li>
                <li>`tin_tra_leng.gpkg` & `tra_leng_3d_qgis.qgs`</li>
                <li>`tra_leng_cross_section.png` & `.csv`</li>
              </ul>
            </div>
          </>
        )}

        {/* TAB 2: NGƯỜI 2 — ĐỊA CHẤT & CHỒNG 3 LỚP MCDA */}
        {tab === "nguoi2" && bundle && analyze && (
          <>
            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5 space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-[11px] font-semibold text-slate-200">
                  Phân cấp Nguy cơ (LSI 3 lớp AHP)
                </span>
                <span className="text-[10px] font-mono text-cyan-300">CR = {analyze.ahp_cr.toFixed(3)}</span>
              </div>
              <div className="space-y-1.5">
                {analyze.class_stats.map((st) => (
                  <div key={st.tier}>
                    <div className="flex justify-between text-[11px] mb-0.5">
                      <span className="flex items-center gap-1.5 text-slate-200">
                        <span className="w-2.5 h-2.5 rounded-sm" style={{ backgroundColor: st.color }} />
                        {st.label_vi} <span className="text-[10px] font-mono text-slate-500">({st.rule})</span>
                      </span>
                      <span className="font-mono text-slate-300">
                        {st.area_km2} km² ({st.percent}%)
                      </span>
                    </div>
                    <div className="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden">
                      <div className="h-full rounded-full" style={{ width: `${Math.max(st.percent, 1)}%`, backgroundColor: st.color }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5 space-y-1.5">
              <div className="text-[11px] font-semibold text-slate-200">
                Điểm thạch học mô phỏng từ DEM và độ dốc
              </div>
              {bundle.nguoi_2.metadata.lithology_classes.map((lc) => (
                <div key={lc.code} className="bg-slate-950/70 rounded-lg p-2 border border-slate-800/80 text-[10.5px]">
                  <div className="flex justify-between font-semibold">
                    <span className="text-purple-300 font-mono">{lc.code}</span>
                    <span className="text-amber-300 font-mono">Điểm: {lc.score}/5</span>
                  </div>
                  <div className="text-slate-200 mt-0.5">{lc.name_vi}</div>
                </div>
              ))}
            </div>

            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5 text-[11px] text-slate-300 space-y-1">
              <div className="font-semibold text-white">Bàn giao QGIS Model (Người 2):</div>
              <div className="font-mono text-[10px] text-slate-400">nguoi_2_dia_chat_mo_hinh/outputs/</div>
              <div className="flex flex-col gap-1 text-[10.5px]">
                <a href={bundle.nguoi_2.mock_map_png_url} target="_blank" rel="noreferrer" className="text-cyan-300 underline">
                  Mở bản đồ chạy thử mưa mẫu (.png)
                </a>
                <a href={bundle.nguoi_2.compare_map_png_url} target="_blank" rel="noreferrer" className="text-emerald-300 underline">
                  Mở bản đồ so sánh 2 kỳ mưa (.png)
                </a>
              </div>
              <div className="text-[10px] text-slate-400">Model QGIS: `landslide_mcda_3layers.model3` & `mo_hinh_mcda_qgis.qgs`</div>
            </div>
          </>
        )}

        {/* TAB 3: NGƯỜI 3 — MƯA 10/2020 & VẾT SẠT LỞ BÃO MOLAVE */}
        {tab === "nguoi3" && bundle && analyze && (
          <>
            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5">
              <div className="flex justify-between items-center mb-1.5">
                <span className="text-[11px] font-semibold text-slate-200">
                  Mưa ngày tại tâm · 10/2020
                </span>
                <span className="text-[10px] font-mono text-rose-300">
                  TB vùng · {bundle.nguoi_3.metadata.molave_mean_mm} mm
                </span>
              </div>
              <div className="h-32 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={dailyRainData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="day" tick={{ fontSize: 8.5, fill: "#94a3b8" }} interval={2} />
                    <YAxis tick={{ fontSize: 9, fill: "#94a3b8" }} width={28} />
                    <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: "11px" }} />
                    <Bar dataKey="mm" name="Mưa ngày (mm)">
                      {dailyRainData.map((entry, idx) => (
                        <Cell key={idx} fill={entry.fill} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="flex flex-wrap gap-3 text-[11px] text-cyan-300 underline">
              <a href={bundle.nguoi_3.rain_chart_png_url} target="_blank" rel="noreferrer">Biểu đồ mưa (.png)</a>
              <a href={bundle.nguoi_3.validation_chart_png_url} target="_blank" rel="noreferrer">Bản đồ kiểm chứng (.png)</a>
            </div>
            {bundle.nguoi_3.validation && (
              <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5 space-y-2">
                <div className="text-[11px] font-semibold text-slate-200">
                  Kiểm chứng trên {bundle.nguoi_3.validation.positive_count} vết Molave · trọng số gốc 40/30/30
                </div>
                <div className="grid grid-cols-2 gap-2 text-[11px]">
                  <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/30 p-2">
                    <div className="text-[10px] text-emerald-300">Kỳ ít mưa (22–24/10)</div>
                    <div className="font-mono font-bold text-white">
                      {bundle.nguoi_3.validation.dry_2020_10_22_24.high_risk_area_km2} km² cao + rất cao
                    </div>
                    <div className="text-[10px] text-slate-400">
                      Điểm LSI ≥ 3: {bundle.nguoi_3.validation.dry_2020_10_22_24.detection_rate_pct}% · AUC {bundle.nguoi_3.validation.dry_2020_10_22_24.auc}
                    </div>
                  </div>
                  <div className="rounded-lg bg-rose-500/10 border border-rose-500/30 p-2">
                    <div className="text-[10px] text-rose-300">Bão Molave (26–28/10)</div>
                    <div className="font-mono font-bold text-white">
                      {bundle.nguoi_3.validation.molave_2020_10_26_28.high_risk_area_km2} km² cao + rất cao
                    </div>
                    <div className="text-[10px] text-slate-400">
                      Điểm LSI ≥ 3: {bundle.nguoi_3.validation.molave_2020_10_26_28.detection_rate_pct}% · AUC{" "}
                      {bundle.nguoi_3.validation.molave_2020_10_26_28.auc}
                    </div>
                  </div>
                </div>

                <div className="h-32 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={rocData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="fpr" tick={{ fontSize: 9, fill: "#94a3b8" }} />
                      <YAxis tick={{ fontSize: 9, fill: "#94a3b8" }} width={26} />
                      <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: "11px" }} />
                      <Legend wrapperStyle={{ fontSize: "10px" }} />
                      <Line type="monotone" dataKey="molave" name="Bão Molave" stroke="#ef4444" dot={false} strokeWidth={2} />
                      <Line type="monotone" dataKey="dry" name="Kỳ ít mưa" stroke="#10b981" dot={false} strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5">
              <div className="flex items-center justify-between mb-1">
                <span className="text-[11px] font-semibold text-slate-200 flex items-center gap-1.5">
                  <Code2 className="w-3.5 h-3.5 text-cyan-400" />
                  Thống kê theo kịch bản
                </span>
                <span className="text-[10px] font-mono text-emerald-300">
                  {analyze.spatial_impact.exposed_buildings} nhà · {analyze.spatial_impact.exposed_road_km} km
                </span>
              </div>
              <p className="text-[10px] text-slate-400 mb-2">Thống kê dùng LSI. SQL minh họa bên dưới lọc theo độ dốc địa hình.</p>
              <pre className="text-[9.5px] font-mono text-cyan-200 bg-slate-950 p-2 rounded-lg border border-slate-800 overflow-x-auto leading-relaxed">
                {analyze.spatial_impact.sql}
              </pre>
            </div>
          </>
        )}
      </div>
    </aside>
  );
};

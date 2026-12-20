import React from "react";
import { Mountain, X } from "lucide-react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { CrossSectionRow, PointInspectResponse } from "../types/gis";

interface PointInspectModalProps {
  point: PointInspectResponse | null;
  crossSection: CrossSectionRow[] | null;
  crossSectionTitle?: string;
  onClosePoint: () => void;
  onCloseCrossSection: () => void;
}

export const PointInspectModal: React.FC<PointInspectModalProps> = ({
  point,
  crossSection,
  crossSectionTitle,
  onClosePoint,
  onCloseCrossSection,
}) => {
  if (!point && !crossSection) return null;

  return (
    <div className="pointer-events-none fixed bottom-4 left-3 right-3 lg:left-[326px] lg:right-[390px] z-30 flex flex-col gap-2 items-center">
      {point && (
        <div className="pointer-events-auto w-full max-w-2xl rounded-xl bg-[#0F1623]/95 backdrop-blur-md border border-cyan-500/40 shadow-2xl p-3">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2">
              <Mountain className="w-4 h-4 text-cyan-400" />
              <span className="text-xs font-bold text-white">
                Truy vấn điểm 3D ({point.lat.toFixed(5)}°N, {point.lon.toFixed(5)}°E) — Cấp: {point.risk_label_vi}
              </span>
            </div>
            <button onClick={onClosePoint} className="text-slate-400 hover:text-white cursor-pointer">
              <X className="w-4 h-4" />
            </button>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
            <div className="bg-slate-900/90 rounded-lg p-2 border border-slate-800">
              <div className="text-slate-400 text-[10px]">[N1] DEM / Độ dốc</div>
              <div className="font-mono font-semibold text-white">
                {point.elev_m}m · {point.slope_deg}° (Đ:{point.slope_score})
              </div>
            </div>
            <div className="bg-slate-900/90 rounded-lg p-2 border border-slate-800">
              <div className="text-slate-400 text-[10px]">[N2] Đá ({point.lithology_code})</div>
              <div className="font-mono font-semibold text-purple-300">Điểm: {point.lithology_score}/5</div>
            </div>
            <div className="bg-slate-900/90 rounded-lg p-2 border border-slate-800">
              <div className="text-slate-400 text-[10px]">[N3] Mưa 3 ngày</div>
              <div className="font-mono font-semibold text-sky-300">
                {point.rain_mm}mm (Đ:{point.rain_score})
              </div>
            </div>
            <div className="bg-slate-900/90 rounded-lg p-2 border border-slate-800">
              <div className="text-slate-400 text-[10px]">Tổng hợp LSI</div>
              <div className="font-mono font-semibold text-amber-300">
                {Number(point.lsi).toFixed(2)} / 5.0
              </div>
            </div>
          </div>
          <div className="mt-1.5 text-[10.5px] text-slate-300">
            <strong className="text-slate-400">Thạch học mô phỏng:</strong> {point.lithology_vi}
          </div>
        </div>
      )}

      {crossSection && crossSection.length > 0 && (
        <div className="pointer-events-auto w-full max-w-2xl rounded-xl bg-[#0F1623]/95 backdrop-blur-md border border-amber-500/40 shadow-2xl p-3">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-xs font-bold text-amber-200">
              {crossSectionTitle ?? "Mặt cắt địa hình 3D & Nguy cơ sạt lở"} (Chiều dài:{" "}
              {crossSection[crossSection.length - 1].dist_m} m)
            </span>
            <button onClick={onCloseCrossSection} className="text-slate-400 hover:text-white cursor-pointer">
              <X className="w-4 h-4" />
            </button>
          </div>
          <div className="h-36 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={crossSection}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="dist_m" tick={{ fontSize: 9, fill: "#94a3b8" }} tickFormatter={(v) => `${Math.round(v)}m`} />
                <YAxis yAxisId="elev" tick={{ fontSize: 9, fill: "#94a3b8" }} width={40} />
                <YAxis yAxisId="slope" orientation="right" tick={{ fontSize: 9, fill: "#f97316" }} width={32} />
                <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: "11px" }} />
                <Area yAxisId="elev" type="monotone" dataKey="elev_m" name="Cao độ (m)" stroke="#38bdf8" fill="#0284c7" fillOpacity={0.32} />
                <Area yAxisId="slope" type="monotone" dataKey="slope_deg" name="Độ dốc (°)" stroke="#f97316" fill="#ef4444" fillOpacity={0.16} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
};

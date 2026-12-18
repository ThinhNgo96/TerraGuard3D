import React from "react";
import { Activity, CloudLightning, CloudSun, FlaskConical, ShieldAlert } from "lucide-react";
import type { AnalyzeResponse, RainPeriod } from "../types/gis";

interface TopBarProps {
  period: RainPeriod;
  onPeriodChange: (p: RainPeriod) => void;
  analyze: AnalyzeResponse | null;
  fps: number;
}

const PERIOD_OPTIONS: { id: RainPeriod; label: string; sub: string; icon: React.ReactNode }[] = [
  {
    id: "molave",
    label: "Bão Molave (26–28/10/2020)",
    sub: "Kỳ mưa cực đoan",
    icon: <CloudLightning className="w-3.5 h-3.5" />,
  },
  {
    id: "dry",
    label: "Kỳ ít mưa (22–24/10/2020)",
    sub: "Cùng ngưỡng đối chiếu",
    icon: <CloudSun className="w-3.5 h-3.5" />,
  },
  {
    id: "mock",
    label: "Raster mẫu (Người 2)",
    sub: "Chạy thử mô hình",
    icon: <FlaskConical className="w-3.5 h-3.5" />,
  },
];

export const TopBar: React.FC<TopBarProps> = ({ period, onPeriodChange, analyze, fps }) => {
  const alert = analyze?.alert;

  return (
    <header className="h-14 shrink-0 px-3 flex items-center justify-between gap-2 bg-[#0F1623]/95 backdrop-blur-md border-b border-slate-800 z-30 overflow-hidden">
      <div className="hidden lg:flex items-center gap-2.5 shrink-0">
        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-500 to-cyan-500 flex items-center justify-center shadow-lg shadow-emerald-500/20">
          <ShieldAlert className="w-4.5 h-4.5 text-slate-950" />
        </div>
        <div className="leading-tight">
          <div className="flex items-center gap-1.5">
            <span className="font-bold text-sm text-white whitespace-nowrap">TerraGuard 3D · Trà Leng</span>
            <span className="hidden xl:inline text-[10px] font-mono px-1.5 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
              IE402 · GIS 3D
            </span>
          </div>
          <p className="hidden 2xl:block text-[11px] text-slate-400 whitespace-nowrap">
            Ứng dụng GIS 3D đánh giá nguy cơ sạt lở đất & cảnh báo thiên tai
          </p>
        </div>
      </div>

      {/* Period / Snapshot Switcher */}
      <div className="flex max-lg:w-full max-lg:justify-between items-center gap-1 bg-slate-900/90 p-1 rounded-xl border border-slate-800 shrink-0">
        {PERIOD_OPTIONS.map((opt) => {
          const active = period === opt.id;
          return (
            <button
              key={opt.id}
              onClick={() => onPeriodChange(opt.id)}
              className={`px-1 sm:px-2.5 py-1 rounded-lg text-left transition flex items-center gap-1.5 cursor-pointer ${
                active
                  ? "bg-gradient-to-r from-cyan-500/20 to-emerald-500/20 text-white border border-cyan-400/40"
                  : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/60 border border-transparent"
              }`}
            >
              <span className={active ? "text-cyan-300" : "text-slate-500"}>{opt.icon}</span>
              <div className="leading-none">
                <div className="text-[11px] font-semibold whitespace-nowrap">
                  <span className="hidden sm:inline">{opt.label}</span>
                  <span className="sm:hidden">{{molave: "Molave", dry: "Ít mưa", mock: "Mưa mẫu"}[opt.id]}</span>
                </div>
                <div className="hidden xl:block text-[9.5px] text-slate-400 whitespace-nowrap mt-0.5">{opt.sub}</div>
              </div>
            </button>
          );
        })}
      </div>

      {/* CRS + FPS + Alert Pill */}
      <div className="hidden lg:flex items-center gap-2 shrink-0">
        <div className="hidden xl:flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-900/90 border border-slate-800 text-[11px] font-mono text-slate-300">
          <span>EPSG:32648 (30m)</span>
          <span className="text-slate-600">|</span>
          <Activity className="w-3 h-3 text-emerald-400" />
          <span>{fps} FPS</span>
        </div>

        {alert && (
          <div
            className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-semibold border whitespace-nowrap"
            style={{
              backgroundColor: `${alert.color}18`,
              borderColor: `${alert.color}55`,
              color: alert.color,
            }}
          >
            <span className="w-2 h-2 rounded-full animate-pulse" style={{ backgroundColor: alert.color }} />
            <span>Mưa TB: {analyze?.mean_rain_mm.toFixed(1)}mm</span>
            <span className="hidden md:inline">· Cấp {alert.level}</span>
          </div>
        )}
      </div>
    </header>
  );
};

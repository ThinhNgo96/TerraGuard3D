import type {
  AnalyzeResponse,
  BundleResponse,
  CrossSectionRow,
  PointInspectResponse,
  RainPeriod,
  Weights3,
} from "../types/gis";

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    const problem = await res.json().catch(() => null);
    throw new Error(typeof problem?.detail === "string" ? problem.detail : `HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export const api = {
  getBundle: () => fetchJson<BundleResponse>("/api/bundle"),

  analyze: (payload: { period: RainPeriod; weights: Weights3; buffer_meters: number }) =>
    fetchJson<AnalyzeResponse>("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  inspectPoint: (lon: number, lat: number, period: RainPeriod, weights: Weights3) => {
    const q = new URLSearchParams({
      lon: String(lon),
      lat: String(lat),
      period,
      w_slope: String(weights.slope),
      w_lithology: String(weights.lithology),
      w_rain: String(weights.rain),
    });
    return fetchJson<PointInspectResponse>(`/api/inspect?${q.toString()}`);
  },

  crossSection: (payload: {
    period: RainPeriod;
    weights: Weights3;
    start_lon: number;
    start_lat: number;
    end_lon: number;
    end_lat: number;
  }) =>
    fetchJson<{ period: RainPeriod; profile: CrossSectionRow[] }>("/api/cross-section", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
};

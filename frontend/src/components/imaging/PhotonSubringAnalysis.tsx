"use client";

import React, { useState } from "react";
import {
  Layers,
  Sparkles,
  TrendingUp,
  CircleDot,
  BarChart3,
  Activity,
  Info,
} from "lucide-react";
import { ImagingResult, PhotonSubringMetrics } from "./types";

interface PhotonSubringAnalysisProps {
  result: ImagingResult | null;
}

export default function PhotonSubringAnalysis({ result }: PhotonSubringAnalysisProps) {
  const [sliceAxis, setSliceAxis] = useState<"horizontal" | "vertical">("horizontal");
  const metrics: PhotonSubringMetrics | undefined = result?.subring_metrics;

  if (!metrics) {
    return (
      <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 text-xs font-mono text-slate-400 flex items-center gap-2">
        <Info className="w-4 h-4 text-sky-400 shrink-0" />
        <span>Sub-ring analysis telemetry will appear after executing ray tracing.</span>
      </div>
    );
  }

  const {
    theoretical_shadow_radius_rg,
    shadow_boundary,
    theoretical_lyapunov_ratio,
    lyapunov_bounds,
    measured_peak_lyapunov_ratio,
    measured_total_flux_ratio,
    order_counts,
    max_intensities,
    horizontal_slice,
    vertical_slice,
  } = metrics;

  const isSchwarzschild = Math.abs(result?.a_star ?? 0) < 1e-6;

  const currentSlice = sliceAxis === "horizontal" ? horizontal_slice : vertical_slice;
  const xCoords = sliceAxis === "horizontal" ? horizontal_slice.alphas : vertical_slice.betas;
  const totalCurve = currentSlice.total_intensity;
  const directCurve = currentSlice.direct_intensity;
  const lensedCurve = currentSlice.lensed_intensity;
  const subringCurve = currentSlice.subring_intensity;

  const maxVal = Math.max(1e-4, ...totalCurve);

  // SVG Chart Dimensions
  const svgWidth = 460;
  const svgHeight = 150;
  const padLeft = 40;
  const padRight = 15;
  const padTop = 15;
  const padBottom = 25;
  const plotW = svgWidth - padLeft - padRight;
  const plotH = svgHeight - padTop - padBottom;

  const numPoints = xCoords.length;

  const getPoints = (arr: number[]) => {
    if (!arr || arr.length === 0) return "";
    return arr
      .map((val, idx) => {
        const x = padLeft + (idx / Math.max(1, numPoints - 1)) * plotW;
        const normY = Math.min(1.0, Math.max(0.0, val / maxVal));
        const y = padTop + plotH - normY * plotH;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");
  };

  const totalPoints = getPoints(totalCurve);
  const directPoints = getPoints(directCurve);
  const lensedPoints = getPoints(lensedCurve);
  const subringPoints = getPoints(subringCurve);

  return (
    <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-4 font-mono text-xs text-slate-200">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800">
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-cyan-400" />
          <span className="font-bold text-sm text-slate-100">
            Higher-Order Photon Rings & Relativistic Lensing
          </span>
        </div>
        <span className="px-2 py-0.5 text-[10px] rounded bg-cyan-950/80 border border-cyan-800 text-cyan-300">
          Gralla–Holz–Wald (2019)
        </span>
      </div>

      {/* Order Decomposition Cards */}
      <div className="grid grid-cols-3 gap-2">
        {/* n = 0 Direct */}
        <div className="p-2.5 rounded-lg bg-slate-950/70 border border-amber-500/30">
          <div className="flex items-center justify-between mb-1">
            <span className="text-[10px] text-amber-400 font-semibold uppercase tracking-wider">
              Direct (n=0)
            </span>
            <div className="w-2 h-2 rounded-full bg-amber-400" />
          </div>
          <div className="text-base font-bold text-amber-200">
            {order_counts[0] ?? 0} <span className="text-[10px] font-normal text-slate-400">px</span>
          </div>
          <div className="text-[10px] text-slate-400 mt-1">
            Peak: {(max_intensities[0] ?? 0).toExponential(2)}
          </div>
        </div>

        {/* n = 1 Lensed */}
        <div className="p-2.5 rounded-lg bg-slate-950/70 border border-cyan-500/30">
          <div className="flex items-center justify-between mb-1">
            <span className="text-[10px] text-cyan-400 font-semibold uppercase tracking-wider">
              Lensed (n=1)
            </span>
            <div className="w-2 h-2 rounded-full bg-cyan-400" />
          </div>
          <div className="text-base font-bold text-cyan-200">
            {order_counts[1] ?? 0} <span className="text-[10px] font-normal text-slate-400">px</span>
          </div>
          <div className="text-[10px] text-slate-400 mt-1">
            Peak: {(max_intensities[1] ?? 0).toExponential(2)}
          </div>
        </div>

        {/* n = 2 Sub-ring */}
        <div className="p-2.5 rounded-lg bg-slate-950/70 border border-fuchsia-500/30">
          <div className="flex items-center justify-between mb-1">
            <span className="text-[10px] text-fuchsia-400 font-semibold uppercase tracking-wider">
              Sub-Ring (n=2)
            </span>
            <div className="w-2 h-2 rounded-full bg-fuchsia-400" />
          </div>
          <div className="text-base font-bold text-fuchsia-200">
            {order_counts[2] ?? 0} <span className="text-[10px] font-normal text-slate-400">px</span>
          </div>
          <div className="text-[10px] text-slate-400 mt-1">
            Peak: {(max_intensities[2] ?? 0).toExponential(2)}
          </div>
        </div>
      </div>

      {/* Lyapunov Demagnification & Shadow Metrics */}
      <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800 space-y-2">
        <div className="flex items-center justify-between text-[11px]">
          <span className="text-slate-400 flex items-center gap-1.5">
            <TrendingUp className="w-3.5 h-3.5 text-sky-400" />
            {isSchwarzschild ? "Lyapunov Demagnification (e⁻ᵖⁱ):" : "Kerr Lyapunov Demagnification (e⁻ᵞ):"}
          </span>
          <span className="text-sky-300 font-bold">
            {isSchwarzschild || !lyapunov_bounds?.min_demagnification
              ? `${isSchwarzschild ? "e⁻ᵖⁱ" : "e⁻ᵞ"} ≈ ${theoretical_lyapunov_ratio.toFixed(4)} (${(theoretical_lyapunov_ratio * 100).toFixed(2)}%)`
              : `${(lyapunov_bounds.min_demagnification * 100).toFixed(2)}%–${(lyapunov_bounds.max_demagnification! * 100).toFixed(2)}% (polar ${(theoretical_lyapunov_ratio * 100).toFixed(2)}%)`}
          </span>
        </div>
        <div className="grid grid-cols-2 gap-2 text-[10px] text-slate-400 pt-1 border-t border-slate-900">
          <div>
            Measured Peak Ratio (I₂/I₁):{" "}
            <span className="text-slate-200 font-bold">
              {measured_peak_lyapunov_ratio > 0 ? measured_peak_lyapunov_ratio.toFixed(4) : "—"}
            </span>
          </div>
          <div>
            {shadow_boundary && !shadow_boundary.is_circular
              ? "Shadow Extent (Δα×Δβ):"
              : "Critical Shadow Radius:"}{" "}
            <span className="text-amber-300 font-bold">
              {shadow_boundary && !shadow_boundary.is_circular
                ? `${shadow_boundary.width_rg.toFixed(2)}×${shadow_boundary.height_rg.toFixed(2)} rg`
                : `${theoretical_shadow_radius_rg.toFixed(2)} rg`}
            </span>
          </div>
        </div>
      </div>

      {/* Cross-Section Intensity Profile (Gralla & Wald Slice) */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold text-slate-300 flex items-center gap-1.5">
            <Activity className="w-3.5 h-3.5 text-orange-400" />
            Cross-Sectional Intensity Profile
          </span>
          <div className="flex rounded border border-slate-800 bg-slate-950 text-[10px] overflow-hidden">
            <button
              onClick={() => setSliceAxis("horizontal")}
              className={`px-2 py-0.5 ${
                sliceAxis === "horizontal"
                  ? "bg-sky-500/20 text-sky-300 font-bold"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              Horizontal (β≈0)
            </button>
            <button
              onClick={() => setSliceAxis("vertical")}
              className={`px-2 py-0.5 ${
                sliceAxis === "vertical"
                  ? "bg-sky-500/20 text-sky-300 font-bold"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              Vertical (α≈0)
            </button>
          </div>
        </div>

        {/* SVG Plot */}
        <div className="bg-slate-950 rounded-lg p-2 border border-slate-800/80">
          <svg viewBox={`0 0 ${svgWidth} ${svgHeight}`} className="w-full h-auto overflow-visible">
            {/* Gridlines */}
            <line
              x1={padLeft}
              y1={padTop}
              x2={padLeft}
              y2={padTop + plotH}
              stroke="#334155"
              strokeWidth="1"
            />
            <line
              x1={padLeft}
              y1={padTop + plotH}
              x2={padLeft + plotW}
              y2={padTop + plotH}
              stroke="#334155"
              strokeWidth="1"
            />

            {/* Sub-ring curve (magenta) */}
            {subringPoints && (
              <polyline
                fill="none"
                stroke="#d946ef"
                strokeWidth="1.5"
                points={subringPoints}
              />
            )}

            {/* Lensed curve (cyan) */}
            {lensedPoints && (
              <polyline
                fill="none"
                stroke="#06b6d4"
                strokeWidth="1.5"
                points={lensedPoints}
              />
            )}

            {/* Direct curve (amber) */}
            {directPoints && (
              <polyline
                fill="none"
                stroke="#f59e0b"
                strokeWidth="1.5"
                strokeDasharray="2,2"
                points={directPoints}
              />
            )}

            {/* Total curve (white) */}
            {totalPoints && (
              <polyline
                fill="none"
                stroke="#f8fafc"
                strokeWidth="2"
                points={totalPoints}
              />
            )}

            {/* Coordinate labels */}
            <text
              x={padLeft}
              y={padTop + plotH + 16}
              fill="#64748b"
              fontSize="9"
              fontFamily="monospace"
            >
              {(xCoords[0] ?? -12).toFixed(1)} rg
            </text>
            <text
              x={padLeft + plotW / 2}
              y={padTop + plotH + 16}
              fill="#64748b"
              fontSize="9"
              textAnchor="middle"
              fontFamily="monospace"
            >
              0 rg
            </text>
            <text
              x={padLeft + plotW}
              y={padTop + plotH + 16}
              fill="#64748b"
              fontSize="9"
              textAnchor="end"
              fontFamily="monospace"
            >
              {(xCoords[xCoords.length - 1] ?? 12).toFixed(1)} rg
            </text>
          </svg>

          {/* Legend */}
          <div className="flex items-center justify-center gap-4 mt-2 text-[10px] text-slate-400">
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-0.5 bg-white inline-block" />
              <span>Total Flux</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-0.5 bg-amber-400 inline-block" />
              <span>Direct (n=0)</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-0.5 bg-cyan-400 inline-block" />
              <span>Lensed (n=1)</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-0.5 bg-fuchsia-400 inline-block" />
              <span>Sub-ring (n=2)</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}


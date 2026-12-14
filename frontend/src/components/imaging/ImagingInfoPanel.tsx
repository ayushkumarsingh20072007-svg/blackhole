"use client";

import React from "react";
import {
  Atom,
  Server,
  Crosshair,
  Info,
  CheckCircle2,
  AlertCircle,
  HelpCircle,
  Activity,
  Layers,
} from "lucide-react";
import { ImagingResult, InspectedPixelData } from "./types";

interface ImagingInfoPanelProps {
  result: ImagingResult | null;
  inspectedPixel: InspectedPixelData | null;
  backendOnline: boolean;
}

export default function ImagingInfoPanel({
  result,
  inspectedPixel,
  backendOnline,
}: ImagingInfoPanelProps) {
  if (!result) return null;

  const aStar = result.a_star;
  const isKerr = Math.abs(aStar) > 0.01;
  const rPlus = 1.0 + Math.sqrt(Math.max(0, 1.0 - aStar * aStar));

  return (
    <div className="bg-slate-950/80 backdrop-blur-xl border border-slate-800/80 rounded-2xl p-4 lg:p-5 text-slate-200 shadow-2xl space-y-4 max-h-[85vh] overflow-y-auto">
      {/* 1. Header & Connectivity */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-800/60">
        <div className="flex items-center gap-2">
          <Atom className="w-4 h-4 text-amber-400" />
          <h2 className="font-mono text-xs uppercase tracking-wider text-slate-300 font-bold">
            Relativistic Telemetry & Physics
          </h2>
        </div>
        <div className="flex items-center gap-1.5 text-[11px] font-mono">
          <Server className={`w-3.5 h-3.5 ${backendOnline ? "text-emerald-400" : "text-amber-400"}`} />
          <span className={backendOnline ? "text-emerald-300" : "text-amber-300"}>
            {backendOnline ? "Python API: Connected" : "Local Engine: Fallback"}
          </span>
        </div>
      </div>

      {/* 2. Spacetime Telemetry Card */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/80 space-y-2">
        <div className="flex items-center justify-between text-xs font-mono font-semibold text-slate-300 pb-1 border-b border-slate-800/50">
          <span>Spacetime Invariants</span>
          <span className="text-[10px] text-sky-400">
            {isKerr ? `Kerr (a* = ${aStar.toFixed(3)})` : "Schwarzschild (a* = 0)"}
          </span>
        </div>
        <div className="grid grid-cols-2 gap-2 text-xs font-mono">
          <div>
            <span className="text-slate-400 block text-[11px]">Outer Horizon r₊</span>
            <span className="text-slate-100 font-bold">{rPlus.toFixed(3)} rg</span>
          </div>
          <div>
            <span className="text-slate-400 block text-[11px]">ISCO Radius r_in</span>
            <span className="text-emerald-300 font-bold">
              {result.disk_inner_radius_rg ? `${result.disk_inner_radius_rg.toFixed(3)} rg` : "Auto"}
            </span>
          </div>
          <div>
            <span className="text-slate-400 block text-[11px]">Observer Inclination</span>
            <span className="text-purple-300 font-bold">{result.inclination_deg.toFixed(1)}°</span>
          </div>
          <div>
            <span className="text-slate-400 block text-[11px]">Render Execution</span>
            <span className="text-amber-300 font-bold">
              {result.render_time_seconds.toFixed(2)}s ({result.nx}×{result.ny})
            </span>
          </div>
        </div>
      </div>

      {/* 3. Global Image Statistics */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/80 space-y-2">
        <div className="flex items-center justify-between text-xs font-mono font-semibold text-slate-300 pb-1 border-b border-slate-800/50">
          <span className="flex items-center gap-1.5">
            <Activity className="w-3.5 h-3.5 text-cyan-400" />
            <span>Image Domain Statistics</span>
          </span>
          <span className="text-[10px] text-slate-400">Ray Census</span>
        </div>
        <div className="grid grid-cols-2 gap-2 text-xs font-mono">
          <div>
            <span className="text-slate-400 block text-[11px]">Shadow Fraction</span>
            <span className="text-rose-400 font-bold">
              {(result.shadow_pixel_fraction * 100).toFixed(1)}%
            </span>
          </div>
          <div>
            <span className="text-slate-400 block text-[11px]">Disk Intersection</span>
            <span className="text-emerald-400 font-bold">
              {(result.disk_pixel_fraction * 100).toFixed(1)}%
            </span>
          </div>
          <div>
            <span className="text-slate-400 block text-[11px]">Max Blueshift (g_max)</span>
            <span className="text-cyan-300 font-bold">
              {result.max_frequency_shift !== null ? result.max_frequency_shift.toFixed(3) : "—"}
            </span>
          </div>
          <div>
            <span className="text-slate-400 block text-[11px]">Max Redshift (g_min)</span>
            <span className="text-amber-300 font-bold">
              {result.min_frequency_shift !== null ? result.min_frequency_shift.toFixed(3) : "—"}
            </span>
          </div>
        </div>
      </div>

      {/* 4. Single-Pixel Geodesic Inspector */}
      <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800/80 space-y-2.5">
        <div className="flex items-center justify-between text-xs font-mono font-semibold text-slate-300 pb-1 border-b border-slate-800/50">
          <span className="flex items-center gap-1.5">
            <Crosshair className="w-3.5 h-3.5 text-sky-400" />
            <span>Geodesic Pixel Probe</span>
          </span>
          <span className="text-[10px] text-slate-400">Hover / Click Canvas</span>
        </div>

        {inspectedPixel ? (
          <div className="space-y-2 text-xs font-mono">
            <div className="flex justify-between items-center bg-slate-950/70 p-1.5 rounded-lg border border-slate-800/60">
              <span className="text-slate-400">Screen Coordinates (α, β)</span>
              <span className="text-sky-300 font-bold">
                ({inspectedPixel.alpha_rg.toFixed(2)}, {inspectedPixel.beta_rg.toFixed(2)}) rg
              </span>
            </div>

            <div className="flex justify-between items-center bg-slate-950/70 p-1.5 rounded-lg border border-slate-800/60">
              <span className="text-slate-400">Geodesic Fate</span>
              <span
                className={`font-bold px-1.5 py-0.5 rounded text-[10px] ${
                  inspectedPixel.status === "CAPTURED_BY_HOLE"
                    ? "bg-rose-500/20 text-rose-300 border border-rose-500/40"
                    : inspectedPixel.status === "DISK_INTERSECTION"
                    ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                    : "bg-slate-800 text-slate-300 border border-slate-700"
                }`}
              >
                {inspectedPixel.status}
              </span>
            </div>

            {inspectedPixel.status === "DISK_INTERSECTION" && (
              <div className="grid grid-cols-2 gap-1.5 pt-1">
                <div className="bg-slate-950/70 p-2 rounded-lg border border-slate-800/60">
                  <span className="text-slate-400 block text-[10px]">Frequency Shift g</span>
                  <span
                    className={`font-bold text-sm ${
                      (inspectedPixel.frequency_shift_g ?? 1) > 1
                        ? "text-cyan-300"
                        : "text-amber-300"
                    }`}
                  >
                    {inspectedPixel.frequency_shift_g?.toFixed(3) ?? "—"}
                  </span>
                  <span className="text-[10px] text-slate-500 block">
                    {(inspectedPixel.frequency_shift_g ?? 1) > 1 ? "Doppler blueshift" : "Redshift dominant"}
                  </span>
                </div>

                <div className="bg-slate-950/70 p-2 rounded-lg border border-slate-800/60">
                  <span className="text-slate-400 block text-[10px]">Emission Radius</span>
                  <span className="text-emerald-300 font-bold text-sm">
                    {inspectedPixel.disk_radius_rg?.toFixed(2) ?? "—"} rg
                  </span>
                  <span className="text-[10px] text-slate-500 block">Accretion disk plane</span>
                </div>

                <div className="bg-slate-950/70 p-2 rounded-lg border border-slate-800/60">
                  <span className="text-slate-400 block text-[10px]">Observed Radiance</span>
                  <span className="text-amber-200 font-bold text-sm">
                    {inspectedPixel.observed_intensity.toFixed(4)}
                  </span>
                  <span className="text-[10px] text-slate-500 block">I_obs = g⁴ (F_emit/π)</span>
                </div>

                <div className="bg-slate-950/70 p-2 rounded-lg border border-slate-800/60">
                  <span className="text-slate-400 block text-[10px]">Beaming Factor g⁴</span>
                  <span className="text-purple-300 font-bold text-sm">
                    {inspectedPixel.frequency_shift_g
                      ? Math.pow(inspectedPixel.frequency_shift_g, 4).toFixed(3)
                      : "—"}
                  </span>
                  <span className="text-[10px] text-slate-500 block">Relativistic boost</span>
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="p-3 text-center text-slate-500 text-xs font-mono bg-slate-950/40 rounded-lg border border-dashed border-slate-800">
            Hover over any pixel on the image to inspect its relativistic frequency shift, emission radius, and geodesic parameters.
          </div>
        )}
      </div>

      {/* 5. Mathematical Formulations */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/80 space-y-2 text-xs font-mono">
        <div className="flex items-center gap-1.5 font-semibold text-slate-300 pb-1 border-b border-slate-800/50">
          <Layers className="w-3.5 h-3.5 text-amber-400" />
          <span>General Relativistic Formulations</span>
        </div>
        <div className="space-y-1.5 text-slate-400 text-[11px] leading-relaxed">
          <p>
            <strong className="text-slate-300">Invariant Frequency Shift & Decomposition:</strong>
            <br />
            <code className="text-sky-300">g = ν_obs / ν_emit = (uᵗ_obs / uᵗ_emit) · [1 / (1 - Ω · ξ̄)]</code>
            <br />
            <span className="text-[10px] text-slate-500">
              Where uᵗ_obs / uᵗ_emit is the coordinate time-dilation ratio (gravitational depth + orbital velocity), and 1/(1 - Ω·ξ̄) is the azimuthal Doppler factor.
            </span>
          </p>
          <p>
            <strong className="text-slate-300">Relativistic Beaming (Lambertian Disk + Liouville Theorem):</strong>
            <br />
            <code className="text-emerald-300">I_emit = F_emit / π | I_obs = g⁴ · I_emit (bolometric) | I_ν(ν_obs) = g³ · I_ν,emit(ν_obs/g)</code>
          </p>
          <p>
            <strong className="text-slate-300">Circular Orbit Velocity in Kerr Metric:</strong>
            <br />
            <code className="text-purple-300">Ω = 1 / (r^(3/2) + a*)</code>
          </p>
        </div>
      </div>

      {/* 6. Scientific Disclosure */}
      <div className="p-2.5 rounded-xl bg-sky-950/20 border border-sky-800/40 flex items-start gap-2 text-[11px] font-mono text-sky-300/90 leading-tight">
        <Info className="w-4 h-4 text-sky-400 shrink-0 mt-0.5" />
        <div>
          <strong>Scientific Disclosure:</strong> Numerical relativistic ray tracing in the Kerr spacetime solution of General Relativity. This is an exact theoretical numerical ray tracer through curved Kerr geometry; it does not solve full GRMHD equations or represent astronomical telescope observations (such as EHT interferometry).
        </div>
      </div>
    </div>
  );
}


"use client";

import React, { useState, useMemo } from "react";
import { computeProperties, calculateMetricComponents, C } from "@/lib/physics";
import {
  Grid3X3,
  Sliders,
  Scale,
  Activity,
  Info,
  ShieldCheck,
  Compass,
} from "lucide-react";

export default function SpacetimeGeometryPage() {
  const [massSolar, setMassSolar] = useState<number>(10.0);
  const [radiusMultiple, setRadiusMultiple] = useState<number>(2.0);
  const [thetaDeg, setThetaDeg] = useState<number>(90.0); // Equatorial by default

  // Differential displacement inputs for ds^2
  const [dtSeconds, setDtSeconds] = useState<number>(0.000001); // 1 microsecond
  const [drMeters, setDrMeters] = useState<number>(0.0);
  const [dThetaRad, setDThetaRad] = useState<number>(0.0);
  const [dPhiRad, setDPhiRad] = useState<number>(0.0);

  const bhData = useMemo(() => computeProperties(massSolar, "M_sun"), [massSolar]);

  const thetaRad = (thetaDeg * Math.PI) / 180.0;
  const currentRadiusM = radiusMultiple * bhData.schwarzschild_radius_m;

  const metric = useMemo(() => {
    return calculateMetricComponents(bhData.mass_kg, currentRadiusM, thetaRad);
  }, [bhData.mass_kg, currentRadiusM, thetaRad]);

  // Compute spacetime interval ds^2
  const intervalDs2 = useMemo(() => {
    if (!metric.is_exterior) return 0;
    const term_t = metric.g_tt * (dtSeconds * dtSeconds);
    const term_r = metric.g_rr * (drMeters * drMeters);
    const term_th = metric.g_theta_theta * (dThetaRad * dThetaRad);
    const term_ph = metric.g_phi_phi * (dPhiRad * dPhiRad);
    return term_t + term_r + term_th + term_ph;
  }, [metric, dtSeconds, drMeters, dThetaRad, dPhiRad]);

  const intervalClassification = useMemo(() => {
    if (Math.abs(intervalDs2) < 1e-12) {
      return { type: "NULL (Light-like)", color: "text-amber-400", desc: "Followed by photons / massless particles (ds² = 0)" };
    } else if (intervalDs2 < 0) {
      return { type: "TIMELIKE", color: "text-sky-400", desc: "Physical trajectory of massive particles (observers, probes) with ds² < 0" };
    } else {
      return { type: "SPACELIKE", color: "text-rose-400", desc: "Causally disconnected displacement requiring faster-than-light speed (ds² > 0)" };
    }
  }, [intervalDs2]);

  return (
    <main className="flex-1 px-4 sm:px-6 lg:px-10 py-8 max-w-7xl mx-auto w-full space-y-10">
      {/* Header */}
      <header className="pb-6 border-b border-slate-800/80">
        <div className="flex items-center gap-3">
          <span className="p-2.5 rounded-xl bg-sky-500/10 border border-sky-500/30 text-sky-400">
            <Grid3X3 className="w-6 h-6" />
          </span>
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-100">
              Spacetime Geometry & Schwarzschild Metric
            </h1>
            <p className="text-xs sm:text-sm text-slate-400 font-mono mt-0.5">
              Phase 1 • Day 4: 4×4 Pseudo-Riemannian Metric Tensor g_μν & Invariant Line Element ds²
            </p>
          </div>
        </div>
      </header>

      {/* Metric Mathematical Formula Panel */}
      <div className="glass-panel rounded-2xl p-6 border-sky-500/20">
        <div className="space-y-3">
          <div className="text-xs font-mono uppercase text-sky-400 font-semibold tracking-wider">
            Schwarzschild Line Element (MTW Mostly-Plus Signature -, +, +, +)
          </div>
          <div className="p-4 rounded-xl bg-slate-950 border border-sky-500/30 font-mono text-center text-sm sm:text-base text-sky-300 overflow-x-auto">
            ds² = -(1 - r_s / r) c² dt² + (1 - r_s / r)⁻¹ dr² + r² dθ² + r² sin²(θ) dφ²
          </div>
          <div className="text-xs text-slate-400 flex flex-wrap gap-4 pt-1 font-mono">
            <span>x⁰ = t [s]</span>
            <span>x¹ = r [m]</span>
            <span>x² = θ ∈ [0, π] [rad]</span>
            <span>x³ = φ ∈ [0, 2π) [rad]</span>
          </div>
        </div>
      </div>

      {/* Controls & Matrix Display */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Coordinate Position Sliders */}
        <div className="lg:col-span-5 glass-panel rounded-2xl p-6 space-y-6 border-slate-800">
          <h2 className="text-base font-bold text-sky-400 flex items-center gap-2">
            <Compass className="w-4 h-4" /> Spacetime Coordinates
          </h2>

          <div>
            <div className="flex justify-between items-center text-xs mb-2">
              <span className="text-slate-300 font-medium">Radial Coordinate (r / r_s):</span>
              <span className="font-mono text-sky-400 font-bold">{radiusMultiple.toFixed(3)} r_s</span>
            </div>
            <input
              type="range"
              min="1.002"
              max="20.0"
              step="0.01"
              value={radiusMultiple}
              onChange={(e) => setRadiusMultiple(parseFloat(e.target.value))}
              className="w-full accent-sky-500 bg-slate-800 rounded-lg h-2 cursor-pointer"
            />
            <div className="flex justify-between text-[10px] text-slate-500 mt-1 font-mono">
              <span>1.002 r_s (Singularity Edge)</span>
              <span>10.0 r_s</span>
              <span>20.0 r_s</span>
            </div>
          </div>

          <div>
            <div className="flex justify-between items-center text-xs mb-2">
              <span className="text-slate-300 font-medium">Polar Colatitude (θ):</span>
              <span className="font-mono text-cyan-400 font-bold">{thetaDeg.toFixed(1)}° ({thetaRad.toFixed(3)} rad)</span>
            </div>
            <input
              type="range"
              min="0.1"
              max="179.9"
              step="0.5"
              value={thetaDeg}
              onChange={(e) => setThetaDeg(parseFloat(e.target.value))}
              className="w-full accent-cyan-500 bg-slate-800 rounded-lg h-2 cursor-pointer"
            />
            <div className="flex justify-between text-[10px] text-slate-500 mt-1 font-mono">
              <span>0° (North Pole)</span>
              <span>90° (Equator)</span>
              <span>180° (South Pole)</span>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 text-xs font-mono space-y-1.5">
            <div className="text-slate-400">Radial Coordinate (r):</div>
            <div className="text-slate-100 font-bold text-sm">
              {(currentRadiusM / 1000).toLocaleString(undefined, { maximumFractionDigits: 3 })} km
            </div>
            <div className="text-slate-400 pt-1">Event Horizon Radius (r_s):</div>
            <div className="text-orange-400 font-bold">
              {bhData.schwarzschild_radius_km.toFixed(3)} km
            </div>
          </div>
        </div>

        {/* Right: 4x4 Metric Tensor Component Matrix */}
        <div className="lg:col-span-7 glass-panel rounded-2xl p-6 space-y-6 border-slate-800">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-sky-400 flex items-center gap-2">
              <Grid3X3 className="w-4 h-4" /> 4×4 Diagonal Metric Tensor g_μν
            </h2>
            <span className="text-[10px] font-mono text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
              Exterior Domain ($r &gt; r_s$)
            </span>
          </div>

          <div className="overflow-x-auto">
            <div className="min-w-[420px] p-4 rounded-xl bg-slate-950 border border-slate-800 font-mono text-xs">
              <div className="grid grid-cols-4 gap-3 text-center">
                {/* Row 0: t */}
                <div className="p-3 rounded-lg bg-sky-950/40 border border-sky-500/30 text-sky-300 font-bold">
                  <div className="text-[9px] text-slate-400">g_00 (g_tt) [m² s⁻²]</div>
                  <div className="text-sm mt-1">{metric.g_tt.toExponential(4)}</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-slate-500">
                  <div className="text-[9px]">g_01</div>
                  <div className="text-sm mt-1">0.0000</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-slate-500">
                  <div className="text-[9px]">g_02</div>
                  <div className="text-sm mt-1">0.0000</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-slate-500">
                  <div className="text-[9px]">g_03</div>
                  <div className="text-sm mt-1">0.0000</div>
                </div>

                {/* Row 1: r */}
                <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-slate-500">
                  <div className="text-[9px]">g_10</div>
                  <div className="text-sm mt-1">0.0000</div>
                </div>
                <div className="p-3 rounded-lg bg-sky-950/40 border border-sky-500/30 text-sky-300 font-bold">
                  <div className="text-[9px] text-slate-400">g_11 (g_rr) [dimless]</div>
                  <div className="text-sm mt-1">{metric.g_rr.toFixed(6)}</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-slate-500">
                  <div className="text-[9px]">g_12</div>
                  <div className="text-sm mt-1">0.0000</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-slate-500">
                  <div className="text-[9px]">g_13</div>
                  <div className="text-sm mt-1">0.0000</div>
                </div>

                {/* Row 2: theta */}
                <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-slate-500">
                  <div className="text-[9px]">g_20</div>
                  <div className="text-sm mt-1">0.0000</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-slate-500">
                  <div className="text-[9px]">g_21</div>
                  <div className="text-sm mt-1">0.0000</div>
                </div>
                <div className="p-3 rounded-lg bg-sky-950/40 border border-sky-500/30 text-sky-300 font-bold">
                  <div className="text-[9px] text-slate-400">g_22 (g_θθ) [m² rad⁻²]</div>
                  <div className="text-sm mt-1">{metric.g_theta_theta.toExponential(4)}</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-slate-500">
                  <div className="text-[9px]">g_23</div>
                  <div className="text-sm mt-1">0.0000</div>
                </div>

                {/* Row 3: phi */}
                <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-slate-500">
                  <div className="text-[9px]">g_30</div>
                  <div className="text-sm mt-1">0.0000</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-slate-500">
                  <div className="text-[9px]">g_31</div>
                  <div className="text-sm mt-1">0.0000</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-slate-500">
                  <div className="text-[9px]">g_32</div>
                  <div className="text-sm mt-1">0.0000</div>
                </div>
                <div className="p-3 rounded-lg bg-sky-950/40 border border-sky-500/30 text-sky-300 font-bold">
                  <div className="text-[9px] text-slate-400">g_33 (g_φφ) [m² rad⁻²]</div>
                  <div className="text-sm mt-1">{metric.g_phi_phi.toExponential(4)}</div>
                </div>
              </div>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 text-xs text-slate-300 space-y-2">
            <div className="font-semibold text-slate-100">Geometric Properties:</div>
            <ul className="list-disc list-inside space-y-1 text-slate-400">
              <li>Orthogonal basis: all off-diagonal metric components g_μν = 0 (μ ≠ ν).</li>
              <li>At the event horizon r → r_s: g_tt → 0 and g_rr → ∞ (coordinate singularity).</li>
              <li>At spatial infinity r → ∞: g_tt → -c², g_rr → 1 (recovering flat Minkowski spacetime).</li>
            </ul>
          </div>
        </div>
      </div>

      {/* Spacetime Interval Calculator */}
      <section className="glass-panel rounded-2xl p-6 border-slate-800 space-y-6">
        <div className="flex items-center gap-2">
          <Activity className="w-5 h-5 text-emerald-400" />
          <h2 className="text-base font-bold text-slate-100">
            Spacetime Interval Evaluator ($ds^2$)
          </h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
            <label className="block text-[11px] uppercase tracking-wider text-slate-400 font-mono mb-1">
              dt Displacement (Seconds):
            </label>
            <input
              type="number"
              step="any"
              value={dtSeconds}
              onChange={(e) => setDtSeconds(parseFloat(e.target.value) || 0)}
              className="w-full px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono text-xs"
            />
          </div>

          <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
            <label className="block text-[11px] uppercase tracking-wider text-slate-400 font-mono mb-1">
              dr Radial (Meters):
            </label>
            <input
              type="number"
              step="any"
              value={drMeters}
              onChange={(e) => setDrMeters(parseFloat(e.target.value) || 0)}
              className="w-full px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono text-xs"
            />
          </div>

          <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
            <label className="block text-[11px] uppercase tracking-wider text-slate-400 font-mono mb-1">
              dθ Polar (Radians):
            </label>
            <input
              type="number"
              step="any"
              value={dThetaRad}
              onChange={(e) => setDThetaRad(parseFloat(e.target.value) || 0)}
              className="w-full px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono text-xs"
            />
          </div>

          <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
            <label className="block text-[11px] uppercase tracking-wider text-slate-400 font-mono mb-1">
              dφ Azimuthal (Radians):
            </label>
            <input
              type="number"
              step="any"
              value={dPhiRad}
              onChange={(e) => setDPhiRad(parseFloat(e.target.value) || 0)}
              className="w-full px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono text-xs"
            />
          </div>
        </div>

        <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="text-xs text-slate-400 font-mono">Calculated Spacetime Interval (ds²):</div>
            <div className="text-xl sm:text-2xl font-bold font-mono text-slate-100 mt-0.5">
              {intervalDs2.toExponential(6)} <span className="text-xs text-slate-400 font-sans">m²</span>
            </div>
          </div>

          <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800 text-right sm:max-w-md">
            <div className={`text-sm font-bold font-mono ${intervalClassification.color}`}>
              {intervalClassification.type}
            </div>
            <div className="text-[11px] text-slate-400 mt-0.5">
              {intervalClassification.desc}
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}

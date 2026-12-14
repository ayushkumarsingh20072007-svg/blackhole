"use client";

import React, { useState, useMemo } from "react";
import { computeProperties, calculateCriticalImpactParameter } from "@/lib/physics";
import {
  Orbit,
  Sliders,
  Scale,
  ShieldCheck,
  Zap,
  Info,
  Compass,
} from "lucide-react";

export default function PhotonOrbitLabPage() {
  const [massSolar, setMassSolar] = useState<number>(10.0);
  const [impactMultiple, setImpactMultiple] = useState<number>(3.0); // b / r_s

  const bhData = useMemo(() => computeProperties(massSolar, "M_sun"), [massSolar]);

  const rs_m = bhData.schwarzschild_radius_m;
  const b_crit_rs = (3.0 * Math.sqrt(3.0)) / 2.0; // ~ 2.598076
  const b_crit_m = calculateCriticalImpactParameter(bhData.mass_kg);
  const b_m = impactMultiple * rs_m;

  // Energy level 1/b^2 vs U_max = 1/b_crit^2
  const energyLevel = 1.0 / (b_m * b_m);
  const u_max = 1.0 / (b_crit_m * b_crit_m);

  // Classification
  const classification = useMemo(() => {
    const diff = impactMultiple - b_crit_rs;
    if (Math.abs(diff) < 0.03) {
      return {
        type: "CRITICAL TRAJECTORY",
        color: "text-purple-400 bg-purple-500/10 border-purple-500/30",
        desc: "Photon asymptotically spirals toward the unstable circular orbit at the photon sphere r = 1.5 r_s.",
      };
    } else if (impactMultiple < b_crit_rs) {
      return {
        type: "CAPTURED (PLUNGING)",
        color: "text-rose-400 bg-rose-500/10 border-rose-500/30",
        desc: "Photon surmounts the centrifugal barrier (1/b² > U_max) and plunges irreversibly into the event horizon.",
      };
    } else {
      return {
        type: "SCATTERED (DEFLECTED)",
        color: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30",
        desc: "Photon encounters centrifugal barrier (1/b² < U_max), reaches a periapsis turning point, and escapes to infinity.",
      };
    }
  }, [impactMultiple, b_crit_rs]);

  // Generate SVG curve points for U(r)
  const curvePoints = useMemo(() => {
    const pts: { r_rs: number; u_norm: number }[] = [];
    const min_r = 1.08;
    const max_r = 6.0;
    const steps = 100;
    const dr = (max_r - min_r) / steps;

    for (let i = 0; i <= steps; i++) {
      const r_rs = min_r + i * dr;
      // Dimensionless potential: U * rs^2 = (1 - 1/r_rs) / r_rs^2
      const u_dimless = (1.0 - 1.0 / r_rs) / (r_rs * r_rs);
      // Normalized so peak at r_rs = 1.5 is exactly 1.0
      // u_dimless at 1.5 is (1 - 2/3) / 2.25 = (1/3) / (9/4) = 4/27 ≈ 0.148148
      const u_norm = u_dimless / (4.0 / 27.0);
      pts.push({ r_rs, u_norm });
    }
    return pts;
  }, []);

  // SVG coordinate transformation
  const svgWidth = 600;
  const svgHeight = 260;
  const padLeft = 50;
  const padRight = 30;
  const padTop = 30;
  const padBottom = 40;

  const toSvgX = (r_rs: number) => {
    return padLeft + ((r_rs - 1.0) / (6.0 - 1.0)) * (svgWidth - padLeft - padRight);
  };
  const toSvgY = (u_norm: number) => {
    return (svgHeight - padBottom) - Math.min(1.2, Math.max(0, u_norm)) * (svgHeight - padTop - padBottom);
  };

  const pathD = curvePoints.reduce((acc, pt, idx) => {
    const x = toSvgX(pt.r_rs);
    const y = toSvgY(pt.u_norm);
    return idx === 0 ? `M ${x} ${y}` : `${acc} L ${x} ${y}`;
  }, "");

  // Energy line
  const normalizedEnergy = Math.pow(b_crit_rs / impactMultiple, 2);
  const energyY = toSvgY(normalizedEnergy);

  return (
    <main className="flex-1 px-4 sm:px-6 lg:px-10 py-8 max-w-7xl mx-auto w-full space-y-10">
      {/* Header */}
      <header className="pb-6 border-b border-slate-800/80">
        <div className="flex items-center gap-3">
          <span className="p-2.5 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-400">
            <Orbit className="w-6 h-6" />
          </span>
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-100">
              Photon Orbit Lab
            </h1>
            <p className="text-xs sm:text-sm text-slate-400 font-mono mt-0.5">
              Phase 1 • Day 5: Photon Sphere (r_ph = 1.5 r_s), Critical Impact Parameter (b_crit), & Effective Potential U(r)
            </p>
          </div>
        </div>
      </header>

      {/* Analytical Foundation Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="glass-panel rounded-xl p-5 border-l-4 border-l-cyan-400">
          <div className="text-[11px] font-mono uppercase text-slate-400">Photon Sphere Radius (r_ph)</div>
          <div className="text-2xl font-bold font-mono text-cyan-400 mt-1">
            {bhData.photon_sphere_radius_km.toFixed(3)} <span className="text-xs text-slate-400 font-sans">km</span>
          </div>
          <div className="text-xs text-slate-400 mt-1.5 font-mono">
            r_ph = 1.5 · r_s = 3GM / c²
          </div>
        </div>

        <div className="glass-panel rounded-xl p-5 border-l-4 border-l-purple-400">
          <div className="text-[11px] font-mono uppercase text-slate-400">Critical Impact Parameter (b_crit)</div>
          <div className="text-2xl font-bold font-mono text-purple-400 mt-1">
            {bhData.critical_impact_parameter_km.toFixed(3)} <span className="text-xs text-slate-400 font-sans">km</span>
          </div>
          <div className="text-xs text-slate-400 mt-1.5 font-mono">
            b_c = (3√3 / 2) · r_s ≈ 2.598 r_s
          </div>
        </div>

        <div className="glass-panel rounded-xl p-5 border-l-4 border-l-emerald-400">
          <div className="text-[11px] font-mono uppercase text-slate-400">Peak Effective Potential (U_max)</div>
          <div className="text-2xl font-bold font-mono text-emerald-400 mt-1">
            {u_max.toExponential(4)} <span className="text-xs text-slate-400 font-sans">m⁻²</span>
          </div>
          <div className="text-xs text-slate-400 mt-1.5 font-mono">
            U_max = 4 / (27 r_s²) = 1 / b_c²
          </div>
        </div>
      </div>

      {/* Effective Potential Curve Visualizer & Controls */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Impact Parameter Slider */}
        <div className="lg:col-span-5 glass-panel rounded-2xl p-6 space-y-6 border-slate-800">
          <h2 className="text-base font-bold text-cyan-400 flex items-center gap-2">
            <Sliders className="w-4 h-4" /> Trajectory Parameters
          </h2>

          <div>
            <div className="flex justify-between items-center text-xs mb-2">
              <span className="text-slate-300 font-medium">Impact Parameter (b / r_s):</span>
              <span className="font-mono text-cyan-400 font-bold">{impactMultiple.toFixed(3)} r_s</span>
            </div>
            <input
              type="range"
              min="1.0"
              max="5.0"
              step="0.01"
              value={impactMultiple}
              onChange={(e) => setImpactMultiple(parseFloat(e.target.value))}
              className="w-full accent-cyan-500 bg-slate-800 rounded-lg h-2 cursor-pointer"
            />
            <div className="flex justify-between text-[10px] text-slate-500 mt-1 font-mono">
              <span>1.0 r_s (Direct Capture)</span>
              <span className="text-purple-400 font-bold">2.598 r_s (b_crit)</span>
              <span>5.0 r_s (Scattered)</span>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 text-xs font-mono space-y-1.5">
            <div className="text-slate-400">Asymptotic Impact Parameter (b):</div>
            <div className="text-slate-100 font-bold text-sm">
              {(b_m / 1000).toLocaleString(undefined, { maximumFractionDigits: 2 })} km
            </div>
            <div className="text-slate-400 pt-1">Threshold Offset:</div>
            <div className={`font-bold ${impactMultiple >= b_crit_rs ? "text-emerald-400" : "text-rose-400"}`}>
              {impactMultiple >= b_crit_rs ? "+" : ""}{((impactMultiple - b_crit_rs) * rs_m / 1000).toFixed(2)} km vs b_crit
            </div>
          </div>

          {/* Classification Banner */}
          <div className={`p-4 rounded-xl border ${classification.color} space-y-1.5`}>
            <div className="text-xs font-mono font-bold tracking-wider uppercase">
              {classification.type}
            </div>
            <p className="text-xs text-slate-300 leading-relaxed font-sans">
              {classification.desc}
            </p>
          </div>
        </div>

        {/* Right: SVG Effective Potential Graph */}
        <div className="lg:col-span-7 glass-panel rounded-2xl p-6 space-y-4 border-slate-800">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-200">
              Null Geodesic Effective Potential Curve $U(r)$
            </h2>
            <span className="text-[10px] font-mono text-cyan-400 bg-cyan-500/10 px-2 py-0.5 rounded border border-cyan-500/20">
              U(r) = (1 - r_s / r) / r²
            </span>
          </div>

          <div className="rounded-xl bg-slate-950 p-4 border border-slate-800 overflow-x-auto">
            <svg
              viewBox={`0 0 ${svgWidth} ${svgHeight}`}
              className="w-full h-auto min-w-[500px]"
            >
              {/* Grid Lines */}
              <line x1={padLeft} y1={toSvgY(0)} x2={svgWidth - padRight} y2={toSvgY(0)} stroke="#334155" strokeWidth="1" />
              <line x1={toSvgX(1.0)} y1={padTop} x2={toSvgX(1.0)} y2={svgHeight - padBottom} stroke="#ef4444" strokeWidth="1.5" strokeDasharray="3 3" />
              <line x1={toSvgX(1.5)} y1={padTop} x2={toSvgX(1.5)} y2={svgHeight - padBottom} stroke="#38bdf8" strokeWidth="1.5" strokeDasharray="4 4" />

              {/* Event Horizon & Photon Sphere Labels */}
              <text x={toSvgX(1.0)} y={padTop - 8} fill="#ef4444" fontSize="10" textAnchor="middle" fontFamily="monospace">Horizon r = 1.0 r_s</text>
              <text x={toSvgX(1.5)} y={padTop - 8} fill="#38bdf8" fontSize="10" textAnchor="middle" fontFamily="monospace">r_ph = 1.5 r_s</text>

              {/* Effective Potential Curve */}
              <path d={pathD} fill="none" stroke="#38bdf8" strokeWidth="2.5" />

              {/* Peak marker */}
              <circle cx={toSvgX(1.5)} cy={toSvgY(1.0)} r="5" fill="#f59e0b" stroke="#000" strokeWidth="1.5" />
              <text x={toSvgX(1.5) + 8} y={toSvgY(1.0) - 6} fill="#f59e0b" fontSize="10" fontFamily="monospace">U_max</text>

              {/* Energy Line 1/b^2 */}
              {normalizedEnergy <= 1.25 && (
                <>
                  <line
                    x1={padLeft}
                    y1={energyY}
                    x2={svgWidth - padRight}
                    y2={energyY}
                    stroke="#a855f7"
                    strokeWidth="2"
                    strokeDasharray="5 3"
                  />
                  <text x={svgWidth - padRight - 6} y={energyY - 6} fill="#a855f7" fontSize="10" textAnchor="end" fontFamily="monospace">
                    Energy Level: 1/b² ({normalizedEnergy.toFixed(2)} U_max)
                  </text>
                </>
              )}

              {/* X Axis Labels */}
              {[1, 2, 3, 4, 5, 6].map((tickR) => (
                <text
                  key={tickR}
                  x={toSvgX(tickR)}
                  y={svgHeight - padBottom + 16}
                  fill="#94a3b8"
                  fontSize="10"
                  textAnchor="middle"
                  fontFamily="monospace"
                >
                  {tickR} r_s
                </text>
              ))}
            </svg>
          </div>

          <div className="text-xs text-slate-400 space-y-1 leading-relaxed">
            <p>
              In General Relativity, the radial motion of photons is governed by (1/L²)(dr/dλ)² + U(r) = 1/b².
            </p>
            <p>
              When 1/b² &lt; U_max (b &gt; b_crit), the photon hits a turning point where dr/dλ = 0 and bounces back to infinity (scattering). When 1/b² &gt; U_max (b &lt; b_crit), the energy surmounts the potential barrier and the light ray plunges across r_s into the singularity.
            </p>
          </div>
        </div>
      </div>
    </main>
  );
}

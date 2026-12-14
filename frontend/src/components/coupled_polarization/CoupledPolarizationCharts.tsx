"use client";

import React, { useMemo } from "react";
import type { Day21RayPayload, Day21SweepResponse } from "./types";

interface Props {
  primaryRay: Day21RayPayload | null;
  weakRay: Day21RayPayload | null;
  sweep: Day21SweepResponse | null;
}

function buildPolyline(xs: number[], ys: number[], xMin: number, xMax: number, yMin: number, yMax: number, w: number, h: number, pad = 28): string {
  if (xs.length === 0 || xs.length !== ys.length) return "";
  const xSpan = Math.max(1e-12, xMax - xMin);
  const ySpan = Math.max(1e-12, yMax - yMin);
  return xs
    .map((x, i) => {
      const px = pad + ((x - xMin) / xSpan) * (w - 2 * pad);
      const py = h - pad - ((ys[i] - yMin) / ySpan) * (h - 2 * pad);
      return `${px.toFixed(1)},${py.toFixed(1)}`;
    })
    .join(" ");
}

export default function CoupledPolarizationCharts({ primaryRay, weakRay, sweep }: Props) {
  const { qLine, uLine, vLine, weakULine, wLine, adLine, sweepLine, maxPathKm, sweepLabels } = useMemo(() => {
    const w = 440;
    const h = 190;
    if (!primaryRay || primaryRay.samples.eikonal_path_m.length < 2) {
      return {
        qLine: "",
        uLine: "",
        vLine: "",
        weakULine: "",
        wLine: "",
        adLine: "",
        sweepLine: "",
        maxPathKm: 0,
        sweepLabels: { left: "—", right: "—", yMax: 0 },
      };
    }

    const s = primaryRay.samples;
    const xKm = s.eikonal_path_m.map((v) => v / 1000.0);
    const xMax = Math.max(1e-6, xKm[xKm.length - 1]);
    const si = Math.max(1e-12, primaryRay.initial_stokes.i);
    const qs = s.stokes_q.map((v) => v / si);
    const us = s.stokes_u.map((v) => v / si);
    const vs = s.stokes_v.map((v) => v / si);

    let wU = "";
    if (weakRay && weakRay.samples.eikonal_path_m.length >= 2) {
      const ws = weakRay.samples;
      const wxKm = ws.eikonal_path_m.map((v) => v / 1000.0);
      const wMax = Math.max(xMax, wxKm[wxKm.length - 1]);
      wU = buildPolyline(wxKm, ws.stokes_u.map((v) => v / si), 0, wMax, -1.05, 1.05, w, h);
    }

    const logAd = s.adiabatic_parameter.map((v) => (v !== null && v > 0 ? Math.max(-3, Math.min(4, Math.log10(v))) : 4));

    let swLine = "";
    let sLabels = { left: "—", right: "—", yMax: 0 };
    if (sweep && sweep.points.length >= 2) {
      const sxs = sweep.points.map((_, idx) => idx);
      const rms = sweep.points.map((p) => Math.abs(p.integrated_faraday_rotation_rad));
      const yMax = Math.max(1e-6, ...rms) * 1.1;
      swLine = buildPolyline(sxs, rms, 0, sweep.points.length - 1, 0, yMax, w, h);
      const fmtVal = (v: number) =>
        sweep.sweep_parameter === "frequency_hz" ? `${(v / 1e9).toFixed(2)} GHz` : v.toFixed(1);
      sLabels = {
        left: fmtVal(sweep.points[0].parameter_value),
        right: fmtVal(sweep.points[sweep.points.length - 1].parameter_value),
        yMax,
      };
    }

    return {
      qLine: buildPolyline(xKm, qs, 0, xMax, -1.05, 1.05, w, h),
      uLine: buildPolyline(xKm, us, 0, xMax, -1.05, 1.05, w, h),
      vLine: buildPolyline(xKm, vs, 0, xMax, -1.05, 1.05, w, h),
      weakULine: wU,
      wLine: buildPolyline(xKm, s.o_mode_weight, 0, xMax, 0, 1.05, w, h),
      adLine: buildPolyline(xKm, logAd, 0, xMax, -3, 4, w, h),
      sweepLine: swLine,
      maxPathKm: xMax,
      sweepLabels: sLabels,
    };
  }, [primaryRay, weakRay, sweep]);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      {/* Stokes Evolution Along Eikonal Path */}
      <div className="bg-slate-900/75 border border-slate-800 rounded-2xl p-4 space-y-2 shadow-xl">
        <div className="flex items-center justify-between">
          <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wide">
            Stokes Evolution Along Eikonal Path s_κ
          </h3>
          <div className="flex gap-2.5 text-[10px] font-mono">
            <span className="text-cyan-400">Q/I</span>
            <span className="text-amber-400">U/I</span>
            <span className="text-rose-400">V/I</span>
            {weakULine && <span className="text-slate-400">U_weak (dashed)</span>}
          </div>
        </div>
        <svg viewBox="0 0 440 190" className="w-full h-auto bg-slate-950 rounded-xl border border-slate-800/80" role="img" aria-label="Stokes I Q U V evolution chart">
          <line x1="28" y1="95" x2="412" y2="95" stroke="#1e293b" strokeWidth="1" strokeDasharray="3 3" />
          <text x="22" y="34" fontSize="8" fill="#64748b" textAnchor="end">+1</text>
          <text x="22" y="98" fontSize="8" fill="#64748b" textAnchor="end">0</text>
          <text x="22" y="164" fontSize="8" fill="#64748b" textAnchor="end">-1</text>
          <text x="412" y="182" fontSize="8" fill="#64748b" textAnchor="end">
            {maxPathKm.toFixed(0)} km
          </text>
          {weakULine && (
            <polyline fill="none" stroke="#94a3b8" strokeWidth="1.3" strokeDasharray="4 3" points={weakULine} />
          )}
          {qLine && <polyline fill="none" stroke="#22d3ee" strokeWidth="2" points={qLine} />}
          {uLine && <polyline fill="none" stroke="#fbbf24" strokeWidth="2" points={uLine} />}
          {vLine && <polyline fill="none" stroke="#fb7185" strokeWidth="2" points={vLine} />}
        </svg>
      </div>

      {/* Mode Coupling / Adiabaticity & Eigenmode Weight + Sweep */}
      <div className="bg-slate-900/75 border border-slate-800 rounded-2xl p-4 space-y-2 shadow-xl">
        <div className="flex items-center justify-between">
          <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wide">
            Mode Weight w_O(s) & Adiabaticity log₁₀ Γ_ad
          </h3>
          <div className="flex gap-2.5 text-[10px] font-mono">
            <span className="text-emerald-400">w_O ∈ [0,1]</span>
            <span className="text-violet-400">log₁₀ Γ_ad</span>
            {sweepLine && <span className="text-sky-300">|∫ρ_V ds| sweep</span>}
          </div>
        </div>
        <svg viewBox="0 0 440 190" className="w-full h-auto bg-slate-950 rounded-xl border border-slate-800/80" role="img" aria-label="Adiabatic mode coupling and sweep chart">
          <line x1="28" y1="95" x2="412" y2="95" stroke="#1e293b" strokeWidth="1" strokeDasharray="3 3" />
          <text x="24" y="34" fontSize="8" fill="#64748b" textAnchor="end">1.0</text>
          <text x="24" y="164" fontSize="8" fill="#64748b" textAnchor="end">0.0</text>
          <text x="28" y="182" fontSize="8" fill="#64748b">{sweepLabels.left}</text>
          <text x="412" y="182" fontSize="8" fill="#64748b" textAnchor="end">{sweepLabels.right}</text>
          {wLine && <polyline fill="none" stroke="#34d399" strokeWidth="2" points={wLine} />}
          {adLine && <polyline fill="none" stroke="#a78bfa" strokeWidth="1.7" points={adLine} opacity="0.85" />}
          {sweepLine && <polyline fill="none" stroke="#38bdf8" strokeWidth="1.6" strokeDasharray="4 3" points={sweepLine} />}
        </svg>
      </div>
    </div>
  );
}

"use client";

import React from "react";
import { Atom, BookOpen, Info, Server, ShieldCheck } from "lucide-react";
import type { PolarizationImageResult, PolarizedPixelProbe } from "./types";

interface PolarizationInfoPanelProps {
  result: PolarizationImageResult | null;
  selectedPixel: PolarizedPixelProbe | null;
  backendOnline: boolean;
}

export default function PolarizationInfoPanel({
  result,
  selectedPixel,
  backendOnline,
}: PolarizationInfoPanelProps) {
  if (!result) return null;

  return (
    <div className="bg-slate-950/85 border border-slate-800/85 rounded-2xl p-4 space-y-4 shadow-2xl">
      <div className="flex items-center justify-between pb-2.5 border-b border-slate-800/70">
        <h2 className="font-mono text-xs uppercase tracking-wider text-slate-200 font-bold flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-emerald-400" />
          <span>Covariant Polarization Transport &amp; Stokes Quantities</span>
        </h2>
        <div className="flex items-center gap-1.5 text-[11px] font-mono">
          <Server className={`w-3.5 h-3.5 ${backendOnline ? "text-emerald-400" : "text-amber-400"}`} />
          <span className={backendOnline ? "text-emerald-300" : "text-amber-300"}>
            {backendOnline ? "Polarization API Online" : "Offline Reference Data"}
          </span>
        </div>
      </div>

      {/* Aggregate Stokes Summary */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs font-mono">
        <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
          <div className="text-[10px] text-slate-400">Integrated Stokes I</div>
          <div className="text-amber-300 font-bold">{result.integrated_stokes_i.toFixed(3)}</div>
        </div>
        <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
          <div className="text-[10px] text-slate-400">Net Polarized Fraction</div>
          <div className="text-cyan-300 font-bold">{(result.net_polarization_fraction * 100).toFixed(2)}%</div>
        </div>
        <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
          <div className="text-[10px] text-slate-400">Net EVPA χ</div>
          <div className="text-white font-bold">
            {result.net_evpa_deg !== null ? `${result.net_evpa_deg.toFixed(1)}°` : "—"}
          </div>
        </div>
        <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
          <div className="text-[10px] text-slate-400">Max |k·f| Orthogonality</div>
          <div className="text-emerald-300 font-bold">{result.max_transport_orthogonality_error.toExponential(2)}</div>
        </div>
      </div>

      {/* Selected Ray Detail */}
      {selectedPixel && (
        <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 space-y-2 text-xs font-mono">
          <div className="flex justify-between items-center text-sky-300 font-bold border-b border-slate-800 pb-1">
            <span>Selected Polarized Ray Breakdown</span>
            <span>
              ({selectedPixel.alpha_rg.toFixed(2)}, {selectedPixel.beta_rg.toFixed(2)}) rg
            </span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
            <div>
              <span className="text-slate-400 block">Stokes (Q, U)</span>
              <strong className="text-emerald-300">
                ({selectedPixel.stokes_q.toFixed(3)}, {selectedPixel.stokes_u.toFixed(3)})
              </strong>
            </div>
            <div>
              <span className="text-slate-400 block">Redshift g / r_emit</span>
              <strong className="text-amber-300">
                {selectedPixel.frequency_shift_g?.toFixed(3) ?? "—"} / {selectedPixel.disk_radius_rg?.toFixed(2) ?? "—"} rg
              </strong>
            </div>
            <div>
              <span className="text-slate-400 block">|k·f| / |f²−1|</span>
              <strong className="text-sky-300">
                {selectedPixel.max_orthogonality_error !== undefined
                  ? `${selectedPixel.max_orthogonality_error.toExponential(1)} / ${selectedPixel.max_norm_error?.toExponential(1)}`
                  : "Grid probe"}
              </strong>
            </div>
            <div>
              <span className="text-slate-400 block">Walker–Penrose Δκ</span>
              <strong className="text-purple-300">
                {selectedPixel.walker_penrose_residual !== undefined && selectedPixel.walker_penrose_residual !== null
                  ? selectedPixel.walker_penrose_residual.toExponential(2)
                  : "—"}
              </strong>
            </div>
          </div>
        </div>
      )}

      {/* Mathematical Equations & Basis Conventions */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-2 text-[11px] font-mono text-slate-300 leading-relaxed">
        <h3 className="text-xs font-bold text-slate-100 flex items-center gap-1.5">
          <Atom className="w-3.5 h-3.5 text-sky-400" />
          Exact Vacuum Parallel Transport &amp; Stokes Definitions
        </h3>
        <ul className="space-y-1 text-slate-400 list-disc pl-4">
          <li>
            <strong className="text-slate-200">Linear Stokes Bounds:</strong>{" "}
            <code>P_L = √(Q² + U²) / I ∈ [0, 1]</code>, <code>χ = ½ atan2(U, Q) ∈ [-90°, +90°]</code>, strictly enforcing <code>Q² + U² ≤ I²</code>. Circular polarization V = 0 (unmodeled).
          </li>
          <li>
            <strong className="text-slate-200">Covariant Transport:</strong> Integrates{" "}
            <code>df^μ/dγ = −Γ^μ_αβ k̃^α f^β</code> along Carter null geodesics, keeping <code>k^μ f_μ = 0</code> and <code>f^μ f_μ = 1</code>, cross-checked against Type-D Walker–Penrose invariant κ_WP.
          </li>
          <li>
            <strong className="text-slate-200">Basis Conventions:</strong> Screen basis <code>(e_α, e_β)</code> spans Horizontal (+α) and North (+β); comoving emitter tetrad rotates with Keplerian 4-velocity <code>(u^t, u^φ)</code>.
          </li>
        </ul>
      </div>

      {/* Scientific Disclosure */}
      <div className="p-3 rounded-xl bg-amber-950/20 border border-amber-800/40 flex items-start gap-2 text-[11px] font-mono text-amber-200/90 leading-snug">
        <Info className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
        <div>
          <strong>Idealized Vacuum Model Scope:</strong> Computes exact GR geodesic aberration and gravitational polarization rotation in vacuum Kerr spacetime paired with a simplified thin-disk polarization model ({result.emission_pol.geometry}, p₀ = {result.emission_pol.polarization_fraction.toFixed(2)}). Does not include plasma Faraday rotation, Faraday conversion (Stokes V), magnetized synchrotron self-absorption, or GRMHD turbulence. Max grid norm residual: <ShieldCheck className="inline w-3.5 h-3.5 text-emerald-400" /> {result.max_transport_norm_error.toExponential(2)}.
        </div>
      </div>
    </div>
  );
}

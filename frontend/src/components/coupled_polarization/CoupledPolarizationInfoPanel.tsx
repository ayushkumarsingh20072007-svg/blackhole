"use client";

import React, { useId } from "react";
import { AlertTriangle, CheckCircle2, Info } from "lucide-react";
import type { Day21DispersionResponse, Day21RayPayload, Day21SweepResponse } from "./types";

interface Props {
  dispersion: Day21DispersionResponse | null;
  primaryRay: Day21RayPayload | null;
  sweep: Day21SweepResponse | null;
  scopeNote: string | null;
}

export default function CoupledPolarizationInfoPanel({ dispersion, primaryRay, sweep, scopeNote }: Props) {
  const captionId = useId();

  return (
    <div className="space-y-4">
      {/* KPI Telemetry Grid */}
      {primaryRay && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="bg-slate-900/75 border border-slate-800 rounded-xl p-3">
            <div className="text-[10px] font-mono uppercase text-slate-400">Faraday Rotation ∫ρ_V ds_κ</div>
            <div className="text-base font-bold text-cyan-300 font-mono">
              {primaryRay.integrated_faraday_rotation_rad.toFixed(4)} rad
            </div>
            <div className="text-[10px] text-slate-500 font-mono">
              Weak limit: {primaryRay.integrated_weak_faraday_rotation_rad.toFixed(4)} rad
            </div>
          </div>

          <div className="bg-slate-900/75 border border-slate-800 rounded-xl p-3">
            <div className="text-[10px] font-mono uppercase text-slate-400">Conversion Depth ∫|ρ_Q| ds_κ</div>
            <div className="text-base font-bold text-rose-300 font-mono">
              {primaryRay.integrated_faraday_conversion_rad.toFixed(4)} rad
            </div>
            <div className="text-[10px] text-slate-500 font-mono">
              Final P_V = {(primaryRay.final_circular_pol_fraction * 100).toFixed(2)}%
            </div>
          </div>

          <div className="bg-slate-900/75 border border-slate-800 rounded-xl p-3">
            <div className="text-[10px] font-mono uppercase text-slate-400">Lossless Conservation</div>
            <div className="text-base font-bold text-emerald-300 font-mono">
              {primaryRay.stokes_norm_conservation_error.toExponential(2)}
            </div>
            <div className="text-[10px] text-slate-500 font-mono">
              Basis ortho err: {primaryRay.max_basis_orthonormality_error.toExponential(1)}
            </div>
          </div>

          <div className="bg-slate-900/75 border border-slate-800 rounded-xl p-3">
            <div className="text-[10px] font-mono uppercase text-slate-400">Adiabaticity & Geometry</div>
            <div className="text-base font-bold text-amber-300 font-mono">
              {primaryRay.min_adiabatic_parameter !== null
                ? `min Γ_ad = ${primaryRay.min_adiabatic_parameter.toExponential(2)}`
                : "Degenerate / Vac"}
            </div>
            <div className="text-[10px] text-slate-500 font-mono">
              Geom holonomy: {primaryRay.cumulative_geometric_twist_deg.toFixed(3)}°
            </div>
          </div>
        </div>
      )}

      {/* Local Dispersion & Validity Banner */}
      <div className="bg-slate-900/75 border border-slate-800 rounded-2xl p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs font-bold text-slate-100 uppercase tracking-wide">
            <Info className="w-4 h-4 text-cyan-400" />
            Physics Diagnostics & Validity Scope
          </div>
          {primaryRay && (
            <span
              className={`inline-flex items-center gap-1.5 text-[11px] font-mono px-2.5 py-0.5 rounded-full border ${
                primaryRay.coupled_transfer_valid
                  ? "bg-emerald-950/60 border-emerald-700/60 text-emerald-300"
                  : "bg-amber-950/60 border-amber-700/60 text-amber-300"
              }`}
            >
              {primaryRay.coupled_transfer_valid ? (
                <CheckCircle2 className="w-3.5 h-3.5" />
              ) : (
                <AlertTriangle className="w-3.5 h-3.5" />
              )}
              {primaryRay.single_mode_cutoff_encountered
                ? "Single-Mode Cutoff Encountered"
                : primaryRay.coupled_transfer_valid
                ? "Both Modes Propagating (WKB Coupled Valid)"
                : "Validity Threshold Exceeded"}
            </span>
          )}
        </div>

        {dispersion && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px] font-mono text-slate-300 bg-slate-950/70 border border-slate-800/80 rounded-xl p-3">
            <div>X = (ν_p/ν)² = {dispersion.x_ratio.toExponential(2)}</div>
            <div>Y = ν_B/ν = {dispersion.y_ratio.toExponential(2)}</div>
            <div>Δk = {dispersion.delta_k_rad_per_m.toExponential(2)} rad/m</div>
            <div>s_O(q,v) = ({dispersion.eigenmode_o_stokes_q_v[0].toFixed(3)}, {dispersion.eigenmode_o_stokes_q_v[1].toFixed(3)})</div>
          </div>
        )}

        <p className="text-xs text-slate-400 leading-relaxed">
          {scopeNote ??
            "Common-carrier eikonal WKB Stokes transfer dS/ds_κ = Ω_AH × S along Day 20 Schwarzschild refracted rays using curved-space Fermi–Walker basis transport. Assumes X < 1 with both O and X branches propagating and neglects collisional absorption or Budden non-WKB tunneling."}
        </p>
      </div>

      {/* Responsive Accessible Sweep Table */}
      {sweep && sweep.points.length > 0 && (
        <div className="bg-slate-900/75 border border-slate-800 rounded-2xl p-4 space-y-2">
          <div className="text-xs font-bold text-slate-100 uppercase tracking-wide" id={captionId}>
            Parameter Sweep Matrix ({sweep.sweep_parameter})
          </div>
          <div
            tabIndex={0}
            role="region"
            aria-labelledby={captionId}
            className="overflow-x-auto max-h-64 rounded-xl border border-slate-800"
          >
            <table className="w-full text-left border-collapse text-xs font-mono">
              <thead className="bg-slate-950 sticky top-0 z-10 text-[11px] text-slate-400 border-b border-slate-800">
                <tr>
                  <th scope="col" className="px-3 py-2">Param Value</th>
                  <th scope="col" className="px-3 py-2">∫ρ_V ds (rad)</th>
                  <th scope="col" className="px-3 py-2">∫|ρ_Q| ds (rad)</th>
                  <th scope="col" className="px-3 py-2">ΔEVPA (°)</th>
                  <th scope="col" className="px-3 py-2">Final (Q, U, V)</th>
                  <th scope="col" className="px-3 py-2">min Γ_ad</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70 text-slate-300">
                {sweep.points.map((pt, idx) => (
                  <tr key={idx} className="hover:bg-slate-800/40">
                    <th scope="row" className="px-3 py-2 font-semibold text-cyan-300 bg-slate-900/90 sticky left-0">
                      {sweep.sweep_parameter === "frequency_hz"
                        ? `${(pt.parameter_value / 1e9).toFixed(2)} GHz`
                        : pt.parameter_value.toFixed(2)}
                    </th>
                    <td className="px-3 py-2">{pt.integrated_faraday_rotation_rad.toFixed(4)}</td>
                    <td className="px-3 py-2">{pt.integrated_faraday_conversion_rad.toFixed(4)}</td>
                    <td className="px-3 py-2">
                      {pt.evpa_change_deg !== null ? `${pt.evpa_change_deg.toFixed(2)}°` : "—"}
                    </td>
                    <td className="px-3 py-2">
                      ({pt.final_stokes_q.toFixed(2)}, {pt.final_stokes_u.toFixed(2)}, {pt.final_stokes_v.toFixed(2)})
                    </td>
                    <td className="px-3 py-2">
                      {pt.min_adiabatic_parameter !== null ? pt.min_adiabatic_parameter.toExponential(1) : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

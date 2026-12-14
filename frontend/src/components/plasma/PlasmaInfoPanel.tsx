"use client";

import React from "react";
import { AlertTriangle, Atom, BookOpen, CheckCircle2, Info, Server } from "lucide-react";
import type { MagnetizedPlasmaImageResult, PlasmaPixelProbe } from "./types";

interface PlasmaInfoPanelProps {
  result: MagnetizedPlasmaImageResult | null;
  selectedPixel: PlasmaPixelProbe | null;
  backendOnline: boolean;
}

export default function PlasmaInfoPanel({
  result,
  selectedPixel,
  backendOnline,
}: PlasmaInfoPanelProps) {
  if (!result) return null;

  return (
    <div className="bg-slate-950/85 border border-slate-800/85 rounded-2xl p-4 space-y-4 shadow-2xl">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-slate-800/70">
        <h2 className="font-mono text-xs uppercase tracking-wider text-slate-200 font-bold flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-emerald-400" />
          <span>Magnetized Plasma Diagnostics &amp; Radiative Transfer Summary</span>
        </h2>
        <div className="flex items-center gap-3 text-[11px] font-mono">
          <span
            className={`flex items-center gap-1 ${
              result.geodesic_refraction_negligible && result.heuristic_frequency_margin_ok
                ? "text-emerald-300"
                : "text-rose-300"
            }`}
          >
            {result.geodesic_refraction_negligible && result.heuristic_frequency_margin_ok ? (
              <CheckCircle2 className="w-3.5 h-3.5" />
            ) : (
              <AlertTriangle className="w-3.5 h-3.5" />
            )}
            <span>
              {result.geodesic_refraction_negligible && result.heuristic_frequency_margin_ok
                ? `Screening OK (δn_est ≈ ${result.max_refractive_index_error.toExponential(1)})`
                : `Screening Flagged (δn_est ≈ ${result.max_refractive_index_error.toExponential(1)})`}
            </span>
          </span>
          <span className="flex items-center gap-1.5">
            <Server className={`w-3.5 h-3.5 ${backendOnline ? "text-emerald-400" : "text-amber-400"}`} />
            <span className={backendOnline ? "text-emerald-300" : "text-amber-300"}>
              {backendOnline ? "Plasma API Active" : "Offline Reference Data"}
            </span>
          </span>
        </div>
      </div>

      {/* Vacuum vs Plasma Aggregate Comparison */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs font-mono">
        <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
          <div className="text-[10px] text-slate-400">Net P_L (Vac → Plasma)</div>
          <div className="text-cyan-300 font-bold">
            {(result.net_polarization_fraction_vacuum * 100).toFixed(2)}% →{" "}
            {(result.net_polarization_fraction_plasma * 100).toFixed(2)}%
          </div>
        </div>
        <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
          <div className="text-[10px] text-slate-400">Net Circular V / I</div>
          <div className="text-fuchsia-300 font-bold">
            {(result.net_circular_polarization_fraction * 100).toFixed(3)}%
          </div>
        </div>
        <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
          <div className="text-[10px] text-slate-400">Net EVPA (Vac → Pla)</div>
          <div className="text-amber-300 font-bold">
            {result.net_evpa_vacuum_deg !== null ? `${result.net_evpa_vacuum_deg.toFixed(1)}°` : "—"} →{" "}
            {result.net_evpa_plasma_deg !== null ? `${result.net_evpa_plasma_deg.toFixed(1)}°` : "—"}
          </div>
        </div>
        <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
          <div className="text-[10px] text-slate-400">Peak ν_p / ν_B</div>
          <div className="text-emerald-300 font-bold">
            {(result.max_plasma_freq_hz / 1e6).toFixed(1)} / {(result.max_cyclotron_freq_hz / 1e6).toFixed(1)} MHz
          </div>
        </div>
      </div>

      {/* Selected Ray Vacuum vs Plasma Probe */}
      {selectedPixel && (
        <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 space-y-2 text-xs font-mono">
          <div className="flex justify-between items-center text-sky-300 font-bold border-b border-slate-800 pb-1">
            <span>Selected Ray Transfer Diagnostics</span>
            <span>
              ({selectedPixel.alpha_rg.toFixed(2)}, {selectedPixel.beta_rg.toFixed(2)}) rg
            </span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
            <div>
              <span className="text-slate-400 block">Vacuum Stokes (Q, U)</span>
              <strong className="text-amber-300">
                ({selectedPixel.stokes_q_vacuum.toFixed(3)}, {selectedPixel.stokes_u_vacuum.toFixed(3)})
              </strong>
            </div>
            <div>
              <span className="text-slate-400 block">Plasma Stokes (Q, U, V)</span>
              <strong className="text-cyan-300">
                ({selectedPixel.stokes_q_plasma.toFixed(3)}, {selectedPixel.stokes_u_plasma.toFixed(3)},{" "}
                {selectedPixel.stokes_v_plasma.toFixed(3)})
              </strong>
            </div>
            <div>
              <span className="text-slate-400 block">Faraday Depth (τ_V / τ_Q)</span>
              <strong className="text-emerald-300">
                {selectedPixel.faraday_rotation_depth_rad.toFixed(3)} / {selectedPixel.faraday_conversion_depth_rad.toFixed(3)} rad
              </strong>
            </div>
            <div>
              <span className="text-slate-400 block">Δχ_FR / V/I</span>
              <strong className="text-fuchsia-300">
                {selectedPixel.faraday_rotation_delta_evpa_deg !== null
                  ? `${selectedPixel.faraday_rotation_delta_evpa_deg.toFixed(1)}°`
                  : "—"}{" "}
                / {(selectedPixel.circular_polarization_fraction * 100).toFixed(2)}%
              </strong>
            </div>
          </div>
        </div>
      )}

      {/* Equations & Active Scientific Scope */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-2 text-[11px] font-mono text-slate-300 leading-relaxed">
        <h3 className="text-xs font-bold text-slate-100 flex items-center gap-1.5">
          <Atom className="w-3.5 h-3.5 text-cyan-400" />
          Weakly Dispersive Transfer Equations (Local ZAMO Plasma Rest Frame)
        </h3>
        <ul className="space-y-1 text-slate-400 list-disc pl-4">
          <li>
            <strong className="text-slate-200">Stokes Transfer Matrix:</strong>{" "}
            Integrates <code>d/ds [Q, U, V]ᵀ = [−ρ_V U + ρ_U V, +ρ_V Q − ρ_Q V, −ρ_U Q + ρ_Q U]ᵀ</code> via exact unitary Rodrigues SO(3) propagators, conserving <code>Q² + U² + V² ≤ I²</code>.
          </li>
          <li>
            <strong className="text-slate-200">Frequency &amp; Thermal Scaling:</strong>{" "}
            Cold <code>ρ_V ∝ n_e B_∥ ν_local⁻²</code> (λ² RM law) and <code>ρ_Q ∝ n_e B_⊥² ν_local⁻³</code> (λ³ law), modulated by Maxwell–Jüttner factors <code>K₀/K₂</code> and <code>K₁/K₂ + 6Θ_e</code> in thermal relativistic mode.
          </li>
          <li>
            <strong className="text-slate-200">GR Frame Matching:</strong>{" "}
            Local frequency uses <code>ν_local = ν_obs (-k·u_ZAMO)/(-k·u_obs)</code> and proper length <code>ds = (-k·u_ZAMO) r_g Σ dγ</code> relative to Day 17&apos;s parallel-transported basis without double-counting redshift or gravitational polarization rotation.
          </li>
        </ul>
      </div>

      <div className="p-3 rounded-xl bg-amber-950/25 border border-amber-800/40 text-[11px] font-mono text-amber-200/90 flex items-start gap-2 leading-relaxed">
        <Info className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
        <span>
          <strong>Simulation Scope &amp; Screening Diagnostics:</strong>{" "}
          <code>refractive_index_error</code> (<code>δn_est ~ 0.5 X / (1−Y)</code>) and{" "}
          <code>geodesic_refraction_negligible</code> are approximate screening diagnostics rather than
          angle/mode-independent upper bounds for full Appleton–Hartree O/X modes.{" "}
          <code>heuristic_frequency_margin_ok</code> enforces{" "}
          <code>X &lt; 0.01</code> and <code>Y &lt; √(1−1/1.01) ≈ 0.0995037</code> (<code>ν_local &gt; 10.05 max(ν_p, ν_B)</code>)
          for &lt;1% cold dispersive correction. Thermal factors <code>K₀/K₂</code> and{" "}
          <code>K₁/K₂ + 6Θ_e</code> are high-frequency asymptotics screened heuristically via{" "}
          <code>ν_local &gt; 3 ν_c</code> (<code>ν_c = 1.5 Θ_e² ν_B</code>), which does not independently
          guarantee uniform asymptotic accuracy. Does <strong>not</strong> model refractive plasma ray bending,
          synchrotron self-absorption, or GRMHD turbulence.
        </span>
      </div>
    </div>
  );
}

"use client";

import React from "react";
import { Info } from "lucide-react";
import type { LocalDispersionResponse, PlasmaRayComparisonResponse } from "./types";
import { formatFrequencyHz } from "./types";

interface PlasmaRefractionInfoPanelProps {
  dispersion: LocalDispersionResponse | null;
  rayComparison: PlasmaRayComparisonResponse | null;
}

export default function PlasmaRefractionInfoPanel({
  dispersion,
  rayComparison,
}: PlasmaRefractionInfoPanelProps) {
  const pRay = rayComparison?.plasma_ray;

  return (
    <aside
      aria-label="Cold Plasma Velocities, Critical Shadow and Scientific Scope"
      className="rounded-2xl border border-slate-800/90 bg-slate-900/60 p-4 space-y-4"
    >
      <div className="flex items-center justify-between border-b border-slate-800 pb-2">
        <h2 className="text-xs font-mono uppercase tracking-wider text-amber-300">
          Dispersion &amp; Ray Diagnostics
        </h2>
        <span className="text-[10px] font-mono text-slate-400">Schwarzschild Isotropic</span>
      </div>

      {dispersion && (
        <div className="space-y-2 text-[11px] font-mono">
          <div className="grid grid-cols-2 gap-2">
            <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
              <div className="text-slate-400">Local Blueshifted nu</div>
              <div className="text-emerald-300 font-semibold">{formatFrequencyHz(dispersion.local_freq_hz)}</div>
            </div>
            <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
              <div className="text-slate-400">Plasma Freq nu_p</div>
              <div className="text-cyan-300 font-semibold">{formatFrequencyHz(dispersion.plasma_freq_hz)}</div>
            </div>
            <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
              <div className="text-slate-400">Group Velocity v_g</div>
              <div className="text-amber-300 font-semibold">
                {dispersion.group_velocity_c !== null ? `${dispersion.group_velocity_c.toFixed(6)} c` : "0.000 c"}
              </div>
            </div>
            <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
              <div className="text-slate-400">Phase Velocity v_p</div>
              <div className="text-sky-300 font-semibold">
                {dispersion.phase_velocity_c !== null ? `${dispersion.phase_velocity_c.toFixed(6)} c` : "Ev. Cutoff"}
              </div>
            </div>
          </div>
          <div className="text-[10px] text-slate-400">
            Exact dispersive invariant: v_phase * v_group = c^2; local X = (nu_p / nu_local)^2 ={" "}
            {dispersion.x_ratio.toExponential(3)}.
          </div>
        </div>
      )}

      {pRay && (
        <div className="space-y-2 border-t border-slate-800 pt-3 text-[11px] font-mono">
          <div className="flex justify-between text-slate-300">
            <span>Ray Outcome</span>
            <span className="text-amber-300 font-semibold">
              {pRay.trajectory_type ?? pRay.termination_reason}
            </span>
          </div>
          <div className="flex justify-between text-slate-300">
            <span>Closest Approach</span>
            <span className="text-slate-100">
              {pRay.closest_approach_rg !== null ? `${pRay.closest_approach_rg.toFixed(4)} r_g` : "—"}
            </span>
          </div>
          <div className="flex justify-between text-slate-300">
            <span>Plasma Deflection Shift</span>
            <span className="text-cyan-300">
              {rayComparison?.deflection_shift_rad !== null && rayComparison?.deflection_shift_rad !== undefined
                ? `${rayComparison.deflection_shift_rad.toExponential(4)} rad`
                : "—"}
            </span>
          </div>
          <div className="flex justify-between text-slate-300">
            <span>Photon Sphere (Plasma / Vac)</span>
            <span className="text-emerald-300">
              {pRay.photon_sphere_rg !== null ? pRay.photon_sphere_rg.toFixed(4) : "—"} / 3.0000 r_g
            </span>
          </div>
          <div className="flex justify-between text-slate-300">
            <span>Shadow Edge b_crit (Pl / Vac)</span>
            <span className="text-emerald-300">
              {pRay.critical_impact_parameter_rg !== null ? pRay.critical_impact_parameter_rg.toFixed(4) : "—"} /{" "}
              {pRay.vacuum_critical_impact_rg.toFixed(4)} r_g
            </span>
          </div>
          <div className="flex justify-between text-slate-400">
            <span>Max Constraint |2H|</span>
            <span>{pRay.max_hamiltonian_residual.toExponential(2)}</span>
          </div>
        </div>
      )}

      <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-[11px] text-slate-300 space-y-1.5 leading-relaxed">
        <div className="flex items-center gap-1.5 font-mono text-sky-300">
          <Info className="w-3.5 h-3.5" />
          <span>Model Scope &amp; Scientific Limitations</span>
        </div>
        <p>
          Trajectory curves solve the curved-spacetime cold isotropic unmagnetized Hamiltonian{" "}
          <code className="text-amber-300">H = 1/2 (g^uv p_u p_v + Omega_p^2(r)) = 0</code> in Schwarzschild spacetime.
          Plasma acts as a dispersive repulsive refractive barrier that lowers gravitational bending and contracts
          b_crit.
        </p>
        <p className="text-slate-400">
          Appleton-Hartree O/X modes are anisotropic whenever B &ne; 0 and are evaluated in the local frame only; full
          anisotropic Kerr magnetoionic ray tracing and Day 18 Faraday coupling along refracted rays remain future work.
        </p>
      </div>
    </aside>
  );
}

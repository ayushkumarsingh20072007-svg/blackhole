"use client";

import React from "react";
import { AlertTriangle, Info } from "lucide-react";
import type { Day20LocalDispersionResponse, Day20RayComparisonResponse } from "./types";
import { formatMHzGHz } from "./types";

interface MagnetoionicRayInfoPanelProps {
  dispersion: Day20LocalDispersionResponse | null;
  rayComparison: Day20RayComparisonResponse | null;
}

export default function MagnetoionicRayInfoPanel({
  dispersion,
  rayComparison,
}: MagnetoionicRayInfoPanelProps) {
  const p = rayComparison?.primary_ray;
  const c = rayComparison?.complementary_ray;
  const oRay = p?.mode === "O" ? p : c?.mode === "O" ? c : null;
  const xRay = p?.mode === "X" ? p : c?.mode === "X" ? c : null;

  return (
    <aside
      aria-label="Magnetoionic Trajectory and Group-Velocity Diagnostics"
      className="rounded-2xl border border-slate-800/90 bg-slate-900/60 p-4 space-y-4"
    >
      <div className="flex items-center justify-between border-b border-slate-800 pb-2">
        <h2 className="text-xs font-mono uppercase tracking-wider text-sky-300">
          O vs X Curved-Space Diagnostics
        </h2>
        <span className="text-[10px] font-mono text-slate-400">Schwarzschild (a* = 0)</span>
      </div>

      {rayComparison?.complementary_error && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-xl border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-[11px] font-mono text-amber-200"
        >
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-400" />
          <span>Complementary Mode Halted: {rayComparison.complementary_error}</span>
        </div>
      )}

      {/* O vs X Trajectory Comparison Table */}
      <div
        tabIndex={0}
        role="region"
        aria-labelledby="day20-ox-table-caption"
        className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950/80"
      >
        <table className="w-full text-left border-collapse text-[11px] font-mono">
          <caption id="day20-ox-table-caption" className="sr-only">
            Anisotropic O-mode and X-mode Schwarzschild Trajectory Comparison
          </caption>
          <thead className="bg-slate-900/90 text-slate-400">
            <tr>
              <th scope="col" className="px-3 py-2 border-b border-slate-800">Observable</th>
              <th scope="col" className="px-3 py-2 border-b border-slate-800 text-sky-300">O-mode</th>
              <th scope="col" className="px-3 py-2 border-b border-slate-800 text-rose-300">X-mode</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70 text-slate-200">
            <tr>
              <th scope="row" className="px-3 py-2 text-slate-300">Termination</th>
              <td className="px-3 py-2">{oRay?.termination_reason ?? "Cut off / N/A"}</td>
              <td className="px-3 py-2">{xRay?.termination_reason ?? "Cut off / N/A"}</td>
            </tr>
            <tr>
              <th scope="row" className="px-3 py-2 text-slate-300">Deflection</th>
              <td className="px-3 py-2 tabular-nums">
                {oRay?.total_in_plane_deflection_rad !== null && oRay?.total_in_plane_deflection_rad !== undefined
                  ? `${oRay.total_in_plane_deflection_rad.toFixed(6)} rad`
                  : "—"}
              </td>
              <td className="px-3 py-2 tabular-nums">
                {xRay?.total_in_plane_deflection_rad !== null && xRay?.total_in_plane_deflection_rad !== undefined
                  ? `${xRay.total_in_plane_deflection_rad.toFixed(6)} rad`
                  : "—"}
              </td>
            </tr>
            <tr>
              <th scope="row" className="px-3 py-2 text-slate-300">Periapsis r_min</th>
              <td className="px-3 py-2 tabular-nums">
                {oRay?.closest_approach_rg !== null && oRay?.closest_approach_rg !== undefined
                  ? `${oRay.closest_approach_rg.toFixed(5)} r_g`
                  : "—"}
              </td>
              <td className="px-3 py-2 tabular-nums">
                {xRay?.closest_approach_rg !== null && xRay?.closest_approach_rg !== undefined
                  ? `${xRay.closest_approach_rg.toFixed(5)} r_g`
                  : "—"}
              </td>
            </tr>
            <tr>
              <th scope="row" className="px-3 py-2 text-slate-300">Max Walkoff</th>
              <td className="px-3 py-2 tabular-nums">
                {oRay ? `${((oRay.max_walkoff_rad * 180) / Math.PI).toFixed(4)} deg` : "—"}
              </td>
              <td className="px-3 py-2 tabular-nums">
                {xRay ? `${((xRay.max_walkoff_rad * 180) / Math.PI).toFixed(4)} deg` : "—"}
              </td>
            </tr>
            <tr>
              <th scope="row" className="px-3 py-2 text-slate-300">Max |2H| Residual</th>
              <td className="px-3 py-2 tabular-nums">
                {oRay ? oRay.max_hamiltonian_residual.toExponential(2) : "—"}
              </td>
              <td className="px-3 py-2 tabular-nums">
                {xRay ? xRay.max_hamiltonian_residual.toExponential(2) : "—"}
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      {/* Local Dispersion & Group Speeds */}
      {dispersion && (
        <div className="space-y-2 text-[11px] font-mono border-t border-slate-800 pt-3">
          <div className="flex justify-between text-slate-400">
            <span>Local Eval r = {dispersion.radius_rg.toFixed(1)} r_g</span>
            <span>
              nu_loc={formatMHzGHz(dispersion.local_freq_hz)} · nu_p={formatMHzGHz(dispersion.local_plasma_freq_hz)} ·
              nu_B={formatMHzGHz(dispersion.local_cyclotron_freq_hz)}
            </span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            {[dispersion.o_mode, dispersion.x_mode].map((m) => (
              <div key={m.mode} className="rounded-lg bg-slate-950/75 border border-slate-800 p-2.5 space-y-1">
                <div className={m.mode === "O" ? "text-sky-300 font-semibold" : "text-rose-300 font-semibold"}>
                  {m.branch_label}
                </div>
                <div className="text-slate-400 text-[10px]">{m.polarization_sense}</div>
                <div className="flex justify-between">
                  <span className="text-slate-400">n_phase:</span>
                  <span>{m.refractive_index !== null ? m.refractive_index.toFixed(5) : "Cutoff"}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">|v_g| / c:</span>
                  <span className="text-amber-300">
                    {m.group_speed_c !== null ? m.group_speed_c.toFixed(5) : "0.000"}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Walkoff:</span>
                  <span>{m.walkoff_angle_deg !== null ? `${m.walkoff_angle_deg.toFixed(4)} deg` : "—"}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-[11px] text-slate-300 space-y-1.5 leading-relaxed">
        <div className="flex items-center gap-1.5 font-mono text-sky-300">
          <Info className="w-3.5 h-3.5" />
          <span>Scientific Assumptions &amp; Scope</span>
        </div>
        <p>
          Ray trajectories integrate the 6D static-tetrad Hamiltonian{" "}
          <code className="text-sky-300">H_s = 1/2 (k^2 - n_s^2(X,Y,mu)/f) = 0</code> using exact partial
          derivatives <code className="text-rose-300">dn_s^2/dmu</code>, producing mode-dependent birefringent bending
          and walkoff between <code className="text-amber-300">v_g</code> and wavevector <code className="text-amber-300">k</code>.
        </p>
        <p className="text-slate-400">
          Models Schwarzschild spacetime (<code className="text-slate-200">a* = 0</code> only) with cold collisionless
          electrons. Full spinning Kerr magnetoionic transport and collisional/thermal damping remain deferred.
        </p>
      </div>
    </aside>
  );
}

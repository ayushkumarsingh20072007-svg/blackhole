"use client";

import React from "react";
import { Atom, Shield, Info, CheckCircle2, Server, AlertCircle } from "lucide-react";
import { KerrPhysicalBoundaries, PhotonTrajectory3D } from "./types";

interface ScientificInfoPanelProps {
  boundaries: KerrPhysicalBoundaries | null;
  trajectories: PhotonTrajectory3D[];
  selectedTrajectoryId: string | null;
  backendOnline: boolean;
  onSelectTrajectory: (id: string) => void;
}

export default function ScientificInfoPanel({
  boundaries,
  trajectories,
  selectedTrajectoryId,
  backendOnline,
  onSelectTrajectory,
}: ScientificInfoPanelProps) {
  if (!boundaries) return null;

  const isKerr = Math.abs(boundaries.a_star) > 0.05;
  const rg_km = boundaries.gravitational_radius_m / 1000.0;
  const rPlus_km = (boundaries.outer_horizon_radius_rg * boundaries.gravitational_radius_m) / 1000.0;
  const isco_km = (boundaries.isco_prograde_radius_rg * boundaries.gravitational_radius_m) / 1000.0;

  const selectedTrajectory =
    trajectories.find((t) => t.id === selectedTrajectoryId) || trajectories[0] || null;

  return (
    <div className="bg-slate-950/80 backdrop-blur-xl border border-slate-800/80 rounded-2xl p-4 lg:p-5 text-slate-200 shadow-2xl space-y-4 max-h-[85vh] overflow-y-auto">
      {/* 1. Header & Backend Connectivity Status */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-800/60">
        <div className="flex items-center gap-2">
          <Atom className="w-4 h-4 text-amber-400" />
          <h2 className="font-mono text-xs uppercase tracking-wider text-slate-300 font-bold">
            General Relativistic Telemetry
          </h2>
        </div>
        <div className="flex items-center gap-1.5 text-[11px] font-mono">
          <Server className={`w-3.5 h-3.5 ${backendOnline ? "text-emerald-400" : "text-amber-400"}`} />
          <span className={backendOnline ? "text-emerald-300" : "text-amber-300"}>
            {backendOnline ? "Python API: Connected" : "Local Engine: Fallback"}
          </span>
        </div>
      </div>

      {/* 2. Spacetime Classification Badge */}
      <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-900/70 border border-slate-800/80">
        <div>
          <div className="text-[10px] font-mono text-slate-400 uppercase tracking-widest">
            Spacetime Metric
          </div>
          <div className="text-sm font-mono font-bold text-slate-100">
            {isKerr ? "Rotating Kerr Spacetime" : "Static Schwarzschild Metric"}
          </div>
        </div>
        <div className="text-right">
          <div className="text-[10px] font-mono text-slate-400 uppercase tracking-widest">
            Spin Parameter
          </div>
          <div className="text-sm font-mono font-bold text-amber-400">
            a* = {boundaries.a_star.toFixed(3)}
          </div>
        </div>
      </div>

      {/* 3. Physical Boundary Telemetry */}
      <div className="space-y-1.5">
        <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">
          Physical Metric Horizons & Scales
        </div>
        <div className="grid grid-cols-2 gap-2 text-xs font-mono">
          <div className="bg-slate-900/40 p-2 rounded-lg border border-slate-800/60">
            <div className="text-slate-400 text-[10px]">Gravitational Radius (rg)</div>
            <div className="text-slate-100 font-bold">{rg_km.toFixed(2)} km</div>
            <div className="text-[10px] text-slate-500">1.0 rg (Scale Factor)</div>
          </div>

          <div className="bg-slate-900/40 p-2 rounded-lg border border-slate-800/60">
            <div className="text-slate-400 text-[10px]">Event Horizon (r+)</div>
            <div className="text-sky-300 font-bold">{rPlus_km.toFixed(2)} km</div>
            <div className="text-[10px] text-sky-400/80">
              {boundaries.outer_horizon_radius_rg.toFixed(3)} rg
            </div>
          </div>

          <div className="bg-slate-900/40 p-2 rounded-lg border border-slate-800/60">
            <div className="text-slate-400 text-[10px]">
              {isKerr ? "Prograde ISCO (r_isco)" : "Schwarzschild ISCO"}
            </div>
            <div className="text-amber-300 font-bold">{isco_km.toFixed(2)} km</div>
            <div className="text-[10px] text-amber-400/80">
              {boundaries.isco_prograde_radius_rg.toFixed(3)} rg
            </div>
          </div>

          <div className="bg-slate-900/40 p-2 rounded-lg border border-slate-800/60">
            <div className="text-slate-400 text-[10px]">
              {isKerr ? "Kerr Photon Region" : "Photon Sphere (r_ph)"}
            </div>
            <div className="text-purple-300 font-bold">
              {isKerr
                ? `[${boundaries.spherical_photon_region_rg[0].toFixed(2)}, ${boundaries.spherical_photon_region_rg[1].toFixed(2)}] rg`
                : "3.00 rg (1.5 rs)"}
            </div>
            <div className="text-[10px] text-purple-400/80">
              {isKerr ? "Continuous Bound Shell" : "Unstable Null Orbit"}
            </div>
          </div>
        </div>
      </div>

      {/* 4. Active Ray Inspector */}
      {selectedTrajectory && (
        <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="font-bold text-slate-200">{selectedTrajectory.label}</span>
            <span
              className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                selectedTrajectory.status === "CAPTURED"
                  ? "bg-rose-500/20 text-rose-300 border border-rose-500/40"
                  : selectedTrajectory.status === "ESCAPED"
                  ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                  : "bg-fuchsia-500/20 text-fuchsia-300 border border-fuchsia-500/40"
              }`}
            >
              {selectedTrajectory.status}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-2 text-[11px] font-mono text-slate-300 pt-1">
            <div>
              <span className="text-slate-500">Screen (α, β):</span> ({selectedTrajectory.alpha_rg.toFixed(1)},{" "}
              {selectedTrajectory.beta_rg.toFixed(1)}) rg
            </div>
            <div>
              <span className="text-slate-500">Closest Approach:</span>{" "}
              {selectedTrajectory.closest_approach_rg !== null
                ? `${selectedTrajectory.closest_approach_rg.toFixed(2)} rg`
                : "Plunge into Horizon"}
            </div>
            <div>
              <span className="text-slate-500">Net Winding Δφ:</span>{" "}
              {(selectedTrajectory.total_phi_change_rad / (2 * Math.PI)).toFixed(2)} revs
            </div>
            <div>
              <span className="text-slate-500">Provenance:</span>{" "}
              {selectedTrajectory.isBackendComputed ? "Python DOP853 (Live)" : "Verified Baseline Fixture"}
            </div>
          </div>
        </div>
      )}

      {/* 5. Ray Bundle Selection List */}
      <div className="space-y-1.5 pt-1">
        <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">
          Numerical Ray Trajectory Bundle ({trajectories.length} paths)
        </div>
        <div className="space-y-1 max-h-36 overflow-y-auto">
          {trajectories.map((t) => (
            <button
              key={t.id}
              onClick={() => onSelectTrajectory(t.id)}
              className={`w-full text-left px-2.5 py-1.5 rounded-lg text-xs font-mono flex items-center justify-between border transition-colors ${
                selectedTrajectoryId === t.id
                  ? "bg-sky-500/20 border-sky-500 text-sky-200 font-bold"
                  : "bg-slate-900/50 border-slate-800 text-slate-400 hover:text-slate-200 hover:border-slate-700"
              }`}
            >
              <div className="flex items-center gap-2 truncate">
                <span
                  className={`w-2 h-2 rounded-full ${
                    t.status === "CAPTURED"
                      ? "bg-rose-500"
                      : t.status === "ESCAPED"
                      ? "bg-emerald-500"
                      : "bg-fuchsia-500"
                  }`}
                />
                <span className="truncate">{t.label}</span>
              </div>
              <span className="text-[10px] opacity-75">{t.status}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}


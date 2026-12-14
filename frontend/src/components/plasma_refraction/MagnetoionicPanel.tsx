"use client";

import React from "react";
import { AlertTriangle } from "lucide-react";
import type { MagnetoionicResponse } from "./types";
import { formatFrequencyHz } from "./types";

interface MagnetoionicPanelProps {
  magnetoionic: MagnetoionicResponse | null;
}

export default function MagnetoionicPanel({ magnetoionic }: MagnetoionicPanelProps) {
  if (!magnetoionic) {
    return (
      <section className="rounded-2xl border border-slate-800/90 bg-slate-900/60 p-4 text-xs font-mono text-slate-400">
        Awaiting live backend magnetoionic Appleton-Hartree evaluation...
      </section>
    );
  }

  const sweep = magnetoionic.angle_sweep || [];
  const validVals = sweep
    .flatMap((pt) => [pt.o_n_squared, pt.x_n_squared])
    .filter((v): v is number => v !== null && Number.isFinite(v) && v >= -1.0 && v <= 4.0);
  const yMin = validVals.length > 0 ? Math.min(0.0, ...validVals) : 0.0;
  const yMax = validVals.length > 0 ? Math.max(1.2, ...validVals) : 1.2;
  const ySpan = Math.max(0.25, yMax - yMin);

  const svgW = 360;
  const svgH = 140;
  const padL = 34;
  const padR = 12;
  const padT = 12;
  const padB = 24;

  const toX = (deg: number) => padL + (deg / 90.0) * (svgW - padL - padR);
  const toY = (n2: number) => padT + ((yMax - n2) / ySpan) * (svgH - padT - padB);

  const buildPath = (pick: (pt: typeof sweep[number]) => number | null) => {
    let d = "";
    let started = false;
    for (const pt of sweep) {
      const val = pick(pt);
      if (val === null || !Number.isFinite(val) || val < yMin - 0.5 || val > yMax + 0.5) {
        started = false;
        continue;
      }
      const x = toX(pt.angle_deg).toFixed(1);
      const y = toY(val).toFixed(1);
      d += `${started ? "L" : "M"} ${x} ${y} `;
      started = true;
    }
    return d.trim();
  };

  const oPath = buildPath((p) => p.o_n_squared);
  const xPath = buildPath((p) => p.x_n_squared);

  return (
    <section
      aria-label="Appleton-Hartree Magnetoionic Mode Diagnostics"
      className="rounded-2xl border border-slate-800/90 bg-slate-900/60 p-4 space-y-3"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-2">
        <h2 className="text-xs font-mono uppercase tracking-wider text-violet-300">
          Local Appleton-Hartree O &amp; X Modes
        </h2>
        <span className="px-2 py-0.5 rounded border border-violet-400/30 bg-violet-500/10 text-[10px] font-mono text-violet-200">
          {magnetoionic.special_case_limit.replace(/_/g, " ")}
        </span>
      </div>

      {magnetoionic.warning && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-xl border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-[11px] font-mono text-amber-200"
        >
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-400" />
          <span>{magnetoionic.warning}</span>
        </div>
      )}

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px] font-mono">
        <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
          <div className="text-slate-400">Plasma X = (nu_p/nu)^2</div>
          <div className="text-cyan-300 font-semibold">{magnetoionic.x_ratio.toExponential(3)}</div>
        </div>
        <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
          <div className="text-slate-400">Cyclotron Y = nu_B/nu</div>
          <div className="text-violet-300 font-semibold">{magnetoionic.y_ratio.toExponential(3)}</div>
        </div>
        <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
          <div className="text-slate-400">nu_B (Electron)</div>
          <div className="text-slate-200 font-semibold">{formatFrequencyHz(magnetoionic.cyclotron_freq_hz)}</div>
        </div>
        <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
          <div className="text-slate-400">|n_O^2 - n_X^2|</div>
          <div className="text-emerald-300 font-semibold">{magnetoionic.anisotropy_ratio.toExponential(3)}</div>
        </div>
      </div>

      {/* Responsive O/X Mode Comparison Table */}
      <div
        tabIndex={0}
        role="region"
        aria-labelledby="ah-ox-table-caption"
        className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950/80"
      >
        <table className="w-full text-left border-collapse text-[11px] font-mono">
          <caption id="ah-ox-table-caption" className="sr-only">
            Comparison of Ordinary and Extraordinary Magnetoionic Modes
          </caption>
          <thead className="bg-slate-900/90 text-slate-400">
            <tr>
              <th scope="col" className="px-3 py-2 border-b border-slate-800">Mode</th>
              <th scope="col" className="px-3 py-2 border-b border-slate-800">n^2</th>
              <th scope="col" className="px-3 py-2 border-b border-slate-800">n_phase</th>
              <th scope="col" className="px-3 py-2 border-b border-slate-800">Status</th>
              <th scope="col" className="px-3 py-2 border-b border-slate-800">Walkoff (deg)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70 text-slate-200">
            {[magnetoionic.o_mode, magnetoionic.x_mode].map((m) => (
              <tr key={m.mode_name}>
                <th scope="row" className="px-3 py-2 font-semibold text-sky-300 whitespace-nowrap">
                  {m.mode_name}
                </th>
                <td className="px-3 py-2 tabular-nums">
                  {m.n_squared !== null ? m.n_squared.toFixed(6) : "Inf"}
                </td>
                <td className="px-3 py-2 tabular-nums">
                  {m.refractive_index !== null ? m.refractive_index.toFixed(6) : "Cutoff"}
                </td>
                <td className="px-3 py-2 whitespace-nowrap">
                  {m.at_resonance ? (
                    <span className="text-rose-400">Resonance</span>
                  ) : m.cutoff_reached || !m.propagating ? (
                    <span className="text-amber-400">Cutoff</span>
                  ) : (
                    <span className="text-emerald-400">Propagating</span>
                  )}
                </td>
                <td className="px-3 py-2 tabular-nums">
                  {m.group_walkoff_rad !== null ? `${((m.group_walkoff_rad * 180) / Math.PI).toFixed(4)} deg` : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Angular sweep SVG plot */}
      {sweep.length > 0 && (
        <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-3">
          <div className="flex items-center justify-between text-[11px] font-mono text-slate-400 mb-1.5">
            <span>Anisotropy Sweep: n^2 vs theta_B (0..90 deg)</span>
            <div className="flex gap-3">
              <span className="text-sky-400">O-mode</span>
              <span className="text-amber-400">X-mode</span>
            </div>
          </div>
          <svg
            viewBox={`0 0 ${svgW} ${svgH}`}
            className="w-full h-36"
            role="img"
            aria-label="Appleton-Hartree O and X mode refractive index squared versus propagation angle"
          >
            <line x1={padL} y1={toY(1.0)} x2={svgW - padR} y2={toY(1.0)} stroke="#334155" strokeDasharray="3 3" />
            <line x1={padL} y1={padT} x2={padL} y2={svgH - padB} stroke="#475569" />
            <line x1={padL} y1={svgH - padB} x2={svgW - padR} y2={svgH - padB} stroke="#475569" />
            <text x={4} y={toY(1.0) + 3} fill="#94a3b8" fontSize="9" fontFamily="monospace">
              1.0
            </text>
            <text x={padL} y={svgH - 6} fill="#94a3b8" fontSize="9" fontFamily="monospace">
              0 deg
            </text>
            <text x={toX(45) - 14} y={svgH - 6} fill="#94a3b8" fontSize="9" fontFamily="monospace">
              45 deg
            </text>
            <text x={svgW - padR - 30} y={svgH - 6} fill="#94a3b8" fontSize="9" fontFamily="monospace">
              90 deg
            </text>
            {oPath && <path d={oPath} fill="none" stroke="#38bdf8" strokeWidth="2" />}
            {xPath && <path d={xPath} fill="none" stroke="#fbbf24" strokeWidth="2" />}
            <line
              x1={toX(Math.min(90, magnetoionic.propagation_angle_deg))}
              y1={padT}
              x2={toX(Math.min(90, magnetoionic.propagation_angle_deg))}
              y2={svgH - padB}
              stroke="#a78bfa"
              strokeWidth="1"
              strokeDasharray="2 2"
            />
          </svg>
        </div>
      )}
    </section>
  );
}

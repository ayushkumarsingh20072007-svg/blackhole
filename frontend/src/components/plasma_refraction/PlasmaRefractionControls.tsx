"use client";

import React from "react";
import type { ColdPlasmaProfileKind, PlasmaRefractionParams } from "./types";

interface PlasmaRefractionControlsProps {
  params: PlasmaRefractionParams;
  onChange: (partial: Partial<PlasmaRefractionParams>) => void;
  onRunTrace: () => void;
  isLoading: boolean;
}

const FREQ_PRESETS: Array<{ label: string; hz: number }> = [
  { label: "300 MHz (Sub-GHz)", hz: 3.0e8 },
  { label: "800 MHz (Cutoff Demo)", hz: 8.0e8 },
  { label: "1.4 GHz (L-Band)", hz: 1.4e9 },
  { label: "5.0 GHz (C-Band)", hz: 5.0e9 },
  { label: "22 GHz (K-Band)", hz: 2.2e10 },
];

export default function PlasmaRefractionControls({
  params,
  onChange,
  onRunTrace,
  isLoading,
}: PlasmaRefractionControlsProps) {
  const densityMantissa = Math.log10(Math.max(1e4, params.electron_density_cm3));
  const freqGHz = params.asymptotic_freq_hz / 1e9;

  return (
    <section
      aria-label="Plasma Refraction Simulation Controls"
      className="rounded-2xl border border-slate-800/90 bg-slate-900/60 p-4 space-y-4"
      style={{ colorScheme: "dark" }}
    >
      <div className="flex items-center justify-between border-b border-slate-800 pb-2.5">
        <h2 className="text-xs font-mono uppercase tracking-wider text-cyan-300">
          Dispersion &amp; Trajectory Parameters
        </h2>
        <button
          type="button"
          onClick={onRunTrace}
          disabled={isLoading}
          className="px-3 py-1 rounded-lg bg-cyan-500/20 hover:bg-cyan-500/30 border border-cyan-400/40 text-xs font-mono text-cyan-200 disabled:opacity-50 transition-colors"
        >
          {isLoading ? "Tracing..." : "Recompute Ray"}
        </button>
      </div>

      {/* Quick frequency presets */}
      <div className="space-y-1.5">
        <span className="block text-[11px] font-mono text-slate-400">
          Asymptotic Observing Frequency Presets
        </span>
        <div className="flex flex-wrap gap-1.5">
          {FREQ_PRESETS.map((p) => {
            const active = Math.abs(params.asymptotic_freq_hz - p.hz) / p.hz < 0.02;
            return (
              <button
                key={p.label}
                type="button"
                onClick={() => onChange({ asymptotic_freq_hz: p.hz })}
                className={`px-2 py-1 rounded text-[11px] font-mono border transition-colors ${
                  active
                    ? "bg-amber-500/20 border-amber-400 text-amber-200"
                    : "bg-slate-950/70 border-slate-800 text-slate-300 hover:border-slate-700"
                }`}
              >
                {p.label}
              </button>
            );
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 text-xs">
        <div>
          <label htmlFor="pr-profile" className="block text-[11px] font-mono text-slate-300 mb-1">
            Plasma Density Profile
          </label>
          <select
            id="pr-profile"
            value={params.profile_type}
            onChange={(e) => onChange({ profile_type: e.target.value as ColdPlasmaProfileKind })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs font-mono text-slate-100"
          >
            <option value="power_law_halo">Power-Law Halo (n_e ~ r^-k)</option>
            <option value="uniform_medium">Uniform Medium (Perlick Benchmark)</option>
            <option value="vacuum">Vacuum Baseline (n_e = 0)</option>
          </select>
        </div>

        <div>
          <label htmlFor="pr-freq-ghz" className="flex justify-between text-[11px] font-mono text-slate-300 mb-1">
            <span>Asymptotic Frequency</span>
            <span className="text-amber-300">{freqGHz.toFixed(2)} GHz</span>
          </label>
          <input
            id="pr-freq-ghz"
            type="range"
            min={0.2}
            max={25.0}
            step={0.1}
            value={freqGHz}
            onChange={(e) => onChange({ asymptotic_freq_hz: Number(e.target.value) * 1e9 })}
            className="w-full accent-amber-400 cursor-pointer"
          />
        </div>

        <div>
          <label htmlFor="pr-density" className="flex justify-between text-[11px] font-mono text-slate-300 mb-1">
            <span>Reference n_e [log10 cm^-3]</span>
            <span className="text-cyan-300">10^{densityMantissa.toFixed(2)}</span>
          </label>
          <input
            id="pr-density"
            type="range"
            min={5.0}
            max={10.5}
            step={0.1}
            value={densityMantissa}
            onChange={(e) => onChange({ electron_density_cm3: 10 ** Number(e.target.value) })}
            className="w-full accent-cyan-400 cursor-pointer"
          />
        </div>

        <div>
          <label htmlFor="pr-impact" className="flex justify-between text-[11px] font-mono text-slate-300 mb-1">
            <span>Impact Parameter b</span>
            <span className="text-sky-300">{params.impact_parameter_rs.toFixed(2)} r_s</span>
          </label>
          <input
            id="pr-impact"
            type="range"
            min={1.8}
            max={7.5}
            step={0.05}
            value={params.impact_parameter_rs}
            onChange={(e) => onChange({ impact_parameter_rs: Number(e.target.value) })}
            className="w-full accent-sky-400 cursor-pointer"
          />
        </div>

        <div>
          <label htmlFor="pr-radius" className="flex justify-between text-[11px] font-mono text-slate-300 mb-1">
            <span>Local Eval Radius r</span>
            <span className="text-emerald-300">{params.local_eval_radius_rg.toFixed(1)} r_g</span>
          </label>
          <input
            id="pr-radius"
            type="range"
            min={2.2}
            max={30.0}
            step={0.2}
            value={params.local_eval_radius_rg}
            onChange={(e) => onChange({ local_eval_radius_rg: Number(e.target.value) })}
            className="w-full accent-emerald-400 cursor-pointer"
          />
        </div>

        <div>
          <label htmlFor="pr-bfield" className="flex justify-between text-[11px] font-mono text-slate-300 mb-1">
            <span>Local Magnetic Field |B|</span>
            <span className="text-violet-300">{params.magnetic_field_gauss.toFixed(1)} G</span>
          </label>
          <input
            id="pr-bfield"
            type="range"
            min={0.0}
            max={500.0}
            step={5.0}
            value={params.magnetic_field_gauss}
            onChange={(e) => onChange({ magnetic_field_gauss: Number(e.target.value) })}
            className="w-full accent-violet-400 cursor-pointer"
          />
        </div>

        <div>
          <label htmlFor="pr-angle" className="flex justify-between text-[11px] font-mono text-slate-300 mb-1">
            <span>Magnetoionic Angle theta_B</span>
            <span className="text-violet-300">{params.propagation_angle_deg.toFixed(0)} deg</span>
          </label>
          <input
            id="pr-angle"
            type="range"
            min={0}
            max={90}
            step={1}
            value={params.propagation_angle_deg}
            onChange={(e) => onChange({ propagation_angle_deg: Number(e.target.value) })}
            className="w-full accent-violet-400 cursor-pointer"
          />
        </div>

        <div className="flex items-center pt-4">
          <label htmlFor="pr-bundle-toggle" className="inline-flex items-center gap-2 cursor-pointer text-xs font-mono text-slate-200">
            <input
              id="pr-bundle-toggle"
              type="checkbox"
              checked={params.show_bundle}
              onChange={(e) => onChange({ show_bundle: e.target.checked })}
              className="w-4 h-4 accent-amber-400 rounded"
            />
            <span>Overlay Vacuum vs Plasma Lensing Bundle</span>
          </label>
        </div>
      </div>
    </section>
  );
}

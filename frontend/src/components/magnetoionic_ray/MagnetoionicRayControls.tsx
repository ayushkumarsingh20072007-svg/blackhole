"use client";

import React from "react";
import type {
  DensityProfileKind,
  MagneticFieldKind,
  MagnetoionicMode,
  MagnetoionicRayParams,
} from "./types";

interface MagnetoionicRayControlsProps {
  params: MagnetoionicRayParams;
  onChange: (partial: Partial<MagnetoionicRayParams>) => void;
  onRunTrace: () => void;
  isLoading: boolean;
}

const FREQ_PRESETS: Array<{ label: string; hz: number }> = [
  { label: "45 MHz (X-Cutoff Edge)", hz: 4.5e7 },
  { label: "60 MHz (Strong O/X Split)", hz: 6.0e7 },
  { label: "150 MHz (VHF)", hz: 1.5e8 },
  { label: "1.4 GHz (High-Freq Limit)", hz: 1.4e9 },
];

export default function MagnetoionicRayControls({
  params,
  onChange,
  onRunTrace,
  isLoading,
}: MagnetoionicRayControlsProps) {
  const densityExp = Math.log10(Math.max(1e4, params.electron_density_cm3));
  const freqMHz = params.asymptotic_freq_hz / 1e6;

  return (
    <section
      aria-label="Schwarzschild Magnetoionic Ray Tracing Controls"
      className="rounded-2xl border border-slate-800/90 bg-slate-900/60 p-4 space-y-4"
      style={{ colorScheme: "dark" }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-2.5">
        <div className="flex items-center gap-2">
          <h2 className="text-xs font-mono uppercase tracking-wider text-sky-300">
            Characteristic Mode &amp; B-Field Configuration
          </h2>
          <div className="inline-flex rounded-lg border border-slate-700 bg-slate-950 p-0.5">
            {(["O", "X"] as MagnetoionicMode[]).map((m) => (
              <button
                key={m}
                type="button"
                aria-pressed={params.mode === m}
                onClick={() => onChange({ mode: m })}
                className={`px-2.5 py-0.5 rounded-md text-xs font-mono transition-colors ${
                  params.mode === m
                    ? m === "O"
                      ? "bg-sky-500/25 text-sky-200 border border-sky-400/50"
                      : "bg-rose-500/25 text-rose-200 border border-rose-400/50"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {m}-mode
              </button>
            ))}
          </div>
        </div>
        <button
          type="button"
          onClick={onRunTrace}
          disabled={isLoading}
          className="px-3 py-1 rounded-lg bg-sky-500/20 hover:bg-sky-500/30 border border-sky-400/40 text-xs font-mono text-sky-200 disabled:opacity-50"
        >
          {isLoading ? "Tracing..." : "Recompute O/X Rays"}
        </button>
      </div>

      {/* Presets */}
      <div className="flex flex-wrap gap-1.5">
        {FREQ_PRESETS.map((p) => {
          const active = Math.abs(params.asymptotic_freq_hz - p.hz) / p.hz < 0.03;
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

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 text-xs">
        <div>
          <label htmlFor="m20-field-type" className="block text-[11px] font-mono text-slate-300 mb-1">
            Schwarzschild Magnetic Field Model
          </label>
          <select
            id="m20-field-type"
            value={params.field_type}
            onChange={(e) => onChange({ field_type: e.target.value as MagneticFieldKind })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs font-mono text-slate-100"
          >
            <option value="monopole_spiral">Split-Monopole + Spiral (div B = 0)</option>
            <option value="vertical_dipole">Vertical Dipole (theta_B = 90 deg, r^-3)</option>
            <option value="constant_local">Constant-|B| Local Test Field</option>
          </select>
        </div>

        <div>
          <label htmlFor="m20-profile" className="block text-[11px] font-mono text-slate-300 mb-1">
            Electron Density Profile
          </label>
          <select
            id="m20-profile"
            value={params.profile_type}
            onChange={(e) => {
              const p = e.target.value as DensityProfileKind;
              onChange({
                profile_type: p,
                outer_taper_rg: p === "uniform_medium" ? null : 45.0,
              });
            }}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs font-mono text-slate-100"
          >
            <option value="power_law_halo">Power-Law Halo (n_e ~ r^-2)</option>
            <option value="uniform_medium">Uniform Slab (Constant n_e)</option>
            <option value="vacuum">Vacuum Baseline (n_e = 0)</option>
          </select>
        </div>

        <div>
          <label htmlFor="m20-freq" className="flex justify-between text-[11px] font-mono text-slate-300 mb-1">
            <span>Observing Frequency nu_inf</span>
            <span className="text-amber-300">{freqMHz.toFixed(1)} MHz</span>
          </label>
          <input
            id="m20-freq"
            type="range"
            min={35}
            max={400}
            step={5}
            value={Math.min(400, freqMHz)}
            onChange={(e) => onChange({ asymptotic_freq_hz: Number(e.target.value) * 1e6 })}
            className="w-full accent-amber-400 cursor-pointer"
          />
        </div>

        <div>
          <label htmlFor="m20-density" className="flex justify-between text-[11px] font-mono text-slate-300 mb-1">
            <span>Reference n_e [log10 cm^-3]</span>
            <span className="text-cyan-300">10^{densityExp.toFixed(2)}</span>
          </label>
          <input
            id="m20-density"
            type="range"
            min={5.0}
            max={8.2}
            step={0.05}
            value={Math.min(8.2, densityExp)}
            onChange={(e) => onChange({ electron_density_cm3: 10 ** Number(e.target.value) })}
            className="w-full accent-cyan-400 cursor-pointer"
          />
        </div>

        <div>
          <label htmlFor="m20-b0" className="flex justify-between text-[11px] font-mono text-slate-300 mb-1">
            <span>Signed Field B_0 (at r_ref=4 r_g)</span>
            <span className="text-rose-300">{params.b0_gauss.toFixed(1)} G</span>
          </label>
          <input
            id="m20-b0"
            type="range"
            min={-25}
            max={25}
            step={0.5}
            value={params.b0_gauss}
            onChange={(e) => onChange({ b0_gauss: Number(e.target.value) })}
            className="w-full accent-rose-400 cursor-pointer"
          />
        </div>

        <div>
          <label htmlFor="m20-pitch" className="flex justify-between text-[11px] font-mono text-slate-300 mb-1">
            <span>Spiral Pitch psi_B / Tilt chi_B</span>
            <span className="text-violet-300">
              {params.azimuthal_pitch_deg.toFixed(0)} deg / {params.polar_tilt_deg.toFixed(0)} deg
            </span>
          </label>
          <div className="grid grid-cols-2 gap-2">
            <input
              id="m20-pitch"
              type="range"
              aria-label="Azimuthal pitch angle psi_B in degrees"
              min={0}
              max={90}
              step={5}
              value={params.azimuthal_pitch_deg}
              onChange={(e) => onChange({ azimuthal_pitch_deg: Number(e.target.value) })}
              className="w-full accent-violet-400 cursor-pointer"
            />
            <input
              id="m20-tilt"
              type="range"
              aria-label="Polar tilt angle chi_B in degrees"
              min={-45}
              max={45}
              step={5}
              value={params.polar_tilt_deg}
              onChange={(e) => onChange({ polar_tilt_deg: Number(e.target.value) })}
              className="w-full accent-violet-400 cursor-pointer"
            />
          </div>
        </div>

        <div>
          <label htmlFor="m20-impact" className="flex justify-between text-[11px] font-mono text-slate-300 mb-1">
            <span>Impact Parameter b</span>
            <span className="text-sky-300">{params.impact_parameter_rs.toFixed(2)} r_s</span>
          </label>
          <input
            id="m20-impact"
            type="range"
            min={0.0}
            max={6.5}
            step={0.1}
            value={params.impact_parameter_rs}
            onChange={(e) => onChange({ impact_parameter_rs: Number(e.target.value) })}
            className="w-full accent-sky-400 cursor-pointer"
          />
        </div>

        <div>
          <label htmlFor="m20-mass" className="flex justify-between text-[11px] font-mono text-slate-300 mb-1">
            <span>Schwarzschild Mass M</span>
            <span className="text-emerald-300">{params.mass_solar.toFixed(0)} M_sun</span>
          </label>
          <input
            id="m20-mass"
            type="range"
            min={5}
            max={100}
            step={5}
            value={params.mass_solar}
            onChange={(e) => onChange({ mass_solar: Number(e.target.value) })}
            className="w-full accent-emerald-400 cursor-pointer"
          />
        </div>

        <div className="sm:col-span-2 flex items-center pt-1">
          <label htmlFor="m20-bundle" className="inline-flex items-center gap-2 cursor-pointer text-xs font-mono text-slate-200">
            <input
              id="m20-bundle"
              type="checkbox"
              checked={params.show_bundle}
              onChange={(e) => onChange({ show_bundle: e.target.checked })}
              className="w-4 h-4 accent-sky-400 rounded"
            />
            <span>Overlay Multi-Ray O vs X Deflection Bundle</span>
          </label>
        </div>
      </div>
    </section>
  );
}

"use client";

import React, { useId } from "react";
import { RotateCcw, Sliders } from "lucide-react";

import type {
  CoupledPolarizationParams,
  CoupledTransferModelKind,
  DensityProfileKind,
  MagneticFieldKind,
  MagnetoionicMode,
  SweepParameterKind,
} from "./types";

interface Props {
  params: CoupledPolarizationParams;
  onChange: (next: CoupledPolarizationParams) => void;
  onReset: () => void;
  isLoading: boolean;
}

const PRESETS: Array<{ label: string; patch: Partial<CoupledPolarizationParams> }> = [
  {
    label: "QT Mode Coupling (3.5 GHz)",
    patch: {
      carrier_mode: "O",
      transfer_model: "cold_exact_ah",
      asymptotic_freq_hz: 3.5e9,
      electron_density_cm3: 1.0e8,
      profile_type: "power_law_halo",
      field_type: "monopole_spiral",
      b0_gauss: 30.0,
      azimuthal_pitch_deg: 35.0,
      polar_tilt_deg: 18.0,
      impact_parameter_rs: 3.8,
      starting_radius_rs: 15.0,
      linear_pol_fraction: 0.95,
      evpa_deg: 0.0,
      circular_pol_fraction: 0.0,
    },
  },
  {
    label: "Faraday Conversion (Strong B)",
    patch: {
      carrier_mode: "X",
      transfer_model: "cold_exact_ah",
      asymptotic_freq_hz: 2.2e9,
      electron_density_cm3: 1.2e8,
      profile_type: "power_law_halo",
      field_type: "monopole_spiral",
      b0_gauss: 65.0,
      azimuthal_pitch_deg: 65.0,
      polar_tilt_deg: 28.0,
      impact_parameter_rs: 3.4,
      starting_radius_rs: 15.0,
      linear_pol_fraction: 0.9,
      evpa_deg: 35.0,
      circular_pol_fraction: 0.0,
    },
  },
  {
    label: "Weak-Dispersion Limit (230 GHz)",
    patch: {
      carrier_mode: "O",
      transfer_model: "cold_exact_ah",
      asymptotic_freq_hz: 230.0e9,
      electron_density_cm3: 1.0e8,
      profile_type: "power_law_halo",
      field_type: "monopole_spiral",
      b0_gauss: 25.0,
      azimuthal_pitch_deg: 35.0,
      polar_tilt_deg: 0.0,
      impact_parameter_rs: 4.0,
      starting_radius_rs: 15.0,
      linear_pol_fraction: 1.0,
      evpa_deg: 15.0,
      circular_pol_fraction: 0.0,
    },
  },
  {
    label: "Unmagnetized Refracting (B=0)",
    patch: {
      carrier_mode: "O",
      transfer_model: "cold_exact_ah",
      asymptotic_freq_hz: 3.0e8,
      electron_density_cm3: 1.5e8,
      profile_type: "power_law_halo",
      field_type: "monopole_spiral",
      b0_gauss: 0.0,
      polar_tilt_deg: 0.0,
      impact_parameter_rs: 3.6,
      starting_radius_rs: 15.0,
      linear_pol_fraction: 0.85,
      evpa_deg: 25.0,
      circular_pol_fraction: 0.1,
    },
  },
];

export default function CoupledPolarizationControls({ params, onChange, onReset, isLoading }: Props) {
  const uid = useId();

  const update = (patch: Partial<CoupledPolarizationParams>) => {
    const merged = { ...params, ...patch };
    // Guard total polarization fraction <= 1.0 interactively
    const maxCirc = Math.sqrt(Math.max(0.0, 1.0 - merged.linear_pol_fraction ** 2));
    if (Math.abs(merged.circular_pol_fraction) > maxCirc) {
      merged.circular_pol_fraction = Math.sign(merged.circular_pol_fraction) * Number(maxCirc.toFixed(3));
    }
    onChange(merged);
  };

  const freqGhz = params.asymptotic_freq_hz / 1e9;
  const densityExp = params.electron_density_cm3 > 0 ? Math.log10(params.electron_density_cm3) : 0;

  return (
    <section
      aria-label="Coupled Polarization Simulation Controls"
      className="bg-slate-900/75 border border-slate-800 rounded-2xl p-5 space-y-5 shadow-xl [color-scheme:dark] accent-cyan-400"
    >
      <div className="flex items-center justify-between border-b border-slate-800 pb-3">
        <div className="flex items-center gap-2">
          <Sliders className="w-4 h-4 text-cyan-400" />
          <h2 className="text-sm font-bold tracking-wide text-slate-100 uppercase">
            Coupled Transfer Parameters
          </h2>
        </div>
        <button
          type="button"
          onClick={onReset}
          disabled={isLoading}
          className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg border border-slate-700 bg-slate-800/80 text-slate-300 hover:text-white hover:border-cyan-500/50 transition-colors"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          Reset
        </button>
      </div>

      {/* Physical Benchmarks */}
      <div className="space-y-2">
        <div className="text-[11px] font-mono uppercase tracking-wider text-slate-400">
          Scientific Benchmark Presets
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
          {PRESETS.map((p) => (
            <button
              key={p.label}
              type="button"
              onClick={() => update(p.patch)}
              className="text-left text-[11px] px-2.5 py-2 rounded-lg border border-slate-800 bg-slate-950/70 text-slate-300 hover:border-cyan-500/50 hover:text-cyan-200 transition-colors"
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {/* Carrier Ray & Transfer Model */}
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label htmlFor={`${uid}-carrier`} className="block text-[11px] text-slate-400 mb-1">
            Carrier Ray Branch
          </label>
          <select
            id={`${uid}-carrier`}
            value={params.carrier_mode}
            onChange={(e) => update({ carrier_mode: e.target.value as MagnetoionicMode })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-100"
          >
            <option value="O">O-Mode (Ordinary)</option>
            <option value="X">X-Mode (Extraordinary)</option>
          </select>
        </div>

        <div>
          <label htmlFor={`${uid}-model`} className="block text-[11px] text-slate-400 mb-1">
            Transfer Model
          </label>
          <select
            id={`${uid}-model`}
            value={params.transfer_model}
            onChange={(e) => update({ transfer_model: e.target.value as CoupledTransferModelKind })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-100"
          >
            <option value="cold_exact_ah">Cold Exact Appleton–Hartree</option>
            <option value="cold_weak_dispersion">Cold Weak-Dispersion Limit</option>
            <option value="thermal_high_freq_approx">High-Freq Thermal Approx</option>
          </select>
        </div>
      </div>

      {/* Frequency & Ray Geometry */}
      <div className="space-y-3 pt-1 border-t border-slate-800/80">
        <div>
          <div className="flex justify-between text-xs mb-1">
            <label htmlFor={`${uid}-freq`} className="text-slate-300">
              Observer Frequency ν∞
            </label>
            <span className="font-mono text-cyan-300">{freqGhz >= 10 ? freqGhz.toFixed(1) : freqGhz.toFixed(2)} GHz</span>
          </div>
          <input
            id={`${uid}-freq`}
            type="range"
            min={-0.6}
            max={2.4}
            step={0.02}
            value={Math.log10(Math.max(0.25, freqGhz))}
            onChange={(e) => update({ asymptotic_freq_hz: Math.pow(10, parseFloat(e.target.value)) * 1e9 })}
            className="w-full"
          />
        </div>

        <div>
          <div className="flex justify-between text-xs mb-1">
            <label htmlFor={`${uid}-impact`} className="text-slate-300">
              Impact Parameter b / r_s
            </label>
            <span className="font-mono text-cyan-300">{params.impact_parameter_rs.toFixed(2)} r_s</span>
          </div>
          <input
            id={`${uid}-impact`}
            type="range"
            min={2.65}
            max={8.0}
            step={0.05}
            value={params.impact_parameter_rs}
            onChange={(e) => update({ impact_parameter_rs: parseFloat(e.target.value) })}
            className="w-full"
          />
        </div>

        <div>
          <div className="flex justify-between text-xs mb-1">
            <label htmlFor={`${uid}-density`} className="text-slate-300">
              Electron Density n_e0 (cm⁻³)
            </label>
            <span className="font-mono text-emerald-300">
              {params.profile_type === "vacuum" ? "0" : `10^${densityExp.toFixed(1)}`}
            </span>
          </div>
          <input
            id={`${uid}-density`}
            type="range"
            min={5.0}
            max={8.8}
            step={0.1}
            disabled={params.profile_type === "vacuum"}
            value={Math.max(5.0, densityExp || 7.0)}
            onChange={(e) => update({ electron_density_cm3: Math.pow(10, parseFloat(e.target.value)) })}
            className="w-full disabled:opacity-40"
          />
        </div>
      </div>

      {/* Magnetic Field Model */}
      <div className="space-y-3 pt-1 border-t border-slate-800/80">
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label htmlFor={`${uid}-prof`} className="block text-[11px] text-slate-400 mb-1">
              Density Profile
            </label>
            <select
              id={`${uid}-prof`}
              value={params.profile_type}
              onChange={(e) => update({ profile_type: e.target.value as DensityProfileKind })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-100"
            >
              <option value="power_law_halo">Power-Law Halo (r^-2)</option>
              <option value="uniform_medium">Uniform Slab (Benchmark)</option>
              <option value="vacuum">Vacuum (n_e = 0)</option>
            </select>
          </div>
          <div>
            <label htmlFor={`${uid}-bfield`} className="block text-[11px] text-slate-400 mb-1">
              Magnetic Topology
            </label>
            <select
              id={`${uid}-bfield`}
              value={params.field_type}
              onChange={(e) => update({ field_type: e.target.value as MagneticFieldKind })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-100"
            >
              <option value="monopole_spiral">Split-Monopole Spiral</option>
              <option value="vertical_dipole">Vertical Dipole (Equat.)</option>
              <option value="constant_local">Constant Local (Toy)</option>
            </select>
          </div>
        </div>

        <div>
          <div className="flex justify-between text-xs mb-1">
            <label htmlFor={`${uid}-b0`} className="text-slate-300">
              Magnetic Field B₀ (signed)
            </label>
            <span className="font-mono text-amber-300">{params.b0_gauss.toFixed(1)} G</span>
          </div>
          <input
            id={`${uid}-b0`}
            type="range"
            min={-80}
            max={80}
            step={1}
            value={params.b0_gauss}
            onChange={(e) => update({ b0_gauss: parseFloat(e.target.value) })}
            className="w-full"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <div className="flex justify-between text-[11px] mb-1">
              <label htmlFor={`${uid}-pitch`} className="text-slate-400">
                Azimuth Pitch
              </label>
              <span className="font-mono text-amber-200">{params.azimuthal_pitch_deg.toFixed(0)}°</span>
            </div>
            <input
              id={`${uid}-pitch`}
              type="range"
              min={-90}
              max={90}
              step={5}
              value={params.azimuthal_pitch_deg}
              onChange={(e) => update({ azimuthal_pitch_deg: parseFloat(e.target.value) })}
              className="w-full"
            />
          </div>

          <div>
            <div className="flex justify-between text-[11px] mb-1">
              <label htmlFor={`${uid}-tilt`} className="text-slate-400">
                Polar Tilt
              </label>
              <span className="font-mono text-amber-200">{params.polar_tilt_deg.toFixed(0)}°</span>
            </div>
            <input
              id={`${uid}-tilt`}
              type="range"
              min={-60}
              max={60}
              step={3}
              value={params.polar_tilt_deg}
              onChange={(e) => update({ polar_tilt_deg: parseFloat(e.target.value) })}
              className="w-full"
            />
          </div>
        </div>
      </div>

      {/* Initial Stokes Polarization */}
      <div className="space-y-3 pt-1 border-t border-slate-800/80">
        <div className="text-[11px] font-mono uppercase tracking-wider text-slate-400">
          Initial Launch Stokes State
        </div>

        <div>
          <div className="flex justify-between text-xs mb-1">
            <label htmlFor={`${uid}-pl`} className="text-slate-300">
              Linear Fraction P_L
            </label>
            <span className="font-mono text-sky-300">{(params.linear_pol_fraction * 100).toFixed(0)}%</span>
          </div>
          <input
            id={`${uid}-pl`}
            type="range"
            min={0}
            max={1}
            step={0.05}
            value={params.linear_pol_fraction}
            onChange={(e) => update({ linear_pol_fraction: parseFloat(e.target.value) })}
            className="w-full"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <div className="flex justify-between text-[11px] mb-1">
              <label htmlFor={`${uid}-evpa`} className="text-slate-400">
                Initial EVPA χ₀
              </label>
              <span className="font-mono text-sky-200">{params.evpa_deg.toFixed(0)}°</span>
            </div>
            <input
              id={`${uid}-evpa`}
              type="range"
              min={-90}
              max={90}
              step={5}
              value={params.evpa_deg}
              onChange={(e) => update({ evpa_deg: parseFloat(e.target.value) })}
              className="w-full"
            />
          </div>

          <div>
            <div className="flex justify-between text-[11px] mb-1">
              <label htmlFor={`${uid}-pv`} className="text-slate-400">
                Circular P_V
              </label>
              <span className="font-mono text-rose-300">{params.circular_pol_fraction.toFixed(2)}</span>
            </div>
            <input
              id={`${uid}-pv`}
              type="range"
              min={-1}
              max={1}
              step={0.05}
              value={params.circular_pol_fraction}
              onChange={(e) => update({ circular_pol_fraction: parseFloat(e.target.value) })}
              className="w-full"
            />
          </div>
        </div>
      </div>

      {/* Comparison & Sweep Options */}
      <div className="space-y-2.5 pt-1 border-t border-slate-800/80 text-xs">
        <div className="flex flex-col gap-2">
          <label htmlFor={`${uid}-cmp-weak`} className="inline-flex items-center gap-2 text-slate-300 cursor-pointer">
            <input
              id={`${uid}-cmp-weak`}
              type="checkbox"
              checked={params.compare_weak_dispersion}
              onChange={(e) => update({ compare_weak_dispersion: e.target.checked })}
            />
            <span>Overlay Weak-Dispersion Approximation</span>
          </label>
          <label htmlFor={`${uid}-cmp-vac`} className="inline-flex items-center gap-2 text-slate-300 cursor-pointer">
            <input
              id={`${uid}-cmp-vac`}
              type="checkbox"
              checked={params.compare_vacuum}
              onChange={(e) => update({ compare_vacuum: e.target.checked })}
            />
            <span>Overlay Vacuum Geodesic Reference</span>
          </label>
        </div>

        <div>
          <label htmlFor={`${uid}-sweep`} className="block text-[11px] text-slate-400 mb-1">
            Sweep Axis
          </label>
          <select
            id={`${uid}-sweep`}
            value={params.sweep_parameter}
            onChange={(e) => update({ sweep_parameter: e.target.value as SweepParameterKind })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-100"
          >
            <option value="frequency_hz">Frequency ν∞ (λ² RM scaling)</option>
            <option value="b0_gauss">Magnetic Field B₀ (Sign reversal & conversion)</option>
            <option value="impact_parameter_rg">Impact Parameter b / r_s (Periapsis depth)</option>
          </select>
        </div>
      </div>
    </section>
  );
}

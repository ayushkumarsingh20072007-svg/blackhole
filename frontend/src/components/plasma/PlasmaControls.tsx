"use client";

import React from "react";
import { Compass, Flame, Magnet, Palette, Play, Radio, Sliders, Square } from "lucide-react";
import type {
  MagnetizedPlasmaImageResult,
  MagnetizedPlasmaParameters,
  PlasmaApproximationMode,
  PlasmaDistribution,
  PlasmaMagneticGeometry,
  PlasmaViewChannel,
} from "./types";

interface PlasmaControlsProps {
  params: MagnetizedPlasmaParameters;
  result: MagnetizedPlasmaImageResult | null;
  channel: PlasmaViewChannel;
  isLoading: boolean;
  onChangeParams: (partial: Partial<MagnetizedPlasmaParameters>) => void;
  onChangeChannel: (ch: PlasmaViewChannel) => void;
  onTriggerRender: () => void;
  onCancelRender: () => void;
}

export default function PlasmaControls({
  params,
  channel,
  isLoading,
  onChangeParams,
  onChangeChannel,
  onTriggerRender,
  onCancelRender,
}: PlasmaControlsProps) {
  const wavelengthMm = (299.792458 / Math.max(0.001, params.observing_frequency_ghz)).toFixed(2);
  const logNe = Math.log10(Math.max(1.0, params.electron_density_cm3));
  const logTe = Math.log10(Math.max(1e4, params.electron_temperature_k));

  return (
    <div className="bg-slate-950/85 border border-slate-800/85 rounded-2xl p-4 space-y-4 shadow-2xl">
      <div className="flex items-center justify-between pb-2.5 border-b border-slate-800/70">
        <h2 className="font-mono text-xs uppercase tracking-wider text-slate-200 font-bold flex items-center gap-2">
          <Sliders className="w-4 h-4 text-emerald-400" />
          <span>Magnetized Plasma Transfer Controls</span>
        </h2>
        <div className="flex items-center gap-2">
          {isLoading && (
            <button
              type="button"
              onClick={onCancelRender}
              className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-rose-500/20 border border-rose-500/40 text-rose-300 font-mono text-xs font-bold hover:bg-rose-500/30 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-rose-400"
            >
              <Square className="w-3 h-3" />
              <span>Cancel</span>
            </button>
          )}
          <button
            type="button"
            onClick={onTriggerRender}
            disabled={isLoading}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-mono text-xs font-bold transition-colors disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-300"
          >
            <Play className="w-3.5 h-3.5" />
            <span>{isLoading ? "Transferring..." : "Render Plasma"}</span>
          </button>
        </div>
      </div>

      {/* 1. Channel Selector */}
      <div className="space-y-1.5">
        <label htmlFor="plasma-channel" className="text-xs font-mono text-slate-300 font-semibold flex items-center gap-1.5">
          <Palette className="w-3.5 h-3.5 text-amber-400" />
          Display Channel
        </label>
        <select
          id="plasma-channel"
          value={channel}
          onChange={(e) => onChangeChannel(e.target.value as PlasmaViewChannel)}
          className="w-full px-2.5 py-2 text-xs font-mono rounded-lg bg-slate-900 border border-slate-700 text-slate-100"
        >
          <option value="plasma_i_ticks">Intensity I + Plasma EVPA Vectors</option>
          <option value="vacuum_vs_plasma">Vacuum (Gold) vs Plasma (Cyan) EVPA Overlay</option>
          <option value="faraday_rotation">Faraday Rotation Map (Δχ = χ_pla − χ_vac)</option>
          <option value="faraday_conversion">Faraday Conversion Map (Stokes V / I)</option>
          <option value="pol_fraction">Linear Polarization Fraction P_L</option>
          <option value="stokes_q">Plasma Stokes Q</option>
          <option value="stokes_u">Plasma Stokes U</option>
          <option value="stokes_v">Plasma Stokes V (Circular)</option>
        </select>
      </div>

      {/* 2. Observing Frequency & Plasma Microphysics */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
        <h3 className="text-[11px] font-mono font-bold uppercase text-slate-300 flex items-center gap-1.5">
          <Radio className="w-3.5 h-3.5 text-cyan-400" />
          Frequency &amp; Electron Plasma
        </h3>

        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <label htmlFor="plasma-freq" className="text-slate-400">Observing Frequency ν_obs</label>
            <span className="text-cyan-300 font-bold">
              {params.observing_frequency_ghz.toFixed(0)} GHz ({wavelengthMm} mm)
            </span>
          </div>
          <input
            id="plasma-freq"
            type="range"
            min={50}
            max={690}
            step={10}
            value={params.observing_frequency_ghz}
            onChange={(e) => onChangeParams({ observing_frequency_ghz: parseFloat(e.target.value) })}
            className="w-full accent-cyan-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>

        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <label htmlFor="plasma-ne" className="text-slate-400">Electron Density n_e0</label>
            <span className="text-emerald-300 font-bold">{params.electron_density_cm3.toExponential(1)} cm⁻³</span>
          </div>
          <input
            id="plasma-ne"
            type="range"
            min={0}
            max={8}
            step={0.1}
            value={params.electron_density_cm3 <= 0 ? 0 : Math.min(8, Math.max(0, logNe))}
            onChange={(e) => {
              const v = parseFloat(e.target.value);
              onChangeParams({ electron_density_cm3: v <= 0.05 ? 0.0 : Math.pow(10, v) });
            }}
            className="w-full accent-emerald-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>

        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <label htmlFor="plasma-te" className="text-slate-400">Electron Temperature T_e0</label>
            <span className="text-amber-300 font-bold">{params.electron_temperature_k.toExponential(1)} K</span>
          </div>
          <input
            id="plasma-te"
            type="range"
            min={6}
            max={12}
            step={0.1}
            value={Math.min(12, Math.max(6, logTe))}
            onChange={(e) => onChangeParams({ electron_temperature_k: Math.pow(10, parseFloat(e.target.value)) })}
            className="w-full accent-amber-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div>
            <label htmlFor="plasma-approx" className="text-[10px] font-mono text-slate-400 block mb-1">
              Plasma Model
            </label>
            <select
              id="plasma-approx"
              value={params.plasma_approximation}
              onChange={(e) => onChangeParams({ plasma_approximation: e.target.value as PlasmaApproximationMode })}
              className="w-full px-2 py-1.5 text-[11px] font-mono rounded bg-slate-950 border border-slate-800 text-slate-200"
            >
              <option value="thermal_relativistic">Thermal Relativistic</option>
              <option value="cold_plasma">Cold Plasma Limit</option>
            </select>
          </div>
          <div>
            <label htmlFor="plasma-dist" className="text-[10px] font-mono text-slate-400 block mb-1">
              Spatial Profile
            </label>
            <select
              id="plasma-dist"
              value={params.plasma_distribution}
              onChange={(e) => onChangeParams({ plasma_distribution: e.target.value as PlasmaDistribution })}
              className="w-full px-2 py-1.5 text-[11px] font-mono rounded bg-slate-950 border border-slate-800 text-slate-200"
            >
              <option value="power_law_torus">Power-Law Torus</option>
              <option value="uniform_shell">Uniform Toy Shell</option>
            </select>
          </div>
        </div>
      </div>

      {/* 3. Magnetic Field Configuration */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
        <h3 className="text-[11px] font-mono font-bold uppercase text-slate-300 flex items-center gap-1.5">
          <Magnet className="w-3.5 h-3.5 text-fuchsia-400" />
          Magnetic Field Configuration
        </h3>

        <div>
          <label htmlFor="plasma-bgeom" className="text-[10px] font-mono text-slate-400 block mb-1">
            ZAMO Field Topology
          </label>
          <select
            id="plasma-bgeom"
            value={params.magnetic_geometry}
            onChange={(e) => onChangeParams({ magnetic_geometry: e.target.value as PlasmaMagneticGeometry })}
            className="w-full px-2 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200"
          >
            <option value="helical">Helical (Toroidal + Poloidal Pitch)</option>
            <option value="toroidal">Toroidal (Azimuthal e_φ)</option>
            <option value="radial">Radial Split-Monopole (e_r)</option>
            <option value="vertical">Vertical / Poloidal (e_up)</option>
            <option value="line_of_sight">Line-of-Sight Radial (e_r Benchmark)</option>
          </select>
        </div>

        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <label htmlFor="plasma-bgauss" className="text-slate-400">Signed Magnetic Field B₀</label>
            <span className="text-fuchsia-300 font-bold">{params.magnetic_field_gauss.toFixed(1)} G</span>
          </div>
          <input
            id="plasma-bgauss"
            type="range"
            min={-80}
            max={80}
            step={2.5}
            value={params.magnetic_field_gauss}
            onChange={(e) => onChangeParams({ magnetic_field_gauss: parseFloat(e.target.value) })}
            className="w-full accent-fuchsia-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>

        <div className="flex items-center justify-between gap-2 pt-1 text-[11px] font-mono">
          <label htmlFor="plasma-enable-fr" className="flex items-center gap-2 text-slate-300 cursor-pointer">
            <input
              id="plasma-enable-fr"
              type="checkbox"
              checked={params.enable_faraday_rotation}
              onChange={(e) => onChangeParams({ enable_faraday_rotation: e.target.checked })}
              className="accent-amber-400"
            />
            <span>Faraday Rotation (ρ_V)</span>
          </label>
          <label htmlFor="plasma-enable-fc" className="flex items-center gap-2 text-slate-300 cursor-pointer">
            <input
              id="plasma-enable-fc"
              type="checkbox"
              checked={params.enable_faraday_conversion}
              onChange={(e) => onChangeParams({ enable_faraday_conversion: e.target.checked })}
              className="accent-fuchsia-400"
            />
            <span>Conversion (ρ_Q)</span>
          </label>
        </div>
      </div>

      {/* 4. Kerr Black Hole & Render Resolution */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
        <h3 className="text-[11px] font-mono font-bold uppercase text-slate-300 flex items-center gap-1.5">
          <Compass className="w-3.5 h-3.5 text-purple-400" />
          Spacetime &amp; Grid
        </h3>

        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <label htmlFor="plasma-spin" className="text-slate-400">Kerr Spin a*</label>
            <span className="text-sky-300 font-bold">{params.a_star.toFixed(2)}</span>
          </div>
          <input
            id="plasma-spin"
            type="range"
            min={-0.98}
            max={0.98}
            step={0.02}
            value={params.a_star}
            onChange={(e) => onChangeParams({ a_star: parseFloat(e.target.value) })}
            className="w-full accent-purple-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>

        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <label htmlFor="plasma-incl" className="text-slate-400">Inclination θ_o</label>
            <span className="text-sky-300 font-bold">{params.inclination_deg.toFixed(0)}°</span>
          </div>
          <input
            id="plasma-incl"
            type="range"
            min={5}
            max={88}
            step={1}
            value={params.inclination_deg}
            onChange={(e) => onChangeParams({ inclination_deg: parseFloat(e.target.value) })}
            className="w-full accent-sky-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div>
            <label htmlFor="plasma-res" className="text-[10px] font-mono text-slate-400 block mb-1">
              Resolution (16–64)
            </label>
            <select
              id="plasma-res"
              value={params.resolution}
              onChange={(e) => onChangeParams({ resolution: parseInt(e.target.value, 10) })}
              className="w-full px-2 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200"
            >
              <option value={16}>16 × 16 (Fast)</option>
              <option value={24}>24 × 24 (Interactive)</option>
              <option value={32}>32 × 32 (Balanced)</option>
              <option value={48}>48 × 48 (Fine)</option>
              <option value={64}>64 × 64 (Max)</option>
            </select>
          </div>
          <div>
            <label htmlFor="plasma-dist-rg" className="text-[10px] font-mono text-slate-400 block mb-1">
              Observer r₀ [25–100 rg]
            </label>
            <input
              id="plasma-dist-rg"
              type="number"
              min={25}
              max={100}
              step={5}
              value={params.distance_rg}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (!Number.isNaN(v)) onChangeParams({ distance_rg: v });
              }}
              className="w-full px-2 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200"
            />
          </div>
        </div>
      </div>

      <div className="p-2.5 rounded-xl bg-slate-900/50 border border-slate-800/80 text-[10px] font-mono text-slate-400 flex items-center gap-2">
        <Flame className="w-3.5 h-3.5 text-amber-400 shrink-0" />
        <span>
          Idealized analytical plasma torus (M = 4.15×10⁶ M☉ default). Zero-density recovers Day 17 vacuum polarization identically.
        </span>
      </div>
    </div>
  );
}

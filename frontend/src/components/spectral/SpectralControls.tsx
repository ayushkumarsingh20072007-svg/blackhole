"use client";

import React from "react";
import { Sliders, Sparkles, Compass, Disc, Palette, Play } from "lucide-react";
import type { SpectralCubeResult, SpectralParameters, SpectralViewMode } from "./types";

interface SpectralControlsProps {
  params: SpectralParameters;
  result: SpectralCubeResult | null;
  activeBinIndex: number;
  viewMode: SpectralViewMode;
  isLoading: boolean;
  onChangeParams: (partial: Partial<SpectralParameters>) => void;
  onChangeBin: (idx: number) => void;
  onChangeViewMode: (mode: SpectralViewMode) => void;
  onTriggerRender: () => void;
}

export default function SpectralControls({
  params,
  result,
  activeBinIndex,
  viewMode,
  isLoading,
  onChangeParams,
  onChangeBin,
  onChangeViewMode,
  onTriggerRender,
}: SpectralControlsProps) {
  const numBins = result?.num_bins ?? params.num_bins;
  const activeKev = result?.energies_kev[activeBinIndex] ?? params.rest_energy_kev;
  const activeAng = result?.wavelengths_angstrom[activeBinIndex] ?? 1.937;
  const activeHz = result?.frequencies_hz[activeBinIndex] ?? 1.5475e18;

  return (
    <div
      className="bg-slate-950/85 border border-slate-800/85 rounded-2xl p-4 space-y-4 shadow-2xl"
      style={{ contentVisibility: "auto", containIntrinsicSize: "auto 600px" }}
    >
      <div className="flex items-center justify-between pb-2.5 border-b border-slate-800/70">
        <h2 className="font-mono text-xs uppercase tracking-wider text-slate-200 font-bold flex items-center gap-2">
          <Sliders className="w-4 h-4 text-sky-400" />
          <span>Spectral Ray-Tracing Controls</span>
        </h2>
        <button
          type="button"
          onClick={onTriggerRender}
          disabled={isLoading}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-mono text-xs font-bold transition-colors disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400"
        >
          <Play className="w-3.5 h-3.5" />
          <span>{isLoading ? "Tracing..." : "Render Cube"}</span>
        </button>
      </div>

      {/* 1. Real-Time Frequency / Wavelength Scrubber (Instant Client-Side Cube Slicing) */}
      <div className="p-3 rounded-xl bg-sky-950/25 border border-sky-500/30 space-y-2">
        <div className="flex items-center justify-between text-xs font-mono">
          <label htmlFor="spectral-bin-slider" className="text-sky-300 font-bold">
            Observed Slice Frequency ν_obs
          </label>
          <span className="text-amber-300 font-bold">{activeKev.toFixed(2)} keV</span>
        </div>
        <input
          id="spectral-bin-slider"
          type="range"
          min={0}
          max={Math.max(0, numBins - 1)}
          step={1}
          value={Math.min(activeBinIndex, Math.max(0, numBins - 1))}
          onChange={(e) => onChangeBin(parseInt(e.target.value, 10))}
          aria-describedby="spectral-bin-units"
          className="w-full accent-sky-400 bg-slate-800 rounded-lg h-2 cursor-pointer"
        />
        <div id="spectral-bin-units" className="flex justify-between text-[10px] font-mono text-slate-400">
          <span>λ = {activeAng.toFixed(3)} Å</span>
          <span>ν = {activeHz.toExponential(2)} Hz</span>
        </div>
      </div>

      {/* 2. View Mode Selector */}
      <div className="space-y-1.5">
        <label htmlFor="spectral-view-mode" className="text-xs font-mono text-slate-300 font-semibold flex items-center gap-1.5">
          <Palette className="w-3.5 h-3.5 text-amber-400" />
          Visualization Channel
        </label>
        <select
          id="spectral-view-mode"
          value={viewMode}
          onChange={(e) => onChangeViewMode(e.target.value as SpectralViewMode)}
          className="w-full px-2.5 py-2 text-xs font-mono rounded-lg bg-slate-900 border border-slate-700 text-slate-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400"
        >
          <option value="doppler_spectrum">Relativistic Doppler Disk + Frequency Resonance</option>
          <option value="spectral_slice">Monochromatic Intensity I_ν(ν_obs, α, β)</option>
          <option value="redshift_map">Redshift / Blueshift Factor g = ν_obs / ν_emit</option>
          <option value="bolometric_map">Frequency-Integrated Bolometric ∫ I_ν dν</option>
          <option value="spectral_comparison">Split Comparison (Slice vs. g-Factor Map)</option>
        </select>
      </div>

      {/* 3. Spacetime & Observer Geometry */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
        <h3 className="text-[11px] font-mono font-bold uppercase text-slate-300 flex items-center gap-1.5">
          <Compass className="w-3.5 h-3.5 text-purple-400" />
          Spacetime & Observer Geometry
        </h3>

        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <label htmlFor="spec-spin" className="text-slate-400">Kerr Spin (a*)</label>
            <span className="text-sky-300 font-bold">{params.a_star.toFixed(2)}</span>
          </div>
          <input
            id="spec-spin"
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
            <label htmlFor="spec-incl" className="text-slate-400">Observer Inclination (θ_o)</label>
            <span className="text-sky-300 font-bold">{params.inclination_deg.toFixed(0)}°</span>
          </div>
          <input
            id="spec-incl"
            type="range"
            min={5}
            max={88}
            step={1}
            value={params.inclination_deg}
            onChange={(e) => onChangeParams({ inclination_deg: parseFloat(e.target.value) })}
            className="w-full accent-sky-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>

        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <label htmlFor="spec-dist" className="text-slate-400">Observer Distance r₀ (25–100 rg)</label>
            <span className="text-sky-300 font-bold">{params.distance_rg.toFixed(0)} rg</span>
          </div>
          <input
            id="spec-dist"
            type="range"
            min={25}
            max={100}
            step={5}
            value={Math.min(100, Math.max(25, params.distance_rg))}
            onChange={(e) => {
              const val = Math.min(100, Math.max(25, parseFloat(e.target.value) || 50));
              onChangeParams({ distance_rg: val });
            }}
            className="w-full accent-sky-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div>
            <label htmlFor="spec-orientation" className="text-[10px] font-mono text-slate-400 block mb-1">
              Orbit Orientation
            </label>
            <select
              id="spec-orientation"
              value={params.disk_orientation}
              onChange={(e) => onChangeParams({ disk_orientation: e.target.value as "prograde" | "retrograde" })}
              className="w-full px-2 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200"
            >
              <option value="prograde">Prograde</option>
              <option value="retrograde">Retrograde</option>
            </select>
          </div>
          <div>
            <label htmlFor="spec-opacity" className="text-[10px] font-mono text-slate-400 block mb-1">
              Disk Optical Depth
            </label>
            <select
              id="spec-opacity"
              value={params.opacity_mode}
              onChange={(e) => onChangeParams({ opacity_mode: e.target.value as "opaque" | "optically_thin" | "semi_transparent" })}
              className="w-full px-2 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200"
            >
              <option value="opaque">Opaque (n=0/first hit)</option>
              <option value="optically_thin">Optically Thin</option>
              <option value="semi_transparent">Semi-Transparent</option>
            </select>
          </div>
        </div>
      </div>

      {/* 4. Local Emission Line Model */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
        <h3 className="text-[11px] font-mono font-bold uppercase text-slate-300 flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-amber-400" />
          Local Gaussian Line + Continuum
        </h3>

        <div className="grid grid-cols-2 gap-2">
          <div>
            <label htmlFor="spec-rest-kev" className="text-[10px] font-mono text-slate-400 block mb-1">
              Rest Energy E₀ (keV)
            </label>
            <input
              id="spec-rest-kev"
              type="number"
              min={0.1}
              max={20.0}
              step={0.1}
              value={params.rest_energy_kev}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (Number.isFinite(v) && v > 0) onChangeParams({ rest_energy_kev: v });
              }}
              className="w-full px-2 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-amber-300"
            />
          </div>
          <div>
            <label htmlFor="spec-sigma-kev" className="text-[10px] font-mono text-slate-400 block mb-1">
              Line Width σ_E (keV)
            </label>
            <input
              id="spec-sigma-kev"
              type="number"
              min={0.01}
              max={2.0}
              step={0.01}
              value={params.line_width_kev}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (Number.isFinite(v) && v > 0) onChangeParams({ line_width_kev: v });
              }}
              className="w-full px-2 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-sky-300"
            />
          </div>
        </div>

        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <label htmlFor="spec-cont" className="text-slate-400">Continuum Weight A_cont</label>
            <span className="text-emerald-300 font-bold">{params.continuum_amplitude.toFixed(2)}</span>
          </div>
          <input
            id="spec-cont"
            type="range"
            min={0.0}
            max={1.0}
            step={0.05}
            value={params.continuum_amplitude}
            onChange={(e) => onChangeParams({ continuum_amplitude: parseFloat(e.target.value) })}
            className="w-full accent-emerald-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div>
            <label htmlFor="spec-emissivity" className="text-[10px] font-mono text-slate-400 block mb-1">
              Radial Emissivity
            </label>
            <select
              id="spec-emissivity"
              value={params.emission_model}
              onChange={(e) => onChangeParams({ emission_model: e.target.value as "novikov_thorne" | "power_law" | "uniform" })}
              className="w-full px-2 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200"
            >
              <option value="novikov_thorne">Page–Thorne (1974)</option>
              <option value="power_law">Power Law r⁻ᵖ</option>
              <option value="uniform">Uniform</option>
            </select>
          </div>
          <div>
            <label htmlFor="spec-res" className="text-[10px] font-mono text-slate-400 block mb-1">
              Cube Spatial Grid
            </label>
            <select
              id="spec-res"
              value={params.resolution}
              onChange={(e) => onChangeParams({ resolution: parseInt(e.target.value, 10) })}
              className="w-full px-2 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200"
            >
              <option value={32}>32 × 32 (Fast)</option>
              <option value={48}>48 × 48 (Balanced)</option>
              <option value={64}>64 × 64 (Sharp)</option>
            </select>
          </div>
        </div>
      </div>
    </div>
  );
}

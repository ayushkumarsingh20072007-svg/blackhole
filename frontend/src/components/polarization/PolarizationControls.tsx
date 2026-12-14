"use client";

import React from "react";
import { Compass, Disc, Palette, Play, Sliders, Square, Waves } from "lucide-react";
import type {
  PolarizationEmissionGeometry,
  PolarizationImageResult,
  PolarizationParameters,
  PolarizationViewChannel,
} from "./types";

interface PolarizationControlsProps {
  params: PolarizationParameters;
  result: PolarizationImageResult | null;
  channel: PolarizationViewChannel;
  isLoading: boolean;
  onChangeParams: (partial: Partial<PolarizationParameters>) => void;
  onChangeChannel: (ch: PolarizationViewChannel) => void;
  onTriggerRender: () => void;
  onCancelRender: () => void;
}

export default function PolarizationControls({
  params,
  channel,
  isLoading,
  onChangeParams,
  onChangeChannel,
  onTriggerRender,
  onCancelRender,
}: PolarizationControlsProps) {
  return (
    <div className="bg-slate-950/85 border border-slate-800/85 rounded-2xl p-4 space-y-4 shadow-2xl">
      <div className="flex items-center justify-between pb-2.5 border-b border-slate-800/70">
        <h2 className="font-mono text-xs uppercase tracking-wider text-slate-200 font-bold flex items-center gap-2">
          <Sliders className="w-4 h-4 text-sky-400" />
          <span>Polarization Transport Controls</span>
        </h2>
        <div className="flex items-center gap-2">
          {isLoading && (
            <button
              type="button"
              onClick={onCancelRender}
              className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-rose-500/20 border border-rose-500/40 text-rose-300 font-mono text-xs font-bold hover:bg-rose-500/30"
            >
              <Square className="w-3 h-3" />
              <span>Cancel</span>
            </button>
          )}
          <button
            type="button"
            onClick={onTriggerRender}
            disabled={isLoading}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-mono text-xs font-bold transition-colors disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" />
            <span>{isLoading ? "Transporting..." : "Render Stokes"}</span>
          </button>
        </div>
      </div>

      {/* 1. Channel View */}
      <div className="space-y-1.5">
        <label htmlFor="pol-channel" className="text-xs font-mono text-slate-300 font-semibold flex items-center gap-1.5">
          <Palette className="w-3.5 h-3.5 text-amber-400" />
          Display Channel
        </label>
        <select
          id="pol-channel"
          value={channel}
          onChange={(e) => onChangeChannel(e.target.value as PolarizationViewChannel)}
          className="w-full px-2.5 py-2 text-xs font-mono rounded-lg bg-slate-900 border border-slate-700 text-slate-100"
        >
          <option value="stokes_i_ticks">Intensity I + Computed EVPA Ticks</option>
          <option value="pol_fraction">Linear Polarization Fraction P_L = √(Q²+U²)/I</option>
          <option value="evpa_map">EVPA Polarization Angle χ (Cyclic Color Map)</option>
          <option value="stokes_q">Stokes Q (+0° / −90°)</option>
          <option value="stokes_u">Stokes U (+45° / −45°)</option>
        </select>
      </div>

      {/* 2. Spacetime & Observer Controls */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
        <h3 className="text-[11px] font-mono font-bold uppercase text-slate-300 flex items-center gap-1.5">
          <Compass className="w-3.5 h-3.5 text-purple-400" />
          Spacetime &amp; Observer
        </h3>

        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <label htmlFor="pol-spin" className="text-slate-400">Kerr Spin (a*)</label>
            <span className="text-sky-300 font-bold">{params.a_star.toFixed(2)}</span>
          </div>
          <input
            id="pol-spin"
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
            <label htmlFor="pol-incl" className="text-slate-400">Observer Inclination (θ_o)</label>
            <span className="text-sky-300 font-bold">{params.inclination_deg.toFixed(0)}°</span>
          </div>
          <input
            id="pol-incl"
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
            <label htmlFor="pol-dist" className="text-slate-400">Observer Distance r₀ (25–100 rg)</label>
            <span className="text-sky-300 font-bold">{params.distance_rg.toFixed(0)} rg</span>
          </div>
          <input
            id="pol-dist"
            type="range"
            min={25}
            max={100}
            step={5}
            value={Math.min(100, Math.max(25, params.distance_rg))}
            onChange={(e) => onChangeParams({ distance_rg: Math.min(100, Math.max(25, parseFloat(e.target.value) || 50)) })}
            className="w-full accent-sky-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>
      </div>

      {/* 3. Local Polarized Emission Model */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
        <h3 className="text-[11px] font-mono font-bold uppercase text-slate-300 flex items-center gap-1.5">
          <Waves className="w-3.5 h-3.5 text-emerald-400" />
          Emission Polarization Model
        </h3>

        <div>
          <label htmlFor="pol-geom" className="text-[10px] font-mono text-slate-400 block mb-1">
            Rest-Frame Field / Scattering Basis
          </label>
          <select
            id="pol-geom"
            value={params.polarization_geometry}
            onChange={(e) => onChangeParams({ polarization_geometry: e.target.value as PolarizationEmissionGeometry })}
            className="w-full px-2 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200"
          >
            <option value="toroidal">Toroidal B_φ (E ∝ n × e_φ)</option>
            <option value="radial">Radial B_r (E ∝ n × e_r)</option>
            <option value="vertical">Vertical/Poloidal B_z (E ∝ n × e_up)</option>
            <option value="scattering">Chandrasekhar Slab (E ∝ e_up × n)</option>
          </select>
        </div>

        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <label htmlFor="pol-frac" className="text-slate-400">Emitted Degree p₀ ∈ [0, 1]</label>
            <span className="text-emerald-300 font-bold">{(params.polarization_fraction * 100).toFixed(0)}%</span>
          </div>
          <input
            id="pol-frac"
            type="range"
            min={0.0}
            max={1.0}
            step={0.05}
            value={params.polarization_fraction}
            onChange={(e) => onChangeParams({ polarization_fraction: parseFloat(e.target.value) })}
            className="w-full accent-emerald-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>

        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <label htmlFor="pol-off" className="text-slate-400">Local EVPA Offset χ₀</label>
            <span className="text-amber-300 font-bold">{(params.evpa_offset_rad * 180 / Math.PI).toFixed(0)}°</span>
          </div>
          <input
            id="pol-off"
            type="range"
            min={-Math.PI / 2}
            max={Math.PI / 2}
            step={Math.PI / 18}
            value={params.evpa_offset_rad}
            onChange={(e) => onChangeParams({ evpa_offset_rad: parseFloat(e.target.value) })}
            className="w-full accent-amber-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>
      </div>

      {/* 4. Disk & Grid */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-2">
        <h3 className="text-[11px] font-mono font-bold uppercase text-slate-300 flex items-center gap-1.5">
          <Disc className="w-3.5 h-3.5 text-amber-400" />
          Disk &amp; Solver Grid
        </h3>
        <div className="grid grid-cols-2 gap-2">
          <div>
            <label htmlFor="pol-orient" className="text-[10px] font-mono text-slate-400 block mb-1">
              Orbit
            </label>
            <select
              id="pol-orient"
              value={params.disk_orientation}
              onChange={(e) => onChangeParams({ disk_orientation: e.target.value as "prograde" | "retrograde" })}
              className="w-full px-2 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200"
            >
              <option value="prograde">Prograde</option>
              <option value="retrograde">Retrograde</option>
            </select>
          </div>
          <div>
            <label htmlFor="pol-res" className="text-[10px] font-mono text-slate-400 block mb-1">
              Resolution
            </label>
            <select
              id="pol-res"
              value={params.resolution}
              onChange={(e) => onChangeParams({ resolution: parseInt(e.target.value, 10) })}
              className="w-full px-2 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200"
            >
              <option value={24}>24 × 24 (Fast)</option>
              <option value={32}>32 × 32 (Balanced)</option>
              <option value={48}>48 × 48 (High)</option>
            </select>
          </div>
        </div>
      </div>
    </div>
  );
}

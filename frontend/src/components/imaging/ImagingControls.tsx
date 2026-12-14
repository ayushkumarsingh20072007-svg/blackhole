"use client";

import React from "react";
import {
  Sliders,
  RefreshCw,
  Camera,
  Disc,
  Layers,
  Palette,
  Sparkles,
  Zap,
} from "lucide-react";
import {
  ImagingParameters,
  MassUnit,
  OrbitOrientation,
  DiskEmissionModel,
  ImageColorMap,
} from "./types";

interface PresetConfig {
  name: string;
  desc: string;
  a_star: number;
  inclination_deg: number;
  distance_rg: number;
  r_outer_rg: number;
  disk_orientation: OrbitOrientation;
  emission_model: DiskEmissionModel;
}

const PRESETS: PresetConfig[] = [
  {
    name: "M87* Analog",
    desc: "Rapid spin a*=0.90, near-polar view θ=17°",
    a_star: 0.9,
    inclination_deg: 17.0,
    distance_rg: 50.0,
    r_outer_rg: 20.0,
    disk_orientation: "prograde",
    emission_model: "novikov_thorne",
  },
  {
    name: "Sgr A* Analog",
    desc: "Moderate spin a*=0.52, moderate view θ=50°",
    a_star: 0.52,
    inclination_deg: 50.0,
    distance_rg: 50.0,
    r_outer_rg: 20.0,
    disk_orientation: "prograde",
    emission_model: "novikov_thorne",
  },
  {
    name: "Edge-On Kerr",
    desc: "Rapid spin a*=0.90, grazing θ=80° (extreme asymmetry)",
    a_star: 0.9,
    inclination_deg: 80.0,
    distance_rg: 50.0,
    r_outer_rg: 22.0,
    disk_orientation: "prograde",
    emission_model: "novikov_thorne",
  },
  {
    name: "Schwarzschild",
    desc: "Non-rotating a*=0.0, symmetric shadow & disk",
    a_star: 0.0,
    inclination_deg: 75.0,
    distance_rg: 50.0,
    r_outer_rg: 20.0,
    disk_orientation: "prograde",
    emission_model: "novikov_thorne",
  },
  {
    name: "Retrograde Disk",
    desc: "Negative spin a*=-0.90, outer ISCO ~ 8.7 rg",
    a_star: -0.9,
    inclination_deg: 75.0,
    distance_rg: 50.0,
    r_outer_rg: 24.0,
    disk_orientation: "retrograde",
    emission_model: "novikov_thorne",
  },
  {
    name: "Near-Extremal",
    desc: "Near-maximal spin a*=0.998, compact ISCO ~ 1.23 rg",
    a_star: 0.998,
    inclination_deg: 75.0,
    distance_rg: 50.0,
    r_outer_rg: 20.0,
    disk_orientation: "prograde",
    emission_model: "novikov_thorne",
  },
];

interface ImagingControlsProps {
  params: ImagingParameters;
  isLoading: boolean;
  onChangeParams: (partial: Partial<ImagingParameters>) => void;
  onTriggerRender: () => void;
}

export default function ImagingControls({
  params,
  isLoading,
  onChangeParams,
  onTriggerRender,
}: ImagingControlsProps) {
  const applyPreset = (p: PresetConfig) => {
    onChangeParams({
      a_star: p.a_star,
      inclination_deg: p.inclination_deg,
      distance_rg: p.distance_rg,
      r_outer_rg: p.r_outer_rg,
      disk_orientation: p.disk_orientation,
      emission_model: p.emission_model,
      r_inner_rg: null, // Reset to auto ISCO
    });
  };

  return (
    <div className="bg-slate-950/80 backdrop-blur-xl border border-slate-800/80 rounded-2xl p-4 lg:p-5 text-slate-200 shadow-2xl space-y-4 max-h-[85vh] overflow-y-auto">
      {/* 1. Header & Render Action */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-800/60">
        <div className="flex items-center gap-2">
          <Sliders className="w-4 h-4 text-sky-400" />
          <h2 className="font-mono text-xs uppercase tracking-wider text-slate-300 font-bold">
            Imaging Controls & Presets
          </h2>
        </div>
        <button
          onClick={onTriggerRender}
          disabled={isLoading}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-mono font-semibold rounded-lg bg-sky-500/20 hover:bg-sky-500/30 text-sky-300 border border-sky-500/40 transition-colors shadow-lg shadow-sky-500/10 disabled:opacity-50"
          title="Trace backward null geodesics to render relativistic image"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? "animate-spin" : ""}`} />
          <span>{isLoading ? "Tracing Rays..." : "Render Image"}</span>
        </button>
      </div>

      {/* 2. Astrophysical Presets */}
      <div className="space-y-1.5">
        <label className="text-[11px] font-mono text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-amber-400" />
          <span>Astrophysical Presets</span>
        </label>
        <div className="grid grid-cols-2 gap-1.5">
          {PRESETS.map((p) => (
            <button
              key={p.name}
              onClick={() => applyPreset(p)}
              className="px-2.5 py-1.5 text-left rounded-lg bg-slate-900/80 hover:bg-slate-800/90 border border-slate-800 hover:border-sky-500/40 transition-all text-xs group"
            >
              <div className="font-mono font-medium text-slate-200 group-hover:text-sky-300 transition-colors">
                {p.name}
              </div>
              <div className="text-[10px] text-slate-400 truncate">{p.desc}</div>
            </button>
          ))}
        </div>
      </div>

      {/* 3. Black Hole Mass & Dimensionless Spin */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/80 space-y-3">
        <div className="flex items-center justify-between text-xs font-mono font-semibold text-slate-300 pb-1 border-b border-slate-800/50">
          <span className="flex items-center gap-1.5">
            <Zap className="w-3.5 h-3.5 text-sky-400" />
            <span>Spacetime Configuration</span>
          </span>
          <span className="text-[10px] text-slate-400">
            {Math.abs(params.a_star) > 0.01 ? "Rotating Kerr Spacetime" : "Static Schwarzschild"}
          </span>
        </div>

        {/* Mass */}
        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <span className="text-slate-400">Mass M</span>
            <span className="text-sky-300 font-bold">
              {params.mass} {params.unit === "M_sun" ? "M☉" : params.unit}
            </span>
          </div>
          <div className="flex gap-2">
            <input
              type="number"
              min="0.1"
              max="1e10"
              step="0.5"
              value={params.mass}
              onChange={(e) => onChangeParams({ mass: Math.max(0.1, parseFloat(e.target.value) || 1.0) })}
              className="flex-1 px-2.5 py-1 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200 focus:outline-none focus:border-sky-500"
            />
            <select
              value={params.unit}
              onChange={(e) => onChangeParams({ unit: e.target.value as MassUnit })}
              className="px-2 py-1 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-300 focus:outline-none focus:border-sky-500"
            >
              <option value="M_sun">M☉ (Solar)</option>
              <option value="M_earth">M⊕ (Earth)</option>
              <option value="kg">kg (SI)</option>
            </select>
          </div>
        </div>

        {/* Dimensionless Spin a* */}
        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <span className="text-slate-400">Spin a* (Jc / GM²)</span>
            <span
              className={`font-bold ${
                params.a_star > 0
                  ? "text-sky-300"
                  : params.a_star < 0
                  ? "text-rose-400"
                  : "text-amber-300"
              }`}
            >
              {params.a_star.toFixed(3)}
            </span>
          </div>
          <input
            type="range"
            min="-0.998"
            max="0.998"
            step="0.01"
            value={params.a_star}
            onChange={(e) => onChangeParams({ a_star: parseFloat(e.target.value) })}
            className="w-full accent-sky-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
          <div className="flex justify-between text-[10px] font-mono text-slate-500">
            <span>-0.998 (Retrograde)</span>
            <span>0.0 (Static)</span>
            <span>+0.998 (Prograde)</span>
          </div>
        </div>
      </div>

      {/* 4. Observer Camera Setup */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/80 space-y-3">
        <div className="flex items-center gap-1.5 text-xs font-mono font-semibold text-slate-300 pb-1 border-b border-slate-800/50">
          <Camera className="w-3.5 h-3.5 text-purple-400" />
          <span>Observer Camera Geometry</span>
        </div>

        {/* Inclination */}
        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <span className="text-slate-400">Inclination θₒ</span>
            <span className="text-purple-300 font-bold">{params.inclination_deg.toFixed(1)}°</span>
          </div>
          <input
            type="range"
            min="5"
            max="85"
            step="1"
            value={params.inclination_deg}
            onChange={(e) => onChangeParams({ inclination_deg: parseFloat(e.target.value) })}
            className="w-full accent-purple-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
          <div className="flex justify-between text-[10px] font-mono text-slate-500">
            <span>5° (Face-On / Pole)</span>
            <span>45°</span>
            <span>85° (Near Edge-On)</span>
          </div>
        </div>

        {/* Observer Distance & Field of View */}
        <div className="grid grid-cols-2 gap-2 text-xs font-mono">
          <div>
            <span className="text-slate-400 block mb-1">Distance r₀</span>
            <input
              type="number"
              min="25"
              max="100"
              step="5"
              value={params.distance_rg}
              onChange={(e) => {
                const raw = parseFloat(e.target.value);
                const clamped = Number.isFinite(raw) ? Math.min(100, Math.max(25, raw)) : 50;
                onChangeParams({ distance_rg: clamped });
              }}
              className="w-full px-2.5 py-1 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200 focus:outline-none focus:border-purple-500"
            />
            <span className="text-[10px] text-slate-500 mt-0.5 block">25–100 rg (ODE safe)</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Screen Half-Width</span>
            <input
              type="number"
              min="10"
              max="40"
              step="1"
              value={params.fov_scale}
              onChange={(e) =>
                onChangeParams({ fov_scale: Math.max(10, parseFloat(e.target.value) || 16) })
              }
              className="w-full px-2.5 py-1 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200 focus:outline-none focus:border-purple-500"
            />
            <span className="text-[10px] text-slate-500 mt-0.5 block">[-α_max, +α_max] rg</span>
          </div>
        </div>
      </div>

      {/* 5. Accretion Disk Physics */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/80 space-y-3">
        <div className="flex items-center gap-1.5 text-xs font-mono font-semibold text-slate-300 pb-1 border-b border-slate-800/50">
          <Disc className="w-3.5 h-3.5 text-emerald-400" />
          <span>Accretion Disk Physics</span>
        </div>

        {/* Orientation & Emissivity */}
        <div className="grid grid-cols-2 gap-2 text-xs font-mono">
          <div>
            <label className="text-slate-400 block mb-1">Orbit Orientation</label>
            <select
              value={params.disk_orientation}
              onChange={(e) =>
                onChangeParams({ disk_orientation: e.target.value as OrbitOrientation })
              }
              className="w-full px-2 py-1 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-300 focus:outline-none focus:border-emerald-500"
            >
              <option value="prograde">Prograde (Co-rotating)</option>
              <option value="retrograde">Retrograde (Counter-rot)</option>
            </select>
          </div>
          <div>
            <label className="text-slate-400 block mb-1">Emissivity Profile</label>
            <select
              value={params.emission_model}
              onChange={(e) =>
                onChangeParams({ emission_model: e.target.value as DiskEmissionModel })
              }
              className="w-full px-2 py-1 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-300 focus:outline-none focus:border-emerald-500"
            >
              <option value="novikov_thorne">Novikov-Thorne (Thin)</option>
              <option value="power_law">Power Law (r^-p)</option>
              <option value="uniform">Uniform Disc</option>
            </select>
          </div>
        </div>

        {/* Outer Radius */}
        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <span className="text-slate-400">Outer Radius r_out</span>
            <span className="text-emerald-300 font-bold">{params.r_outer_rg.toFixed(1)} rg</span>
          </div>
          <input
            type="range"
            min="10"
            max="35"
            step="0.5"
            value={params.r_outer_rg}
            onChange={(e) => onChangeParams({ r_outer_rg: parseFloat(e.target.value) })}
            className="w-full accent-emerald-400 bg-slate-800 rounded-lg h-1.5 cursor-pointer"
          />
        </div>

        {/* Opacity Mode & Optical Depth (Day 15) */}
        <div className="grid grid-cols-2 gap-2 text-xs font-mono pt-1">
          <div>
            <label className="text-slate-400 block mb-1">Disk Opacity</label>
            <select
              value={params.opacity_mode || "opaque"}
              onChange={(e) => onChangeParams({ opacity_mode: e.target.value as any })}
              className="w-full px-2 py-1 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-300 focus:outline-none focus:border-emerald-500"
            >
              <option value="opaque">Opaque (First Hit)</option>
              <option value="optically_thin">Optically Thin (Cumulative)</option>
              <option value="semi_transparent">Semi-Transparent (τ)</option>
            </select>
          </div>
          <div>
            <div className="flex justify-between mb-1">
              <span className="text-slate-400">Optical Depth τ</span>
              <span className="text-emerald-300 font-bold">{(params.optical_depth ?? 1.0).toFixed(1)}</span>
            </div>
            <input
              type="range"
              min="0.1"
              max="5.0"
              step="0.1"
              disabled={params.opacity_mode !== "semi_transparent"}
              value={params.optical_depth ?? 1.0}
              onChange={(e) => onChangeParams({ optical_depth: parseFloat(e.target.value) })}
              className={`w-full accent-emerald-400 bg-slate-800 rounded-lg h-1.5 ${
                params.opacity_mode !== "semi_transparent" ? "opacity-40 cursor-not-allowed" : "cursor-pointer"
              }`}
            />
          </div>
        </div>
      </div>

      {/* 6. Visualization & Resolution */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/80 space-y-3">
        <div className="flex items-center gap-1.5 text-xs font-mono font-semibold text-slate-300 pb-1 border-b border-slate-800/50">
          <Palette className="w-3.5 h-3.5 text-amber-400" />
          <span>Visualization Mode & Resolution</span>
        </div>

        {/* Colormap */}
        <div className="space-y-1">
          <label className="text-xs font-mono text-slate-400 block">Colormap Channel / Filter</label>
          <select
            value={params.colormap}
            onChange={(e) => onChangeParams({ colormap: e.target.value as ImageColorMap })}
            className="w-full px-2.5 py-1.5 text-xs font-mono rounded bg-slate-950 border border-slate-800 text-slate-200 focus:outline-none focus:border-amber-500"
          >
            <option value="bolometric">Bolometric Intensity (g⁴ I_emit)</option>
            <option value="lensing_order">Lensing Order (n=0 Gold, n=1 Cyan, n=2 Fuchsia)</option>
            <option value="direct_only">Direct Image Only (n = 0)</option>
            <option value="lensed_only">First Lensed Ring Only (n = 1)</option>
            <option value="subring_only">Photon Sub-Ring Only (n = 2)</option>
            <option value="frequency_shift">Relativistic Frequency Shift g (Doppler + Grav)</option>
            <option value="emission_radius">Emission Disk Radius r (rg)</option>
            <option value="diagnostic_order">Diagnostic Classification</option>
          </select>
        </div>

        {/* Grid Resolution */}
        <div className="space-y-1">
          <div className="flex justify-between text-xs font-mono">
            <span className="text-slate-400">Ray-Tracing Resolution</span>
            <span className="text-amber-300 font-bold">
              {params.resolution} × {params.resolution} ({params.resolution * params.resolution} rays)
            </span>
          </div>
          <div className="grid grid-cols-4 gap-1.5 pt-1">
            {[24, 32, 48, 64].map((res) => (
              <button
                key={res}
                onClick={() => onChangeParams({ resolution: res })}
                className={`py-1 text-xs font-mono rounded border transition-colors ${
                  params.resolution === res
                    ? "bg-amber-500/20 border-amber-500/50 text-amber-300 font-bold"
                    : "bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200"
                }`}
              >
                {res}×{res}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}


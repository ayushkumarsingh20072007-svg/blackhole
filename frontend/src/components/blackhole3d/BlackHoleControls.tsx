"use client";

import React from "react";
import {
  Play,
  Pause,
  RotateCw,
  Eye,
  Sliders,
  Layers,
  Camera,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import { SceneVisualSettings, CameraPreset, MassUnit } from "./types";

interface BlackHoleControlsProps {
  mass: number;
  massUnit: MassUnit;
  aStar: number;
  observerInclinationDeg: number;
  settings: SceneVisualSettings;
  isLoading: boolean;
  onMassChange: (mass: number) => void;
  onMassUnitChange: (unit: MassUnit) => void;
  onSpinChange: (aStar: number) => void;
  onInclinationChange: (deg: number) => void;
  onSettingsChange: (settings: Partial<SceneVisualSettings>) => void;
  onRefreshTrajectories: () => void;
}

export default function BlackHoleControls({
  mass,
  massUnit,
  aStar,
  observerInclinationDeg,
  settings,
  isLoading,
  onMassChange,
  onMassUnitChange,
  onSpinChange,
  onInclinationChange,
  onSettingsChange,
  onRefreshTrajectories,
}: BlackHoleControlsProps) {
  const isKerr = Math.abs(aStar) > 0.05;

  return (
    <div className="bg-slate-950/80 backdrop-blur-xl border border-slate-800/80 rounded-2xl p-4 lg:p-5 text-slate-200 shadow-2xl space-y-4 max-h-[85vh] overflow-y-auto">
      {/* Header */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-800/60">
        <div className="flex items-center gap-2">
          <Sliders className="w-4 h-4 text-sky-400" />
          <h2 className="font-mono text-xs uppercase tracking-wider text-slate-300 font-bold">
            Laboratory Telemetry & Controls
          </h2>
        </div>
        <button
          onClick={onRefreshTrajectories}
          disabled={isLoading}
          className="flex items-center gap-1.5 px-2.5 py-1 text-xs font-mono rounded-lg bg-sky-500/10 hover:bg-sky-500/20 text-sky-300 border border-sky-500/30 transition-colors disabled:opacity-50"
          title="Recompute numerical ray bundle via backend API"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? "animate-spin" : ""}`} />
          <span>{isLoading ? "Tracing..." : "Trace Rays"}</span>
        </button>
      </div>

      {/* 1. Mass & Spacetime Scale */}
      <div className="space-y-1.5">
        <label className="text-xs font-mono text-slate-400 flex justify-between">
          <span>Black Hole Mass M</span>
          <span className="text-sky-300 font-bold">
            {mass} {massUnit}
          </span>
        </label>
        <div className="flex gap-2">
          <input
            type="number"
            min="0.1"
            max="1000000000"
            step="0.5"
            value={mass}
            onChange={(e) => onMassChange(Math.max(0.1, parseFloat(e.target.value) || 1.0))}
            className="flex-1 bg-slate-900/90 border border-slate-800 rounded-lg px-3 py-1.5 text-xs font-mono text-slate-200 focus:outline-none focus:border-sky-500"
          />
          <select
            value={massUnit}
            onChange={(e) => onMassUnitChange(e.target.value as MassUnit)}
            className="bg-slate-900/90 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs font-mono text-slate-200 focus:outline-none focus:border-sky-500"
          >
            <option value="M_sun">M⊙ (Solar)</option>
            <option value="M_earth">M⊕ (Earth)</option>
            <option value="kg">kg (SI)</option>
          </select>
        </div>
      </div>

      {/* 2. Dimensionless Spin Parameter a* */}
      <div className="space-y-2">
        <div className="flex justify-between items-center text-xs font-mono">
          <span className="text-slate-400">Spin Parameter a* [cJ / GM²]</span>
          <span className={`font-bold ${isKerr ? "text-amber-400" : "text-slate-400"}`}>
            {aStar >= 0 ? `+${aStar.toFixed(3)}` : aStar.toFixed(3)}
          </span>
        </div>
        <input
          type="range"
          min="-1.0"
          max="1.0"
          step="0.01"
          value={aStar}
          onChange={(e) => onSpinChange(parseFloat(e.target.value))}
          className="w-full h-1.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-amber-500"
        />
        {/* Quick Spin Presets */}
        <div className="grid grid-cols-5 gap-1 pt-1">
          {[
            { label: "-0.9", val: -0.9 },
            { label: "0 (Sch)", val: 0.0 },
            { label: "+0.5", val: 0.5 },
            { label: "+0.9", val: 0.9 },
            { label: "+0.998", val: 0.998 },
          ].map((preset) => (
            <button
              key={preset.label}
              onClick={() => onSpinChange(preset.val)}
              className={`py-1 text-[10px] font-mono rounded border transition-colors ${
                Math.abs(aStar - preset.val) < 0.01
                  ? "bg-amber-500/20 border-amber-500/60 text-amber-300 font-bold"
                  : "bg-slate-900/60 border-slate-800/80 text-slate-400 hover:text-slate-200"
              }`}
            >
              {preset.label}
            </button>
          ))}
        </div>
      </div>

      {/* 3. Observer Colatitude Inclination */}
      <div className="space-y-2">
        <div className="flex justify-between items-center text-xs font-mono">
          <span className="text-slate-400">Observer Inclination θₒ</span>
          <span className="text-sky-300 font-bold">{observerInclinationDeg.toFixed(1)}°</span>
        </div>
        <input
          type="range"
          min="0"
          max="180"
          step="1"
          value={observerInclinationDeg}
          onChange={(e) => onInclinationChange(parseFloat(e.target.value))}
          className="w-full h-1.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-sky-500"
        />
        <div className="grid grid-cols-4 gap-1 pt-1">
          {[
            { label: "0° (Pole)", val: 0 },
            { label: "45° (Mid)", val: 45 },
            { label: "90° (Eq)", val: 90 },
            { label: "163° (M87*)", val: 163 },
          ].map((preset) => (
            <button
              key={preset.label}
              onClick={() => onInclinationChange(preset.val)}
              className={`py-1 text-[10px] font-mono rounded border transition-colors ${
                Math.abs(observerInclinationDeg - preset.val) < 1.0
                  ? "bg-sky-500/20 border-sky-500/60 text-sky-300 font-bold"
                  : "bg-slate-900/60 border-slate-800/80 text-slate-400 hover:text-slate-200"
              }`}
            >
              {preset.label}
            </button>
          ))}
        </div>
      </div>

      {/* 4. Camera View Presets */}
      <div className="space-y-1.5 pt-1">
        <label className="text-xs font-mono text-slate-400 flex items-center gap-1.5">
          <Camera className="w-3.5 h-3.5 text-sky-400" />
          <span>Camera Perspective Preset</span>
        </label>
        <div className="grid grid-cols-4 gap-1">
          {(["cinematic", "equatorial", "polar", "perspective"] as CameraPreset[]).map(
            (preset) => (
              <button
                key={preset}
                onClick={() => onSettingsChange({ cameraPreset: preset })}
                className={`py-1.5 capitalize text-[10px] font-mono rounded border transition-colors ${
                  settings.cameraPreset === preset
                    ? "bg-sky-500/20 border-sky-500 text-sky-300 font-bold"
                    : "bg-slate-900/60 border-slate-800 text-slate-400 hover:text-slate-200"
                }`}
              >
                {preset}
              </button>
            )
          )}
        </div>
      </div>

      {/* 5. Geometric & Physical Layers */}
      <div className="space-y-2 pt-1 border-t border-slate-800/60">
        <div className="flex items-center gap-1.5 text-xs font-mono text-slate-400">
          <Layers className="w-3.5 h-3.5 text-amber-400" />
          <span>Physical Layers & Geometries</span>
        </div>

        <div className="grid grid-cols-2 gap-2 text-xs font-mono">
          <label className="flex items-center gap-2 cursor-pointer bg-slate-900/40 p-2 rounded-lg border border-slate-800/60 hover:border-slate-700">
            <input
              type="checkbox"
              checked={settings.showEventHorizon}
              onChange={(e) => onSettingsChange({ showEventHorizon: e.target.checked })}
              className="rounded accent-sky-500"
            />
            <span>Event Horizon</span>
          </label>

          <label className="flex items-center gap-2 cursor-pointer bg-slate-900/40 p-2 rounded-lg border border-slate-800/60 hover:border-slate-700">
            <input
              type="checkbox"
              checked={settings.showPhotonSphere}
              onChange={(e) => onSettingsChange({ showPhotonSphere: e.target.checked })}
              className="rounded accent-sky-500"
            />
            <span>{isKerr ? "Photon Region" : "Photon Sphere"}</span>
          </label>

          <label
            className={`flex items-center gap-2 p-2 rounded-lg border transition-opacity ${
              isKerr
                ? "cursor-pointer bg-slate-900/40 border-slate-800/60 hover:border-slate-700"
                : "opacity-40 cursor-not-allowed bg-slate-900/20 border-slate-900"
            }`}
          >
            <input
              type="checkbox"
              disabled={!isKerr}
              checked={settings.showErgosphere && isKerr}
              onChange={(e) => onSettingsChange({ showErgosphere: e.target.checked })}
              className="rounded accent-sky-500"
            />
            <span>Ergosphere</span>
          </label>

          <label className="flex items-center gap-2 cursor-pointer bg-slate-900/40 p-2 rounded-lg border border-slate-800/60 hover:border-slate-700">
            <input
              type="checkbox"
              checked={settings.showAccretionDisk}
              onChange={(e) => onSettingsChange({ showAccretionDisk: e.target.checked })}
              className="rounded accent-amber-500"
            />
            <span>Accretion Disk</span>
          </label>

          <label className="flex items-center gap-2 cursor-pointer bg-slate-900/40 p-2 rounded-lg border border-slate-800/60 hover:border-slate-700">
            <input
              type="checkbox"
              checked={settings.showTrajectories}
              onChange={(e) => onSettingsChange({ showTrajectories: e.target.checked })}
              className="rounded accent-emerald-500"
            />
            <span>Photon Rays</span>
          </label>

          <label className="flex items-center gap-2 cursor-pointer bg-slate-900/40 p-2 rounded-lg border border-slate-800/60 hover:border-slate-700">
            <input
              type="checkbox"
              checked={settings.showCoordinateGrid}
              onChange={(e) => onSettingsChange({ showCoordinateGrid: e.target.checked })}
              className="rounded accent-sky-500"
            />
            <span>Grid & Spin Axis</span>
          </label>
        </div>
      </div>

      {/* 6. Playback & Simulation Speed */}
      <div className="flex items-center justify-between pt-2 border-t border-slate-800/60">
        <button
          onClick={() => onSettingsChange({ isPaused: !settings.isPaused })}
          className={`flex items-center gap-2 px-3 py-1.5 text-xs font-mono rounded-lg border transition-colors ${
            settings.isPaused
              ? "bg-amber-500/10 border-amber-500/40 text-amber-300"
              : "bg-slate-900 border-slate-800 text-slate-300 hover:text-white"
          }`}
        >
          {settings.isPaused ? <Play className="w-3.5 h-3.5" /> : <Pause className="w-3.5 h-3.5" />}
          <span>{settings.isPaused ? "Resume Simulation" : "Pause Animation"}</span>
        </button>

        <div className="flex items-center gap-1">
          {[0.5, 1.0, 2.0].map((spd) => (
            <button
              key={spd}
              onClick={() => onSettingsChange({ animationSpeed: spd })}
              className={`px-2 py-1 text-[10px] font-mono rounded border ${
                settings.animationSpeed === spd
                  ? "bg-sky-500/20 border-sky-500 text-sky-300"
                  : "bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200"
              }`}
            >
              {spd}x
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}


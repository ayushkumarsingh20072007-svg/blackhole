"use client";

import React, { useState, useMemo } from "react";
import { computeProperties, BENCHMARK_10_SOLAR } from "@/lib/physics";
import {
  Compass,
  Sliders,
  Scale,
  ShieldCheck,
  Info,
  CircleDot,
  Check,
  Atom,
} from "lucide-react";

export default function BlackHoleExplorerPage() {
  const [preset, setPreset] = useState<string>("10_solar");
  const [customMass, setCustomMass] = useState<number>(10.0);
  const [customUnit, setCustomUnit] = useState<"M_sun" | "M_earth" | "kg">("M_sun");

  const activeMass = useMemo(() => {
    switch (preset) {
      case "earth":
        return { mass: 1.0, unit: "M_earth" as const };
      case "sun":
        return { mass: 1.0, unit: "M_sun" as const };
      case "10_solar":
        return { mass: 10.0, unit: "M_sun" as const };
      case "100_solar":
        return { mass: 100.0, unit: "M_sun" as const };
      case "sgr_a":
        return { mass: 4.154e6, unit: "M_sun" as const };
      case "m87":
        return { mass: 6.5e9, unit: "M_sun" as const };
      case "custom":
      default:
        return { mass: customMass, unit: customUnit };
    }
  }, [preset, customMass, customUnit]);

  const bhData = useMemo(() => {
    return computeProperties(activeMass.mass, activeMass.unit);
  }, [activeMass]);

  return (
    <main className="flex-1 px-4 sm:px-6 lg:px-10 py-8 max-w-7xl mx-auto w-full space-y-10">
      {/* Header */}
      <header className="pb-6 border-b border-slate-800/80">
        <div className="flex items-center gap-3">
          <span className="p-2.5 rounded-xl bg-orange-500/10 border border-orange-500/30 text-orange-400">
            <Compass className="w-6 h-6" />
          </span>
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-100">
              Black Hole Explorer
            </h1>
            <p className="text-xs sm:text-sm text-slate-400 font-mono mt-0.5">
              Phase 1 • Day 1 & Day 2: Analytical Schwarzschild Radius & Dimensional Scaling
            </p>
          </div>
        </div>
      </header>

      {/* Mass Selection Controls */}
      <section className="space-y-4">
        <div className="flex items-center gap-2">
          <Sliders className="w-4 h-4 text-orange-400" />
          <h2 className="text-base font-bold text-slate-200">1. Select Gravitating Spacetime Mass</h2>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2.5">
          {[
            { id: "earth", label: "Earth Mass", desc: "1.0 M⊕" },
            { id: "sun", label: "Solar Mass", desc: "1.0 M☉" },
            { id: "10_solar", label: "Stellar BH", desc: "10.0 M☉ (Benchmark)" },
            { id: "100_solar", label: "Intermediate", desc: "100 M☉" },
            { id: "sgr_a", label: "Sagittarius A*", desc: "4.154M M☉" },
            { id: "m87", label: "M87*", desc: "6.5B M☉" },
            { id: "custom", label: "Custom Mass", desc: "User Input" },
          ].map((btn) => (
            <button
              key={btn.id}
              onClick={() => setPreset(btn.id)}
              className={`p-3 rounded-xl border text-left transition-all ${
                preset === btn.id
                  ? "border-orange-500 bg-orange-950/40 shadow-lg shadow-orange-500/10 text-white"
                  : "border-slate-800 bg-slate-900/60 hover:border-slate-700 text-slate-300"
              }`}
            >
              <div className="text-xs font-semibold">{btn.label}</div>
              <div className="text-[10px] text-slate-400 font-mono mt-0.5">{btn.desc}</div>
            </button>
          ))}
        </div>

        {preset === "custom" && (
          <div className="glass-panel rounded-xl p-4 flex flex-wrap items-center gap-4 border border-slate-800">
            <div className="flex-1 min-w-[200px]">
              <label className="block text-xs uppercase tracking-wider text-slate-400 mb-1 font-mono">
                Numerical Mass Value:
              </label>
              <input
                type="number"
                min="0.000001"
                step="any"
                value={customMass}
                onChange={(e) => setCustomMass(Math.max(1e-12, parseFloat(e.target.value) || 1))}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono text-sm focus:outline-none focus:border-orange-400"
              />
            </div>
            <div className="w-56">
              <label className="block text-xs uppercase tracking-wider text-slate-400 mb-1 font-mono">
                Mass Unit:
              </label>
              <select
                value={customUnit}
                onChange={(e) => setCustomUnit(e.target.value as any)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 text-sm focus:outline-none focus:border-orange-400 font-mono"
              >
                <option value="M_sun">Solar Masses (M☉)</option>
                <option value="M_earth">Earth Masses (M⊕)</option>
                <option value="kg">Kilograms (kg)</option>
              </select>
            </div>
          </div>
        )}
      </section>

      {/* Calculated Physical Scales */}
      <section className="space-y-4">
        <div className="flex items-center gap-2">
          <Scale className="w-4 h-4 text-cyan-400" />
          <h2 className="text-base font-bold text-slate-200">2. Relativistic Horizon & Scale Measurements</h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="glass-panel rounded-xl p-5 border-l-4 border-l-cyan-400">
            <div className="text-[11px] font-mono uppercase text-slate-400">Gravitating Mass (M)</div>
            <div className="text-xl sm:text-2xl font-bold font-mono text-cyan-400 mt-1">
              {bhData.mass_kg.toExponential(4)} <span className="text-xs text-slate-400">kg</span>
            </div>
            <div className="text-xs text-slate-400 mt-2">
              Input: {bhData.input_mass.toLocaleString()} {bhData.input_unit}
            </div>
          </div>

          <div className="glass-panel rounded-xl p-5 border-l-4 border-l-orange-400">
            <div className="text-[11px] font-mono uppercase text-slate-400">Event Horizon Radius (r_s)</div>
            <div className="text-xl sm:text-2xl font-bold font-mono text-orange-400 mt-1">
              {bhData.schwarzschild_radius_km < 0.01
                ? `${(bhData.schwarzschild_radius_m * 1000).toFixed(4)} mm`
                : `${bhData.schwarzschild_radius_km.toLocaleString(undefined, { maximumFractionDigits: 4 })} km`}
            </div>
            <div className="text-xs text-slate-400 mt-2 font-mono">
              r_s = 2GM / c²
            </div>
          </div>

          <div className="glass-panel rounded-xl p-5 border-l-4 border-l-amber-400">
            <div className="text-[11px] font-mono uppercase text-slate-400">Photon Sphere Radius (r_ph)</div>
            <div className="text-xl sm:text-2xl font-bold font-mono text-amber-400 mt-1">
              {bhData.photon_sphere_radius_km < 0.01
                ? `${(bhData.photon_sphere_radius_km * 1e6).toFixed(4)} mm`
                : `${bhData.photon_sphere_radius_km.toLocaleString(undefined, { maximumFractionDigits: 4 })} km`}
            </div>
            <div className="text-xs text-slate-400 mt-2 font-mono">
              r_ph = 1.5 · r_s = 3GM / c²
            </div>
          </div>

          <div className="glass-panel rounded-xl p-5 border-l-4 border-l-purple-400">
            <div className="text-[11px] font-mono uppercase text-slate-400">Critical Impact Parameter (b_c)</div>
            <div className="text-xl sm:text-2xl font-bold font-mono text-purple-400 mt-1">
              {bhData.critical_impact_parameter_km < 0.01
                ? `${(bhData.critical_impact_parameter_km * 1e6).toFixed(4)} mm`
                : `${bhData.critical_impact_parameter_km.toLocaleString(undefined, { maximumFractionDigits: 4 })} km`}
            </div>
            <div className="text-xs text-slate-400 mt-2 font-mono">
              b_c = (3√3 / 2) · r_s
            </div>
          </div>
        </div>
      </section>

      {/* Scientific Theory & Reference Benchmarks */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-panel rounded-xl p-6 border-slate-800 space-y-4">
          <div className="flex items-center gap-2 text-slate-100 font-bold text-base">
            <Info className="w-4 h-4 text-sky-400" /> Theoretical Foundations
          </div>
          <div className="space-y-3 text-xs text-slate-300 leading-relaxed">
            <p>
              In 1915, Karl Schwarzschild discovered the first exact vacuum solution to the Einstein Field Equations:
            </p>
            <div className="p-3 rounded-lg bg-slate-950 font-mono text-center text-sky-300 border border-slate-800">
              R_μν = 0
            </div>
            <p>
              Under <strong>Birkhoff’s Theorem</strong>, any spherically symmetric vacuum gravitational field is necessarily static and described uniquely by the Schwarzschild metric, regardless of the pulsation or internal dynamics of the central mass.
            </p>
            <p>
              Because r_s is directly proportional to M, the radius of the event horizon scales linearly with mass: exactly ≈ 2.9533 km per solar mass (M☉).
            </p>
          </div>
        </div>

        <div className="glass-panel rounded-xl p-6 border-slate-800 space-y-4">
          <div className="flex items-center gap-2 text-slate-100 font-bold text-base">
            <ShieldCheck className="w-4 h-4 text-emerald-400" /> Validated Physical Benchmarks
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="pb-2">Astrophysical Object</th>
                  <th className="pb-2">Mass</th>
                  <th className="pb-2">Horizon Radius (r_s)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 text-slate-300">
                <tr>
                  <td className="py-2 font-sans font-semibold text-slate-200">Earth ($M_\oplus$)</td>
                  <td className="py-2 text-slate-400">5.9722 × 10²⁴ kg</td>
                  <td className="py-2 text-orange-400">8.870 mm</td>
                </tr>
                <tr>
                  <td className="py-2 font-sans font-semibold text-slate-200">Sun ($M_\odot$)</td>
                  <td className="py-2 text-slate-400">1.98847 × 10³⁰ kg</td>
                  <td className="py-2 text-orange-400">2.9533 km</td>
                </tr>
                <tr className="bg-orange-500/5">
                  <td className="py-2 font-sans font-bold text-orange-300">Stellar BH (Benchmark)</td>
                  <td className="py-2 text-orange-200">10.0 M☉</td>
                  <td className="py-2 font-bold text-orange-400">29.5334 km</td>
                </tr>
                <tr>
                  <td className="py-2 font-sans font-semibold text-slate-200">Sagittarius A*</td>
                  <td className="py-2 text-slate-400">4.154 × 10⁶ M☉</td>
                  <td className="py-2 text-orange-400">1.2268 × 10⁷ km</td>
                </tr>
                <tr>
                  <td className="py-2 font-sans font-semibold text-slate-200">M87* Central BH</td>
                  <td className="py-2 text-slate-400">6.5 × 10⁹ M☉</td>
                  <td className="py-2 text-orange-400">1.9197 × 10¹⁰ km</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </main>
  );
}

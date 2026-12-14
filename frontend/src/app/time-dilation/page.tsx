"use client";

import React, { useState, useMemo, useEffect } from "react";
import { computeProperties, calculateTimeDilationFactor } from "@/lib/physics";
import {
  Clock,
  Sliders,
  Compass,
  Scale,
  ArrowRight,
  Info,
  ShieldCheck,
  Zap,
} from "lucide-react";

export default function TimeDilationLabPage() {
  const [massMultiple, setMassMultiple] = useState<number>(10.0);
  const [radiusMultiple, setRadiusMultiple] = useState<number>(2.0);
  const [coordTimeHours, setCoordTimeHours] = useState<number>(1.0);

  // Two-observer comparison
  const [obs1Mult, setObs1Mult] = useState<number>(1.5);
  const [obs2Mult, setObs2Mult] = useState<number>(5.0);

  // Animated clock tick emulation
  const [tick, setTick] = useState<number>(0);
  useEffect(() => {
    const timer = setInterval(() => setTick((t) => t + 1), 100);
    return () => clearInterval(timer);
  }, []);

  const bhData = useMemo(() => computeProperties(massMultiple, "M_sun"), [massMultiple]);

  const obsRadiusMeters = radiusMultiple * bhData.schwarzschild_radius_m;
  const dilationFactor = useMemo(() => {
    try {
      return calculateTimeDilationFactor(bhData.mass_kg, obsRadiusMeters);
    } catch {
      return 0.001;
    }
  }, [bhData.mass_kg, obsRadiusMeters]);

  const coordSeconds = coordTimeHours * 3600.0;
  const properSeconds = coordSeconds * dilationFactor;
  const properMinutes = properSeconds / 60.0;
  const properHours = properSeconds / 3600.0;
  const slowdownPercent = (1.0 - dilationFactor) * 100.0;

  // Comparison between two hovering observers
  const comp1Factor = useMemo(() => {
    try {
      return calculateTimeDilationFactor(bhData.mass_kg, obs1Mult * bhData.schwarzschild_radius_m);
    } catch {
      return 0;
    }
  }, [bhData.mass_kg, obs1Mult, bhData.schwarzschild_radius_m]);

  const comp2Factor = useMemo(() => {
    try {
      return calculateTimeDilationFactor(bhData.mass_kg, obs2Mult * bhData.schwarzschild_radius_m);
    } catch {
      return 0;
    }
  }, [bhData.mass_kg, obs2Mult, bhData.schwarzschild_radius_m]);

  const relativeClockRate = comp2Factor > 0 ? comp1Factor / comp2Factor : 0;

  return (
    <main className="flex-1 px-4 sm:px-6 lg:px-10 py-8 max-w-7xl mx-auto w-full space-y-10">
      {/* Header */}
      <header className="pb-6 border-b border-slate-800/80">
        <div className="flex items-center gap-3">
          <span className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-400">
            <Clock className="w-6 h-6" />
          </span>
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-100">
              Gravitational Time Dilation Laboratory
            </h1>
            <p className="text-xs sm:text-sm text-slate-400 font-mono mt-0.5">
              Phase 1 • Day 3: Metric Time Dilation Factor & Proper Time Transformations
            </p>
          </div>
        </div>
      </header>

      {/* Relativistic Time Dilation Formula Card */}
      <div className="glass-panel rounded-2xl p-6 border-amber-500/20">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
          <div className="md:col-span-2 space-y-2">
            <div className="text-xs font-mono uppercase text-amber-400 font-semibold tracking-wider">
              Exact Schwarzschild Time Dilation Formula
            </div>
            <p className="text-xs text-slate-300 leading-relaxed">
              In Schwarzschild spacetime, a clock held stationary at coordinate radius $r &gt; r_s$ has zero spatial coordinate velocity ($dr = d\theta = d\phi = 0$). Substituting into the line element $ds^2 = -c^2 d\tau^2 = -(1 - r_s/r)c^2 dt^2$ yields the exact time dilation ratio:
            </p>
          </div>
          <div className="p-4 rounded-xl bg-slate-950 border border-amber-500/30 text-center font-mono">
            <div className="text-base sm:text-lg font-bold text-amber-300">
              dτ/dt = √(1 - r_s / r)
            </div>
            <div className="text-[11px] text-slate-400 mt-1">
              dτ: Proper Time • dt: Coordinate Time
            </div>
          </div>
        </div>
      </div>

      {/* Live Experiment Controls & Visualizer */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Interactive Controls */}
        <div className="lg:col-span-5 glass-panel-orange rounded-2xl p-6 space-y-6">
          <h2 className="text-base font-bold text-orange-400 flex items-center gap-2">
            <Compass className="w-4 h-4" /> Experiment Parameters
          </h2>

          {/* Mass Multiple */}
          <div>
            <div className="flex justify-between items-center text-xs mb-2">
              <span className="text-slate-300 font-medium">Black Hole Mass (M):</span>
              <span className="font-mono text-orange-400 font-bold">{massMultiple.toFixed(1)} M☉</span>
            </div>
            <input
              type="range"
              min="1.0"
              max="50.0"
              step="0.5"
              value={massMultiple}
              onChange={(e) => setMassMultiple(parseFloat(e.target.value))}
              className="w-full accent-orange-500 bg-slate-800 rounded-lg h-2 cursor-pointer"
            />
            <div className="text-[11px] text-slate-400 font-mono mt-1">
              r_s = {bhData.schwarzschild_radius_km.toFixed(2)} km
            </div>
          </div>

          {/* Distance Slider */}
          <div>
            <div className="flex justify-between items-center text-xs mb-2">
              <span className="text-slate-300 font-medium">Stationary Hover Radius (r):</span>
              <span className="font-mono text-amber-400 font-bold">{radiusMultiple.toFixed(3)} r_s</span>
            </div>
            <input
              type="range"
              min="1.002"
              max="20.0"
              step="0.01"
              value={radiusMultiple}
              onChange={(e) => setRadiusMultiple(parseFloat(e.target.value))}
              className="w-full accent-amber-500 bg-slate-800 rounded-lg h-2 cursor-pointer"
            />
            <div className="flex justify-between text-[10px] text-slate-500 mt-1 font-mono">
              <span>1.002 r_s (Horizon Boundary)</span>
              <span>10.0 r_s</span>
              <span>20.0 r_s (Weak Field)</span>
            </div>
          </div>

          {/* Coordinate Radius in km */}
          <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800 text-xs font-mono space-y-1">
            <div className="text-slate-400">Physical Radial Coordinate:</div>
            <div className="text-slate-200 text-sm font-bold">
              {(obsRadiusMeters / 1000).toLocaleString(undefined, { maximumFractionDigits: 2 })} km
            </div>
            <div className="text-[11px] text-slate-500">
              Altitude above horizon: {((obsRadiusMeters - bhData.schwarzschild_radius_m) / 1000).toLocaleString(undefined, { maximumFractionDigits: 2 })} km
            </div>
          </div>

          {/* Coordinate Time Input */}
          <div>
            <label className="block text-xs uppercase tracking-wider text-slate-400 mb-1 font-mono">
              Reference Time on Earth / Infinity (Hours):
            </label>
            <input
              type="number"
              min="0.1"
              step="0.5"
              value={coordTimeHours}
              onChange={(e) => setCoordTimeHours(Math.max(0.01, parseFloat(e.target.value) || 1))}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono text-sm focus:outline-none focus:border-amber-400"
            />
          </div>
        </div>

        {/* Right: Real-time Relativistic Readouts */}
        <div className="lg:col-span-7 glass-panel rounded-2xl p-6 flex flex-col justify-between space-y-6">
          <div>
            <h2 className="text-base font-bold text-amber-400 flex items-center gap-2 mb-4">
              <Zap className="w-4 h-4" /> Relativistic Proper Time Output
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-6">
              <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800">
                <div className="text-xs uppercase tracking-wider text-slate-400 font-mono">
                  Dilation Factor (dτ / dt)
                </div>
                <div className="text-3xl font-extrabold text-amber-400 font-mono mt-1">
                  {dilationFactor.toFixed(6)}
                </div>
                <div className="text-xs text-slate-400 mt-1">
                  Fraction of distant observer clock speed
                </div>
              </div>

              <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800">
                <div className="text-xs uppercase tracking-wider text-slate-400 font-mono">
                  Clock Slowdown
                </div>
                <div className="text-3xl font-extrabold text-rose-400 font-mono mt-1">
                  {slowdownPercent.toFixed(2)}%
                </div>
                <div className="text-xs text-slate-400 mt-1">
                  Time passage loss relative to Earth
                </div>
              </div>
            </div>

            {/* Earth vs Astronaut Comparison */}
            <div className="p-5 rounded-xl bg-gradient-to-r from-slate-900 via-slate-900 to-amber-950/30 border border-amber-500/20 space-y-3">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-300 font-mono">
                Comparative Time Passage
              </div>

              <div className="flex flex-col sm:flex-row sm:items-center justify-between p-3 rounded-lg bg-slate-950/80 border border-slate-800 gap-2">
                <span className="text-sky-400 font-mono font-bold text-sm">
                  {coordTimeHours.toFixed(2)} hours on Earth
                </span>
                <ArrowRight className="w-4 h-4 text-slate-600 hidden sm:block" />
                <span className="text-amber-400 font-mono font-bold text-sm">
                  {properMinutes < 60
                    ? `${properMinutes.toFixed(2)} minutes`
                    : `${properHours.toFixed(3)} hours (${properMinutes.toFixed(1)} mins)`}
                </span>
              </div>

              <p className="text-xs text-slate-400 leading-relaxed">
                As the astronaut hovers at r = {radiusMultiple.toFixed(2)} r_s, their wristwatch runs locally at 1 second/second, but from Earth’s vantage point, the astronaut’s clock ticks significantly slower due to deep gravitational potential.
              </p>
            </div>
          </div>

          <div className="pt-4 border-t border-slate-800 text-xs text-slate-500 flex justify-between font-mono">
            <span>Verified Day 3 Engine</span>
            <span>dτ = dt √(1 - r_s/r)</span>
          </div>
        </div>
      </div>

      {/* Two-Observer Comparison Section */}
      <section className="glass-panel rounded-2xl p-6 border-slate-800 space-y-6">
        <div className="flex items-center gap-2">
          <Scale className="w-5 h-5 text-purple-400" />
          <h2 className="text-base font-bold text-slate-100">
            Compare Two Hovering Astronaut Clocks ($d\tau_1 / d\tau_2$)
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
          <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 space-y-2">
            <label className="block text-xs uppercase tracking-wider text-slate-400 font-mono">
              Astronaut 1 Radius (r₁ / r_s):
            </label>
            <input
              type="number"
              min="1.002"
              max="100.0"
              step="0.1"
              value={obs1Mult}
              onChange={(e) => setObs1Mult(Math.max(1.002, parseFloat(e.target.value) || 1.1))}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono text-sm"
            />
            <div className="text-xs text-cyan-400 font-mono pt-1">
              Factor dτ₁/dt: {comp1Factor.toFixed(6)}
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 space-y-2">
            <label className="block text-xs uppercase tracking-wider text-slate-400 font-mono">
              Astronaut 2 Radius (r₂ / r_s):
            </label>
            <input
              type="number"
              min="1.002"
              max="100.0"
              step="0.1"
              value={obs2Mult}
              onChange={(e) => setObs2Mult(Math.max(1.002, parseFloat(e.target.value) || 1.1))}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono text-sm"
            />
            <div className="text-xs text-amber-400 font-mono pt-1">
              Factor dτ₂/dt: {comp2Factor.toFixed(6)}
            </div>
          </div>

          <div className="p-4 rounded-xl bg-purple-950/20 border border-purple-500/30 space-y-2">
            <div className="text-xs uppercase tracking-wider text-purple-300 font-semibold font-mono">
              Relative Clock Ratio (dτ₁ / dτ₂)
            </div>
            <div className="text-2xl font-bold font-mono text-purple-400">
              {relativeClockRate.toFixed(6)}
            </div>
            <div className="text-xs text-slate-400">
              For every 1 hr elapsed on Astronaut 2’s clock, Astronaut 1 experiences {(relativeClockRate * 60).toFixed(2)} minutes.
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}

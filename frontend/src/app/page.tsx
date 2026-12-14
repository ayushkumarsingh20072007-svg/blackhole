"use client";

import React from "react";
import Link from "next/link";
import SpacetimeHero from "@/components/SpacetimeHero";
import { BENCHMARK_10_SOLAR } from "@/lib/physics";
import {
  Compass,
  Clock,
  Grid3X3,
  Orbit,
  Zap,
  BookOpen,
  ArrowRight,
  ShieldCheck,
  CheckCircle2,
  Layers,
  Atom,
  Sliders,
  Scale,
  Sparkles,
} from "lucide-react";

export default function OverviewPage() {
  return (
    <main className="flex-1 px-4 sm:px-6 lg:px-10 py-8 max-w-7xl mx-auto w-full space-y-12">
      {/* Top Header */}
      <header className="flex flex-col md:flex-row md:items-center justify-between pb-6 border-b border-slate-800/80 gap-4">
        <div>
          <div className="flex items-center gap-3">
            <span className="p-2 rounded-xl bg-gradient-to-tr from-amber-500/20 to-orange-500/20 border border-orange-500/30 text-orange-400">
              <Orbit className="w-6 h-6 animate-spin-slow" />
            </span>
            <div>
              <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight bg-gradient-to-r from-slate-100 via-sky-200 to-orange-400 bg-clip-text text-transparent">
                EVENT HORIZON
              </h1>
              <p className="text-sm text-slate-400 font-medium">
                Interactive Black Hole Simulation & General Relativity Laboratory
              </p>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-mono">
            <ShieldCheck className="w-3.5 h-3.5" /> Next.js App Router
          </span>
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-sky-500/10 text-sky-400 border border-sky-500/20 font-mono">
            <Atom className="w-3.5 h-3.5" /> 183 Tests Passing (Day 1–6)
          </span>
        </div>
      </header>

      {/* A. Hero Section with Cinematic Black Hole Visualization */}
      <section className="space-y-6">
        <div className="glass-panel rounded-2xl p-6 sm:p-8 relative overflow-hidden border border-slate-800/80">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            <div className="lg:col-span-5 space-y-4">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-md bg-orange-500/10 border border-orange-500/30 text-orange-400 text-xs font-mono font-medium">
                <Sparkles className="w-3.5 h-3.5" /> General Relativistic Laboratory
              </div>
              <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-100">
                Spacetime Curvature & Geodesic Ray Tracing
              </h2>
              <p className="text-sm text-slate-300 leading-relaxed">
                EVENT HORIZON is a precision scientific computing platform simulating the exterior vacuum solution of Einstein’s Field Equations (R_μν = 0) for non-rotating, uncharged Schwarzschild black holes.
              </p>
              <p className="text-xs text-slate-400 leading-relaxed">
                From exact closed-form metric tensors and gravitational time dilation to numerical null-geodesic trajectories using Dormand-Prince 8th-order integration, every simulation is grounded in exact mathematical derivations and verified against physical benchmarks.
              </p>

              <div className="pt-2 flex flex-wrap gap-3">
                <Link
                  href="/explorer"
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-orange-500 hover:bg-orange-600 text-slate-950 font-bold text-xs transition-all shadow-md shadow-orange-500/20"
                >
                  <Compass className="w-4 h-4" /> Explore Black Holes
                </Link>
                <Link
                  href="/photon-trajectories"
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-200 font-semibold text-xs transition-all"
                >
                  <Zap className="w-4 h-4 text-sky-400" /> Trajectory Engine
                </Link>
              </div>
            </div>

            <div className="lg:col-span-7">
              <div className="rounded-xl overflow-hidden border border-slate-800/80 shadow-2xl bg-black/60">
                <SpacetimeHero dilationFactor={0.7071} radiusMultiple={2.0} />
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* B. Implemented Physics Modules (Days 1–6) */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Layers className="w-5 h-5 text-sky-400" />
            <h2 className="text-xl font-bold text-slate-100">Physics Modules</h2>
          </div>
          <span className="text-xs text-slate-400 font-mono">Exterior Schwarzschild Solution</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {/* Module 1: Schwarzschild Radius */}
          <Link
            href="/explorer"
            className="glass-panel p-5 rounded-xl border border-slate-800 hover:border-orange-500/40 transition-all group flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="p-2 rounded-lg bg-orange-500/10 text-orange-400 border border-orange-500/20">
                  <Compass className="w-4 h-4" />
                </span>
                <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-400">
                  Day 1–2 Core
                </span>
              </div>
              <h3 className="font-bold text-slate-100 group-hover:text-orange-400 transition-colors text-base">
                Schwarzschild Radius
              </h3>
              <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">
                Calculates the causal event horizon boundary $r_s = 2GM/c^2$ and physical scales for solar, planetary, and supermassive bodies.
              </p>
              <div className="mt-3 p-2.5 rounded-lg bg-slate-950/80 border border-slate-800 font-mono text-[11px] text-orange-300">
                r_s = 2GM / c²
              </div>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-800/60 flex items-center justify-between text-xs text-slate-400 group-hover:text-slate-200">
              <span>Open Module</span>
              <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
            </div>
          </Link>

          {/* Module 2: Gravitational Time Dilation */}
          <Link
            href="/time-dilation"
            className="glass-panel p-5 rounded-xl border border-slate-800 hover:border-amber-500/40 transition-all group flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="p-2 rounded-lg bg-amber-500/10 text-amber-400 border border-amber-500/20">
                  <Clock className="w-4 h-4" />
                </span>
                <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-400">
                  Day 3 Core
                </span>
              </div>
              <h3 className="font-bold text-slate-100 group-hover:text-amber-400 transition-colors text-base">
                Gravitational Time Dilation
              </h3>
              <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">
                Computes proper time interval dτ = dt√(1 - r_s/r) on hovering wristwatches compared to distant observers at infinity.
              </p>
              <div className="mt-3 p-2.5 rounded-lg bg-slate-950/80 border border-slate-800 font-mono text-[11px] text-amber-300">
                dτ/dt = √(1 - r_s/r)
              </div>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-800/60 flex items-center justify-between text-xs text-slate-400 group-hover:text-slate-200">
              <span>Open Module</span>
              <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
            </div>
          </Link>

          {/* Module 3: Schwarzschild Metric */}
          <Link
            href="/spacetime"
            className="glass-panel p-5 rounded-xl border border-slate-800 hover:border-sky-500/40 transition-all group flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="p-2 rounded-lg bg-sky-500/10 text-sky-400 border border-sky-500/20">
                  <Grid3X3 className="w-4 h-4" />
                </span>
                <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-400">
                  Day 4 Core
                </span>
              </div>
              <h3 className="font-bold text-slate-100 group-hover:text-sky-400 transition-colors text-base">
                Schwarzschild Metric Tensor
              </h3>
              <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">
                4×4 diagonal pseudo-Riemannian tensor g_μν with signature (-, +, +, +) and spacetime interval ds² invariant.
              </p>
              <div className="mt-3 p-2.5 rounded-lg bg-slate-950/80 border border-slate-800 font-mono text-[11px] text-sky-300">
                ds² = g_tt c²dt² + g_rr dr² + ...
              </div>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-800/60 flex items-center justify-between text-xs text-slate-400 group-hover:text-slate-200">
              <span>Open Module</span>
              <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
            </div>
          </Link>

          {/* Module 4: Photon Sphere */}
          <Link
            href="/photon-orbits"
            className="glass-panel p-5 rounded-xl border border-slate-800 hover:border-cyan-500/40 transition-all group flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="p-2 rounded-lg bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
                  <Orbit className="w-4 h-4" />
                </span>
                <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-400">
                  Day 5 Core
                </span>
              </div>
              <h3 className="font-bold text-slate-100 group-hover:text-cyan-400 transition-colors text-base">
                Photon Sphere
              </h3>
              <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">
                Unstable circular null orbit at r_ph = 1.5 · r_s where light rays can orbit the black hole indefinitely.
              </p>
              <div className="mt-3 p-2.5 rounded-lg bg-slate-950/80 border border-slate-800 font-mono text-[11px] text-cyan-300">
                r_ph = 1.5 · r_s = 3GM / c²
              </div>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-800/60 flex items-center justify-between text-xs text-slate-400 group-hover:text-slate-200">
              <span>Open Module</span>
              <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
            </div>
          </Link>

          {/* Module 5: Critical Impact Parameter */}
          <Link
            href="/photon-orbits"
            className="glass-panel p-5 rounded-xl border border-slate-800 hover:border-purple-500/40 transition-all group flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="p-2 rounded-lg bg-purple-500/10 text-purple-400 border border-purple-500/20">
                  <Scale className="w-4 h-4" />
                </span>
                <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-400">
                  Day 5 Core
                </span>
              </div>
              <h3 className="font-bold text-slate-100 group-hover:text-purple-400 transition-colors text-base">
                Critical Impact Parameter
              </h3>
              <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">
                The asymptotic capture-scattering boundary b_crit = (3√3 / 2) · r_s and maximum effective potential barrier.
              </p>
              <div className="mt-3 p-2.5 rounded-lg bg-slate-950/80 border border-slate-800 font-mono text-[11px] text-purple-300">
                b_c = (3√3 / 2) · r_s ≈ 2.598 r_s
              </div>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-800/60 flex items-center justify-between text-xs text-slate-400 group-hover:text-slate-200">
              <span>Open Module</span>
              <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
            </div>
          </Link>

          {/* Module 6: Numerical Photon Trajectories */}
          <Link
            href="/photon-trajectories"
            className="glass-panel p-5 rounded-xl border border-slate-800 hover:border-emerald-500/40 transition-all group flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="p-2 rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  <Zap className="w-4 h-4" />
                </span>
                <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-400">
                  Day 6 Core
                </span>
              </div>
              <h3 className="font-bold text-slate-100 group-hover:text-emerald-400 transition-colors text-base">
                Numerical Photon Trajectories
              </h3>
              <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">
                Second-order Binet orbit solver using DOP853 integration with calibrated error tolerance for weak and strong field deflection.
              </p>
              <div className="mt-3 p-2.5 rounded-lg bg-slate-950/80 border border-slate-800 font-mono text-[11px] text-emerald-300">
                d²u/dφ² + u = (3/2) r_s u²
              </div>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-800/60 flex items-center justify-between text-xs text-slate-400 group-hover:text-slate-200">
              <span>Open Module</span>
              <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
            </div>
          </Link>
        </div>
      </section>

      {/* C. Scientific Reference Panel (Verified 10 Solar Mass Benchmarks) */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-amber-400" />
            <h2 className="text-xl font-bold text-slate-100">Scientific Reference Benchmark</h2>
          </div>
          <span className="text-xs text-amber-400/90 font-mono bg-amber-500/10 px-2.5 py-1 rounded-md border border-amber-500/20">
            Validated Reference Standard
          </span>
        </div>

        <div className="glass-panel rounded-2xl p-6 border-amber-500/20">
          <div className="mb-4">
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 font-mono">
              Canonical 10-Solar-Mass Benchmark System (M = 10 M☉ = 1.98847 × 10³¹ kg)
            </div>
            <p className="text-xs text-slate-400 mt-1">
              The following values are established theoretical reference benchmarks derived strictly from CODATA SI physical constants (G = 6.67430 × 10⁻¹¹ m³ kg⁻¹ s⁻², c = 299,792,458 m s⁻¹), not uncalibrated or live observational sensor measurements.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800/80">
              <div className="text-xs text-slate-400 font-medium">Schwarzschild Radius (r_s = 2GM / c²)</div>
              <div className="text-lg sm:text-xl font-bold font-mono text-orange-400 mt-1">
                {BENCHMARK_10_SOLAR.schwarzschild_radius_m.toFixed(12)} <span className="text-xs text-slate-400 font-sans">m</span>
              </div>
              <div className="text-xs text-slate-500 font-mono mt-1">
                ≈ {BENCHMARK_10_SOLAR.schwarzschild_radius_km.toFixed(6)} km
              </div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800/80">
              <div className="text-xs text-slate-400 font-medium">Photon Sphere Radius (r_ph = 1.5 · r_s)</div>
              <div className="text-lg sm:text-xl font-bold font-mono text-cyan-400 mt-1">
                {BENCHMARK_10_SOLAR.photon_sphere_radius_m.toFixed(12)} <span className="text-xs text-slate-400 font-sans">m</span>
              </div>
              <div className="text-xs text-slate-500 font-mono mt-1">
                ≈ {BENCHMARK_10_SOLAR.photon_sphere_radius_km.toFixed(6)} km
              </div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800/80">
              <div className="text-xs text-slate-400 font-medium">Critical Impact Parameter (b_crit = [3√3 / 2] · r_s)</div>
              <div className="text-lg sm:text-xl font-bold font-mono text-purple-400 mt-1">
                {BENCHMARK_10_SOLAR.critical_impact_parameter_m.toFixed(11)} <span className="text-xs text-slate-400 font-sans">m</span>
              </div>
              <div className="text-xs text-slate-500 font-mono mt-1">
                ≈ {BENCHMARK_10_SOLAR.critical_impact_parameter_km.toFixed(6)} km
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* D. Project Progress (Days 1–6) */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5 text-emerald-400" />
            <h2 className="text-xl font-bold text-slate-100">Project Roadmap & Implemented Phases</h2>
          </div>
          <span className="text-xs font-mono text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 rounded">
            Phase 1 Foundation
          </span>
        </div>

        <div className="glass-panel rounded-2xl p-6 border-slate-800">
          <div className="space-y-4">
            {[
              {
                day: "Day 1",
                title: "SI Constants & Analytical Schwarzschild Foundation",
                status: "Completed",
                desc: "Defined immutable constants (G, c, M_sun, M_earth), r_s, r_ph, and strict unit input validation.",
              },
              {
                day: "Day 2",
                title: "Black Hole Calculator & Polymorphic Mass Conversions",
                status: "Completed",
                desc: "Engineered BlackHoleCalculator dataclasses, solar/earth/kg units, and reference examples.",
              },
              {
                day: "Day 3",
                title: "Gravitational Time Dilation Laboratory",
                status: "Completed",
                desc: "Implemented exact proper time, coordinate time, and two-observer clock comparisons.",
              },
              {
                day: "Day 4",
                title: "Schwarzschild Metric & Spacetime Geometry",
                status: "Completed",
                desc: "Constructed 4x4 metric tensor g_μν, line element ds², and polar angle domain validation.",
              },
              {
                day: "Day 5",
                title: "Photon Sphere & Null Geodesic Effective Potential",
                status: "Completed",
                desc: "Derived b_critical, effective potential U(r) = (1 - r_s/r)/r², and trajectory classification.",
              },
              {
                day: "Day 6",
                title: "Numerical Photon Trajectory Engine & DOP853 Solver",
                status: "Completed",
                desc: "Solved Binet ODE with SciPy DOP853, calibrated error tolerances, and weak-field audit.",
              },
            ].map((item, idx) => (
              <div
                key={item.day}
                className="flex flex-col sm:flex-row sm:items-center justify-between p-3.5 rounded-xl bg-slate-900/60 border border-slate-800/80 gap-3"
              >
                <div className="flex items-start sm:items-center gap-3">
                  <div className="w-7 h-7 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 flex items-center justify-center font-mono text-xs font-bold shrink-0">
                    {idx + 1}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-sm text-slate-100">{item.title}</span>
                      <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-slate-800 text-slate-300">
                        {item.day}
                      </span>
                    </div>
                    <p className="text-xs text-slate-400 mt-0.5">{item.desc}</p>
                  </div>
                </div>

                <div className="flex items-center gap-2 self-end sm:self-auto shrink-0">
                  <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-400 font-mono">
                    <CheckCircle2 className="w-3.5 h-3.5" /> {item.status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="pt-8 border-t border-slate-900 text-xs text-slate-500 flex flex-col sm:flex-row items-center justify-between gap-4">
        <div>EVENT HORIZON — Scientific Python Physics Core & Next.js Laboratory</div>
        <div className="font-mono text-[11px]">General Relativity exterior vacuum solution (R_μν = 0)</div>
      </footer>
    </main>
  );
}

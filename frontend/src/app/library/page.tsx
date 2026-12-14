"use client";

import React from "react";
import { BENCHMARK_10_SOLAR, G, C, SOLAR_MASS, EARTH_MASS } from "@/lib/physics";
import {
  BookOpen,
  Atom,
  ShieldCheck,
  FileText,
  Binary,
  Compass,
  Clock,
  Grid3X3,
  Orbit,
  Zap,
} from "lucide-react";

export default function PhysicsLibraryPage() {
  return (
    <main className="flex-1 px-4 sm:px-6 lg:px-10 py-8 max-w-7xl mx-auto w-full space-y-10">
      {/* Header */}
      <header className="pb-6 border-b border-slate-800/80">
        <div className="flex items-center gap-3">
          <span className="p-2.5 rounded-xl bg-purple-500/10 border border-purple-500/30 text-purple-400">
            <BookOpen className="w-6 h-6" />
          </span>
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-100">
              Physics Library & Documentation
            </h1>
            <p className="text-xs sm:text-sm text-slate-400 font-mono mt-0.5">
              General Relativistic Foundations, CODATA Constants, Verified Benchmarks, & Mathematical Formulations
            </p>
          </div>
        </div>
      </header>

      {/* 1. Fundamental Physical Constants */}
      <section className="space-y-4">
        <div className="flex items-center gap-2">
          <Atom className="w-4 h-4 text-cyan-400" />
          <h2 className="text-base font-bold text-slate-200">1. Established Physical Constants</h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="glass-panel rounded-xl p-4 border border-slate-800">
            <div className="text-[11px] font-mono uppercase text-slate-400">Gravitational Constant (G)</div>
            <div className="text-lg font-bold font-mono text-cyan-400 mt-1">6.67430 × 10⁻¹¹</div>
            <div className="text-[11px] text-slate-500 font-mono mt-1">m³ kg⁻¹ s⁻² (CODATA 2018)</div>
          </div>

          <div className="glass-panel rounded-xl p-4 border border-slate-800">
            <div className="text-[11px] font-mono uppercase text-slate-400">Speed of Light (c)</div>
            <div className="text-lg font-bold font-mono text-orange-400 mt-1">299,792,458</div>
            <div className="text-[11px] text-slate-500 font-mono mt-1">m s⁻¹ (Exact SI Definition)</div>
          </div>

          <div className="glass-panel rounded-xl p-4 border border-slate-800">
            <div className="text-[11px] font-mono uppercase text-slate-400">Solar Mass (M☉)</div>
            <div className="text-lg font-bold font-mono text-amber-400 mt-1">1.98847 × 10³⁰</div>
            <div className="text-[11px] text-slate-500 font-mono mt-1">kg (IAU Standard)</div>
          </div>

          <div className="glass-panel rounded-xl p-4 border border-slate-800">
            <div className="text-[11px] font-mono uppercase text-slate-400">Earth Mass (M⊕)</div>
            <div className="text-lg font-bold font-mono text-emerald-400 mt-1">5.9722 × 10²⁴</div>
            <div className="text-[11px] text-slate-500 font-mono mt-1">kg (IAU Standard)</div>
          </div>
        </div>
      </section>

      {/* 2. Core Relativistic Equations Index */}
      <section className="space-y-4">
        <div className="flex items-center gap-2">
          <Binary className="w-4 h-4 text-purple-400" />
          <h2 className="text-base font-bold text-slate-200">2. Mathematical Formulation Compendium</h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="glass-panel rounded-xl p-5 border border-slate-800 space-y-3">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-100">
              <Compass className="w-4 h-4 text-orange-400" /> Schwarzschild Horizon & Radius
            </div>
            <div className="p-3 rounded-lg bg-slate-950 font-mono text-xs text-orange-300 border border-slate-800">
              r_s = 2GM / c² ≈ 2.9533 × 10³ · (M / M☉) m
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              Demarcates the boundary beyond which the radial coordinate becomes timelike and the outward escape cone shrinks to zero.
            </p>
          </div>

          <div className="glass-panel rounded-xl p-5 border border-slate-800 space-y-3">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-100">
              <Clock className="w-4 h-4 text-amber-400" /> Gravitational Time Dilation
            </div>
            <div className="p-3 rounded-lg bg-slate-950 font-mono text-xs text-amber-300 border border-slate-800">
              dτ = dt · √(1 - r_s / r)
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              Relates proper wristwatch ticks dτ for stationary observers held at radius r to coordinate ticks dt at asymptotic infinity.
            </p>
          </div>

          <div className="glass-panel rounded-xl p-5 border border-slate-800 space-y-3">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-100">
              <Grid3X3 className="w-4 h-4 text-sky-400" /> Spacetime Metric Line Element
            </div>
            <div className="p-3 rounded-lg bg-slate-950 font-mono text-xs text-sky-300 border border-slate-800 overflow-x-auto">
              ds² = -(1 - r_s / r) c² dt² + (1 - r_s / r)⁻¹ dr² + r² dΩ²
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              Standard exterior Schwarzschild metric in spherical coordinates (t, r, θ, φ) with dΩ² = dθ² + sin²(θ) dφ².
            </p>
          </div>

          <div className="glass-panel rounded-xl p-5 border border-slate-800 space-y-3">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-100">
              <Orbit className="w-4 h-4 text-cyan-400" /> Null Geodesic Effective Potential
            </div>
            <div className="p-3 rounded-lg bg-slate-950 font-mono text-xs text-cyan-300 border border-slate-800">
              U(r) = (1 - r_s / r) / r² = 1/r² - r_s / r³
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              Governs radial motion of photons. The potential attains its global maximum U_max = 4 / (27 r_s²) = 1 / b_c² precisely at r_ph = 1.5 r_s.
            </p>
          </div>

          <div className="glass-panel rounded-xl p-5 border border-slate-800 space-y-3 md:col-span-2">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-100">
              <Zap className="w-4 h-4 text-emerald-400" /> Second-Order Binet Orbit Equation
            </div>
            <div className="p-3 rounded-lg bg-slate-950 font-mono text-xs text-emerald-300 border border-slate-800">
              d²u/dφ² + u = (3/2) r_s u²   [where u ≡ 1/r]
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              Differentiated from the first-order null-geodesic equation. The nonlinear right-hand term +(3/2) r_s u² represents the exact General Relativistic curvature correction to classical Newtonian optics.
            </p>
          </div>
        </div>
      </section>

      {/* 3. Canonical 10 Solar Mass Reference Table */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-amber-400" />
            <h2 className="text-base font-bold text-slate-200">3. Canonical 10-Solar-Mass Verified Benchmarks</h2>
          </div>
          <span className="text-xs font-mono text-amber-400">Double Precision float64</span>
        </div>

        <div className="glass-panel rounded-xl p-6 border-slate-800 overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="pb-2.5">Physical Quantity</th>
                <th className="pb-2.5">Exact Analytical Formula</th>
                <th className="pb-2.5">Verified Numerical Value</th>
                <th className="pb-2.5">Units</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 text-slate-300">
              <tr>
                <td className="py-2.5 font-sans font-semibold text-slate-100">Schwarzschild Radius (r_s)</td>
                <td className="py-2.5 text-orange-400">2GM / c²</td>
                <td className="py-2.5 font-bold text-orange-300">29,533.393820668785</td>
                <td className="py-2.5 text-slate-400">m</td>
              </tr>
              <tr>
                <td className="py-2.5 font-sans font-semibold text-slate-100">Photon Sphere Radius (r_ph)</td>
                <td className="py-2.5 text-cyan-400">1.5 · r_s</td>
                <td className="py-2.5 font-bold text-cyan-300">44,300.090731003176</td>
                <td className="py-2.5 text-slate-400">m</td>
              </tr>
              <tr>
                <td className="py-2.5 font-sans font-semibold text-slate-100">Critical Impact Parameter (b_crit)</td>
                <td className="py-2.5 text-purple-400">(3√3 / 2) · r_s</td>
                <td className="py-2.5 font-bold text-purple-300">76,730.00792600859</td>
                <td className="py-2.5 text-slate-400">m</td>
              </tr>
              <tr>
                <td className="py-2.5 font-sans font-semibold text-slate-100">Peak Effective Potential (U_max)</td>
                <td className="py-2.5 text-emerald-400">4 / (27 r_s²) = 1 / b_c²</td>
                <td className="py-2.5 font-bold text-emerald-300">1.698515497836534 × 10⁻¹⁰</td>
                <td className="py-2.5 text-slate-400">m⁻²</td>
              </tr>
              <tr>
                <td className="py-2.5 font-sans font-semibold text-slate-100">Weak-Field Deflection (b = 1000 r_s)</td>
                <td className="py-2.5 text-sky-400">2 r_s / b + (15π/16)(r_s/b)²</td>
                <td className="py-2.5 font-bold text-sky-300">0.00200295</td>
                <td className="py-2.5 text-slate-400">rad</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* 4. Coordinate Radius vs Proper Radial Distance */}
      <section className="glass-panel rounded-xl p-6 border-slate-800 space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-slate-100">
          <FileText className="w-4 h-4 text-sky-400" /> Areal Radius vs Proper Radial Distance
        </div>
        <p className="text-xs text-slate-300 leading-relaxed">
          In Schwarzschild coordinates, $r$ is the <strong>areal radius</strong>, defined geometrically such that the proper surface area of a sphere of constant $(t, r)$ is $A = 4\pi r^2$.
        </p>
        <p className="text-xs text-slate-400 leading-relaxed">
          The physical <strong>proper radial distance</strong> $\Delta\sigma$ measured by static rulers between radial coordinates $r_1$ and $r_2$ is stretched by spatial metric curvature:
        </p>
        <div className="p-3 rounded-lg bg-slate-950 font-mono text-center text-xs text-sky-300 border border-slate-800">
          Δσ = ∫ √(g_rr) dr = ∫ dr / √(1 - r_s / r) &gt; r₂ - r₁
        </div>
      </section>
    </main>
  );
}

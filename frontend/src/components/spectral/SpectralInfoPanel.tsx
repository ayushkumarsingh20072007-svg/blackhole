"use client";

import React from "react";
import { Atom, BookOpen, Info, Server } from "lucide-react";
import type { SpectralCubeResult, SpectralPixelProbe } from "./types";

interface SpectralInfoPanelProps {
  result: SpectralCubeResult | null;
  selectedPixel: SpectralPixelProbe | null;
  backendOnline: boolean;
}

export default function SpectralInfoPanel({
  result,
  selectedPixel,
  backendOnline,
}: SpectralInfoPanelProps) {
  if (!result) return null;

  const restKev = result.line_model.rest_frequency_hz / ((1000.0 * 1.602176634e-19) / 6.62607015e-34);

  return (
    <div
      className="bg-slate-950/85 border border-slate-800/85 rounded-2xl p-4 space-y-4 shadow-2xl"
      style={{ contentVisibility: "auto", containIntrinsicSize: "auto 500px" }}
    >
      <div className="flex items-center justify-between pb-2.5 border-b border-slate-800/70">
        <h2 className="font-mono text-xs uppercase tracking-wider text-slate-200 font-bold flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-emerald-400" />
          <span>Spectroscopy Equations &amp; Units</span>
        </h2>
        <div className="flex items-center gap-1.5 text-[11px] font-mono">
          <Server className={`w-3.5 h-3.5 ${backendOnline ? "text-emerald-400" : "text-amber-400"}`} />
          <span className={backendOnline ? "text-emerald-300" : "text-amber-300"}>
            {backendOnline ? "API Online" : "Baseline Cube"}
          </span>
        </div>
      </div>

      {/* Selected Pixel Radiometry Readout */}
      {selectedPixel && (
        <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 space-y-2 text-xs font-mono">
          <div className="flex justify-between items-center text-sky-300 font-bold border-b border-slate-800 pb-1">
            <span>Selected Ray Probe</span>
            <span>
              ({selectedPixel.alpha_rg.toFixed(2)}, {selectedPixel.beta_rg.toFixed(2)}) rg
            </span>
          </div>
          <div className="grid grid-cols-2 gap-2 text-[11px]">
            <div>
              <span className="text-slate-400 block">Redshift g = ν_obs/ν_emit</span>
              <strong className={(selectedPixel.frequency_shift_g ?? 1) >= 1 ? "text-cyan-300" : "text-orange-400"}>
                {selectedPixel.frequency_shift_g?.toFixed(4) ?? "—"}
              </strong>
            </div>
            <div>
              <span className="text-slate-400 block">Shifted Peak E_obs</span>
              <strong className="text-amber-300">
                {selectedPixel.shifted_line_peak_kev
                  ? `${selectedPixel.shifted_line_peak_kev.toFixed(3)} keV (rest ${restKev.toFixed(1)})`
                  : "—"}
              </strong>
            </div>
            <div>
              <span className="text-slate-400 block">Slice I_ν (per Hz)</span>
              <strong className="text-emerald-300">{selectedPixel.slice_specific_intensity.toExponential(3)}</strong>
            </div>
            <div>
              <span className="text-slate-400 block">
                Band ∫ I_ν dν ({result.energies_kev[0].toFixed(1)}–{result.energies_kev[result.energies_kev.length - 1].toFixed(1)} keV)
              </span>
              <strong className="text-purple-300">{selectedPixel.bolometric_radiance.toExponential(3)}</strong>
            </div>
          </div>
        </div>
      )}

      {/* Radiometric Definitions */}
      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-2 text-[11px] font-mono text-slate-300 leading-relaxed">
        <h3 className="text-xs font-bold text-slate-100 flex items-center gap-1.5">
          <Atom className="w-3.5 h-3.5 text-sky-400" />
          Relativistic Radiative Transfer Law
        </h3>
        <p>
          <strong className="text-sky-300">Liouville Invariance:</strong>{" "}
          <code>I_ν / ν³ = invariant</code> along vacuum Kerr geodesics yields{" "}
          <code className="text-emerald-300">I_ν,obs(ν_obs) = g³ · I_ν,emit(ν_obs / g)</code>.
        </p>
        <ul className="space-y-1 text-slate-400 list-disc pl-4">
          <li>
            <strong>Specific Intensity I_ν:</strong> Radiance per Hz at each pixel (uses Day 15 Lambertian{" "}
            <code>I_emit = F_emit / π</code>).
          </li>
          <li>
            <strong>Spectral Flux Density F_ν:</strong> Integrated over solid angle{" "}
            <code>dΩ = (r_g / D)² dᾱ dβ̄</code> (D = {result.distance_rg.toFixed(0)} r_g, pixel dΩ ={" "}
            {result.solid_angle_pixel_sr.toExponential(2)} sr).
          </li>
          <li>
            <strong>Band-Limited vs. Bolometric Radiance:</strong> Full-domain integral{" "}
            <code>∫₀^∞ I_ν,obs dν = g⁴ I_bol,emit</code> holds strictly for pure unit-normalized line emission (
            <code>A_cont = 0</code>); finite-band cube integrals obey{" "}
            <code>∫_band I_ν,obs dν = g⁴ ∫_(ν_min/g)^(ν_max/g) I_ν,emit dν</code>.
          </li>
          <li>
            <strong>Range Observed:</strong> g ∈ [{result.min_frequency_shift?.toFixed(3) ?? "—"},{" "}
            {result.max_frequency_shift?.toFixed(3) ?? "—"}].
          </li>
        </ul>
      </div>

      {/* Scientific Disclosure */}
      <div className="p-3 rounded-xl bg-amber-950/20 border border-amber-800/40 flex items-start gap-2 text-[11px] font-mono text-amber-200/90 leading-snug">
        <Info className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
        <div>
          <strong>Emission Model Scope:</strong> Exact Kerr null geodesics and GR frequency shifts paired with an illustrative Gaussian rest-frame line ({result.line_model.line_name}) and power-law continuum. This does not model full non-LTE disk atmospheres, Compton reflection, or GRMHD turbulence.
        </div>
      </div>
    </div>
  );
}

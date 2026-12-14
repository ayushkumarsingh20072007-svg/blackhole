"use client";

import React, { useState } from "react";
import { Activity, Sparkles, GitCompare } from "lucide-react";
import type { SpectralCubeResult, SpectralPixelProbe } from "./types";
import { getBaselineSchwarzschildSpectrum } from "./baselineFixtures";

interface SpectrumPlotProps {
  result: SpectralCubeResult | null;
  activeBinIndex: number;
  selectedPixel: SpectralPixelProbe | null;
  onSelectBin: (idx: number) => void;
}

export default function SpectrumPlot({
  result,
  activeBinIndex,
  selectedPixel,
  onSelectBin,
}: SpectrumPlotProps) {
  const [xAxisUnit, setXAxisUnit] = useState<"kev" | "angstrom">("kev");
  const [compareNoSpin, setCompareNoSpin] = useState<boolean>(true);

  if (!result) return null;

  const schwRef = getBaselineSchwarzschildSpectrum();

  const energies = result.energies_kev;
  const wavelengths = result.wavelengths_angstrom;
  const totalFlux = result.flux_density_spectrum;
  const directFlux = result.direct_flux_spectrum;
  const lensedFlux = result.lensed_flux_spectrum;

  const restKev = result.line_model.rest_frequency_hz / ((1000.0 * 1.602176634e-19) / 6.62607015e-34);
  const restAng = (299_792_458.0 / result.line_model.rest_frequency_hz) * 1.0e10;

  const maxFlux = Math.max(1e-35, ...totalFlux);
  const svgW = 620;
  const svgH = 220;
  const padL = 48;
  const padR = 20;
  const padT = 20;
  const padB = 34;
  const plotW = svgW - padL - padR;
  const plotH = svgH - padT - padB;

  const nBins = energies.length;
  const toX = (idx: number) => padL + (idx / Math.max(1, nBins - 1)) * plotW;

  const buildPolyline = (arr: number[], scale: number) =>
    arr
      .map((v, i) => {
        const x = toX(i);
        const y = padT + plotH - Math.min(1.0, Math.max(0.0, v / scale)) * plotH;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");

  const totalPts = buildPolyline(totalFlux, maxFlux);
  const directPts = buildPolyline(directFlux, maxFlux);
  const lensedPts = buildPolyline(lensedFlux, maxFlux);

  // Schwarzschild (a* = 0) reference overlay scaled to same peak for line-shape comparison
  const schwMax = Math.max(1e-35, ...schwRef.flux_density_spectrum);
  const schwPts =
    compareNoSpin && schwRef.flux_density_spectrum.length === nBins
      ? buildPolyline(schwRef.flux_density_spectrum, schwMax)
      : null;

  // Optional normalized pixel spectrum overlay
  const pixSpec = selectedPixel?.pixel_spectrum;
  const pixMax = pixSpec ? Math.max(1e-35, ...pixSpec) : 1.0;
  const pixPts = pixSpec && pixMax > 1e-30 ? buildPolyline(pixSpec, pixMax) : null;

  // Locate rest-frame E0 along energy grid
  const eMin = energies[0];
  const eMax = energies[nBins - 1];
  const restFrac = (restKev - eMin) / Math.max(1e-6, eMax - eMin);
  const restX = restFrac >= 0 && restFrac <= 1 ? padL + restFrac * plotW : null;
  const activeX = toX(activeBinIndex);

  return (
    <section
      className="rounded-2xl bg-slate-950/90 border border-slate-800/90 p-4 space-y-3 shadow-xl"
      style={{ contentVisibility: "auto", containIntrinsicSize: "auto 320px" }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-800/70">
        <div>
          <h2 className="font-mono text-xs font-bold uppercase tracking-wider text-slate-200 flex items-center gap-2">
            <Activity className="w-4 h-4 text-emerald-400" />
            <span>Observer-Frame Broadened Line Spectrum F_ν(ν_obs)</span>
          </h2>
          <p className="text-[11px] font-mono text-slate-400">
            Solid-angle integral ∫ I_ν,obs dΩ showing gravitational red wing (&lt;{restKev.toFixed(1)} keV) &amp; Doppler blue horn (&gt;{restKev.toFixed(1)} keV)
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setCompareNoSpin((s) => !s)}
            aria-pressed={compareNoSpin}
            className={`flex items-center gap-1 px-2.5 py-1 rounded-lg border text-[11px] font-mono ${
              compareNoSpin
                ? "bg-amber-500/20 border-amber-500/40 text-amber-300 font-semibold"
                : "bg-slate-900 border-slate-800 text-slate-400 hover:text-white"
            }`}
          >
            <GitCompare className="w-3.5 h-3.5" />
            <span>Compare No-Spin (a*=0)</span>
          </button>

          <div className="flex rounded-lg border border-slate-800 bg-slate-900 text-[11px] font-mono overflow-hidden">
            <button
              type="button"
              onClick={() => setXAxisUnit("kev")}
              aria-pressed={xAxisUnit === "kev"}
              className={`px-2.5 py-1 ${xAxisUnit === "kev" ? "bg-sky-500/20 text-sky-300 font-bold" : "text-slate-400 hover:text-white"}`}
            >
              Energy (keV)
            </button>
            <button
              type="button"
              onClick={() => setXAxisUnit("angstrom")}
              aria-pressed={xAxisUnit === "angstrom"}
              className={`px-2.5 py-1 ${xAxisUnit === "angstrom" ? "bg-sky-500/20 text-sky-300 font-bold" : "text-slate-400 hover:text-white"}`}
            >
              Wavelength (Å)
            </button>
          </div>
        </div>
      </div>

      <div className="bg-slate-900/50 rounded-xl p-2 border border-slate-800/80">
        <svg
          role="img"
          aria-label="Observer-frame relativistic spectral flux density plot across frequency bins"
          viewBox={`0 0 ${svgW} ${svgH}`}
          className="w-full h-auto overflow-visible"
          onClick={(e) => {
            const rect = e.currentTarget.getBoundingClientRect();
            const relX = ((e.clientX - rect.left) / Math.max(1, rect.width)) * svgW;
            const frac = Math.min(1, Math.max(0, (relX - padL) / plotW));
            const bin = Math.round(frac * (nBins - 1));
            onSelectBin(bin);
          }}
        >
          <title>Observer-frame relativistic accretion disk spectrum</title>

          {/* Axes */}
          <line x1={padL} y1={padT} x2={padL} y2={padT + plotH} stroke="#334155" strokeWidth="1" />
          <line x1={padL} y1={padT + plotH} x2={padL + plotW} y2={padT + plotH} stroke="#334155" strokeWidth="1" />

          {/* Rest energy vertical reference */}
          {restX !== null && (
            <g>
              <line x1={restX} y1={padT} x2={restX} y2={padT + plotH} stroke="#64748b" strokeWidth="1" strokeDasharray="4,4" />
              <text x={restX + 4} y={padT + 11} fill="#94a3b8" fontSize="10" fontFamily="monospace">
                Rest {xAxisUnit === "kev" ? `${restKev.toFixed(1)} keV` : `${restAng.toFixed(2)} Å`}
              </text>
            </g>
          )}

          {/* Active frequency slice indicator */}
          <line x1={activeX} y1={padT} x2={activeX} y2={padT + plotH} stroke="#38bdf8" strokeWidth="1.5" />

          {/* Schwarzschild (a*=0) comparison profile */}
          {schwPts && (
            <polyline fill="none" stroke="#94a3b8" strokeWidth="1.4" strokeDasharray="4,4" points={schwPts} />
          )}

          {/* Lensed flux curve (cyan) */}
          <polyline fill="none" stroke="#06b6d4" strokeWidth="1.5" points={lensedPts} />

          {/* Direct disk curve (amber dashed) */}
          <polyline fill="none" stroke="#f59e0b" strokeWidth="1.5" strokeDasharray="3,2" points={directPts} />

          {/* Total spectral flux density (emerald) */}
          <polyline fill="none" stroke="#34d399" strokeWidth="2.2" points={totalPts} />

          {/* Selected pixel local spectrum (fuchsia normalized) */}
          {pixPts && (
            <polyline fill="none" stroke="#e879f9" strokeWidth="1.6" strokeDasharray="5,2" points={pixPts} />
          )}

          {/* Axis Labels */}
          <text x={padL} y={padT + plotH + 18} fill="#94a3b8" fontSize="10" fontFamily="monospace">
            {xAxisUnit === "kev" ? `${energies[0].toFixed(1)} keV` : `${wavelengths[0].toFixed(2)} Å`}
          </text>
          <text x={padL + plotW / 2} y={padT + plotH + 18} fill="#cbd5e1" fontSize="10" textAnchor="middle" fontFamily="monospace">
            Active: {xAxisUnit === "kev" ? `${energies[activeBinIndex]?.toFixed(2)} keV` : `${wavelengths[activeBinIndex]?.toFixed(3)} Å`} (Click plot to select slice)
          </text>
          <text x={padL + plotW} y={padT + plotH + 18} fill="#94a3b8" fontSize="10" textAnchor="end" fontFamily="monospace">
            {xAxisUnit === "kev" ? `${energies[nBins - 1].toFixed(1)} keV` : `${wavelengths[nBins - 1].toFixed(2)} Å`}
          </text>
        </svg>

        <div className="flex flex-wrap items-center justify-center gap-4 pt-2 text-[11px] font-mono text-slate-300">
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-0.5 bg-emerald-400 inline-block" /> Total F_ν,obs
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-0.5 bg-amber-400 inline-block" /> Direct (n=0)
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-0.5 bg-cyan-400 inline-block" /> Lensed (n=1)
          </span>
          {schwPts && (
            <span className="flex items-center gap-1.5 text-slate-400">
              <span className="w-3 h-0.5 bg-slate-400 inline-block" /> Schwarzschild (a*=0, normalized)
            </span>
          )}
          {pixPts && (
            <span className="flex items-center gap-1.5 text-fuchsia-300">
              <Sparkles className="w-3 h-3" /> Selected Pixel I_ν (scaled)
            </span>
          )}
        </div>
      </div>

      {/* Red vs Blue wing summary */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs font-mono">
        <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
          <span className="text-[10px] text-slate-400 block">Observed Line Peak</span>
          <span className="text-amber-300 font-bold">{result.peak_observed_energy_kev.toFixed(2)} keV</span>
        </div>
        <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
          <span className="text-[10px] text-slate-400 block">Red Wing (&lt; E₀)</span>
          <span className="text-orange-400 font-bold">{(result.red_wing_flux_fraction * 100).toFixed(1)}%</span>
        </div>
        <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
          <span className="text-[10px] text-slate-400 block">Blue Wing (≥ E₀)</span>
          <span className="text-cyan-300 font-bold">{(result.blue_wing_flux_fraction * 100).toFixed(1)}%</span>
        </div>
        <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
          <span className="text-[10px] text-slate-400 block">Integrated Flux F_obs</span>
          <span className="text-emerald-300 font-bold">{result.integrated_observed_flux.toExponential(2)}</span>
        </div>
      </div>
    </section>
  );
}

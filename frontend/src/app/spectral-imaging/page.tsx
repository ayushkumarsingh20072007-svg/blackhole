"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle, Server, Sparkles } from "lucide-react";

import type {
  SpectralCubeResult,
  SpectralParameters,
  SpectralPixelProbe,
  SpectralViewMode,
} from "@/components/spectral/types";
import { getBaselineSpectralCube } from "@/components/spectral/baselineFixtures";
import SpectralCanvas from "@/components/spectral/SpectralCanvas";
import SpinComparisonPanel from "@/components/spectral/SpinComparisonPanel";
import SpectrumPlot from "@/components/spectral/SpectrumPlot";
import SpectralControls from "@/components/spectral/SpectralControls";
import SpectralInfoPanel from "@/components/spectral/SpectralInfoPanel";

const DEFAULT_SPECTRAL_PARAMS: SpectralParameters = {
  mass: 10.0,
  unit: "M_sun",
  a_star: 0.9,
  inclination_deg: 75.0,
  distance_rg: 50.0,
  r_inner_rg: null,
  r_outer_rg: 18.0,
  disk_orientation: "prograde",
  emission_model: "novikov_thorne",
  power_law_index: 3.0,
  opacity_mode: "opaque",
  optical_depth: 1.0,
  rest_energy_kev: 6.4,
  line_width_kev: 0.12,
  line_amplitude: 1.0,
  continuum_amplitude: 0.25,
  continuum_index: 1.0,
  bolometric_consistent: true,
  energy_min_kev: 2.0,
  energy_max_kev: 9.0,
  num_bins: 25,
  resolution: 48,
  fov_scale: 1.9,
};

export default function SpectralImagingPage() {
  const [params, setParams] = useState<SpectralParameters>(DEFAULT_SPECTRAL_PARAMS);
  const [result, setResult] = useState<SpectralCubeResult | null>(() => getBaselineSpectralCube());
  const [activeBinIndex, setActiveBinIndex] = useState<number>(() => getBaselineSpectralCube().active_bin_index);
  const [viewMode, setViewMode] = useState<SpectralViewMode>("doppler_spectrum");
  const [selectedPixel, setSelectedPixel] = useState<SpectralPixelProbe | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [renderProgress, setRenderProgress] = useState<number>(0);
  const [backendOnline, setBackendOnline] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/kerr/parameters?mass=10&unit=M_sun&a_star=0.9")
      .then((res) => {
        if (res.ok) setBackendOnline(true);
      })
      .catch(() => setBackendOnline(false));
  }, []);

  const updateParams = (partial: Partial<SpectralParameters>) => {
    setParams((prev) => ({ ...prev, ...partial }));
  };

  const renderCube = useCallback(async (currentParams: SpectralParameters) => {
    setIsLoading(true);
    setRenderProgress(0.05);
    setErrorMsg(null);
    try {
      const jobRes = await fetch("http://127.0.0.1:8000/api/spectral/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(currentParams),
      });

      if (jobRes.ok) {
        const { job_id } = await jobRes.json();
        for (let i = 0; i < 400; i++) {
          await new Promise((r) => setTimeout(r, 300));
          const poll = await fetch(`http://127.0.0.1:8000/api/spectral/jobs/${job_id}`);
          if (!poll.ok) break;
          const pdata = await poll.json();
          setRenderProgress(pdata.progress ?? 0);
          if (pdata.status === "COMPLETED" && pdata.result) {
            const cubeRes = pdata.result as SpectralCubeResult;
            setResult(cubeRes);
            setActiveBinIndex(cubeRes.active_bin_index);
            setSelectedPixel(null);
            setBackendOnline(true);
            setIsLoading(false);
            setRenderProgress(1.0);
            return;
          }
          if (pdata.status === "FAILED" || pdata.status === "CANCELLED") {
            throw new Error(pdata.error || "Spectral job failed.");
          }
        }
      }

      const syncRes = await fetch("http://127.0.0.1:8000/api/spectral/render", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(currentParams),
      });
      if (!syncRes.ok) {
        const detail = await syncRes.json().catch(() => ({}));
        throw new Error(detail.detail || "Spectral render request failed.");
      }
      const data = (await syncRes.json()) as SpectralCubeResult;
      setResult(data);
      setActiveBinIndex(data.active_bin_index);
      setSelectedPixel(null);
      setBackendOnline(true);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to compute spectral cube.");
    } finally {
      setIsLoading(false);
      setRenderProgress(1.0);
    }
  }, []);

  const handleSelectPixel = async (probe: SpectralPixelProbe) => {
    setSelectedPixel(probe);
    if (!backendOnline) return;
    try {
      const res = await fetch("http://127.0.0.1:8000/api/spectral/ray", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...params,
          alpha_rg: probe.alpha_rg,
          beta_rg: probe.beta_rg,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setSelectedPixel((prev) =>
          prev
            ? {
                ...prev,
                gravitational_redshift: data.gravitational_redshift,
                doppler_factor: data.doppler_factor,
                shifted_line_peak_kev: data.shifted_line_peak_kev,
                liouville_invariant_residual: data.liouville_invariant_residual,
                pixel_spectrum: data.total_specific_intensity,
              }
            : null
        );
      }
    } catch {
      // Keep fast local cube probe on network error
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800/80 bg-slate-950/75 backdrop-blur-md px-4 lg:px-8 py-3.5 sticky top-0 z-30 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-gradient-to-tr from-amber-500/20 to-sky-500/20 border border-amber-500/30 text-amber-400">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-mono text-sm lg:text-base font-bold tracking-tight text-slate-100">
                RELATIVISTIC SPECTRAL IMAGING &amp; DOPPLER SPECTROSCOPY
              </h1>
              <span className="hidden sm:inline-block px-2 py-0.5 text-[10px] font-mono font-semibold uppercase tracking-wider rounded bg-amber-500/15 text-amber-300 border border-amber-500/30">
                Day 16 Laboratory
              </span>
            </div>
            <p className="text-[11px] font-mono text-slate-400">
              Frequency-resolved Kerr null-geodesic radiative transfer: I_ν,obs(ν_obs) = g³ · I_ν,emit(ν_obs / g) with gravitational redshift &amp; Doppler broadening.
            </p>
          </div>
        </div>

        <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900/80 border border-slate-800 text-xs font-mono">
          <Server className={`w-3.5 h-3.5 ${backendOnline ? "text-emerald-400" : "text-amber-400"}`} />
          <span className={backendOnline ? "text-emerald-300" : "text-amber-300"}>
            {backendOnline ? "Spectral API Active" : "Offline Reference Cube"}
          </span>
        </div>
      </header>

      <div aria-live="polite" className="px-4 lg:px-8">
        {errorMsg && (
          <div role="alert" className="mt-3 p-3 rounded-xl bg-rose-950/50 border border-rose-700/60 text-xs font-mono text-rose-200 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}
      </div>

      <main className="flex-1 p-4 lg:p-6 space-y-5 max-w-[1720px] w-full mx-auto">
        {/* Top 3-Panel Observatory Mosaic */}
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-stretch">
          <div className="xl:col-span-7">
            <SpectralCanvas
              result={result}
              activeBinIndex={activeBinIndex}
              viewMode={viewMode}
              selectedPixel={selectedPixel}
              onSelectPixel={handleSelectPixel}
              isLoading={isLoading}
              renderProgress={renderProgress}
            />
          </div>
          <div className="xl:col-span-5">
            <SpinComparisonPanel result={result} activeBinIndex={activeBinIndex} />
          </div>
        </div>

        {/* Lower Laboratory Workbench: Detailed Spectrum + Controls & Radiometry */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-7 xl:col-span-8 flex flex-col gap-5">
            <SpectrumPlot
              result={result}
              activeBinIndex={activeBinIndex}
              selectedPixel={selectedPixel}
              onSelectBin={setActiveBinIndex}
            />
            <SpectralInfoPanel
              result={result}
              selectedPixel={selectedPixel}
              backendOnline={backendOnline}
            />
          </div>
          <div className="lg:col-span-5 xl:col-span-4">
            <SpectralControls
              params={params}
              result={result}
              activeBinIndex={activeBinIndex}
              viewMode={viewMode}
              isLoading={isLoading}
              onChangeParams={updateParams}
              onChangeBin={setActiveBinIndex}
              onChangeViewMode={setViewMode}
              onTriggerRender={() => renderCube(params)}
            />
          </div>
        </div>
      </main>
    </div>
  );
}

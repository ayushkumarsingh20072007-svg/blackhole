"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { AlertCircle, Compass, Server } from "lucide-react";

import type {
  PolarizationImageResult,
  PolarizationParameters,
  PolarizationViewChannel,
  PolarizedPixelProbe,
} from "@/components/polarization/types";
import { getBaselinePolarizedKerr09 } from "@/components/polarization/baselineFixtures";
import PolarizationCanvas from "@/components/polarization/PolarizationCanvas";
import PolarizationControls from "@/components/polarization/PolarizationControls";
import PolarizationInfoPanel from "@/components/polarization/PolarizationInfoPanel";

const DEFAULT_POLARIZED_PARAMS: PolarizationParameters = {
  mass: 10.0,
  unit: "M_sun",
  a_star: 0.9,
  inclination_deg: 65.0,
  distance_rg: 50.0,
  r_inner_rg: null,
  r_outer_rg: 16.0,
  disk_orientation: "prograde",
  emission_model: "novikov_thorne",
  power_law_index: 3.0,
  opacity_mode: "opaque",
  optical_depth: 1.0,
  polarization_geometry: "toroidal",
  polarization_fraction: 0.5,
  evpa_offset_rad: 0.0,
  resolution: 32,
  fov_scale: 1.2,
};

export default function PolarizedImagingPage() {
  const [params, setParams] = useState<PolarizationParameters>(DEFAULT_POLARIZED_PARAMS);
  const [result, setResult] = useState<PolarizationImageResult | null>(() => getBaselinePolarizedKerr09());
  const [channel, setChannel] = useState<PolarizationViewChannel>("stokes_i_ticks");
  const [selectedPixel, setSelectedPixel] = useState<PolarizedPixelProbe | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [renderProgress, setRenderProgress] = useState<number>(0);
  const [backendOnline, setBackendOnline] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const activeJobIdRef = useRef<string | null>(null);
  const cancelledRef = useRef<boolean>(false);

  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/kerr/parameters?mass=10&unit=M_sun&a_star=0.9")
      .then((res) => {
        if (res.ok) setBackendOnline(true);
      })
      .catch(() => setBackendOnline(false));
  }, []);

  const updateParams = (partial: Partial<PolarizationParameters>) => {
    setParams((prev) => ({ ...prev, ...partial }));
  };

  const cancelRender = useCallback(async () => {
    cancelledRef.current = true;
    const jid = activeJobIdRef.current;
    activeJobIdRef.current = null;
    if (jid) {
      await fetch(`http://127.0.0.1:8000/api/polarization/jobs/${jid}`, { method: "DELETE" }).catch(() => {});
    }
    setIsLoading(false);
    setRenderProgress(0);
  }, []);

  const renderPolarized = useCallback(async (currentParams: PolarizationParameters) => {
    cancelledRef.current = false;
    setIsLoading(true);
    setRenderProgress(0.05);
    setErrorMsg(null);
    try {
      const jobRes = await fetch("http://127.0.0.1:8000/api/polarization/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(currentParams),
      });

      if (jobRes.ok) {
        const { job_id } = await jobRes.json();
        activeJobIdRef.current = job_id;
        for (let i = 0; i < 400; i++) {
          if (cancelledRef.current) return;
          await new Promise((r) => setTimeout(r, 300));
          if (cancelledRef.current) return;
          const poll = await fetch(`http://127.0.0.1:8000/api/polarization/jobs/${job_id}`);
          if (!poll.ok) break;
          const pdata = await poll.json();
          setRenderProgress(pdata.progress ?? 0);
          if (pdata.status === "COMPLETED" && pdata.result) {
            activeJobIdRef.current = null;
            setResult(pdata.result as PolarizationImageResult);
            setSelectedPixel(null);
            setBackendOnline(true);
            setIsLoading(false);
            setRenderProgress(1.0);
            return;
          }
          if (pdata.status === "FAILED" || pdata.status === "CANCELLED") {
            activeJobIdRef.current = null;
            throw new Error(pdata.error || "Polarized render job cancelled or failed.");
          }
        }
      }

      if (cancelledRef.current) return;
      const syncRes = await fetch("http://127.0.0.1:8000/api/polarization/render", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(currentParams),
      });
      if (!syncRes.ok) {
        const detail = await syncRes.json().catch(() => ({}));
        throw new Error(detail.detail || "Polarized render request failed.");
      }
      const data = (await syncRes.json()) as PolarizationImageResult;
      setResult(data);
      setSelectedPixel(null);
      setBackendOnline(true);
    } catch (err) {
      if (!cancelledRef.current) {
        setErrorMsg(err instanceof Error ? err.message : "Failed to transport polarization cube.");
      }
    } finally {
      activeJobIdRef.current = null;
      setIsLoading(false);
    }
  }, []);

  const handleSelectPixel = async (probe: PolarizedPixelProbe) => {
    setSelectedPixel(probe);
    if (!backendOnline) return;
    try {
      const res = await fetch("http://127.0.0.1:8000/api/polarization/ray", {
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
                max_orthogonality_error: data.max_orthogonality_error,
                max_norm_error: data.max_norm_error,
                walker_penrose_residual: data.walker_penrose_residual,
              }
            : null
        );
      }
    } catch {
      // Retain local pixel Stokes probe on offline fallback
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800/80 bg-slate-950/75 backdrop-blur-md px-4 lg:px-8 py-3.5 sticky top-0 z-30 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-gradient-to-tr from-sky-500/20 to-emerald-500/20 border border-sky-500/30 text-sky-400">
            <Compass className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-mono text-sm lg:text-base font-bold tracking-tight text-slate-100">
                POLARIZED RELATIVISTIC IMAGING &amp; PARALLEL TRANSPORT
              </h1>
              <span className="hidden sm:inline-block px-2 py-0.5 text-[10px] font-mono font-semibold uppercase tracking-wider rounded bg-sky-500/15 text-sky-300 border border-sky-500/30">
                Day 17 Lab
              </span>
            </div>
            <p className="text-[11px] font-mono text-slate-400">
              Covariant Kerr geodesic parallel transport (k^ν ∇_ν f^μ = 0, k_μ f^μ = 0) of linear Stokes parameters (I, Q, U) &amp; EVPA χ.
            </p>
          </div>
        </div>

        <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900/80 border border-slate-800 text-xs font-mono">
          <Server className={`w-3.5 h-3.5 ${backendOnline ? "text-emerald-400" : "text-amber-400"}`} />
          <span className={backendOnline ? "text-emerald-300" : "text-amber-300"}>
            {backendOnline ? "Polarization API Active" : "Offline Reference Data"}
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

      <main className="flex-1 p-4 lg:p-6 max-w-[1680px] w-full mx-auto">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-7 xl:col-span-8 flex flex-col gap-5">
            <PolarizationCanvas
              result={result}
              channel={channel}
              selectedPixel={selectedPixel}
              onSelectPixel={handleSelectPixel}
              isLoading={isLoading}
              renderProgress={renderProgress}
            />
            <PolarizationInfoPanel
              result={result}
              selectedPixel={selectedPixel}
              backendOnline={backendOnline}
            />
          </div>
          <div className="lg:col-span-5 xl:col-span-4">
            <PolarizationControls
              params={params}
              result={result}
              channel={channel}
              isLoading={isLoading}
              onChangeParams={updateParams}
              onChangeChannel={setChannel}
              onTriggerRender={() => renderPolarized(params)}
              onCancelRender={cancelRender}
            />
          </div>
        </div>
      </main>
    </div>
  );
}

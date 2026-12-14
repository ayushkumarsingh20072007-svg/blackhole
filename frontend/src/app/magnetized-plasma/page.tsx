"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { Activity, AlertCircle, Server } from "lucide-react";

import type {
  MagnetizedPlasmaImageResult,
  MagnetizedPlasmaParameters,
  PlasmaPixelProbe,
  PlasmaViewChannel,
} from "@/components/plasma/types";
import { getBaselinePlasmaKerr09 } from "@/components/plasma/baselineFixtures";
import PlasmaCanvas from "@/components/plasma/PlasmaCanvas";
import PlasmaControls from "@/components/plasma/PlasmaControls";
import PlasmaInfoPanel from "@/components/plasma/PlasmaInfoPanel";

const DEFAULT_PLASMA_PARAMS: MagnetizedPlasmaParameters = {
  mass: 4.15e6,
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
  electron_density_cm3: 5.0e5,
  electron_temperature_k: 4.0e10,
  magnetic_field_gauss: 25.0,
  magnetic_geometry: "helical",
  helical_pitch_deg: 45.0,
  plasma_distribution: "power_law_torus",
  plasma_approximation: "thermal_relativistic",
  observing_frequency_ghz: 230.0,
  enable_faraday_rotation: true,
  enable_faraday_conversion: true,
  resolution: 24,
  fov_scale: 1.2,
};

export default function MagnetizedPlasmaPage() {
  const [params, setParams] = useState<MagnetizedPlasmaParameters>(DEFAULT_PLASMA_PARAMS);
  const [result, setResult] = useState<MagnetizedPlasmaImageResult | null>(() => getBaselinePlasmaKerr09());
  const [channel, setChannel] = useState<PlasmaViewChannel>("vacuum_vs_plasma");
  const [selectedPixel, setSelectedPixel] = useState<PlasmaPixelProbe | null>(null);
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

  const updateParams = (partial: Partial<MagnetizedPlasmaParameters>) => {
    setParams((prev) => ({ ...prev, ...partial }));
  };

  const cancelRender = useCallback(async () => {
    cancelledRef.current = true;
    const jid = activeJobIdRef.current;
    activeJobIdRef.current = null;
    if (jid) {
      await fetch(`http://127.0.0.1:8000/api/plasma/jobs/${jid}`, { method: "DELETE" }).catch(() => {});
    }
    setIsLoading(false);
    setRenderProgress(0);
  }, []);

  const renderPlasma = useCallback(async (currentParams: MagnetizedPlasmaParameters) => {
    cancelledRef.current = false;
    setIsLoading(true);
    setRenderProgress(0.05);
    setErrorMsg(null);
    try {
      const jobRes = await fetch("http://127.0.0.1:8000/api/plasma/jobs", {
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
          const poll = await fetch(`http://127.0.0.1:8000/api/plasma/jobs/${job_id}`);
          if (!poll.ok) break;
          const pdata = await poll.json();
          setRenderProgress(pdata.progress ?? 0);
          if (pdata.status === "COMPLETED" && pdata.result) {
            activeJobIdRef.current = null;
            setResult(pdata.result as MagnetizedPlasmaImageResult);
            setSelectedPixel(null);
            setBackendOnline(true);
            setIsLoading(false);
            setRenderProgress(1.0);
            return;
          }
          if (pdata.status === "FAILED" || pdata.status === "CANCELLED") {
            activeJobIdRef.current = null;
            throw new Error(pdata.error || "Magnetized plasma render job cancelled or failed.");
          }
        }
      }

      if (cancelledRef.current) return;
      const syncRes = await fetch("http://127.0.0.1:8000/api/plasma/render", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(currentParams),
      });
      if (!syncRes.ok) {
        const detail = await syncRes.json().catch(() => ({}));
        throw new Error(detail.detail || "Magnetized plasma render request failed.");
      }
      const data = (await syncRes.json()) as MagnetizedPlasmaImageResult;
      setResult(data);
      setSelectedPixel(null);
      setBackendOnline(true);
    } catch (err) {
      if (!cancelledRef.current) {
        setErrorMsg(err instanceof Error ? err.message : "Failed to compute magnetized plasma transfer.");
      }
    } finally {
      activeJobIdRef.current = null;
      setIsLoading(false);
    }
  }, []);

  const handleSelectPixel = async (probe: PlasmaPixelProbe) => {
    setSelectedPixel(probe);
    if (!backendOnline) return;
    try {
      const res = await fetch("http://127.0.0.1:8000/api/plasma/ray", {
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
                transport_valid: data.transport_valid,
                geodesic_refraction_negligible: data.geodesic_refraction_negligible,
                heuristic_frequency_margin_ok: data.heuristic_frequency_margin_ok,
                max_refractive_index_error: data.max_refractive_index_error,
              }
            : null
        );
      }
    } catch {
      // Preserve local pixel probe on offline fallback
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800/80 bg-slate-950/75 backdrop-blur-md px-4 lg:px-8 py-3.5 sticky top-0 z-30 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-gradient-to-tr from-emerald-500/20 to-fuchsia-500/20 border border-emerald-500/30 text-emerald-400">
            <Activity className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-mono text-sm lg:text-base font-bold tracking-tight text-slate-100">
                MAGNETIZED PLASMA, FARADAY ROTATION &amp; CONVERSION
              </h1>
              <span className="hidden sm:inline-block px-2 py-0.5 text-[10px] font-mono font-semibold uppercase tracking-wider rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                Day 18 Lab
              </span>
            </div>
            <p className="text-[11px] font-mono text-slate-400">
              Full Stokes (I, Q, U, V) transfer along Kerr geodesics in an idealized magnetized relativistic electron plasma.
            </p>
          </div>
        </div>

        <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900/80 border border-slate-800 text-xs font-mono">
          <Server className={`w-3.5 h-3.5 ${backendOnline ? "text-emerald-400" : "text-amber-400"}`} />
          <span className={backendOnline ? "text-emerald-300" : "text-amber-300"}>
            {backendOnline ? "Plasma API Active" : "Offline Reference Snapshot"}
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
            <PlasmaCanvas
              result={result}
              channel={channel}
              selectedPixel={selectedPixel}
              onSelectPixel={handleSelectPixel}
              isLoading={isLoading}
              renderProgress={renderProgress}
            />
            <PlasmaInfoPanel
              result={result}
              selectedPixel={selectedPixel}
              backendOnline={backendOnline}
            />
          </div>

          <div className="lg:col-span-5 xl:col-span-4">
            <PlasmaControls
              params={params}
              result={result}
              channel={channel}
              isLoading={isLoading}
              onChangeParams={updateParams}
              onChangeChannel={setChannel}
              onTriggerRender={() => renderPlasma(params)}
              onCancelRender={cancelRender}
            />
          </div>
        </div>
      </main>
    </div>
  );
}

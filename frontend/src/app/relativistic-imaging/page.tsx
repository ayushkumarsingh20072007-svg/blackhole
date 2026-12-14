"use client";

import React, { useState, useEffect, useCallback } from "react";
import dynamic from "next/dynamic";
import {
  Atom,
  Sliders,
  Crosshair,
  Sparkles,
  Info,
  Server,
  Layers,
  Camera,
  RefreshCw,
  AlertCircle,
} from "lucide-react";

import {
  ImagingParameters,
  ImagingResult,
  InspectedPixelData,
} from "@/components/imaging/types";
import { getBaselineKerrImaging } from "@/components/imaging/baselineFixtures";
import ImagingControls from "@/components/imaging/ImagingControls";
import ImagingInfoPanel from "@/components/imaging/ImagingInfoPanel";
import PhotonSubringAnalysis from "@/components/imaging/PhotonSubringAnalysis";

// Dynamic import for the canvas component to guarantee SSR safety
const RelativisticCanvas = dynamic(
  () => import("@/components/imaging/RelativisticCanvas"),
  {
    ssr: false,
    loading: () => (
      <div className="w-full h-[600px] rounded-2xl bg-slate-950 border border-slate-800 flex items-center justify-center text-slate-400 font-mono text-xs">
        <div className="flex items-center gap-2.5">
          <div className="w-4 h-4 border-2 border-sky-400 border-t-transparent rounded-full animate-spin" />
          <span>Mounting Relativistic Geodesic Canvas...</span>
        </div>
      </div>
    ),
  }
);

const DEFAULT_PARAMS: ImagingParameters = {
  mass: 10.0,
  unit: "M_sun",
  a_star: 0.9,
  inclination_deg: 75.0,
  distance_rg: 50.0,
  r_inner_rg: null, // null = auto ISCO
  r_outer_rg: 20.0,
  disk_orientation: "prograde",
  emission_model: "novikov_thorne",
  power_law_index: 3.0,
  opacity_mode: "opaque",
  optical_depth: 1.0,
  colormap: "bolometric",
  resolution: 32, // Responsive default
  fov_scale: 16.0,
};

export default function RelativisticImagingPage() {
  const [params, setParams] = useState<ImagingParameters>(DEFAULT_PARAMS);
  const [result, setResult] = useState<ImagingResult | null>(() => getBaselineKerrImaging());
  const [inspectedPixel, setInspectedPixel] = useState<InspectedPixelData | null>(null);
  const [showGuides, setShowGuides] = useState<boolean>(true);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [renderProgress, setRenderProgress] = useState<number>(0);
  const [backendOnline, setBackendOnline] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState<"canvas" | "controls" | "telemetry">("canvas");

  // Update parameters partially
  const updateParams = (partial: Partial<ImagingParameters>) => {
    setParams((prev) => ({ ...prev, ...partial }));
  };

  // Check backend connectivity on mount without blocking initial page display
  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/kerr/parameters?mass=10&unit=M_sun&a_star=0.9")
      .then((res) => {
        if (res.ok) setBackendOnline(true);
      })
      .catch(() => setBackendOnline(false));
  }, []);

  // Perform backward ray tracing render
  const renderImagingScene = useCallback(async (currentParams: ImagingParameters) => {
    setIsLoading(true);
    setRenderProgress(0.01);
    try {
      const payload = {
        mass: currentParams.mass,
        unit: currentParams.unit,
        a_star: currentParams.a_star,
        inclination_deg: currentParams.inclination_deg,
        distance_rg: currentParams.distance_rg,
        r_inner_rg: currentParams.r_inner_rg,
        r_outer_rg: currentParams.r_outer_rg,
        disk_orientation: currentParams.disk_orientation,
        emission_model: currentParams.emission_model,
        power_law_index: currentParams.power_law_index,
        opacity_mode: currentParams.opacity_mode,
        optical_depth: currentParams.optical_depth,
        colormap: currentParams.colormap,
        resolution: currentParams.resolution,
        fov_scale: currentParams.fov_scale,
      };

      // Attempt background job API with progress tracking
      const jobRes = await fetch("http://127.0.0.1:8000/api/imaging/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (jobRes.ok) {
        const jobInit = await jobRes.json();
        const jobId = jobInit.job_id;

        // Poll job status until complete
        let pollCount = 0;
        while (pollCount < 600) {
          // Up to ~3 minutes timeout
          await new Promise((resolve) => setTimeout(resolve, 350));
          pollCount++;
          const pollRes = await fetch(`http://127.0.0.1:8000/api/imaging/jobs/${jobId}`);
          if (!pollRes.ok) break;
          const pollData = await pollRes.json();
          setRenderProgress(pollData.progress ?? 0);

          if (pollData.status === "COMPLETED" && pollData.result) {
            setResult(pollData.result as ImagingResult);
            setBackendOnline(true);
            setIsLoading(false);
            setRenderProgress(1.0);
            return;
          } else if (pollData.status === "FAILED" || pollData.status === "CANCELLED") {
            throw new Error(pollData.error || "Rendering job failed.");
          }
        }
      }

      // Direct fallback to synchronous render
      const res = await fetch("http://127.0.0.1:8000/api/imaging/render", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (res.ok) {
        const data = await res.json();
        setResult(data as ImagingResult);
        setBackendOnline(true);
        setIsLoading(false);
        setRenderProgress(1.0);
        return;
      }
    } catch (err) {
      // Backend offline or network failure; continue to baseline fallback
    }

    // Fallback to high-fidelity baseline fixture
    setResult(getBaselineKerrImaging());
    setBackendOnline(false);
    setIsLoading(false);
    setRenderProgress(1.0);
  }, []);

  // Inspect single pixel via backend ray probe if clicked
  const handleInspectPixel = async (pixel: InspectedPixelData) => {
    setInspectedPixel(pixel);

    // If backend is online, query the full trajectory telemetry
    if (backendOnline) {
      try {
        const rayRes = await fetch("http://127.0.0.1:8000/api/imaging/ray", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            mass: params.mass,
            unit: params.unit,
            a_star: params.a_star,
            inclination_deg: params.inclination_deg,
            distance_rg: params.distance_rg,
            r_inner_rg: params.r_inner_rg,
            r_outer_rg: params.r_outer_rg,
            disk_orientation: params.disk_orientation,
            emission_model: params.emission_model,
            power_law_index: params.power_law_index,
            alpha_rg: pixel.alpha_rg,
            beta_rg: pixel.beta_rg,
          }),
        });

        if (rayRes.ok) {
          const rayData = await rayRes.json();
          setInspectedPixel((prev) =>
            prev
              ? {
                  ...prev,
                  emitted_flux: rayData.emitted_flux,
                  gravitational_redshift: rayData.gravitational_redshift,
                  doppler_factor: rayData.doppler_factor,
                  xi_bar: rayData.xi_bar,
                  eta_bar: rayData.eta_bar,
                  steps: rayData.steps,
                }
              : null
          );
        }
      } catch (e) {
        // Ignore single-ray telemetry failure
      }
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Top Navigation / Breadcrumb Header */}
      <header className="border-b border-slate-800/80 bg-slate-950/60 backdrop-blur-md px-4 lg:px-8 py-3.5 sticky top-0 z-30 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-gradient-to-tr from-sky-500/20 to-purple-500/20 border border-sky-500/30 text-sky-400">
            <Camera className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-mono text-sm lg:text-base font-bold tracking-tight text-slate-100">
                RELATIVISTIC BLACK-HOLE IMAGING & ACCRETION DISK
              </h1>
              <span className="hidden sm:inline-block px-2 py-0.5 text-[10px] font-mono font-semibold uppercase tracking-wider rounded bg-sky-500/10 text-sky-300 border border-sky-500/20">
                Day 14 Laboratory
              </span>
            </div>
            <p className="text-[11px] font-mono text-slate-400">
              Numerical relativistic ray tracing in the Kerr spacetime solution of General Relativity with gravitational lensing, Doppler beaming (I ∝ g⁴), and black hole shadow.
            </p>
          </div>
        </div>

        {/* Backend & Action Status */}
        <div className="flex items-center gap-2">
          <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900/80 border border-slate-800 text-xs font-mono">
            <Server className={`w-3.5 h-3.5 ${backendOnline ? "text-emerald-400" : "text-amber-400"}`} />
            <span className={backendOnline ? "text-emerald-300" : "text-amber-300"}>
              {backendOnline ? "API Engine Active" : "Offline Baseline"}
            </span>
          </div>

          <button
            onClick={() => renderImagingScene(params)}
            disabled={isLoading}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-mono font-semibold rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold transition-colors shadow-lg shadow-sky-500/20 disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? "animate-spin" : ""}`} />
            <span>{isLoading ? "Tracing..." : "Render Image"}</span>
          </button>
        </div>
      </header>

      {/* Offline Reference Fixture Notice */}
      {result?.isOfflineFallback && (
        <div className="bg-amber-950/30 border-b border-amber-800/40 px-4 lg:px-8 py-2 flex items-center justify-between text-xs font-mono text-amber-300">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-amber-400 shrink-0" />
            <span>
              <strong>Offline Reference Fixture Active:</strong> Currently displaying pre-computed Kerr reference baseline (a* = 0.90, θ = 75°, 32×32). Click <strong>Render Image</strong> to compute your custom configuration via the Python engine.
            </span>
          </div>
          <span className="hidden md:inline-block text-[10px] text-amber-400/80 uppercase tracking-wider font-semibold">
            Reference Baseline
          </span>
        </div>
      )}

      {/* Mobile / Tablet Tab Switcher */}
      <div className="lg:hidden flex border-b border-slate-800/80 bg-slate-950/80 px-4 py-2 gap-2 text-xs font-mono">
        <button
          onClick={() => setActiveTab("canvas")}
          className={`flex-1 py-1.5 rounded-lg border text-center transition-colors ${
            activeTab === "canvas"
              ? "bg-sky-500/20 border-sky-500/40 text-sky-300 font-bold"
              : "border-slate-800 text-slate-400"
          }`}
        >
          Image View
        </button>
        <button
          onClick={() => setActiveTab("controls")}
          className={`flex-1 py-1.5 rounded-lg border text-center transition-colors ${
            activeTab === "controls"
              ? "bg-sky-500/20 border-sky-500/40 text-sky-300 font-bold"
              : "border-slate-800 text-slate-400"
          }`}
        >
          Controls
        </button>
        <button
          onClick={() => setActiveTab("telemetry")}
          className={`flex-1 py-1.5 rounded-lg border text-center transition-colors ${
            activeTab === "telemetry"
              ? "bg-sky-500/20 border-sky-500/40 text-sky-300 font-bold"
              : "border-slate-800 text-slate-400"
          }`}
        >
          Telemetry
        </button>
      </div>

      {/* Main Laboratory Grid */}
      <main className="flex-1 p-4 lg:p-6 grid grid-cols-1 lg:grid-cols-12 gap-5 max-w-[1700px] w-full mx-auto">
        {/* Left Column: Interactive 2D Relativistic Canvas (Span 7 on lg, 8 on xl) */}
        <div
          className={`lg:col-span-7 xl:col-span-8 flex flex-col gap-4 ${
            activeTab !== "canvas" ? "hidden lg:flex" : "flex"
          }`}
        >
          <RelativisticCanvas
            imageResult={result}
            colormap={params.colormap}
            selectedPixel={inspectedPixel}
            onSelectPixel={handleInspectPixel}
            isLoading={isLoading}
            renderProgress={renderProgress}
            showOverlayGuides={showGuides}
            onToggleOverlayGuides={() => setShowGuides((prev) => !prev)}
          />

          {/* Day 15: Photon Sub-ring Analysis & Profile Decomposition */}
          <PhotonSubringAnalysis result={result} />
        </div>

        {/* Right Column: Controls & Scientific Telemetry (Span 5 on lg, 4 on xl) */}
        <div
          className={`lg:col-span-5 xl:col-span-4 flex flex-col gap-4 ${
            activeTab === "canvas" ? "hidden lg:flex" : "flex"
          }`}
        >
          {/* Controls Panel */}
          <div className={activeTab === "telemetry" ? "hidden lg:block" : "block"}>
            <ImagingControls
              params={params}
              isLoading={isLoading}
              onChangeParams={updateParams}
              onTriggerRender={() => renderImagingScene(params)}
            />
          </div>

          {/* Telemetry & Physics Panel */}
          <div className={activeTab === "controls" ? "hidden lg:block" : "block"}>
            <ImagingInfoPanel
              result={result}
              inspectedPixel={inspectedPixel}
              backendOnline={backendOnline}
            />
          </div>
        </div>
      </main>
    </div>
  );
}

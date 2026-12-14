"use client";

import React, { useState, useEffect, useCallback } from "react";
import dynamic from "next/dynamic";
import {
  Atom,
  Sliders,
  Info,
  Layers,
  Sparkles,
  Maximize2,
  RefreshCw,
  Orbit,
} from "lucide-react";

import {
  KerrPhysicalBoundaries,
  PhotonTrajectory3D,
  SceneVisualSettings,
  MassUnit,
} from "@/components/blackhole3d/types";
import {
  computeKerrBoundaries,
  fetchKerrBoundaries,
  fetchKerrTrajectoryBundle,
  getBaselineKerrTrajectories,
} from "@/components/blackhole3d/coordinateAdapter";
import BlackHoleControls from "@/components/blackhole3d/BlackHoleControls";
import ScientificInfoPanel from "@/components/blackhole3d/ScientificInfoPanel";

// SSR-safe dynamic import for Three.js canvas
const BlackHoleScene = dynamic(
  () => import("@/components/blackhole3d/BlackHoleScene"),
  {
    ssr: false,
    loading: () => (
      <div className="w-full h-[620px] rounded-2xl bg-slate-950 border border-slate-800 flex items-center justify-center text-slate-400 font-mono text-xs">
        <div className="flex items-center gap-2.5">
          <div className="w-4 h-4 border-2 border-sky-400 border-t-transparent rounded-full animate-spin" />
          <span>Mounting WebGL 3D Canvas...</span>
        </div>
      </div>
    ),
  }
);

export default function BlackHole3DPage() {
  // Physical parameters
  const [mass, setMass] = useState<number>(10.0);
  const [massUnit, setMassUnit] = useState<MassUnit>("M_sun");
  const [aStar, setAStar] = useState<number>(0.9);
  const [observerInclinationDeg, setObserverInclinationDeg] = useState<number>(90.0);

  // Computed state
  const [boundaries, setBoundaries] = useState<KerrPhysicalBoundaries | null>(null);
  const [trajectories, setTrajectories] = useState<PhotonTrajectory3D[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [backendOnline, setBackendOnline] = useState<boolean>(false);

  // Active UI tab on mobile / compact views
  const [activeTab, setActiveTab] = useState<"controls" | "telemetry">("controls");

  // Visual settings
  const [settings, setSettings] = useState<SceneVisualSettings>({
    showAccretionDisk: true,
    showEventHorizon: true,
    showPhotonSphere: true,
    showErgosphere: true,
    showTrajectories: true,
    showCoordinateGrid: true,
    isPaused: false,
    animationSpeed: 1.0,
    selectedTrajectoryId: "prograde_grazing",
    cameraPreset: "cinematic",
  });

  const updateSettings = (partial: Partial<SceneVisualSettings>) => {
    setSettings((prev) => ({ ...prev, ...partial }));
  };

  // Synchronize boundaries & trajectories
  const syncPhysics = useCallback(
    async (currentMass: number, currentUnit: MassUnit, currentSpin: number, currentIncDeg: number) => {
      setIsLoading(true);
      try {
        // 1. Fetch boundaries
        const { boundaries: bData, fromBackend: bBackend } = await fetchKerrBoundaries(
          currentMass,
          currentUnit,
          currentSpin
        );
        setBoundaries(bData);
        setBackendOnline(bBackend);

        // 2. Fetch ray bundle
        const incRad = (currentIncDeg * Math.PI) / 180.0;
        const { trajectories: tData, fromBackend: tBackend } = await fetchKerrTrajectoryBundle(
          bData.mass_kg,
          currentSpin,
          incRad
        );
        setTrajectories(tData);
        setBackendOnline(bBackend && tBackend);
      } catch (err) {
        // Fallback to client-side analytical calculations
        const fallbackBoundaries = computeKerrBoundaries(currentMass, currentUnit, currentSpin);
        setBoundaries(fallbackBoundaries);
        setTrajectories(getBaselineKerrTrajectories(currentSpin));
        setBackendOnline(false);
      } finally {
        setIsLoading(false);
      }
    },
    []
  );

  // Initial load
  useEffect(() => {
    syncPhysics(mass, massUnit, aStar, observerInclinationDeg);
  }, []);

  // Update on mass or spin parameter change
  const handleMassChange = (newMass: number) => {
    setMass(newMass);
    syncPhysics(newMass, massUnit, aStar, observerInclinationDeg);
  };

  const handleMassUnitChange = (newUnit: MassUnit) => {
    setMassUnit(newUnit);
    syncPhysics(mass, newUnit, aStar, observerInclinationDeg);
  };

  const handleSpinChange = (newSpin: number) => {
    setAStar(newSpin);
    syncPhysics(mass, massUnit, newSpin, observerInclinationDeg);
  };

  const handleInclinationChange = (newInc: number) => {
    setObserverInclinationDeg(newInc);
    syncPhysics(mass, massUnit, aStar, newInc);
  };

  const isKerr = Math.abs(aStar) > 0.05;

  return (
    <div className="space-y-6">
      {/* Top Banner & Context Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-4 border-b border-slate-800/80">
        <div>
          <div className="flex items-center gap-2.5 mb-1.5">
            <div className="p-1.5 rounded-lg bg-sky-500/10 border border-sky-500/30 text-sky-400">
              <Atom className="w-5 h-5" />
            </div>
            <span className="font-mono text-xs text-sky-400 uppercase tracking-widest font-semibold">
              Phase 1 • Day 13 Laboratory
            </span>
          </div>
          <h1 className="text-2xl lg:text-3xl font-extrabold tracking-tight bg-gradient-to-r from-slate-100 via-sky-200 to-amber-300 bg-clip-text text-transparent">
            Interactive 3D Kerr & Schwarzschild Spacetime
          </h1>
          <p className="text-xs lg:text-sm text-slate-400 max-w-2xl mt-1">
            Immersive WebGL visualization of curved black-hole geometries, frame-dragged ergospheres,
            Keplerian accretion disks, and numerical 4D null-geodesic trajectories.
          </p>
        </div>

        {/* Feature Badges */}
        <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono">
          <span className="px-2.5 py-1 rounded-md bg-slate-900 border border-slate-800 text-slate-300 flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-sky-400 animate-pulse" />
            Boyer-Lindquist 4D Embedding
          </span>
          <span className="px-2.5 py-1 rounded-md bg-slate-900 border border-slate-800 text-slate-300 flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />
            DOP853 Mino Integration
          </span>
          <span
            className={`px-2.5 py-1 rounded-md border flex items-center gap-1.5 ${
              backendOnline
                ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                : "bg-amber-500/10 border-amber-500/30 text-amber-300"
            }`}
          >
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                backendOnline ? "bg-emerald-400" : "bg-amber-400"
              }`}
            />
            {backendOnline ? "Python Engine (Online)" : "Analytical Engine (Local)"}
          </span>
        </div>
      </div>

      {/* Main Grid: 3D Canvas Dominates Left/Center, Controls & Telemetry on Right */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        {/* Left/Center: 3D Visualization Canvas (Dominant Area) */}
        <div className="xl:col-span-8 flex flex-col space-y-3">
          <div className="relative w-full h-[580px] lg:h-[660px] rounded-2xl border border-slate-800/80 shadow-2xl overflow-hidden">
            <BlackHoleScene
              aStar={aStar}
              boundaries={boundaries}
              trajectories={trajectories}
              settings={settings}
              onSelectTrajectory={(id) => updateSettings({ selectedTrajectoryId: id })}
            />
          </div>

          {/* Quick HUD Bar Under the Canvas */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="p-2.5 rounded-xl bg-slate-950/60 border border-slate-800/80 text-xs font-mono">
              <span className="text-slate-500 block text-[10px]">CURRENT METRIC</span>
              <span className="text-slate-200 font-bold">
                {isKerr ? `Kerr (a* = ${aStar >= 0 ? "+" : ""}${aStar})` : "Schwarzschild (a* = 0)"}
              </span>
            </div>
            <div className="p-2.5 rounded-xl bg-slate-950/60 border border-slate-800/80 text-xs font-mono">
              <span className="text-slate-500 block text-[10px]">EVENT HORIZON r+</span>
              <span className="text-sky-300 font-bold">
                {boundaries ? `${boundaries.outer_horizon_radius_rg.toFixed(3)} rg` : "--"}
              </span>
            </div>
            <div className="p-2.5 rounded-xl bg-slate-950/60 border border-slate-800/80 text-xs font-mono">
              <span className="text-slate-500 block text-[10px]">PROGRADE ISCO</span>
              <span className="text-amber-300 font-bold">
                {boundaries ? `${boundaries.isco_prograde_radius_rg.toFixed(3)} rg` : "--"}
              </span>
            </div>
            <div className="p-2.5 rounded-xl bg-slate-950/60 border border-slate-800/80 text-xs font-mono">
              <span className="text-slate-500 block text-[10px]">PHOTON BOUNDARY</span>
              <span className="text-purple-300 font-bold">
                {boundaries
                  ? isKerr
                    ? `[${boundaries.spherical_photon_region_rg[0].toFixed(2)}, ${boundaries.spherical_photon_region_rg[1].toFixed(2)}] rg`
                    : "3.00 rg"
                  : "--"}
              </span>
            </div>
          </div>
        </div>

        {/* Right Side: Tabbed Controls & Scientific Telemetry */}
        <div className="xl:col-span-4 flex flex-col space-y-4">
          {/* Panel Selector Tabs */}
          <div className="flex rounded-xl bg-slate-900/80 p-1 border border-slate-800">
            <button
              onClick={() => setActiveTab("controls")}
              className={`flex-1 flex items-center justify-center gap-2 py-2 rounded-lg text-xs font-mono transition-colors ${
                activeTab === "controls"
                  ? "bg-slate-800 text-sky-300 font-bold shadow"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Sliders className="w-3.5 h-3.5" />
              <span>Simulation Controls</span>
            </button>
            <button
              onClick={() => setActiveTab("telemetry")}
              className={`flex-1 flex items-center justify-center gap-2 py-2 rounded-lg text-xs font-mono transition-colors ${
                activeTab === "telemetry"
                  ? "bg-slate-800 text-amber-300 font-bold shadow"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Info className="w-3.5 h-3.5" />
              <span>Physics Telemetry</span>
            </button>
          </div>

          {/* Active Panel View */}
          {activeTab === "controls" ? (
            <BlackHoleControls
              mass={mass}
              massUnit={massUnit}
              aStar={aStar}
              observerInclinationDeg={observerInclinationDeg}
              settings={settings}
              isLoading={isLoading}
              onMassChange={handleMassChange}
              onMassUnitChange={handleMassUnitChange}
              onSpinChange={handleSpinChange}
              onInclinationChange={handleInclinationChange}
              onSettingsChange={updateSettings}
              onRefreshTrajectories={() =>
                syncPhysics(mass, massUnit, aStar, observerInclinationDeg)
              }
            />
          ) : (
            <ScientificInfoPanel
              boundaries={boundaries}
              trajectories={trajectories}
              selectedTrajectoryId={settings.selectedTrajectoryId}
              backendOnline={backendOnline}
              onSelectTrajectory={(id) => updateSettings({ selectedTrajectoryId: id })}
            />
          )}
        </div>
      </div>
    </div>
  );
}


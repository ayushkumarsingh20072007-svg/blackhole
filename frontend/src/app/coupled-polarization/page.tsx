"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle, Compass, Server } from "lucide-react";

import CoupledPolarizationCanvas from "@/components/coupled_polarization/CoupledPolarizationCanvas";
import CoupledPolarizationCharts from "@/components/coupled_polarization/CoupledPolarizationCharts";
import CoupledPolarizationControls from "@/components/coupled_polarization/CoupledPolarizationControls";
import CoupledPolarizationInfoPanel from "@/components/coupled_polarization/CoupledPolarizationInfoPanel";
import {
  buildCoupledSweepValues,
  type CoupledPolarizationParams,
  type Day21DispersionResponse,
  type Day21RayComparisonResponse,
  type Day21SweepResponse,
} from "@/components/coupled_polarization/types";

const API_BASE = "http://127.0.0.1:8000";

const DEFAULT_DAY21_PARAMS: CoupledPolarizationParams = {
  mass_solar: 10.0,
  carrier_mode: "O",
  transfer_model: "cold_exact_ah",
  impact_parameter_rs: 3.8,
  starting_radius_rs: 15.0,
  asymptotic_freq_hz: 3.5e9,
  inward: true,
  profile_type: "power_law_halo",
  electron_density_cm3: 1.0e8,
  reference_radius_rg: 4.0,
  power_index: 2.0,
  outer_taper_rg: 45.0,
  field_type: "monopole_spiral",
  b0_gauss: 30.0,
  field_reference_radius_rg: 4.0,
  azimuthal_pitch_deg: 35.0,
  polar_tilt_deg: 18.0,
  propagation_angle_deg: 45.0,
  local_eval_radius_rg: 6.0,
  electron_temperature_k: 5.0e6,
  linear_pol_fraction: 0.95,
  evpa_deg: 0.0,
  circular_pol_fraction: 0.0,
  compare_weak_dispersion: true,
  compare_vacuum: true,
  sweep_parameter: "frequency_hz",
};

export default function CoupledPolarizationPage() {
  const [params, setParams] = useState<CoupledPolarizationParams>(DEFAULT_DAY21_PARAMS);
  const [dispersion, setDispersion] = useState<Day21DispersionResponse | null>(null);
  const [rayData, setRayData] = useState<Day21RayComparisonResponse | null>(null);
  const [sweepData, setSweepData] = useState<Day21SweepResponse | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [backendOnline, setBackendOnline] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const runSimulation = useCallback(async (current: CoupledPolarizationParams) => {
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const common = {
        mass_solar: current.mass_solar,
        asymptotic_freq_hz: current.asymptotic_freq_hz,
        profile_type: current.profile_type,
        electron_density_cm3: current.electron_density_cm3,
        reference_radius_rg: current.reference_radius_rg,
        power_index: current.power_index,
        outer_taper_rg: current.outer_taper_rg,
        field_type: current.field_type,
        b0_gauss: current.b0_gauss,
        field_reference_radius_rg: current.field_reference_radius_rg,
        azimuthal_pitch_deg: current.azimuthal_pitch_deg,
        polar_tilt_deg: current.polar_tilt_deg,
        electron_temperature_k: current.electron_temperature_k,
        transfer_model: current.transfer_model,
      };

      const dispPromise = fetch(`${API_BASE}/api/coupled-polarization/dispersion`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...common,
          radius_rg: current.local_eval_radius_rg,
          propagation_angle_deg: current.propagation_angle_deg,
        }),
      });

      const rayPromise = fetch(`${API_BASE}/api/coupled-polarization/ray`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...common,
          carrier_mode: current.carrier_mode,
          impact_parameter_rs: current.impact_parameter_rs,
          starting_radius_rs: current.starting_radius_rs,
          inward: current.inward,
          linear_pol_fraction: current.linear_pol_fraction,
          evpa_deg: current.evpa_deg,
          circular_pol_fraction: current.circular_pol_fraction,
          compare_weak_dispersion: current.compare_weak_dispersion,
          compare_vacuum: current.compare_vacuum,
        }),
      });

      const sweepPromise = fetch(`${API_BASE}/api/coupled-polarization/sweep`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...common,
          carrier_mode: current.carrier_mode,
          impact_parameter_rs: current.impact_parameter_rs,
          starting_radius_rs: current.starting_radius_rs,
          inward: current.inward,
          linear_pol_fraction: current.linear_pol_fraction,
          evpa_deg: current.evpa_deg,
          circular_pol_fraction: current.circular_pol_fraction,
          sweep_parameter: current.sweep_parameter,
          values: buildCoupledSweepValues(current),
        }),
      });

      const [dispRes, rayRes, swRes] = await Promise.all([dispPromise, rayPromise, sweepPromise]);
      setBackendOnline(true);

      if (dispRes.ok) {
        setDispersion(await dispRes.json());
      } else {
        const err = await dispRes.json().catch(() => ({ detail: "Local dispersion rejected." }));
        setErrorMsg(err.detail || "Local dispersion rejected.");
      }

      if (rayRes.ok) {
        setRayData(await rayRes.json());
      } else {
        const err = await rayRes.json().catch(() => ({ detail: "Ray propagation rejected or below cutoff." }));
        setErrorMsg(err.detail || "Ray propagation rejected or below cutoff.");
      }

      if (swRes.ok) {
        setSweepData(await swRes.json());
      }
    } catch {
      setBackendOnline(false);
      setErrorMsg("FastAPI backend offline at http://127.0.0.1:8000 — start uvicorn to run coupled polarization integration.");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      runSimulation(params);
    }, 180);
    return () => clearTimeout(timer);
  }, [params, runSimulation]);

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-4 sm:p-6 lg:p-8 space-y-6">
      <header className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-800/80 pb-5">
        <div className="space-y-1">
          <div className="inline-flex items-center gap-2 text-xs font-mono text-cyan-400 uppercase tracking-widest">
            <Compass className="w-3.5 h-3.5" />
            Day 21 — Coupled Magnetoionic Polarization Transport
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight bg-gradient-to-r from-slate-100 via-cyan-200 to-rose-300 bg-clip-text text-transparent">
            Coupled Stokes Transport Along Refracted Rays
          </h1>
          <p className="text-xs sm:text-sm text-slate-400 max-w-3xl">
            Integrates exact Appleton–Hartree Faraday rotation (ρ_V), Faraday conversion (ρ_Q), and curved-space
            Fermi–Walker basis parallel transport along refracted Schwarzschild Day 20 rays.
          </p>
        </div>

        <div className="flex items-center gap-2 text-xs font-mono">
          <span
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border ${
              backendOnline
                ? "bg-emerald-950/60 border-emerald-700/60 text-emerald-300"
                : "bg-rose-950/60 border-rose-700/60 text-rose-300"
            }`}
          >
            <Server className="w-3.5 h-3.5" />
            {backendOnline ? "Physics Engine Online" : "Backend Offline"}
          </span>
        </div>
      </header>

      {errorMsg && (
        <div
          role="alert"
          className="flex items-start gap-2.5 bg-amber-950/50 border border-amber-700/60 text-amber-200 rounded-xl p-3.5 text-xs"
        >
          <AlertCircle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-4">
          <CoupledPolarizationControls
            params={params}
            onChange={setParams}
            onReset={() => setParams(DEFAULT_DAY21_PARAMS)}
            isLoading={isLoading}
          />
        </div>

        <div className="lg:col-span-8 space-y-5">
          <CoupledPolarizationCanvas
            primaryRay={rayData?.primary_ray ?? null}
            vacuumRay={rayData?.vacuum_ray ?? null}
          />
          <CoupledPolarizationCharts
            primaryRay={rayData?.primary_ray ?? null}
            weakRay={rayData?.weak_dispersion_ray ?? null}
            sweep={sweepData}
          />
          <CoupledPolarizationInfoPanel
            dispersion={dispersion}
            primaryRay={rayData?.primary_ray ?? null}
            sweep={sweepData}
            scopeNote={rayData?.scope_note ?? null}
          />
        </div>
      </div>
    </main>
  );
}

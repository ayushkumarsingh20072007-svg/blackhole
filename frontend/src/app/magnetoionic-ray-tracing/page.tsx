"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle, Compass, Server } from "lucide-react";

import MagnetoionicRayCanvas from "@/components/magnetoionic_ray/MagnetoionicRayCanvas";
import MagnetoionicRayControls from "@/components/magnetoionic_ray/MagnetoionicRayControls";
import MagnetoionicRayInfoPanel from "@/components/magnetoionic_ray/MagnetoionicRayInfoPanel";
import {
  buildMagnetoionicBundleImpacts,
  type Day20BundleResponse,
  type Day20LocalDispersionResponse,
  type Day20RayComparisonResponse,
  type MagnetoionicRayParams,
} from "@/components/magnetoionic_ray/types";

const API_BASE = "http://127.0.0.1:8000";

const DEFAULT_DAY20_PARAMS: MagnetoionicRayParams = {
  mass_solar: 10.0,
  mode: "O",
  impact_parameter_rs: 3.4,
  starting_radius_rs: 25.0,
  asymptotic_freq_hz: 6.0e7,
  profile_type: "power_law_halo",
  electron_density_cm3: 1.5e7,
  reference_radius_rg: 4.0,
  power_index: 2.0,
  outer_taper_rg: 45.0,
  field_type: "monopole_spiral",
  b0_gauss: 8.0,
  field_reference_radius_rg: 4.0,
  azimuthal_pitch_deg: 45.0,
  polar_tilt_deg: 0.0,
  propagation_angle_deg: 45.0,
  local_eval_radius_rg: 6.0,
  electron_temperature_k: 5.0e6,
  show_bundle: true,
};

export default function MagnetoionicRayTracingPage() {
  const [params, setParams] = useState<MagnetoionicRayParams>(DEFAULT_DAY20_PARAMS);
  const [dispersion, setDispersion] = useState<Day20LocalDispersionResponse | null>(null);
  const [rayComparison, setRayComparison] = useState<Day20RayComparisonResponse | null>(null);
  const [bundle, setBundle] = useState<Day20BundleResponse | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [backendOnline, setBackendOnline] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const runSimulation = useCallback(async (current: MagnetoionicRayParams) => {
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
      };

      const dispPromise = fetch(`${API_BASE}/api/magnetoionic-ray/dispersion`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...common,
          radius_rg: current.local_eval_radius_rg,
          propagation_angle_deg: current.propagation_angle_deg,
          electron_temperature_k: current.electron_temperature_k,
        }),
      });

      const rayPromise = fetch(`${API_BASE}/api/magnetoionic-ray/ray`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...common,
          mode: current.mode,
          impact_parameter_rs: current.impact_parameter_rs,
          starting_radius_rs: current.starting_radius_rs,
          propagation_angle_deg: current.propagation_angle_deg,
          electron_temperature_k: current.electron_temperature_k,
          compare_complementary_mode: true,
          compare_isotropic: true,
        }),
      });

      const bundlePromise = current.show_bundle
        ? fetch(`${API_BASE}/api/magnetoionic-ray/bundle`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              ...common,
              impact_parameters_rs: buildMagnetoionicBundleImpacts(current.impact_parameter_rs),
              starting_radius_rs: current.starting_radius_rs,
            }),
          })
        : Promise.resolve(null);

      const [dispRes, rayRes, bunRes] = await Promise.all([dispPromise, rayPromise, bundlePromise]);
      setBackendOnline(true);

      if (dispRes.ok) {
        setDispersion(await dispRes.json());
      } else {
        const err = await dispRes.json().catch(() => ({ detail: "Local dispersion rejected." }));
        setErrorMsg(err.detail || "Local dispersion rejected.");
      }

      if (rayRes.ok) {
        setRayComparison(await rayRes.json());
      } else {
        const err = await rayRes.json().catch(() => ({ detail: "Mode cutoff or forbidden ray launch." }));
        setRayComparison(null);
        setBundle(null);
        setErrorMsg(err.detail || "Selected magnetoionic mode could not propagate.");
        setIsLoading(false);
        return;
      }

      if (bunRes && bunRes.ok) {
        setBundle(await bunRes.json());
      } else {
        setBundle(null);
      }
    } catch (err) {
      setBackendOnline(false);
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Unable to connect to Event Horizon Python physics backend (127.0.0.1:8000)."
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    const t = setTimeout(() => {
      runSimulation(params);
    }, 140);
    return () => clearTimeout(t);
  }, [params, runSimulation]);

  const handleChange = (partial: Partial<MagnetoionicRayParams>) => {
    setParams((prev) => ({ ...prev, ...partial }));
  };

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-4 md:p-6 space-y-5">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800/80 pb-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-sky-500/20 to-rose-500/20 border border-sky-400/30 flex items-center justify-center">
            <Compass className="w-5 h-5 text-sky-300" />
          </div>
          <div>
            <h1 className="text-lg md:text-xl font-bold tracking-tight text-slate-100">
              Schwarzschild Magnetoionic O/X Ray-Tracing Lab
            </h1>
            <p className="text-xs font-mono text-slate-400">
              Day 20 · Anisotropic Appleton-Hartree Hamiltonian Integration with Group-Velocity Walkoff
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 text-xs font-mono">
          <span
            className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full border ${
              backendOnline
                ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                : "border-rose-500/40 bg-rose-500/10 text-rose-300"
            }`}
          >
            <Server className="w-3.5 h-3.5" />
            {backendOnline ? "6D Hamiltonian Backend Live" : "Backend Offline / Notice"}
          </span>
        </div>
      </header>

      {errorMsg && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs font-mono text-rose-200"
        >
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-rose-400" />
          <div>
            <div className="font-semibold text-rose-100">Magnetoionic Cutoff / Launch Validation</div>
            <div>{errorMsg}</div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
        <div className="xl:col-span-7 space-y-5">
          <MagnetoionicRayCanvas
            rayComparison={rayComparison}
            bundle={bundle}
            showBundle={params.show_bundle}
            isLoading={isLoading}
          />
          <MagnetoionicRayControls
            params={params}
            onChange={handleChange}
            onRunTrace={() => runSimulation(params)}
            isLoading={isLoading}
          />
        </div>

        <div className="xl:col-span-5">
          <MagnetoionicRayInfoPanel dispersion={dispersion} rayComparison={rayComparison} />
        </div>
      </div>
    </main>
  );
}

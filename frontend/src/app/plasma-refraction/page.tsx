"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle, Radio, Server } from "lucide-react";

import MagnetoionicPanel from "@/components/plasma_refraction/MagnetoionicPanel";
import PlasmaRefractionCanvas from "@/components/plasma_refraction/PlasmaRefractionCanvas";
import PlasmaRefractionControls from "@/components/plasma_refraction/PlasmaRefractionControls";
import PlasmaRefractionInfoPanel from "@/components/plasma_refraction/PlasmaRefractionInfoPanel";
import {
  computeBundleImpactParametersRs,
  type LocalDispersionResponse,
  type MagnetoionicResponse,
  type PlasmaBundleResponse,
  type PlasmaRayComparisonResponse,
  type PlasmaRefractionParams,
} from "@/components/plasma_refraction/types";

const API_BASE = "http://127.0.0.1:8000";

const DEFAULT_PARAMS: PlasmaRefractionParams = {
  mass_solar: 10.0,
  impact_parameter_rs: 3.35,
  starting_radius_rs: 25.0,
  asymptotic_freq_hz: 1.4e9,
  profile_type: "power_law_halo",
  electron_density_cm3: 8.0e9,
  reference_radius_rg: 4.0,
  power_index: 2.0,
  outer_taper_rg: 45.0,
  magnetic_field_gauss: 85.0,
  propagation_angle_deg: 45.0,
  electron_temperature_k: 5.0e6,
  local_eval_radius_rg: 6.0,
  show_bundle: true,
};

export default function PlasmaRefractionPage() {
  const [params, setParams] = useState<PlasmaRefractionParams>(DEFAULT_PARAMS);
  const [rayComparison, setRayComparison] = useState<PlasmaRayComparisonResponse | null>(null);
  const [bundle, setBundle] = useState<PlasmaBundleResponse | null>(null);
  const [dispersion, setDispersion] = useState<LocalDispersionResponse | null>(null);
  const [magnetoionic, setMagnetoionic] = useState<MagnetoionicResponse | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [backendOnline, setBackendOnline] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const runSimulation = useCallback(async (current: PlasmaRefractionParams) => {
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const dispPromise = fetch(`${API_BASE}/api/plasma-refraction/dispersion`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          electron_density_cm3: current.electron_density_cm3,
          asymptotic_freq_hz: current.asymptotic_freq_hz,
          mass_solar: current.mass_solar,
          radius_rg: current.local_eval_radius_rg,
        }),
      });

      const rayPromise = fetch(`${API_BASE}/api/plasma-refraction/ray`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          mass_solar: current.mass_solar,
          impact_parameter_rs: current.impact_parameter_rs,
          starting_radius_rs: current.starting_radius_rs,
          asymptotic_freq_hz: current.asymptotic_freq_hz,
          profile_type: current.profile_type,
          electron_density_cm3: current.electron_density_cm3,
          reference_radius_rg: current.reference_radius_rg,
          power_index: current.power_index,
          outer_taper_rg: current.outer_taper_rg,
          compare_vacuum: true,
        }),
      });

      const bundlePromise = current.show_bundle
        ? fetch(`${API_BASE}/api/plasma-refraction/bundle`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              mass_solar: current.mass_solar,
              impact_parameters_rs: computeBundleImpactParametersRs(current.impact_parameter_rs),
              starting_radius_rs: current.starting_radius_rs,
              asymptotic_freq_hz: current.asymptotic_freq_hz,
              profile_type: current.profile_type,
              electron_density_cm3: current.electron_density_cm3,
              reference_radius_rg: current.reference_radius_rg,
              power_index: current.power_index,
              outer_taper_rg: current.outer_taper_rg,
            }),
          })
        : Promise.resolve(null);

      const dispRes = await dispPromise;
      setBackendOnline(true);
      let localFreqHz = current.asymptotic_freq_hz;
      if (dispRes.ok) {
        const dJson: LocalDispersionResponse = await dispRes.json();
        setDispersion(dJson);
        localFreqHz = dJson.local_freq_hz;
      } else {
        const err = await dispRes.json().catch(() => ({ detail: "Dispersion calculation rejected." }));
        throw new Error(err.detail || "Dispersion endpoint error");
      }

      const ahPromise = fetch(`${API_BASE}/api/plasma-refraction/magnetoionic`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          electron_density_cm3: current.electron_density_cm3,
          magnetic_field_gauss: current.magnetic_field_gauss,
          local_freq_hz: localFreqHz,
          propagation_angle_deg: current.propagation_angle_deg,
          electron_temperature_k: current.electron_temperature_k,
          include_angle_sweep: true,
        }),
      });

      const [rayRes, bundleRes, ahRes] = await Promise.all([rayPromise, bundlePromise, ahPromise]);

      if (ahRes.ok) {
        setMagnetoionic(await ahRes.json());
      } else {
        const err = await ahRes.json().catch(() => ({ detail: "Magnetoionic evaluation failed." }));
        setErrorMsg(err.detail || "Magnetoionic evaluation failed.");
      }

      if (rayRes.ok) {
        setRayComparison(await rayRes.json());
      } else {
        const err = await rayRes.json().catch(() => ({ detail: "Ray cutoff or validation error." }));
        setRayComparison(null);
        setBundle(null);
        setErrorMsg(err.detail || "Ray integration rejected by backend.");
        setIsLoading(false);
        return;
      }

      if (bundleRes && bundleRes.ok) {
        setBundle(await bundleRes.json());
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
    const timer = setTimeout(() => {
      runSimulation(params);
    }, 120);
    return () => clearTimeout(timer);
  }, [params, runSimulation]);

  const handleChange = (partial: Partial<PlasmaRefractionParams>) => {
    setParams((prev) => ({ ...prev, ...partial }));
  };

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-4 md:p-6 space-y-5">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800/80 pb-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500/20 to-amber-500/20 border border-cyan-400/30 flex items-center justify-center">
            <Radio className="w-5 h-5 text-cyan-300" />
          </div>
          <div>
            <h1 className="text-lg md:text-xl font-bold tracking-tight text-slate-100">
              Plasma Refraction &amp; Magnetoionic Dispersion Lab
            </h1>
            <p className="text-xs font-mono text-slate-400">
              Day 19 · Schwarzschild Cold-Plasma Hamiltonian Ray Tracing &amp; Local Appleton-Hartree O/X Modes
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
            {backendOnline ? "SciPy Hamiltonian Backend Live" : "Backend Offline / Error"}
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
            <div className="font-semibold text-rose-100">Plasma Cutoff / Physics Engine Notice</div>
            <div>{errorMsg}</div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
        <div className="xl:col-span-7 space-y-5">
          <PlasmaRefractionCanvas
            rayComparison={rayComparison}
            bundle={bundle}
            showBundle={params.show_bundle}
            isLoading={isLoading}
          />
          <PlasmaRefractionControls
            params={params}
            onChange={handleChange}
            onRunTrace={() => runSimulation(params)}
            isLoading={isLoading}
          />
        </div>

        <div className="xl:col-span-5 space-y-5">
          <PlasmaRefractionInfoPanel dispersion={dispersion} rayComparison={rayComparison} />
          <MagnetoionicPanel magnetoionic={magnetoionic} />
        </div>
      </div>
    </main>
  );
}

export type ColdPlasmaProfileKind = "power_law_halo" | "uniform_medium" | "vacuum";

export interface PlasmaRefractionParams {
  mass_solar: number;
  impact_parameter_rs: number;
  starting_radius_rs: number;
  asymptotic_freq_hz: number;
  profile_type: ColdPlasmaProfileKind;
  electron_density_cm3: number;
  reference_radius_rg: number;
  power_index: number;
  outer_taper_rg: number | null;
  magnetic_field_gauss: number;
  propagation_angle_deg: number;
  electron_temperature_k: number;
  local_eval_radius_rg: number;
  show_bundle: boolean;
}

export interface PlasmaRaySamples {
  phi_rad: number[];
  radius_rg: number[];
  radius_rs: number[];
  local_freq_hz: number[];
  local_plasma_freq_hz: number[];
  phase_refractive_index: number[];
  group_velocity_c: number[];
}

export interface PlasmaRayPayload {
  trajectory_type: string | null;
  termination_reason: string;
  integration_success: boolean;
  mass_kg: number;
  schwarzschild_radius_m: number;
  gravitational_radius_m: number;
  impact_parameter_m: number;
  impact_parameter_rg: number;
  impact_parameter_rs: number;
  starting_radius_rg: number;
  starting_radius_rs: number;
  asymptotic_freq_hz: number;
  closest_approach_rg: number | null;
  closest_approach_rs: number | null;
  total_deflection_rad: number | null;
  refraction_turn_count: number;
  max_hamiltonian_residual: number;
  max_local_x_ratio: number;
  photon_sphere_rg: number | null;
  photon_sphere_rs: number | null;
  critical_impact_parameter_rg: number | null;
  critical_impact_parameter_rs: number | null;
  vacuum_photon_sphere_rg: number;
  vacuum_critical_impact_rg: number;
  samples: PlasmaRaySamples;
}

export interface PlasmaRayComparisonResponse {
  scope_note: string;
  plasma_ray: PlasmaRayPayload;
  vacuum_ray: PlasmaRayPayload | null;
  deflection_shift_rad: number | null;
  closest_approach_shift_rg: number | null;
}

export interface PlasmaBundleResponse {
  scope_note: string;
  photon_sphere_rg: number | null;
  critical_impact_parameter_rg: number | null;
  vacuum_photon_sphere_rg: number;
  vacuum_critical_impact_rg: number;
  plasma_rays: PlasmaRayPayload[];
  vacuum_rays: PlasmaRayPayload[];
}

export interface LocalDispersionResponse {
  electron_density_cm3: number;
  electron_density_m3: number;
  asymptotic_freq_hz: number;
  local_freq_hz: number;
  plasma_freq_hz: number;
  plasma_angular_freq_rad_s: number;
  x_ratio: number;
  omega_p_over_omega_inf_sq: number;
  phase_refractive_index: number | null;
  wavenumber_rad_per_m: number | null;
  phase_velocity_m_s: number | null;
  group_velocity_m_s: number | null;
  phase_velocity_c: number | null;
  group_velocity_c: number | null;
  propagating: boolean;
  cutoff_reached: boolean;
  gravitational_blueshift_factor: number;
}

export interface MagnetoionicModePayload {
  mode_name: string;
  n_squared: number | null;
  refractive_index: number | null;
  propagating: boolean;
  at_resonance: boolean;
  cutoff_reached: boolean;
  phase_velocity_c: number | null;
  polarization_sense: string;
  group_walkoff_rad: number | null;
}

export interface MagnetoionicAnglePoint {
  angle_deg: number;
  o_n_squared: number | null;
  o_refractive_index: number | null;
  x_n_squared: number | null;
  x_refractive_index: number | null;
  o_walkoff_deg: number | null;
  x_walkoff_deg: number | null;
}

export interface MagnetoionicResponse {
  electron_density_cm3: number;
  magnetic_field_gauss: number;
  local_freq_hz: number;
  propagation_angle_deg: number;
  plasma_freq_hz: number;
  cyclotron_freq_hz: number;
  upper_hybrid_freq_hz: number;
  x_ratio: number;
  y_ratio: number;
  y_longitudinal: number;
  y_transverse: number;
  isotropic_n_squared: number;
  cutoff_x_plus_y_reached: boolean;
  cutoff_x_minus_y_reached: boolean;
  cutoff_x_unity_reached: boolean;
  upper_hybrid_resonance_factor: number;
  special_case_limit: string;
  anisotropy_ratio: number;
  cold_plasma_valid: boolean | null;
  theta_e: number | null;
  warning: string | null;
  o_mode: MagnetoionicModePayload;
  x_mode: MagnetoionicModePayload;
  angle_sweep: MagnetoionicAnglePoint[];
}

export function formatFrequencyHz(freqHz: number): string {
  if (!Number.isFinite(freqHz) || freqHz < 0) return "—";
  if (freqHz >= 1e9) return `${(freqHz / 1e9).toFixed(3)} GHz`;
  if (freqHz >= 1e6) return `${(freqHz / 1e6).toFixed(2)} MHz`;
  if (freqHz >= 1e3) return `${(freqHz / 1e3).toFixed(2)} kHz`;
  return `${freqHz.toFixed(1)} Hz`;
}

export function computeBundleImpactParametersRs(centerRs: number): number[] {
  const safe = Math.max(1.5, Math.min(8.0, Number.isFinite(centerRs) ? centerRs : 3.5));
  const candidates = [2.2, 2.75, 3.1, 3.6, 4.3, 5.2, 6.4, safe];
  const unique = Array.from(new Set(candidates.map((v) => Number(v.toFixed(3)))));
  unique.sort((a, b) => a - b);
  return unique.slice(0, 8);
}

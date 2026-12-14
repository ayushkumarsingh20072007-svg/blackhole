export type MagnetoionicMode = "O" | "X";
export type DensityProfileKind = "power_law_halo" | "uniform_medium" | "vacuum";
export type MagneticFieldKind = "monopole_spiral" | "vertical_dipole" | "constant_local";

export interface MagnetoionicRayParams {
  mass_solar: number;
  mode: MagnetoionicMode;
  impact_parameter_rs: number;
  starting_radius_rs: number;
  asymptotic_freq_hz: number;
  profile_type: DensityProfileKind;
  electron_density_cm3: number;
  reference_radius_rg: number;
  power_index: number;
  outer_taper_rg: number | null;
  field_type: MagneticFieldKind;
  b0_gauss: number;
  field_reference_radius_rg: number;
  azimuthal_pitch_deg: number;
  polar_tilt_deg: number;
  propagation_angle_deg: number;
  local_eval_radius_rg: number;
  electron_temperature_k: number;
  show_bundle: boolean;
}

export interface Day20RaySamples {
  x_rg: number[];
  y_rg: number[];
  z_rg: number[];
  radius_rg: number[];
  phi_rad: number[];
  local_freq_hz: number[];
  local_plasma_freq_hz: number[];
  local_cyclotron_freq_hz: number[];
  local_b_gauss: number[];
  theta_b_deg: number[];
  phase_refractive_index: number[];
  group_speed_c: number[];
  walkoff_angle_rad: number[];
  polarization_sense: string[];
}

export interface Day20RayPayload {
  mode: MagnetoionicMode;
  trajectory_type: string | null;
  termination_reason: string;
  integration_success: boolean;
  mass_kg: number;
  schwarzschild_radius_m: number;
  gravitational_radius_m: number;
  impact_parameter_rg: number;
  impact_parameter_rs: number;
  starting_radius_rg: number;
  starting_radius_rs: number;
  asymptotic_freq_hz: number;
  closest_approach_rg: number | null;
  total_in_plane_deflection_rad: number | null;
  max_out_of_plane_rad: number;
  max_walkoff_rad: number;
  max_hamiltonian_residual: number;
  max_x_ratio: number;
  max_y_ratio: number;
  cold_plasma_valid: boolean | null;
  electron_theta_e: number | null;
  samples: Day20RaySamples;
}

export interface Day20IsotropicBaseline {
  trajectory_type: string | null;
  termination_reason: string;
  closest_approach_rg: number | null;
  total_deflection_rad: number | null;
  samples: {
    phi_rad: number[];
    radius_rg: number[];
  };
}

export interface Day20RayComparisonResponse {
  scope_note: string;
  primary_ray: Day20RayPayload;
  complementary_ray: Day20RayPayload | null;
  complementary_error: string | null;
  isotropic_ray: Day20IsotropicBaseline | null;
  isotropic_error: string | null;
  ox_deflection_split_rad: number | null;
  ox_periapsis_split_rg: number | null;
}

export interface Day20BundleResponse {
  scope_note: string;
  o_rays: Day20RayPayload[];
  x_rays: Day20RayPayload[];
  o_errors: Array<{ impact_parameter_rs: number; error: string }>;
  x_errors: Array<{ impact_parameter_rs: number; error: string }>;
}

export interface Day20ModeLocalPayload {
  mode: MagnetoionicMode;
  branch_label: string;
  polarization_sense: string;
  propagating: boolean;
  cutoff_reached: boolean;
  resonance_hit: boolean;
  n_squared: number | null;
  refractive_index: number | null;
  group_index: number | null;
  phase_velocity_c: number | null;
  group_speed_c: number | null;
  group_speed_parallel_c: number | null;
  walkoff_angle_rad: number | null;
  walkoff_angle_deg: number | null;
}

export interface Day20LocalDispersionResponse {
  radius_rg: number;
  asymptotic_freq_hz: number;
  local_freq_hz: number;
  local_plasma_freq_hz: number;
  local_cyclotron_freq_hz: number;
  local_b_gauss: number;
  x_ratio: number;
  y_ratio: number;
  cold_plasma_valid: boolean | null;
  electron_theta_e: number | null;
  o_mode: Day20ModeLocalPayload;
  x_mode: Day20ModeLocalPayload;
}

export function formatMHzGHz(freqHz: number): string {
  if (!Number.isFinite(freqHz) || freqHz < 0) return "—";
  if (freqHz >= 1e9) return `${(freqHz / 1e9).toFixed(3)} GHz`;
  if (freqHz >= 1e6) return `${(freqHz / 1e6).toFixed(2)} MHz`;
  if (freqHz >= 1e3) return `${(freqHz / 1e3).toFixed(2)} kHz`;
  return `${freqHz.toFixed(1)} Hz`;
}

export function buildMagnetoionicBundleImpacts(selectedRs: number): number[] {
  const safe = Math.max(1.5, Math.min(8.0, Number.isFinite(selectedRs) ? selectedRs : 3.4));
  const vals = [2.4, 2.9, 3.4, 4.1, 5.0, safe];
  return Array.from(new Set(vals.map((v) => Number(v.toFixed(3))))).sort((a, b) => a - b);
}

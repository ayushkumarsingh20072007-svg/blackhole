export type MagnetoionicMode = "O" | "X";
export type CoupledTransferModelKind = "cold_exact_ah" | "cold_weak_dispersion" | "thermal_high_freq_approx";
export type DensityProfileKind = "power_law_halo" | "uniform_medium" | "vacuum";
export type MagneticFieldKind = "monopole_spiral" | "vertical_dipole" | "constant_local";
export type SweepParameterKind = "frequency_hz" | "b0_gauss" | "impact_parameter_rg";

export interface CoupledPolarizationParams {
  mass_solar: number;
  carrier_mode: MagnetoionicMode;
  transfer_model: CoupledTransferModelKind;
  impact_parameter_rs: number;
  starting_radius_rs: number;
  asymptotic_freq_hz: number;
  inward: boolean;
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
  linear_pol_fraction: number;
  evpa_deg: number;
  circular_pol_fraction: number;
  compare_weak_dispersion: boolean;
  compare_vacuum: boolean;
  sweep_parameter: SweepParameterKind;
}

export interface Day21DispersionResponse {
  radius_rg: number;
  local_freq_hz: number;
  local_plasma_freq_hz: number;
  local_cyclotron_freq_hz: number;
  local_b_gauss: number;
  x_ratio: number;
  y_ratio: number;
  theta_b_deg: number;
  o_mode_n: number | null;
  x_mode_n: number | null;
  o_mode_propagating: boolean;
  x_mode_propagating: boolean;
  both_modes_propagating: boolean;
  delta_k_rad_per_m: number;
  rho_v_rad_per_m: number;
  rho_q_bframe_rad_per_m: number;
  rho_v_weak_rad_per_m: number;
  rho_q_weak_rad_per_m: number;
  eigenmode_o_stokes_q_v: [number, number];
  eigenmode_x_stokes_q_v: [number, number];
  ellipticity_angle_rad: number;
  conversion_to_rotation_ratio: number | null;
  cold_plasma_valid: boolean | null;
  electron_theta_e: number | null;
  transfer_model: CoupledTransferModelKind;
  regime_note: string;
}

export interface Day21RaySamples {
  x_rg: number[];
  y_rg: number[];
  z_rg: number[];
  radius_rg: number[];
  phi_rad: number[];
  eikonal_path_m: number[];
  ray_arc_length_m: number[];
  local_freq_hz: number[];
  local_b_gauss: number[];
  theta_b_deg: number[];
  psi_b_deg: number[];
  walkoff_angle_rad: number[];
  stokes_q: number[];
  stokes_u: number[];
  stokes_v: number[];
  linear_pol_fraction: number[];
  circular_pol_fraction: number[];
  evpa_deg: Array<number | null>;
  rho_v_rad_per_m: number[];
  rho_q_fw_rad_per_m: number[];
  delta_k_rad_per_m: number[];
  o_mode_weight: number[];
  adiabatic_parameter: Array<number | null>;
  e1_loc: number[][];
  e2_loc: number[][];
  k_hat_loc: number[][];
  b_hat_loc: number[][];
}

export interface Day21RayPayload {
  carrier_mode: MagnetoionicMode;
  transfer_model: CoupledTransferModelKind;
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
  inward: boolean;
  initial_stokes: { i: number; q: number; u: number; v: number };
  final_stokes: { i: number; q: number; u: number; v: number };
  initial_evpa_deg: number | null;
  final_evpa_deg: number | null;
  evpa_change_deg: number | null;
  final_linear_pol_fraction: number;
  final_circular_pol_fraction: number;
  final_total_pol_fraction: number;
  total_ray_arc_length_m: number;
  total_eikonal_path_m: number;
  integrated_faraday_rotation_rad: number;
  integrated_faraday_conversion_rad: number;
  integrated_weak_faraday_rotation_rad: number;
  cumulative_geometric_twist_rad: number;
  cumulative_geometric_twist_deg: number;
  stokes_norm_conservation_error: number;
  max_basis_orthonormality_error: number;
  max_hamiltonian_residual: number;
  min_adiabatic_parameter: number | null;
  single_mode_cutoff_encountered: boolean;
  coupled_transfer_valid: boolean;
  cold_plasma_valid: boolean | null;
  electron_theta_e: number | null;
  closest_approach_rg: number | null;
  total_in_plane_deflection_rad: number | null;
  max_out_of_plane_rad: number;
  samples: Day21RaySamples;
}

export interface Day21RayComparisonResponse {
  scope_note: string;
  primary_ray: Day21RayPayload;
  weak_dispersion_ray: Day21RayPayload | null;
  vacuum_ray: Day21RayPayload | null;
}

export interface Day21SweepPoint {
  parameter_value: number;
  termination_reason: string;
  trajectory_type: string | null;
  final_stokes_q: number;
  final_stokes_u: number;
  final_stokes_v: number;
  linear_pol_fraction: number;
  circular_pol_fraction: number;
  evpa_change_deg: number | null;
  integrated_faraday_rotation_rad: number;
  integrated_faraday_conversion_rad: number;
  total_eikonal_path_m: number;
  min_adiabatic_parameter: number | null;
  coupled_transfer_valid: boolean;
}

export interface Day21SweepResponse {
  sweep_parameter: SweepParameterKind;
  carrier_mode: MagnetoionicMode;
  transfer_model: CoupledTransferModelKind;
  points: Day21SweepPoint[];
}

export function buildCoupledSweepValues(params: CoupledPolarizationParams): number[] {
  if (params.sweep_parameter === "frequency_hz") {
    const f = params.asymptotic_freq_hz;
    return [0.5 * f, 0.75 * f, f, 1.5 * f, 2.5 * f, 5.0 * f];
  }
  if (params.sweep_parameter === "b0_gauss") {
    const b = Math.max(5.0, Math.abs(params.b0_gauss));
    return [-b, -0.5 * b, 0.0, 0.5 * b, b, 1.5 * b];
  }
  const baseB = Math.max(2.6, params.impact_parameter_rs);
  return [
    Math.max(2.6, baseB - 1.2),
    Math.max(2.7, baseB - 0.6),
    baseB,
    baseB + 0.8,
    baseB + 1.8,
    baseB + 3.0,
  ];
}

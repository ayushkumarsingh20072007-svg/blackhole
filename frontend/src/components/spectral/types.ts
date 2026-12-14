/**
 * EVENT HORIZON — Day 16 Relativistic Spectral Imaging & Doppler Spectroscopy Types
 */

import type { DiskEmissionModel, DiskOpacityMode, MassUnit, OrbitOrientation } from "../imaging/types";

export const KEV_TO_HZ = (1000.0 * 1.602176634e-19) / 6.62607015e-34;
export const SPEED_OF_LIGHT = 299_792_458.0;

export type SpectralViewMode =
  | "doppler_spectrum"
  | "spectral_slice"
  | "redshift_map"
  | "bolometric_map"
  | "spectral_comparison";

export interface SpectralParameters {
  mass: number;
  unit: MassUnit;
  a_star: number;
  inclination_deg: number;
  distance_rg: number;
  r_inner_rg: number | null;
  r_outer_rg: number;
  disk_orientation: OrbitOrientation;
  emission_model: DiskEmissionModel;
  power_law_index: number;
  opacity_mode: DiskOpacityMode;
  optical_depth: number;
  rest_energy_kev: number;
  line_width_kev: number;
  line_amplitude: number;
  continuum_amplitude: number;
  continuum_index: number;
  bolometric_consistent: boolean;
  energy_min_kev: number;
  energy_max_kev: number;
  num_bins: number;
  resolution: number;
  fov_scale: number;
}

export interface SpectralLineModelInfo {
  line_name: string;
  rest_frequency_hz: number;
  line_width_hz: number;
  line_amplitude: number;
  continuum_amplitude: number;
  continuum_index: number;
  bolometric_consistent: boolean;
}

export interface SpectralCubeResult {
  mass_kg: number;
  a_star: number;
  inclination_deg: number;
  distance_rg: number;
  nx: number;
  ny: number;
  num_bins: number;
  alphas: number[];
  betas: number[];
  frequencies_hz: number[];
  energies_kev: number[];
  wavelengths_angstrom: number[];
  active_bin_index: number;
  active_frequency_hz: number;
  active_energy_kev: number;
  spectral_cube?: number[][][];
  redshift_matrix: (number | null)[][];
  disk_radius_matrix: (number | null)[][];
  status_matrix: string[][];
  order_matrix: (number | null)[][];
  integrated_bolometric_matrix: number[][];
  bolometric_model_matrix: number[][];
  flux_density_spectrum: number[];
  screen_flux_spectrum: number[];
  direct_flux_spectrum: number[];
  lensed_flux_spectrum: number[];
  subring_flux_spectrum: number[];
  integrated_observed_flux: number;
  peak_observed_energy_kev: number;
  min_frequency_shift: number | null;
  max_frequency_shift: number | null;
  red_wing_flux_fraction: number;
  blue_wing_flux_fraction: number;
  shadow_pixel_fraction: number;
  disk_pixel_fraction: number;
  solid_angle_pixel_sr: number;
  render_time_seconds: number;
  active_slice_png_base64?: string | null;
  redshift_map_png_base64?: string | null;
  line_model: SpectralLineModelInfo;
  isOfflineFallback?: boolean;
}

export interface SpectralPixelProbe {
  pixel_x: number;
  pixel_y: number;
  alpha_rg: number;
  beta_rg: number;
  status: string;
  disk_radius_rg: number | null;
  frequency_shift_g: number | null;
  gravitational_redshift?: number | null;
  doppler_factor?: number | null;
  dominant_order: number | null;
  slice_specific_intensity: number;
  bolometric_radiance: number;
  shifted_line_peak_kev: number | null;
  pixel_spectrum?: number[];
  liouville_invariant_residual?: number;
}

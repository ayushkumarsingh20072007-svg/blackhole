/**
 * EVENT HORIZON — Relativistic Black-Hole Imaging Types
 * Phase 1, Week 2, Day 14-15
 */

export type MassUnit = "M_sun" | "M_earth" | "kg";
export type OrbitOrientation = "prograde" | "retrograde";
export type DiskEmissionModel = "novikov_thorne" | "power_law" | "uniform";
export type DiskOpacityMode = "opaque" | "optically_thin" | "semi_transparent";
export type ImageColorMap =
  | "bolometric"
  | "frequency_shift"
  | "emission_radius"
  | "diagnostic_order"
  | "lensing_order"
  | "direct_only"
  | "lensed_only"
  | "subring_only";

export interface ImagingParameters {
  mass: number;
  unit: MassUnit;
  a_star: number;
  inclination_deg: number;
  distance_rg: number;
  r_inner_rg: number | null; // null = auto ISCO
  r_outer_rg: number;
  disk_orientation: OrbitOrientation;
  emission_model: DiskEmissionModel;
  power_law_index: number;
  opacity_mode: DiskOpacityMode;
  optical_depth: number;
  colormap: ImageColorMap;
  resolution: number;
  fov_scale: number;
}

export interface PhotonSubringMetrics {
  theoretical_shadow_radius_rg: number;
  shadow_boundary?: {
    is_circular: boolean;
    alpha_min_rg: number;
    alpha_max_rg: number;
    beta_min_rg: number;
    beta_max_rg: number;
    width_rg: number;
    height_rg: number;
    horizontal_shift_rg: number;
    radius_rg: number;
  };
  theoretical_lyapunov_ratio: number;
  lyapunov_bounds?: {
    is_universal_schwarzschild: boolean;
    prograde_edge_ratio?: number;
    retrograde_edge_ratio?: number;
    polar_edge_ratio?: number;
    min_demagnification?: number;
    max_demagnification?: number;
  };
  measured_peak_lyapunov_ratio: number;
  measured_total_flux_ratio: number;
  order_counts: Record<number, number>;
  max_intensities: Record<number, number>;
  total_flux: Record<number, number>;
  horizontal_slice: {
    beta_rg: number;
    alphas: number[];
    total_intensity: number[];
    direct_intensity: number[];
    lensed_intensity: number[];
    subring_intensity: number[];
    slice_width_n1_rg: number;
    slice_width_n2_rg: number;
  };
  vertical_slice: {
    alpha_rg: number;
    betas: number[];
    total_intensity: number[];
    direct_intensity: number[];
    lensed_intensity: number[];
    subring_intensity: number[];
  };
}

export interface ImagingResult {
  mass_kg: number;
  a_star: number;
  inclination_deg: number;
  nx: number;
  ny: number;
  alphas: number[];
  betas: number[];
  intensity_matrix: number[][];
  redshift_matrix: (number | null)[][];
  disk_radius_matrix: (number | null)[][];
  status_matrix: string[][];
  order_matrix?: (number | null)[][];
  direct_intensity_matrix?: number[][];
  lensed_intensity_matrix?: number[][];
  subring_intensity_matrix?: number[][];
  subring_metrics?: PhotonSubringMetrics;
  rgba_png_base64: string | null;
  shadow_pixel_fraction: number;
  disk_pixel_fraction: number;
  min_frequency_shift: number | null;
  max_frequency_shift: number | null;
  render_time_seconds: number;
  disk_inner_radius_rg: number | null;
  disk_outer_radius_rg: number;
  disk_orientation: string;
  opacity_mode?: string;
  optical_depth?: number;
  isOfflineFallback?: boolean;
}

export interface InspectedPixelData {
  pixel_x: number;
  pixel_y: number;
  alpha_rg: number;
  beta_rg: number;
  status: string;
  frequency_shift_g: number | null;
  disk_radius_rg: number | null;
  observed_intensity: number;
  dominant_order?: number | null;
  total_eq_crossings?: number;
  azimuthal_winding?: number;
  emitted_flux?: number | null;
  gravitational_redshift?: number | null;
  doppler_factor?: number | null;
  xi_bar?: number | null;
  eta_bar?: number | null;
  steps?: number | null;
}


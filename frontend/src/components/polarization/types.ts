export type PolarizationEmissionGeometry = "toroidal" | "radial" | "vertical" | "scattering";

export type PolarizationViewChannel =
  | "stokes_i_ticks"
  | "pol_fraction"
  | "evpa_map"
  | "stokes_q"
  | "stokes_u";

export interface PolarizationParameters {
  mass: number;
  unit: "M_sun" | "M_earth" | "kg";
  a_star: number;
  inclination_deg: number;
  distance_rg: number;
  r_inner_rg: number | null;
  r_outer_rg: number;
  disk_orientation: "prograde" | "retrograde";
  emission_model: "novikov_thorne" | "power_law" | "uniform";
  power_law_index: number;
  opacity_mode: "opaque" | "optically_thin" | "semi_transparent";
  optical_depth: number;
  polarization_geometry: PolarizationEmissionGeometry;
  polarization_fraction: number;
  evpa_offset_rad: number;
  resolution: number;
  fov_scale: number;
}

export interface PolarizationImageResult {
  mass_kg: number;
  a_star: number;
  inclination_deg: number;
  distance_rg: number;
  nx: number;
  ny: number;
  alphas: number[];
  betas: number[];
  stokes_i_matrix: number[][];
  stokes_q_matrix: number[][];
  stokes_u_matrix: number[][];
  polarization_fraction_matrix: number[][];
  evpa_rad_matrix: (number | null)[][];
  evpa_deg_matrix: (number | null)[][];
  redshift_matrix: (number | null)[][];
  disk_radius_matrix: (number | null)[][];
  status_matrix: string[][];
  order_matrix: (number | null)[][];
  integrated_stokes_i: number;
  integrated_stokes_q: number;
  integrated_stokes_u: number;
  net_polarization_fraction: number;
  net_evpa_deg: number | null;
  shadow_pixel_fraction: number;
  disk_pixel_fraction: number;
  max_transport_orthogonality_error: number;
  max_transport_norm_error: number;
  invalid_disk_transport_count?: number;
  render_time_seconds: number;
  intensity_png_base64: string | null;
  pol_fraction_png_base64: string | null;
  evpa_png_base64: string | null;
  emission_pol: {
    geometry: string;
    polarization_fraction: number;
    evpa_offset_rad: number;
  };
}

export interface PolarizedPixelProbe {
  pixel_x: number;
  pixel_y: number;
  alpha_rg: number;
  beta_rg: number;
  status: string;
  disk_radius_rg: number | null;
  frequency_shift_g: number | null;
  dominant_order: number | null;
  stokes_i: number;
  stokes_q: number;
  stokes_u: number;
  polarization_fraction: number;
  evpa_rad: number | null;
  evpa_deg: number | null;
  max_orthogonality_error?: number;
  max_norm_error?: number;
  walker_penrose_residual?: number | null;
  transport_valid?: boolean;
}

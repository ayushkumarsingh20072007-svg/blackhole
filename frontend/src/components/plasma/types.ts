export type PlasmaMagneticGeometry = "helical" | "toroidal" | "radial" | "vertical" | "line_of_sight";
export type PlasmaDistribution = "power_law_torus" | "uniform_shell";
export type PlasmaApproximationMode = "thermal_relativistic" | "cold_plasma";
export type PolarizationEmissionGeometry = "toroidal" | "radial" | "vertical" | "scattering";

export type PlasmaViewChannel =
  | "plasma_i_ticks"
  | "vacuum_vs_plasma"
  | "faraday_rotation"
  | "faraday_conversion"
  | "pol_fraction"
  | "stokes_q"
  | "stokes_u"
  | "stokes_v";

export interface MagnetizedPlasmaParameters {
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
  electron_density_cm3: number;
  electron_temperature_k: number;
  magnetic_field_gauss: number;
  magnetic_geometry: PlasmaMagneticGeometry;
  helical_pitch_deg: number;
  plasma_distribution: PlasmaDistribution;
  plasma_approximation: PlasmaApproximationMode;
  observing_frequency_ghz: number;
  enable_faraday_rotation: boolean;
  enable_faraday_conversion: boolean;
  resolution: number;
  fov_scale: number;
}

export interface MagnetizedPlasmaImageResult {
  mass_kg: number;
  a_star: number;
  inclination_deg: number;
  distance_rg: number;
  nx: number;
  ny: number;
  alphas: number[];
  betas: number[];
  stokes_i_matrix: number[][];
  stokes_q_vacuum_matrix: number[][];
  stokes_u_vacuum_matrix: number[][];
  stokes_q_plasma_matrix: number[][];
  stokes_u_plasma_matrix: number[][];
  stokes_v_plasma_matrix: number[][];
  polarization_fraction_vacuum_matrix: number[][];
  polarization_fraction_plasma_matrix: number[][];
  circular_polarization_fraction_matrix: number[][];
  evpa_vacuum_deg_matrix: (number | null)[][];
  evpa_plasma_deg_matrix: (number | null)[][];
  faraday_rotation_delta_evpa_deg_matrix: (number | null)[][];
  faraday_rotation_depth_matrix: number[][];
  faraday_conversion_depth_matrix: number[][];
  redshift_matrix: (number | null)[][];
  disk_radius_matrix: (number | null)[][];
  status_matrix: string[][];
  integrated_stokes_i: number;
  integrated_stokes_q_vacuum: number;
  integrated_stokes_u_vacuum: number;
  integrated_stokes_q_plasma: number;
  integrated_stokes_u_plasma: number;
  integrated_stokes_v_plasma: number;
  net_polarization_fraction_vacuum: number;
  net_polarization_fraction_plasma: number;
  net_circular_polarization_fraction: number;
  net_evpa_vacuum_deg: number | null;
  net_evpa_plasma_deg: number | null;
  shadow_pixel_fraction: number;
  disk_pixel_fraction: number;
  max_transport_orthogonality_error: number;
  max_transport_norm_error: number;
  invalid_disk_transport_count: number;
  geodesic_refraction_negligible: boolean;
  heuristic_frequency_margin_ok: boolean;
  heuristic_thermal_hf_screening_ok: boolean;
  max_x_plasma_ratio: number;
  max_y_cyclotron_ratio: number;
  max_refractive_index_error: number;
  max_plasma_freq_hz: number;
  max_cyclotron_freq_hz: number;
  render_time_seconds: number;
  intensity_png_base64: string | null;
  pol_fraction_png_base64: string | null;
  faraday_rotation_png_base64: string | null;
  stokes_v_png_base64: string | null;
  emission_pol: {
    geometry: string;
    polarization_fraction: number;
    evpa_offset_rad: number;
  };
  plasma: {
    electron_density_cm3: number;
    electron_temperature_k: number;
    magnetic_field_gauss: number;
    magnetic_geometry: string;
    helical_pitch_deg: number;
    distribution: string;
    approximation: string;
    observing_frequency_ghz: number;
    enable_faraday_rotation: boolean;
    enable_faraday_conversion: boolean;
  };
}

export interface PlasmaPixelProbe {
  pixel_x: number;
  pixel_y: number;
  alpha_rg: number;
  beta_rg: number;
  status: string;
  disk_radius_rg: number | null;
  frequency_shift_g: number | null;
  stokes_i: number;
  stokes_q_vacuum: number;
  stokes_u_vacuum: number;
  stokes_q_plasma: number;
  stokes_u_plasma: number;
  stokes_v_plasma: number;
  polarization_fraction_vacuum: number;
  polarization_fraction_plasma: number;
  circular_polarization_fraction: number;
  evpa_vacuum_deg: number | null;
  evpa_plasma_deg: number | null;
  faraday_rotation_delta_evpa_deg: number | null;
  faraday_rotation_depth_rad: number;
  faraday_conversion_depth_rad: number;
  transport_valid?: boolean;
  geodesic_refraction_negligible?: boolean;
  heuristic_frequency_margin_ok?: boolean;
  max_refractive_index_error?: number;
}

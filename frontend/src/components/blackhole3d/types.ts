/**
 * EVENT HORIZON — 3D Black Hole Visualization Types & State Interfaces.
 * Phase 1, Week 2, Day 13: Three.js / React Three Fiber Integration.
 */

export type MassUnit = "M_sun" | "M_earth" | "kg";

export type TrajectoryStatus3D = "CAPTURED" | "ESCAPED" | "NEAR_CRITICAL" | "UNRESOLVED" | "SOLVER_ERROR";

export interface KerrPhysicalBoundaries {
  mass_kg: number;
  a_star: number;
  gravitational_radius_m: number;
  schwarzschild_radius_m: number;
  outer_horizon_radius_rg: number;
  inner_horizon_radius_rg: number | null;
  ergosphere_equator_radius_rg: number;
  ergosphere_pole_radius_rg: number;
  isco_prograde_radius_rg: number;
  isco_retrograde_radius_rg: number;
  photon_orbit_prograde_radius_rg: number;
  photon_orbit_retrograde_radius_rg: number;
  spherical_photon_region_rg: [number, number];
}

export interface PhotonTrajectory3D {
  id: string;
  label: string;
  alpha_rg: number;
  beta_rg: number;
  status: TrajectoryStatus3D;
  termination_reason: string;
  closest_approach_rg: number | null;
  total_phi_change_rad: number;
  points: [number, number, number][]; // [X, Y, Z] in Three.js coordinates (rg units)
  sample_count: number;
  isBackendComputed: boolean;
}

export type CameraPreset = "perspective" | "equatorial" | "polar" | "cinematic";

export interface SceneVisualSettings {
  showAccretionDisk: boolean;
  showEventHorizon: boolean;
  showPhotonSphere: boolean;
  showErgosphere: boolean;
  showTrajectories: boolean;
  showCoordinateGrid: boolean;
  isPaused: boolean;
  animationSpeed: number;
  selectedTrajectoryId: string | null;
  cameraPreset: CameraPreset;
}

export interface KerrSimulationState {
  mass: number;
  massUnit: MassUnit;
  aStar: number; // Dimensionless spin in [-1.0, 1.0]
  observerInclinationDeg: number; // Colatitude in degrees [0, 180]
  boundaries: KerrPhysicalBoundaries | null;
  trajectories: PhotonTrajectory3D[];
  isLoadingTrajectories: boolean;
  backendOnline: boolean;
  errorMessage: string | null;
}


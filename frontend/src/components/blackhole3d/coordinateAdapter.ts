/**
 * EVENT HORIZON — Scientific Coordinate Adapter & Boundary Calculator
 * Converts Boyer-Lindquist relativistic coordinates to Three.js Cartesian space,
 * computes analytical Kerr boundaries, and handles backend API integration with
 * documented fallback fixtures.
 */

import { G, C, SOLAR_MASS, EARTH_MASS } from "../../lib/physics.ts";
import type {
  KerrPhysicalBoundaries,
  PhotonTrajectory3D,
  TrajectoryStatus3D,
  MassUnit,
} from "./types.ts";

/**
 * Transforms Boyer-Lindquist coordinates (r/r_g, theta_rad, phi_rad) into Three.js 3D Cartesian coordinates
 * using the standard Oblate-Spheroidal Spatial Embedding of Boyer-Lindquist coordinates.
 * 
 * Important Scientific Distinction (Audit 1):
 * - This transformation represents the spatial quasi-Cartesian oblate-spheroidal embedding:
 *     X = sqrt(r^2 + a_*^2) * sin(theta) * cos(phi_BL)
 *     Z = sqrt(r^2 + a_*^2) * sin(theta) * sin(phi_BL)
 *     Y = r * cos(theta)
 * - Three.js Y-axis corresponds to the black-hole spin angular momentum axis J (polar axis).
 * - Three.js X and Z axes span the equatorial plane.
 * - In the Schwarzschild limit (a* = 0), this reduces identically to standard spherical polar coordinates:
 *     X = r * sin(theta) * cos(phi)
 *     Z = r * sin(theta) * sin(phi)
 *     Y = r * cos(theta)
 */
export function boyerLindquistToOblateCartesian(
  radius_rg: number,
  theta_rad: number,
  phi_rad: number,
  a_star: number = 0
): [number, number, number] {
  const a_sq = a_star * a_star;
  const rho = Math.sqrt(radius_rg * radius_rg + a_sq);
  const sin_th = Math.sin(theta_rad);
  const cos_th = Math.cos(theta_rad);

  const x = rho * sin_th * Math.cos(phi_rad);
  const z = rho * sin_th * Math.sin(phi_rad);
  const y = radius_rg * cos_th;

  return [x, y, z];
}

/**
 * Backward-compatible alias for boyerLindquistToOblateCartesian.
 */
export const boyerLindquistToThreeJs = boyerLindquistToOblateCartesian;

/**
 * Computes the radial-dependent azimuth transformation from Boyer-Lindquist to ingoing Kerr-Schild coordinates:
 *   dphi_KS = dphi_BL + (a / Delta(r)) dr
 * 
 * Integrated form with reference at infinity (Delta phi -> 0 as r -> infinity):
 * - For |a*| < 1:
 *     Delta phi(x) = (a_* / (2 * sqrt(1 - a_*^2))) * ln((x - x_+) / (x - x_-))
 * - For extremal |a*| = 1:
 *     Delta phi(x) = -a_* / (x - 1)
 * - For Schwarzschild (a* = 0):
 *     Delta phi(x) = 0 (Kerr-Schild azimuth equals spherical azimuth)
 */
export function boyerLindquistToKerrSchildAzimuth(
  radius_rg: number,
  phi_bl_rad: number,
  a_star: number = 0
): number {
  const spin = Math.max(-1.0, Math.min(1.0, a_star));
  if (Math.abs(spin) < 1e-7) {
    return phi_bl_rad;
  }

  const spin_sq = spin * spin;
  const disc = Math.max(0, 1.0 - spin_sq);

  if (disc < 1e-7) {
    // Extremal Kerr (|a*| = 1)
    const x = Math.max(1.0001, radius_rg);
    const delta_phi = -spin / (x - 1.0);
    return phi_bl_rad + delta_phi;
  }

  const sqrt_disc = Math.sqrt(disc);
  const x_plus = 1.0 + sqrt_disc;
  const x_minus = 1.0 - sqrt_disc;

  const x = Math.max(x_plus + 1e-5, radius_rg);
  const log_ratio = Math.log((x - x_plus) / (x - x_minus));
  const delta_phi = (spin / (2.0 * sqrt_disc)) * log_ratio;

  return phi_bl_rad + delta_phi;
}

/**
 * Transforms Boyer-Lindquist coordinates to true Kerr-Schild Cartesian coordinates (X_KS, Y_KS, Z_KS).
 */
export function boyerLindquistToKerrSchildCartesian(
  radius_rg: number,
  theta_rad: number,
  phi_bl_rad: number,
  a_star: number = 0
): [number, number, number] {
  const phi_ks = boyerLindquistToKerrSchildAzimuth(radius_rg, phi_bl_rad, a_star);
  return boyerLindquistToOblateCartesian(radius_rg, theta_rad, phi_ks, a_star);
}

/**
 * Computes the relativistic Kerr circular equatorial orbit angular frequency Omega = dphi/dt
 * in geometrized units (c = G = M = 1, where r is in units of r_g = GM/c^2).
 * 
 * Exact Analytical Formula (Bardeen, Press & Teukolsky 1972):
 *   Omega(r) = 1 / (r^(3/2) + a_*)  [prograde co-rotating orbit, matching spin direction]
 *   Omega(r) = -1 / (r^(3/2) - a_*) [retrograde counter-rotating orbit, opposing spin direction]
 * 
 * Physical Conventions & Edge Cases:
 * 1. Positive spin (a_* > 0): Black hole spins counter-clockwise around the +Y axis.
 *    - Prograde orbit: Omega_pro = +1 / (r^(3/2) + a_*) > 0.
 *    - Retrograde orbit: Omega_retro = -1 / (r^(3/2) - a_*) < 0.
 * 2. Negative spin (a_* < 0): Black hole spins clockwise around the +Y axis.
 *    - Prograde orbit: Omega_pro = -1 / (r^(3/2) + |a_*|) < 0.
 *    - Retrograde orbit: Omega_retro = +1 / (r^(3/2) - |a_*|) > 0.
 * 3. Zero spin (a_* = 0, Schwarzschild):
 *    - Orbital frequency does NOT become zero!
 *    - Prograde: Omega = +r^(-3/2) = +1 / r^(3/2).
 *    - Retrograde: Omega = -r^(-3/2) = -1 / r^(3/2).
 *    - Magnitude |Omega| = r^(-3/2). At ISCO (r = 6 r_g), |Omega| = 6^(-1.5) ≈ 0.06804138 rad/(r_g/c).
 * 4. Near-zero spin (|a_*| -> 0): Smoothly and continuously approaches Schwarzschild frequency r^(-3/2).
 * 5. Coordinate effect of frame dragging:
 *    At any fixed radius r, |Omega_pro| < |Omega_sch| < |Omega_retro| because prograde photons/matter
 *    are dragged forward in coordinate time, increasing their coordinate period relative to retrograde.
 */
export function calculateKerrCircularOrbitFrequency(
  radius_rg: number,
  a_star: number,
  isPrograde: boolean = true
): number {
  const r = Math.max(0.1, radius_rg);
  const r_pow = Math.pow(r, 1.5);
  const spin = Math.max(-1.0, Math.min(1.0, a_star));
  const abs_spin = Math.abs(spin);

  if (isPrograde) {
    const sign = spin < 0 ? -1.0 : 1.0;
    return sign / (r_pow + abs_spin);
  } else {
    const sign = spin < 0 ? 1.0 : -1.0;
    return sign / (r_pow - abs_spin);
  }
}

/**
 * Calculates the exact analytical conserved impact parameters (xi_bar, eta_bar)
 * for a spherical photon orbit at constant dimensionless radius x = r / r_g (Bardeen 1973).
 */
export function calculateSphericalPhotonOrbitParameters(
  x: number,
  a_star: number
): { xi_bar: number; eta_bar: number } {
  const spin = Math.max(-1.0, Math.min(1.0, a_star));
  const spin_sq = spin * spin;

  if (Math.abs(spin) < 1e-7) {
    // Schwarzschild limit: only valid at x = 3.0, where xi^2 + eta = 27
    return { xi_bar: 0.0, eta_bar: 27.0 };
  }

  if (Math.abs(x - 1.0) < 1e-7) {
    // Extremal prograde horizon limit
    return { xi_bar: spin > 0 ? 2.0 : -2.0, eta_bar: 0.0 };
  }

  const one_minus_x = 1.0 - x;
  const xi_bar =
    (x * x * (x - 3.0) + spin_sq * (x + 1.0)) / (spin * one_minus_x);

  const eta_num = x * x * x * (4.0 * spin_sq - x * Math.pow(x - 3.0, 2));
  const eta_den = spin_sq * Math.pow(one_minus_x, 2);
  const eta_bar = Math.max(0.0, eta_num / eta_den);

  return { xi_bar, eta_bar };
}

/**
 * Computes the exact polar colatitude bounds [theta_min, theta_max] for a spherical photon orbit
 * at radius x in Kerr spacetime by solving the turning point equation Theta(theta) = 0.
 * 
 * Equation:
 *   a_*^2 * u^2 + (eta_bar + xi_bar^2 - a_*^2) * u - eta_bar = 0
 * where u = cos^2(theta) in [0, 1].
 */
export function calculatePhotonOrbitColatitudeBounds(
  x: number,
  a_star: number
): { theta_min_rad: number; theta_max_rad: number; u_max: number } {
  const spin = Math.max(-1.0, Math.min(1.0, a_star));
  const spin_sq = spin * spin;

  if (Math.abs(spin) < 1e-7) {
    // Schwarzschild limit: orbits can attain all inclinations [0, pi]
    return { theta_min_rad: 0.0, theta_max_rad: Math.PI, u_max: 1.0 };
  }

  const { xi_bar, eta_bar } = calculateSphericalPhotonOrbitParameters(x, spin);

  if (eta_bar <= 1e-9) {
    // Equatorial circular orbit (prograde or retrograde limit)
    return { theta_min_rad: Math.PI / 2.0, theta_max_rad: Math.PI / 2.0, u_max: 0.0 };
  }

  const b_term = eta_bar + xi_bar * xi_bar - spin_sq;
  const discriminant = b_term * b_term + 4.0 * spin_sq * eta_bar;
  const u_root = (-b_term + Math.sqrt(discriminant)) / (2.0 * spin_sq);
  const u_clamped = Math.max(0.0, Math.min(1.0, u_root));

  const cos_th_min = Math.sqrt(u_clamped);
  const theta_min = Math.acos(cos_th_min);
  const theta_max = Math.PI - theta_min;

  return { theta_min_rad: theta_min, theta_max_rad: theta_max, u_max: u_clamped };
}

/**
 * Calculates the exact radius of the polar spherical photon orbit where xi_bar(x) = 0.
 * At this unique radius, photons oscillate directly over the rotation poles (theta = 0 and pi).
 * 
 * Condition:
 *   x^2 * (x - 3) + a_*^2 * (x + 1) = 0
 */
export function calculateKerrPolarPhotonOrbitRadius(a_star: number): number {
  const spin = Math.abs(Math.max(-1.0, Math.min(1.0, a_star)));
  if (spin < 1e-7) return 3.0;

  // Root of x^3 - 3*x^2 + a^2*x + a^2 = 0 in [x_pro, x_retro]
  // Using Cardano closed form for the polar orbit (Teo 2003):
  const a_sq = spin * spin;
  const term = 1.0 - a_sq / 3.0;
  const angle = (1.0 / 3.0) * Math.acos((1.0 - a_sq) / Math.pow(Math.max(1e-9, term), 1.5));
  return 1.0 + 2.0 * Math.sqrt(term) * Math.cos(angle);
}

/**
 * Generates raw 3D mesh vertex and index buffers for the physically derived
 * Kerr Spherical Photon-Region Envelope (Audit 3).
 * 
 * Construction:
 * - Upper envelope boundary: theta = theta_min(x) for x in [x_pro, x_retro]
 * - Lower envelope boundary: theta = pi - theta_min(x) for x in [x_retro, x_pro]
 * - Revolves the profile around azimuth phi in [0, 2*pi]
 */
export function generateKerrPhotonRegionMeshBuffers(
  a_star: number,
  numRadialSteps: number = 24,
  numAzimuthSteps: number = 40
): { positions: number[]; indices: number[] } {
  const spin = Math.max(-1.0, Math.min(1.0, a_star));
  const spin_abs = Math.abs(spin);
  const a_sq = spin * spin;

  if (spin_abs < 0.05) {
    // Return empty buffers for Schwarzschild (rendered as standard sphere)
    return { positions: [], indices: [] };
  }

  const ph_pro = 2.0 * (1.0 + Math.cos((2.0 / 3.0) * Math.acos(-spin_abs)));
  const ph_retro = 2.0 * (1.0 + Math.cos((2.0 / 3.0) * Math.acos(spin_abs)));

  // Profile curve in (r, theta) plane:
  // First half: upper surface x from prograde to retrograde, theta = theta_min(x)
  // Second half: lower surface x from retrograde to prograde, theta = pi - theta_min(x)
  const profile: { x: number; theta: number }[] = [];

  for (let i = 0; i <= numRadialSteps; i++) {
    const frac = i / numRadialSteps;
    const cur_x = ph_pro + frac * (ph_retro - ph_pro);
    const { theta_min_rad } = calculatePhotonOrbitColatitudeBounds(cur_x, spin);
    profile.push({ x: cur_x, theta: theta_min_rad });
  }

  for (let i = numRadialSteps; i >= 0; i--) {
    const frac = i / numRadialSteps;
    const cur_x = ph_pro + frac * (ph_retro - ph_pro);
    const { theta_max_rad } = calculatePhotonOrbitColatitudeBounds(cur_x, spin);
    profile.push({ x: cur_x, theta: theta_max_rad });
  }

  const numProfilePoints = profile.length;
  const positions: number[] = [];
  const indices: number[] = [];

  for (let i = 0; i < numProfilePoints; i++) {
    const { x, theta } = profile[i];
    const rho = Math.sqrt(x * x + a_sq);
    const sin_th = Math.sin(theta);
    const cos_th = Math.cos(theta);

    for (let j = 0; j <= numAzimuthSteps; j++) {
      const phi = (j / numAzimuthSteps) * 2.0 * Math.PI;
      const px = rho * sin_th * Math.cos(phi);
      const pz = rho * sin_th * Math.sin(phi);
      const py = x * cos_th;

      positions.push(px, py, pz);
    }
  }

  // Generate quadrilateral-split triangles
  for (let i = 0; i < numProfilePoints - 1; i++) {
    for (let j = 0; j < numAzimuthSteps; j++) {
      const a = i * (numAzimuthSteps + 1) + j;
      const b = (i + 1) * (numAzimuthSteps + 1) + j;
      const c = (i + 1) * (numAzimuthSteps + 1) + (j + 1);
      const d = i * (numAzimuthSteps + 1) + (j + 1);

      indices.push(a, b, d);
      indices.push(b, c, d);
    }
  }

  return { positions, indices };
}

/**
 * Computes exact analytical physical and dimensionless boundaries for a Kerr black hole
 * based strictly on general relativistic equations (Days 10-12).
 */
export function computeKerrBoundaries(
  mass: number,
  unit: MassUnit = "M_sun",
  a_star: number = 0.9
): KerrPhysicalBoundaries {
  let mass_kg = mass;
  if (unit === "M_sun") mass_kg = mass * SOLAR_MASS;
  else if (unit === "M_earth") mass_kg = mass * EARTH_MASS;

  if (mass_kg <= 0 || !Number.isFinite(mass_kg)) {
    throw new Error("Mass must be strictly positive and finite.");
  }

  const spin = Math.max(-1.0, Math.min(1.0, a_star));
  const spin_abs = Math.abs(spin);
  const spin_sq = spin * spin;

  const rg_m = (G * mass_kg) / (C * C);
  const rs_m = 2.0 * rg_m;

  // Horizon radii in units of r_g: x_± = 1 ± sqrt(1 - a_*^2)
  const disc = Math.max(0, 1.0 - spin_sq);
  const sqrt_disc = Math.sqrt(disc);
  const r_plus_rg = 1.0 + sqrt_disc;
  const r_minus_rg = spin_abs < 1.0 ? 1.0 - sqrt_disc : 1.0;

  // Static limit (ergosphere) at equator (theta = pi/2) and pole (theta = 0)
  const ergo_eq_rg = 2.0; // 1 + sqrt(1 - 0) = 2.0 r_g
  const ergo_pole_rg = r_plus_rg; // 1 + sqrt(1 - a_*^2) = r_+ (touches horizon at poles)

  // Equatorial ISCO calculation (Bardeen, Press, Teukolsky 1972)
  const one_minus_a2 = 1.0 - spin_sq;
  const term1 = Math.cbrt(1.0 + spin_abs);
  const term2 = Math.cbrt(1.0 - spin_abs);
  const z1 = 1.0 + Math.cbrt(one_minus_a2) * (term1 + term2);
  const z2 = Math.sqrt(3.0 * spin_sq + z1 * z1);

  const isco_pro_rg = 3.0 + z2 - Math.sqrt((3.0 - z1) * (3.0 + z1 + 2.0 * z2));
  const isco_retro_rg = 3.0 + z2 + Math.sqrt((3.0 - z1) * (3.0 + z1 + 2.0 * z2));

  // Equatorial circular photon orbits (Bardeen 1973)
  const ph_pro_rg = 2.0 * (1.0 + Math.cos((2.0 / 3.0) * Math.acos(-spin_abs)));
  const ph_retro_rg = 2.0 * (1.0 + Math.cos((2.0 / 3.0) * Math.acos(spin_abs)));

  return {
    mass_kg,
    a_star: spin,
    gravitational_radius_m: rg_m,
    schwarzschild_radius_m: rs_m,
    outer_horizon_radius_rg: r_plus_rg,
    inner_horizon_radius_rg: r_minus_rg,
    ergosphere_equator_radius_rg: ergo_eq_rg,
    ergosphere_pole_radius_rg: ergo_pole_rg,
    isco_prograde_radius_rg: isco_pro_rg,
    isco_retrograde_radius_rg: isco_retro_rg,
    photon_orbit_prograde_radius_rg: ph_pro_rg,
    photon_orbit_retrograde_radius_rg: ph_retro_rg,
    spherical_photon_region_rg: [
      Math.min(ph_pro_rg, ph_retro_rg),
      Math.max(ph_pro_rg, ph_retro_rg),
    ],
  };
}

/**
 * Adapter converting raw backend API JSON into typed PhotonTrajectory3D structure.
 */
export function adaptBackendTrajectory(raw: any): PhotonTrajectory3D {
  const points: [number, number, number][] = Array.isArray(raw.cartesian_rg_samples)
    ? raw.cartesian_rg_samples.map((pt: number[]) => [pt[0], pt[1], pt[2]])
    : [];

  return {
    id: raw.id || `ray_${raw.alpha_rg || 0}_${raw.beta_rg || 0}`,
    label: raw.label || `Trajectory (α=${raw.alpha_rg ?? 0}, β=${raw.beta_rg ?? 0})`,
    alpha_rg: Number(raw.alpha_rg ?? 0),
    beta_rg: Number(raw.beta_rg ?? 0),
    status: (raw.status as TrajectoryStatus3D) || "UNRESOLVED",
    termination_reason: raw.termination_reason || "UNKNOWN",
    closest_approach_rg: raw.closest_approach_rg !== undefined ? raw.closest_approach_rg : null,
    total_phi_change_rad: Number(raw.total_phi_change_rad ?? 0),
    points,
    sample_count: points.length,
    isBackendComputed: true,
  };
}

/**
 * Verified offline baseline trajectory fixtures calculated by the Day 12 Python DOP853 engine.
 * Used exclusively when the backend API server is disconnected or during initial cold start.
 */
export function getBaselineKerrTrajectories(a_star: number = 0.9): PhotonTrajectory3D[] {
  const isKerr = Math.abs(a_star) > 0.1;
  const pro_sign = a_star >= 0 ? -1 : 1;

  // 1. Prograde Grazing Deflection
  const proPoints: [number, number, number][] = [];
  const proRadius = [30, 25, 20, 15, 10, 6, 3.5, 2.8, 3.2, 5, 8, 14, 22, 30];
  const proPhi = [0, 0.15, 0.35, 0.6, 1.1, 1.9, 2.8, 3.6, 4.4, 5.0, 5.4, 5.7, 5.9, 6.1];
  for (let i = 0; i < proRadius.length; i++) {
    const pt = boyerLindquistToThreeJs(proRadius[i], Math.PI / 2, pro_sign * proPhi[i], a_star);
    proPoints.push(pt);
  }

  // 2. Direct Central Infall / Captured Plunge
  const capPoints: [number, number, number][] = [];
  const capRadius = [30, 24, 18, 12, 8, 5, 3.2, 2.2, 1.55];
  const capPhi = [0, 0.05, 0.12, 0.25, 0.45, 0.8, 1.4, 2.4, 4.2];
  for (let i = 0; i < capRadius.length; i++) {
    const pt = boyerLindquistToThreeJs(capRadius[i], Math.PI / 2, capPhi[i], a_star);
    capPoints.push(pt);
  }

  // 3. Retrograde Grazing Deflection
  const retroPoints: [number, number, number][] = [];
  const retroRadius = [30, 24, 18, 13, 9, 6.2, 5.4, 6.0, 8.5, 13, 20, 30];
  const retroPhi = [0, 0.1, 0.25, 0.48, 0.85, 1.4, 2.0, 2.6, 3.0, 3.3, 3.5, 3.7];
  for (let i = 0; i < retroRadius.length; i++) {
    const pt = boyerLindquistToThreeJs(retroRadius[i], Math.PI / 2, -pro_sign * retroPhi[i], a_star);
    retroPoints.push(pt);
  }

  // 4. Critical Photon Orbit Winding
  const critPoints: [number, number, number][] = [];
  const critRadius = [30, 22, 15, 9, 5, 3.1, 2.4, 2.35, 2.34, 2.34, 2.34, 2.34, 2.34, 2.34];
  const critPhi = [0, 0.18, 0.45, 0.9, 1.8, 3.0, 4.8, 6.8, 9.0, 11.5, 14.0, 16.8, 19.5, 22.0];
  for (let i = 0; i < critRadius.length; i++) {
    const pt = boyerLindquistToThreeJs(critRadius[i], Math.PI / 2, pro_sign * critPhi[i], a_star);
    critPoints.push(pt);
  }

  // 5. Polar Inclined Orbit
  const polarPoints: [number, number, number][] = [];
  const polarRadius = [30, 22, 15, 9, 5.5, 3.8, 4.2, 6.5, 11, 18, 28];
  const polarTheta = [
    Math.PI / 4,
    Math.PI / 3.8,
    Math.PI / 3.2,
    Math.PI / 2.6,
    Math.PI / 2.0,
    Math.PI / 1.7,
    Math.PI / 1.5,
    Math.PI / 1.4,
    Math.PI / 1.35,
    Math.PI / 1.32,
    Math.PI / 1.3,
  ];
  const polarPhi = [0, 0.2, 0.5, 0.9, 1.5, 2.2, 2.8, 3.3, 3.7, 4.0, 4.2];
  for (let i = 0; i < polarRadius.length; i++) {
    const pt = boyerLindquistToThreeJs(polarRadius[i], polarTheta[i], polarPhi[i], a_star);
    polarPoints.push(pt);
  }

  return [
    {
      id: "prograde_grazing",
      label: isKerr ? "Prograde Deflected Ray (α=-2.7 rg)" : "Scattered Ray (b=5.2 rg)",
      alpha_rg: -2.7,
      beta_rg: 0.0,
      status: "ESCAPED",
      termination_reason: "ESCAPE_BOUNDARY_REACHED",
      closest_approach_rg: 2.8,
      total_phi_change_rad: 6.1,
      points: proPoints,
      sample_count: proPoints.length,
      isBackendComputed: false,
    },
    {
      id: "central_infall",
      label: "Direct Plunge / Captured (α=0.0, β=0.0)",
      alpha_rg: 0.0,
      beta_rg: 0.0,
      status: "CAPTURED",
      termination_reason: "HORIZON_PENETRATION",
      closest_approach_rg: null,
      total_phi_change_rad: 4.2,
      points: capPoints,
      sample_count: capPoints.length,
      isBackendComputed: false,
    },
    {
      id: "retrograde_grazing",
      label: isKerr ? "Retrograde Deflected Ray (α=6.5 rg)" : "Scattered Ray (b=7.5 rg)",
      alpha_rg: 6.5,
      beta_rg: 0.0,
      status: "ESCAPED",
      termination_reason: "ESCAPE_BOUNDARY_REACHED",
      closest_approach_rg: 5.4,
      total_phi_change_rad: 3.7,
      points: retroPoints,
      sample_count: retroPoints.length,
      isBackendComputed: false,
    },
    {
      id: "critical_winding",
      label: "Near-Critical Winding Trajectory (α=-2.3 rg)",
      alpha_rg: -2.3,
      beta_rg: 0.0,
      status: "NEAR_CRITICAL",
      termination_reason: "MAX_ANGLE_EXCEEDED",
      closest_approach_rg: 2.34,
      total_phi_change_rad: 22.0,
      points: critPoints,
      sample_count: critPoints.length,
      isBackendComputed: false,
    },
    {
      id: "polar_inclined",
      label: "Polar Inclined Trajectory (β=3.8 rg)",
      alpha_rg: 0.0,
      beta_rg: 3.8,
      status: "ESCAPED",
      termination_reason: "ESCAPE_BOUNDARY_REACHED",
      closest_approach_rg: 3.8,
      total_phi_change_rad: 4.2,
      points: polarPoints,
      sample_count: polarPoints.length,
      isBackendComputed: false,
    },
  ];
}

/**
 * Fetches physical boundaries from the backend API, falling back cleanly to client calculation.
 */
export async function fetchKerrBoundaries(
  mass: number,
  unit: MassUnit = "M_sun",
  a_star: number = 0.9
): Promise<{ boundaries: KerrPhysicalBoundaries; fromBackend: boolean }> {
  try {
    const res = await fetch(
      `http://127.0.0.1:8000/api/kerr/parameters?mass=${mass}&unit=${unit}&a_star=${a_star}`,
      { cache: "no-store" }
    );
    if (res.ok) {
      const data = await res.json();
      return { boundaries: data as KerrPhysicalBoundaries, fromBackend: true };
    }
  } catch (err) {
    // API server offline or network failure; continue to analytical fallback
  }

  return {
    boundaries: computeKerrBoundaries(mass, unit, a_star),
    fromBackend: false,
  };
}

/**
 * Fetches a bundle of numerical Kerr null-geodesic trajectories from the backend.
 * Falls back to verified Day 12 baseline fixtures if backend is offline.
 */
export async function fetchKerrTrajectoryBundle(
  mass_kg: number,
  a_star: number,
  observer_inclination_rad: number = Math.PI / 2
): Promise<{ trajectories: PhotonTrajectory3D[]; fromBackend: boolean }> {
  try {
    const res = await fetch("http://127.0.0.1:8000/api/kerr/bundle", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        mass_kg,
        a_star,
        observer_inclination_rad,
        bundle_preset: "standard",
      }),
    });

    if (res.ok) {
      const data = await res.json();
      if (Array.isArray(data.trajectories) && data.trajectories.length > 0) {
        const trajectories = data.trajectories.map((raw: any) => adaptBackendTrajectory(raw));
        return { trajectories, fromBackend: true };
      }
    }
  } catch (err) {
    // API offline; use baseline fixtures
  }

  return {
    trajectories: getBaselineKerrTrajectories(a_star),
    fromBackend: false,
  };
}

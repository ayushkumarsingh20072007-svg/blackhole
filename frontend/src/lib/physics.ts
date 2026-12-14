/**
 * EVENT HORIZON — Scientific Physics Library (Client & Shared)
 * Exact SI Constants and General Relativistic Calculations
 * Directly mirroring backend/physics_engine modules (Days 1–6).
 */

export const G = 6.67430e-11;          // Gravitational Constant [m^3 kg^-1 s^-2]
export const C = 299792458.0;          // Speed of Light [m s^-1]
export const SOLAR_MASS = 1.98847e30;  // Solar Mass M_sun [kg]
export const EARTH_MASS = 5.9722e24;   // Earth Mass M_earth [kg]

/**
 * Verified canonical 10-Solar-Mass Schwarzschild benchmarks (Days 1-6 audit).
 * Exact double-precision values computed from established SI constants.
 */
export const BENCHMARK_10_SOLAR = {
  mass_solar: 10.0,
  mass_kg: 1.98847e31,
  schwarzschild_radius_m: 29533.393820668785,
  schwarzschild_radius_km: 29.533393820668785,
  photon_sphere_radius_m: 44300.090731003176,
  photon_sphere_radius_km: 44.300090731003176,
  critical_impact_parameter_m: 76730.00792600859,
  critical_impact_parameter_km: 76.73000792600859,
  u_max_m2: 4.0 / (27.0 * Math.pow(29533.393820668785, 2)), // 1 / b_crit^2
  weak_field_leading_order_deflection_rad: 0.00200000,        // b = 1000 r_s
  weak_field_asymptotic_deflection_rad: 0.00200295,           // 2nd-order GR at b = 1000 r_s
} as const;

export interface BlackHoleData {
  input_mass: number;
  input_unit: "M_sun" | "M_earth" | "kg";
  mass_kg: number;
  schwarzschild_radius_m: number;
  schwarzschild_radius_km: number;
  photon_sphere_radius_km: number;
  event_horizon_diameter_km: number;
  critical_impact_parameter_km: number;
}

export interface MetricComponents {
  g_tt: number;          // m^2 s^-2
  g_rr: number;          // dimensionless
  g_theta_theta: number; // m^2 rad^-2
  g_phi_phi: number;     // m^2 rad^-2
  is_exterior: boolean;
}

export function calculateSchwarzschildRadius(mass_kg: number): number {
  if (mass_kg <= 0 || !Number.isFinite(mass_kg)) {
    throw new Error("Mass must be strictly positive and finite.");
  }
  return (2.0 * G * mass_kg) / (C * C);
}

export function calculatePhotonSphereRadius(mass_kg: number): number {
  return 1.5 * calculateSchwarzschildRadius(mass_kg);
}

export function calculateCriticalImpactParameter(mass_kg: number): number {
  const rs = calculateSchwarzschildRadius(mass_kg);
  return (3.0 * Math.sqrt(3.0) / 2.0) * rs;
}

export function calculateEffectivePotential(mass_kg: number, r_m: number): number {
  const rs = calculateSchwarzschildRadius(mass_kg);
  if (r_m <= rs) {
    throw new Error("Effective potential defined strictly in exterior domain r > r_s.");
  }
  return (1.0 - rs / r_m) / (r_m * r_m);
}

export function calculateTimeDilationFactor(mass_kg: number, radius_m: number): number {
  const rs = calculateSchwarzschildRadius(mass_kg);
  if (radius_m <= rs) {
    throw new Error("Stationary observer radius must be strictly greater than Schwarzschild radius.");
  }
  return Math.sqrt(1.0 - (rs / radius_m));
}

export function calculateMetricComponents(mass_kg: number, r_m: number, theta_rad: number): MetricComponents {
  const rs = calculateSchwarzschildRadius(mass_kg);
  if (r_m <= rs) {
    return {
      g_tt: 0,
      g_rr: Infinity,
      g_theta_theta: r_m * r_m,
      g_phi_phi: r_m * r_m * Math.pow(Math.sin(theta_rad), 2),
      is_exterior: false,
    };
  }
  const factor = 1.0 - rs / r_m;
  return {
    g_tt: -factor * C * C,
    g_rr: 1.0 / factor,
    g_theta_theta: r_m * r_m,
    g_phi_phi: r_m * r_m * Math.pow(Math.sin(theta_rad), 2),
    is_exterior: true,
  };
}

export function computeProperties(mass: number, unit: "M_sun" | "M_earth" | "kg"): BlackHoleData {
  let mass_kg = mass;
  if (unit === "M_sun") mass_kg = mass * SOLAR_MASS;
  else if (unit === "M_earth") mass_kg = mass * EARTH_MASS;

  const rs_m = calculateSchwarzschildRadius(mass_kg);
  const rs_km = rs_m / 1000.0;
  const r_ph_km = (1.5 * rs_m) / 1000.0;
  const diam_km = (2.0 * rs_m) / 1000.0;
  const b_crit_km = calculateCriticalImpactParameter(mass_kg) / 1000.0;

  return {
    input_mass: mass,
    input_unit: unit,
    mass_kg,
    schwarzschild_radius_m: rs_m,
    schwarzschild_radius_km: rs_km,
    photon_sphere_radius_km: r_ph_km,
    event_horizon_diameter_km: diam_km,
    critical_impact_parameter_km: b_crit_km,
  };
}

/**
 * Solves the Binet orbit equation: d^2u/dphi^2 + u = 1.5 * r_s * u^2
 * using 4th-order Runge-Kutta for high-speed client-side interactive rendering.
 */
/**
 * Trajectory outcome classification matching Day 6 scientific audit semantics.
 * - SCATTERED: Deflected back to escape boundary r >= R_0.
 * - CAPTURED: Surmounted potential barrier and crossed horizon buffer (r <= 1.01 r_s).
 * - NEAR_CRITICAL_CANDIDATE: Exceeded angular budget near photon sphere (r_min ≈ 1.5 r_s, |b - b_c|/b_c <= 5%, φ >= 2π).
 * - UNRESOLVED: Truncated or insufficient evidence.
 */
export type TrajectoryOutcome = "SCATTERED" | "CAPTURED" | "NEAR_CRITICAL_CANDIDATE" | "UNRESOLVED";

export type TrajectoryTerminationReason = "ESCAPED_TO_INFINITY" | "HORIZON_APPROACH" | "MAX_ANGLE_EXCEEDED";

export interface TrajectoryPoint {
  phi: number;
  u: number;
  r: number;
  x: number;
  y: number;
}

export interface TrajectorySimulationResult {
  points: TrajectoryPoint[];
  outcome: TrajectoryOutcome;
  terminationReason: TrajectoryTerminationReason;
  closestApproach_rs: number;
  totalDeflection_deg: number;
  totalDeflection_rad: number;
}

/**
 * Solves the second-order Binet orbit equation: d^2u/dphi^2 + u = 1.5 * r_s * u^2
 * using 4th-order Runge-Kutta with linear boundary root-crossing interpolation.
 */
export function simulatePhotonBinet(
  mass_kg: number,
  impactParam_rs: number, // b / r_s
  releaseRadius_rs: number = 25.0, // R_0 / r_s
  maxPhiRad: number = 6.0 * Math.PI,
  steps: number = 1000,
  horizonBuffer: number = 0.01 // 1% buffer matching Python backend r_stop = 1.01 r_s
): TrajectorySimulationResult {
  const rs = calculateSchwarzschildRadius(mass_kg);
  const b = impactParam_rs * rs;
  const R0 = releaseRadius_rs * rs;
  const u0 = 1.0 / R0;

  // Exact energy equation initial condition: (du/dphi)^2 + u^2 - rs * u^3 = 1/b^2
  const v0_sq = (1.0 / (b * b)) - (u0 * u0) + (rs * Math.pow(u0, 3));
  if (v0_sq < 0) {
    throw new Error("Invalid initial condition: turning point outside release radius.");
  }
  const v0 = Math.sqrt(v0_sq); // Inward propagation (u increasing)

  // Asymptotic / finite flat-space subtended chord angle
  const flatSubtended = Math.PI - 2.0 * Math.asin(Math.min(1.0, b / R0));

  // In weak field (b >> r_s), the entire trajectory finishes near flatSubtended.
  // Constrain integration span to allocate steps densely across the trajectory:
  let activeMaxPhi = maxPhiRad;
  if (impactParam_rs >= 100.0) {
    activeMaxPhi = Math.min(maxPhiRad, flatSubtended + 0.05);
  }

  const dphi = activeMaxPhi / steps;
  let phi = 0;
  let u = u0;
  let v = v0;

  let min_r = R0;
  const horizon_u = 1.0 / ((1.0 + horizonBuffer) * rs);

  const points: TrajectoryPoint[] = [];
  points.push({
    phi: 0,
    u: u0,
    r: releaseRadius_rs,
    x: releaseRadius_rs,
    y: 0,
  });

  const f = (_u: number) => -_u + 1.5 * rs * _u * _u;

  let outcome: TrajectoryOutcome = "UNRESOLVED";
  let terminationReason: TrajectoryTerminationReason = "MAX_ANGLE_EXCEEDED";
  let totalDeflectionRad = 0;

  for (let i = 0; i < steps; i++) {
    const u_old = u;
    const v_old = v;
    const phi_old = phi;

    // Classical 4th-order Runge-Kutta
    const k1_u = v;
    const k1_v = f(u);

    const k2_u = v + 0.5 * dphi * k1_v;
    const k2_v = f(u + 0.5 * dphi * k1_u);

    const k3_u = v + 0.5 * dphi * k2_v;
    const k3_v = f(u + 0.5 * dphi * k2_u);

    const k4_u = v + dphi * k3_v;
    const k4_v = f(u + dphi * k3_u);

    u += (dphi / 6.0) * (k1_u + 2.0 * k2_u + 2.0 * k3_u + k4_u);
    v += (dphi / 6.0) * (k1_v + 2.0 * k2_v + 2.0 * k3_v + k4_v);
    phi += dphi;

    // Periapsis detection: root interpolation where radial velocity v = 0
    if (v_old > 0 && v <= 0) {
      const frac_v = v_old / (v_old - v);
      const u_peak = u_old + frac_v * (u - u_old);
      const r_peak = 1.0 / u_peak;
      if (r_peak < min_r) min_r = r_peak;
    } else {
      const current_r = 1.0 / u;
      if (current_r < min_r) min_r = current_r;
    }

    // Capture condition: crossing the safe horizon buffer boundary (u >= horizon_u)
    if (u >= horizon_u) {
      outcome = "CAPTURED";
      terminationReason = "HORIZON_APPROACH";
      const frac = (horizon_u - u_old) / (u - u_old);
      const phi_cross = phi_old + frac * dphi;
      min_r = (1.0 + horizonBuffer) * rs;
      points.push({
        phi: phi_cross,
        u: horizon_u,
        r: 1.0 + horizonBuffer,
        x: (1.0 + horizonBuffer) * Math.cos(phi_cross),
        y: (1.0 + horizonBuffer) * Math.sin(phi_cross),
      });
      break;
    }

    // Escape condition: outward propagation (v < 0) crossing back past starting radius (u <= u0)
    if (v < 0 && u <= u0) {
      outcome = "SCATTERED";
      terminationReason = "ESCAPED_TO_INFINITY";
      const frac = (u0 - u_old) / (u - u_old);
      const phi_cross = phi_old + frac * dphi;
      points.push({
        phi: phi_cross,
        u: u0,
        r: releaseRadius_rs,
        x: releaseRadius_rs * Math.cos(phi_cross),
        y: releaseRadius_rs * Math.sin(phi_cross),
      });
      totalDeflectionRad = Math.max(0, phi_cross - flatSubtended);
      break;
    }

    if (u <= 0) break; // Divergent escape

    points.push({
      phi,
      u,
      r: (1.0 / u) / rs,
      x: ((1.0 / u) / rs) * Math.cos(phi),
      y: ((1.0 / u) / rs) * Math.sin(phi),
    });
  }

  // Evaluate near-critical candidate heuristics if angle limit was reached
  if (outcome === "UNRESOLVED") {
    const b_crit = (3.0 * Math.sqrt(3.0) / 2.0) * rs;
    const b_rel_diff = Math.abs(b - b_crit) / b_crit;
    const r_closest_rs = min_r / rs;
    const r_rel_diff = Math.abs(r_closest_rs - 1.5) / 1.5;

    // Day 6 heuristics: within 5% of b_crit, within 10% of photon sphere, wound >= 2pi
    if (b_rel_diff <= 0.05 && r_rel_diff <= 0.10 && phi >= 2.0 * Math.PI) {
      outcome = "NEAR_CRITICAL_CANDIDATE";
    }
  }

  return {
    points,
    outcome,
    terminationReason,
    closestApproach_rs: min_r / rs,
    totalDeflection_deg: (totalDeflectionRad * 180.0) / Math.PI,
    totalDeflection_rad: totalDeflectionRad,
  };
}

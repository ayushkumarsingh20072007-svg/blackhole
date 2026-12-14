/**
 * Automated Frontend Scientific Benchmark Tests
 * Validating frontend/src/lib/physics.ts against established General Relativity benchmarks.
 */

import { describe, it } from "node:test";
import assert from "node:assert";
import {
  G,
  C,
  SOLAR_MASS,
  EARTH_MASS,
  BENCHMARK_10_SOLAR,
  calculateSchwarzschildRadius,
  calculatePhotonSphereRadius,
  calculateCriticalImpactParameter,
  calculateEffectivePotential,
  calculateTimeDilationFactor,
  calculateMetricComponents,
  computeProperties,
  simulatePhotonBinet,
} from "../src/lib/physics.ts";

function approxEqual(actual: number, expected: number, relTol: number = 1e-12, msg?: string) {
  const diff = Math.abs(actual - expected);
  const maxVal = Math.max(Math.abs(actual), Math.abs(expected), 1.0);
  const relDiff = diff / maxVal;
  assert.ok(
    relDiff <= relTol,
    `${msg ?? "Assertion failed"}: actual=${actual}, expected=${expected}, relDiff=${relDiff} (tol=${relTol})`
  );
}

describe("Frontend General Relativity Physics Benchmarks", () => {
  const M_10_kg = 10.0 * SOLAR_MASS; // 1.98847e31 kg

  it("1. Validates 10-solar-mass Schwarzschild radius (r_s)", () => {
    const rs = calculateSchwarzschildRadius(M_10_kg);
    const expected_rs = 29533.393820668785;
    approxEqual(rs, expected_rs, 1e-14, "Schwarzschild radius mismatch");
    approxEqual(rs, BENCHMARK_10_SOLAR.schwarzschild_radius_m, 1e-14);
  });

  it("2. Validates 10-solar-mass Photon sphere radius (r_ph = 1.5 r_s)", () => {
    const r_ph = calculatePhotonSphereRadius(M_10_kg);
    const expected_r_ph = 1.5 * 29533.393820668785; // 44300.090731003176
    approxEqual(r_ph, expected_r_ph, 1e-14, "Photon sphere radius mismatch");
    approxEqual(r_ph, BENCHMARK_10_SOLAR.photon_sphere_radius_m, 1e-14);
  });

  it("3. Validates Critical impact parameter (b_critical = (3√3 / 2) r_s)", () => {
    const b_crit = calculateCriticalImpactParameter(M_10_kg);
    const expected_b_crit = ((3.0 * Math.sqrt(3.0)) / 2.0) * 29533.393820668785; // 76730.00792600859
    approxEqual(b_crit, expected_b_crit, 1e-14, "Critical impact parameter mismatch");
    approxEqual(b_crit, BENCHMARK_10_SOLAR.critical_impact_parameter_m, 1e-14);
  });

  it("4. Validates Effective potential maximum (U_max = 4 / (27 r_s²) = 1 / b_c²)", () => {
    const rs = calculateSchwarzschildRadius(M_10_kg);
    const r_ph = 1.5 * rs;
    const u_at_rph = calculateEffectivePotential(M_10_kg, r_ph);
    const expected_u_max = 1.698515497836534e-10;

    // Direct potential at r_ph
    approxEqual(u_at_rph, expected_u_max, 1e-14, "U(r_ph) mismatch with theoretical maximum");

    // Equality with 4 / (27 * rs^2)
    const formula_u_max = 4.0 / (27.0 * rs * rs);
    approxEqual(formula_u_max, expected_u_max, 1e-14, "Formula 4/(27*rs²) mismatch");

    // Equality with 1 / b_critical^2
    const b_crit = calculateCriticalImpactParameter(M_10_kg);
    const b_crit_inv_sq = 1.0 / (b_crit * b_crit);
    approxEqual(b_crit_inv_sq, expected_u_max, 1e-14, "1/b_crit² mismatch");
  });

  it("5. Validates Gravitational time dilation at r = 2 r_s (dτ/dt = √(1 - 1/2) = 1/√2)", () => {
    const rs = calculateSchwarzschildRadius(M_10_kg);
    const factor_2rs = calculateTimeDilationFactor(M_10_kg, 2.0 * rs);
    const expected_factor = Math.SQRT1_2; // 1 / sqrt(2) ≈ 0.7071067811865475
    approxEqual(factor_2rs, expected_factor, 1e-14, "Time dilation factor at 2*rs mismatch");
  });

  it("6. Validates Metric tensor components at representative point (r = 2 r_s, θ = π/2)", () => {
    const rs = calculateSchwarzschildRadius(M_10_kg);
    const r_eval = 2.0 * rs;
    const theta_eval = Math.PI / 2.0;

    const metric = calculateMetricComponents(M_10_kg, r_eval, theta_eval);
    assert.strictEqual(metric.is_exterior, true);

    // At r = 2 r_s: (1 - rs/r) = 0.5
    // g_tt = -0.5 * c^2
    const expected_g_tt = -0.5 * C * C;
    approxEqual(metric.g_tt, expected_g_tt, 1e-12, "g_tt mismatch");

    // g_rr = 1 / 0.5 = 2.0
    approxEqual(metric.g_rr, 2.0, 1e-14, "g_rr mismatch");

    // g_theta_theta = r^2 = (2 * rs)^2
    const expected_g_th = r_eval * r_eval;
    approxEqual(metric.g_theta_theta, expected_g_th, 1e-12, "g_theta_theta mismatch");

    // g_phi_phi = r^2 * sin^2(pi/2) = r^2
    approxEqual(metric.g_phi_phi, expected_g_th, 1e-12, "g_phi_phi mismatch");
  });

  it("7. Validates Polymorphic Mass scaling and Earth/Sun properties", () => {
    const earthData = computeProperties(1.0, "M_earth");
    const sunData = computeProperties(1.0, "M_sun");

    // Earth r_s ≈ 8.870 mm
    approxEqual(earthData.schwarzschild_radius_m, 0.00887005607963, 1e-6);

    // Sun r_s ≈ 2953.339 m
    approxEqual(sunData.schwarzschild_radius_m, 2953.3393820668785, 1e-14);
  });

  it("8. Validates Captured trajectory stopping boundary accuracy (r_stop = 1.010000 r_s)", () => {
    const rs = calculateSchwarzschildRadius(M_10_kg);
    const b_crit = calculateCriticalImpactParameter(M_10_kg);

    const captured = simulatePhotonBinet(M_10_kg, 0.5 * (b_crit / rs), 50.0, 6.0 * Math.PI, 1500, 0.01);
    assert.strictEqual(captured.outcome, "CAPTURED");
    assert.strictEqual(captured.terminationReason, "HORIZON_APPROACH");

    // Exact stopping radius should equal 1.01 * r_s
    approxEqual(captured.closestApproach_rs, 1.01, 1e-6, "Captured stop radius must equal 1.01 rs");
    const lastPt = captured.points[captured.points.length - 1];
    approxEqual(lastPt.r, 1.01, 1e-6, "Last endpoint radius must be at 1.01 rs");
  });

  it("9. Validates Scattered trajectory consistency with analytical periapsis and Python DOP853", () => {
    const rs = calculateSchwarzschildRadius(M_10_kg);
    const b_crit = calculateCriticalImpactParameter(M_10_kg);
    const b = 2.0 * b_crit; // ~ 5.19615 r_s

    const scattered = simulatePhotonBinet(M_10_kg, 2.0 * (b_crit / rs), 50.0, 8.0 * Math.PI, 2000);
    assert.strictEqual(scattered.outcome, "SCATTERED");
    assert.strictEqual(scattered.terminationReason, "ESCAPED_TO_INFINITY");

    // Exact analytical periapsis from u^2(1 - rs*u) = 1/b^2 is ~ 4.596267 r_s
    approxEqual(scattered.closestApproach_rs, 4.596267, 1e-4, "Periapsis must match analytical root to 0.01%");

    // Python DOP853 deflection is 0.556916 rad (31.9090 deg)
    approxEqual(scattered.totalDeflection_rad, 0.556916, 5e-5, "Deflection angle must match Python DOP853 within 0.01%");
    approxEqual(scattered.totalDeflection_deg, 31.909, 5e-4, "Deflection deg must match Python DOP853");
  });

  it("10. Validates Weak-field benchmark accuracy against Python DOP853 (b = 1000 r_s)", () => {
    // Python DOP853 yields: 0.00200295 rad
    const weakField = simulatePhotonBinet(M_10_kg, 1000.0, 100000.0, 2.0 * Math.PI, 4000);
    assert.strictEqual(weakField.outcome, "SCATTERED");
    assert.strictEqual(weakField.terminationReason, "ESCAPED_TO_INFINITY");

    const expected_deflection_rad = 0.00200295;
    approxEqual(
      weakField.totalDeflection_rad,
      expected_deflection_rad,
      1e-6,
      "Weak-field deflection must match Python DOP853 benchmark of 0.00200295 rad"
    );
  });

  it("11. Validates Near-Critical Candidate semantics and classification distinction", () => {
    const rs = calculateSchwarzschildRadius(M_10_kg);
    const b_crit = calculateCriticalImpactParameter(M_10_kg);

    // Case A: Ray winding near photon sphere limited by angular budget (maxPhi = 3.5 pi)
    // Within 5% of b_crit, approaches 1.5 r_s, winds >= 2pi
    const nearCrit = simulatePhotonBinet(M_10_kg, 1.00001 * (b_crit / rs), 50.0, 3.5 * Math.PI, 1500);
    assert.strictEqual(nearCrit.outcome, "NEAR_CRITICAL_CANDIDATE");
    assert.strictEqual(nearCrit.terminationReason, "MAX_ANGLE_EXCEEDED");
    approxEqual(nearCrit.closestApproach_rs, 1.5, 0.05, "Closest approach must be within 10% of 1.5 r_s");

    // Case B: Truncated prematurely far from photon sphere (e.g. b = 10.0 r_s with maxPhi = 0.1 rad)
    const truncated = simulatePhotonBinet(M_10_kg, 10.0, 50.0, 0.1, 100);
    assert.strictEqual(truncated.outcome, "UNRESOLVED");
    assert.strictEqual(truncated.terminationReason, "MAX_ANGLE_EXCEEDED");

    // Case C: Near-critical impact parameter that fully completes escape within budget
    // With large angular budget (10 pi), b = 1.001 * b_crit winds and then escapes to R_0
    const resolvedEscape = simulatePhotonBinet(M_10_kg, 1.001 * (b_crit / rs), 50.0, 10.0 * Math.PI, 3000);
    assert.strictEqual(resolvedEscape.outcome, "SCATTERED");
    assert.strictEqual(resolvedEscape.terminationReason, "ESCAPED_TO_INFINITY");
  });
});

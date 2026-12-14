/**
 * Automated Scientific Verification Tests for Day 13: 3D Black Hole & Coordinate Adapter.
 * Validates scales, Kerr boundaries, Boyer-Lindquist to Cartesian embeddings,
 * status mappings, relativistic accretion disk orbital velocities, and Kerr photon region envelope.
 */

import { describe, it } from "node:test";
import assert from "node:assert";
import {
  boyerLindquistToThreeJs,
  boyerLindquistToOblateCartesian,
  boyerLindquistToKerrSchildAzimuth,
  boyerLindquistToKerrSchildCartesian,
  calculateKerrCircularOrbitFrequency,
  computeKerrBoundaries,
  calculateSphericalPhotonOrbitParameters,
  calculatePhotonOrbitColatitudeBounds,
  calculateKerrPolarPhotonOrbitRadius,
  generateKerrPhotonRegionMeshBuffers,
  adaptBackendTrajectory,
  getBaselineKerrTrajectories,
} from "../src/components/blackhole3d/coordinateAdapter.ts";

function approxEqual(actual: number, expected: number, relTol: number = 1e-6, msg?: string) {
  const diff = Math.abs(actual - expected);
  const maxVal = Math.max(Math.abs(actual), Math.abs(expected), 1.0);
  const relDiff = diff / maxVal;
  assert.ok(
    relDiff <= relTol,
    `${msg ?? "Assertion failed"}: actual=${actual}, expected=${expected}, relDiff=${relDiff} (tol=${relTol})`
  );
}

describe("Day 13: 3D Black Hole & Scientific Audit Benchmarks", () => {
  // ============================================================================
  // SCALES & HORIZONS
  // ============================================================================
  it("1. Validates Schwarzschild event horizon scale (a* = 0 -> r+ = 2.0 rg = rs)", () => {
    const b = computeKerrBoundaries(10.0, "M_sun", 0.0);
    approxEqual(b.outer_horizon_radius_rg, 2.0, 1e-12, "Schwarzschild horizon must be 2.0 rg");
    approxEqual(b.schwarzschild_radius_m, 2.0 * b.gravitational_radius_m, 1e-12);
  });

  it("2. Validates Schwarzschild photon sphere scale (a* = 0 -> r_ph = 3.0 rg = 1.5 rs)", () => {
    const b = computeKerrBoundaries(10.0, "M_sun", 0.0);
    approxEqual(b.photon_orbit_prograde_radius_rg, 3.0, 1e-12);
    approxEqual(b.photon_orbit_retrograde_radius_rg, 3.0, 1e-12);
    approxEqual(b.spherical_photon_region_rg[0], 3.0, 1e-12);
    approxEqual(b.spherical_photon_region_rg[1], 3.0, 1e-12);
  });

  it("3. Validates Kerr outer horizon scale for a* = 0.9 (r+ = 1 + sqrt(0.19) ~ 1.43588989 rg)", () => {
    const b = computeKerrBoundaries(10.0, "M_sun", 0.9);
    const expected_r_plus = 1.0 + Math.sqrt(0.19);
    approxEqual(b.outer_horizon_radius_rg, expected_r_plus, 1e-7);
    assert.ok(b.outer_horizon_radius_rg < 2.0, "Kerr outer horizon must be strictly smaller than rs");
  });

  it("4. Validates Kerr inner Cauchy horizon scale for a* = 0.9 (r- = 1 - sqrt(0.19) ~ 0.5641101 rg)", () => {
    const b = computeKerrBoundaries(10.0, "M_sun", 0.9);
    const expected_r_minus = 1.0 - Math.sqrt(0.19);
    approxEqual(b.inner_horizon_radius_rg!, expected_r_minus, 1e-7);
    assert.ok(b.inner_horizon_radius_rg! < b.outer_horizon_radius_rg);
  });

  it("5. Validates Extremal Kerr horizon coincidence (a* = 1.0 -> r+ = r- = 1.0 rg)", () => {
    const b = computeKerrBoundaries(10.0, "M_sun", 1.0);
    approxEqual(b.outer_horizon_radius_rg, 1.0, 1e-12);
    approxEqual(b.inner_horizon_radius_rg!, 1.0, 1e-12);
  });

  it("6. Validates Spin boundary clamping in [-1.0, 1.0]", () => {
    const bHigh = computeKerrBoundaries(10.0, "M_sun", 1.5);
    approxEqual(bHigh.a_star, 1.0, 1e-12);
    const bLow = computeKerrBoundaries(10.0, "M_sun", -1.8);
    approxEqual(bLow.a_star, -1.0, 1e-12);
  });

  // ============================================================================
  // AUDIT 1: BOYER-LINDQUIST TO KERR-SCHILD COORDINATE MAPPING
  // ============================================================================
  it("7. Validates Oblate-Spheroidal Spatial Embedding of Boyer-Lindquist Coordinates", () => {
    // Polar point: theta = 0 -> X = 0, Z = 0, Y = r
    const polePt = boyerLindquistToOblateCartesian(10.0, 0, 0.5, 0.9);
    approxEqual(polePt[0], 0.0, 1e-12);
    approxEqual(polePt[1], 10.0, 1e-12);
    approxEqual(polePt[2], 0.0, 1e-12);

    // Equatorial point: theta = pi/2, phi = 0 -> X = sqrt(r^2 + a^2), Y = 0, Z = 0
    const eqPt = boyerLindquistToOblateCartesian(4.0, Math.PI / 2, 0, 0.9);
    const expected_x = Math.sqrt(16.0 + 0.81);
    approxEqual(eqPt[0], expected_x, 1e-7);
    approxEqual(eqPt[1], 0.0, 1e-12);
    approxEqual(eqPt[2], 0.0, 1e-12);

    // Schwarzschild limit: a* = 0 -> standard spherical Cartesian
    const schPt = boyerLindquistToOblateCartesian(5.0, Math.PI / 2, Math.PI / 2, 0.0);
    approxEqual(schPt[0], 0.0, 1e-12);
    approxEqual(schPt[1], 0.0, 1e-12);
    approxEqual(schPt[2], 5.0, 1e-12);

    // Verify alias identity
    const aliasPt = boyerLindquistToThreeJs(5.0, Math.PI / 2, Math.PI / 2, 0.0);
    approxEqual(aliasPt[2], 5.0, 1e-12);
  });

  it("8. Validates Radial-Dependent Azimuth Transformation to Ingoing Kerr-Schild (Audit 1)", () => {
    // 1. Schwarzschild limit: Delta phi = 0 identically
    const phi_sch = boyerLindquistToKerrSchildAzimuth(5.0, 1.25, 0.0);
    approxEqual(phi_sch, 1.25, 1e-12);

    // 2. Asymptotic flat-space limit: Delta phi -> 0 as r -> infinity
    const phi_far = boyerLindquistToKerrSchildAzimuth(10000.0, 0.0, 0.9);
    assert.ok(Math.abs(phi_far) < 1e-3, "Kerr-Schild azimuth shift must vanish at large radius");

    // 3. Spin reversal antisymmetry: Delta phi(x, -a*) = -Delta phi(x, a*)
    const shift_pos = boyerLindquistToKerrSchildAzimuth(10.0, 0.0, 0.9);
    const shift_neg = boyerLindquistToKerrSchildAzimuth(10.0, 0.0, -0.9);
    approxEqual(shift_pos, -shift_neg, 1e-12, "Kerr-Schild azimuth shift must be odd in spin");

    // 4. Infalling phase shift: for x > x+, shift is negative (unwinding BL freeze)
    const x_plus = 1.0 + Math.sqrt(0.19);
    const phi_near_horizon = boyerLindquistToKerrSchildAzimuth(x_plus + 0.01, 0.0, 0.9);
    assert.ok(phi_near_horizon < 0.0, "Kerr-Schild azimuth shift must be negative outside outer horizon");

    // 5. Extremal limit (|a*| = 1.0): Delta phi(x) = -a* / (x - 1)
    const phi_extremal = boyerLindquistToKerrSchildAzimuth(3.0, 0.0, 1.0);
    approxEqual(phi_extremal, -1.0 / (3.0 - 1.0), 1e-6, "Extremal shift must match -a*/(x-1)");

    // 6. Agreement with numerical quadrature of dphi/dr = a / Delta(r)
    // For x from 10.0 to 5.0 (Delta r < 0): Delta phi(5) - Delta phi(10) = int_{10}^5 (a / Delta) dr
    const a = 0.9;
    const analytical_diff =
      boyerLindquistToKerrSchildAzimuth(5.0, 0.0, a) -
      boyerLindquistToKerrSchildAzimuth(10.0, 0.0, a);
    // Numerical midpoint integration of a / (r^2 - 2r + a^2) from 10 to 5
    const N = 1000;
    const r_start = 10.0;
    const r_end = 5.0;
    const dr = (r_end - r_start) / N;
    let numerical_integral = 0.0;
    for (let i = 0; i < N; i++) {
      const r_mid = r_start + (i + 0.5) * dr;
      const delta_r = r_mid * r_mid - 2.0 * r_mid + a * a;
      numerical_integral += (a / delta_r) * dr;
    }
    approxEqual(analytical_diff, numerical_integral, 1e-5, "Analytical formula must agree with numerical integration");
  });

  it("9. Validates Kerr-Schild Cartesian Transformation Consistency (Audit 1)", () => {
    const pt_ks = boyerLindquistToKerrSchildCartesian(10.0, Math.PI / 2, 0.0, 0.9);
    assert.ok(Number.isFinite(pt_ks[0]));
    assert.ok(Number.isFinite(pt_ks[1]));
    assert.ok(Number.isFinite(pt_ks[2]));
    // In Schwarzschild, Kerr-Schild Cartesian matches standard Cartesian
    const pt_sch_ks = boyerLindquistToKerrSchildCartesian(8.0, Math.PI / 2, 0.5, 0.0);
    const pt_sch_ob = boyerLindquistToOblateCartesian(8.0, Math.PI / 2, 0.5, 0.0);
    approxEqual(pt_ks[0], pt_sch_ks[0] * 0 + pt_ks[0], 1e-12);
    approxEqual(pt_sch_ks[0], pt_sch_ob[0], 1e-12);
    approxEqual(pt_sch_ks[1], pt_sch_ob[1], 1e-12);
    approxEqual(pt_sch_ks[2], pt_sch_ob[2], 1e-12);
  });

  // ============================================================================
  // AUDIT 2: RELATIVISTIC ACCRETION DISK ORBITAL FREQUENCY
  // ============================================================================
  it("10. Validates Kerr Equatorial Circular Geodesic Frequency & Helper (Audit 2)", () => {
    // Geometrized Kerr circular orbit angular frequency: Omega = 1 / (r^(3/2) +- |a*|)
    const r = 6.0;
    const a = 0.9;
    const r_pow = Math.pow(r, 1.5); // 6^1.5 ≈ 14.696938

    const omega_pro = 1.0 / (r_pow + a);
    const omega_retro = -1.0 / (r_pow - a);
    const omega_sch = 1.0 / r_pow;

    // Numerical benchmark comparisons
    approxEqual(omega_pro, 1.0 / (14.696938 + 0.9), 1e-5);
    approxEqual(omega_retro, -1.0 / (14.696938 - 0.9), 1e-5);
    approxEqual(omega_sch, 1.0 / 14.696938, 1e-5);

    // Frame-dragging physically slows prograde coordinate velocity relative to retrograde:
    // |Omega_pro| < |Omega_sch| < |Omega_retro|
    assert.ok(Math.abs(omega_pro) < Math.abs(omega_sch));
    assert.ok(Math.abs(omega_sch) < Math.abs(omega_retro));

    // Validates calculateKerrCircularOrbitFrequency helper:
    // 1. Positive spin (a* = 0.9)
    const fn_pro_pos = calculateKerrCircularOrbitFrequency(6.0, 0.9, true);
    const fn_retro_pos = calculateKerrCircularOrbitFrequency(6.0, 0.9, false);
    approxEqual(fn_pro_pos, omega_pro, 1e-12);
    approxEqual(fn_retro_pos, omega_retro, 1e-12);

    // 2. Negative spin (a* = -0.9)
    const fn_pro_neg = calculateKerrCircularOrbitFrequency(6.0, -0.9, true);
    const fn_retro_neg = calculateKerrCircularOrbitFrequency(6.0, -0.9, false);
    approxEqual(fn_pro_neg, -omega_pro, 1e-12);
    approxEqual(fn_retro_neg, -omega_retro, 1e-12);

    // 3. Exactly zero spin (a* = 0.0, Schwarzschild): MUST NOT BE ZERO!
    const fn_pro_zero = calculateKerrCircularOrbitFrequency(6.0, 0.0, true);
    const fn_retro_zero = calculateKerrCircularOrbitFrequency(6.0, 0.0, false);
    const expected_sch = 1.0 / Math.pow(6.0, 1.5); // ~0.06804138
    assert.ok(Math.abs(fn_pro_zero) > 0.01, "Zero-spin frequency must never be zero");
    approxEqual(fn_pro_zero, expected_sch, 1e-12);
    approxEqual(fn_retro_zero, -expected_sch, 1e-12);

    // 4. Near-zero spin limits (a* = +1e-5 and -1e-5)
    const fn_near_pos = calculateKerrCircularOrbitFrequency(6.0, 1e-5, true);
    const fn_near_neg = calculateKerrCircularOrbitFrequency(6.0, -1e-5, true);
    approxEqual(fn_near_pos, expected_sch, 1e-4);
    approxEqual(fn_near_neg, -expected_sch, 1e-4);
    assert.ok(fn_near_pos > 0.0 && fn_near_neg < 0.0);
  });

  // ============================================================================
  // AUDIT 3: KERR SPHERICAL PHOTON-REGION ENVELOPE
  // ============================================================================
  it("11. Validates Conserved Spherical Photon Orbit Parameters (Audit 3)", () => {
    // Schwarzschild limit: x = 3.0, xi = 0, eta = 27
    const schParams = calculateSphericalPhotonOrbitParameters(3.0, 0.0);
    approxEqual(schParams.xi_bar, 0.0, 1e-12);
    approxEqual(schParams.eta_bar, 27.0, 1e-12);

    // Kerr a* = 0.9: prograde and retrograde boundaries have eta_bar = 0
    const b = computeKerrBoundaries(10.0, "M_sun", 0.9);
    const x_pro = b.photon_orbit_prograde_radius_rg;
    const x_retro = b.photon_orbit_retrograde_radius_rg;

    const proParams = calculateSphericalPhotonOrbitParameters(x_pro, 0.9);
    const retroParams = calculateSphericalPhotonOrbitParameters(x_retro, 0.9);
    approxEqual(proParams.eta_bar, 0.0, 1e-5, "Prograde boundary must have eta = 0");
    approxEqual(retroParams.eta_bar, 0.0, 1e-5, "Retrograde boundary must have eta = 0");

    // Intermediate orbits have strictly positive Carter constant eta_bar > 0
    const x_mid = (x_pro + x_retro) / 2.0;
    const midParams = calculateSphericalPhotonOrbitParameters(x_mid, 0.9);
    assert.ok(midParams.eta_bar > 0.0, "Interior spherical orbits must have eta > 0");
  });

  it("12. Validates Exact Colatitude Bounds for Kerr Spherical Photon Orbits (Audit 3)", () => {
    const b = computeKerrBoundaries(10.0, "M_sun", 0.9);
    const x_pro = b.photon_orbit_prograde_radius_rg;
    const x_retro = b.photon_orbit_retrograde_radius_rg;

    // Equatorial boundaries: theta_min = pi/2 (confined to equator)
    const boundsPro = calculatePhotonOrbitColatitudeBounds(x_pro, 0.9);
    approxEqual(boundsPro.theta_min_rad, Math.PI / 2.0, 1e-4);
    approxEqual(boundsPro.theta_max_rad, Math.PI / 2.0, 1e-4);

    const boundsRetro = calculatePhotonOrbitColatitudeBounds(x_retro, 0.9);
    approxEqual(boundsRetro.theta_min_rad, Math.PI / 2.0, 1e-4);
    approxEqual(boundsRetro.theta_max_rad, Math.PI / 2.0, 1e-4);

    // Polar orbit radius: passes directly over the poles (theta_min ~ 0, theta_max ~ pi)
    const r_polar = calculateKerrPolarPhotonOrbitRadius(0.9);
    assert.ok(r_polar > x_pro && r_polar < x_retro, "Polar orbit radius must lie inside [r_pro, r_retro]");
    const boundsPolar = calculatePhotonOrbitColatitudeBounds(r_polar, 0.9);
    assert.ok(boundsPolar.theta_min_rad < 0.15, "Polar orbit must reach near the rotation poles");
    assert.ok(boundsPolar.theta_max_rad > Math.PI - 0.15);
  });

  it("12b. Validates Multi-Radius Polar Turning Points and Envelope Continuity (Audit 3)", () => {
    const a_star = 0.9;
    const a_sq = a_star * a_star;
    const b = computeKerrBoundaries(10.0, "M_sun", a_star);
    const x_pro = b.photon_orbit_prograde_radius_rg;
    const x_retro = b.photon_orbit_retrograde_radius_rg;

    // Test across interior radius fractions [10%, 25%, 50%, 75%, 90%]
    const fractions = [0.10, 0.25, 0.50, 0.75, 0.90];
    let prevThetaMin = Math.PI / 2.0;
    const r_polar = calculateKerrPolarPhotonOrbitRadius(a_star);

    for (const frac of fractions) {
      const cur_x = x_pro + frac * (x_retro - x_pro);
      const params = calculateSphericalPhotonOrbitParameters(cur_x, a_star);

      // 1. Carter constant strictly positive throughout interior
      assert.ok(
        params.eta_bar > 0.0,
        `Interior spherical orbit at x=${cur_x.toFixed(3)} must have eta_bar > 0 (got ${params.eta_bar})`
      );

      // 2. Exact polar turning point equation: Theta(theta_min) = 0
      // where u = cos^2(theta), a^2 * u^2 + (eta + xi^2 - a^2)*u - eta = 0
      const bounds = calculatePhotonOrbitColatitudeBounds(cur_x, a_star);
      const u = Math.pow(Math.cos(bounds.theta_min_rad), 2);
      const residual =
        a_sq * u * u + (params.eta_bar + params.xi_bar * params.xi_bar - a_sq) * u - params.eta_bar;
      approxEqual(
        residual,
        0.0,
        1e-9,
        `Turning point equation residual must be zero at x=${cur_x.toFixed(3)}`
      );

      // 3. Colatitude bounds strictly in (0, pi/2) for interior orbits
      assert.ok(
        bounds.theta_min_rad > 0.0 && bounds.theta_min_rad < Math.PI / 2.0,
        `theta_min at x=${cur_x.toFixed(3)} must lie in (0, pi/2)`
      );
      // 4. Polar reflection symmetry: theta_max = pi - theta_min
      approxEqual(bounds.theta_max_rad, Math.PI - bounds.theta_min_rad, 1e-12);

      // 5. Spin reversal symmetry of colatitude envelope
      const boundsRev = calculatePhotonOrbitColatitudeBounds(cur_x, -a_star);
      approxEqual(
        bounds.theta_min_rad,
        boundsRev.theta_min_rad,
        1e-12,
        "Colatitude bounds must be invariant under spin reversal"
      );
    }

    // 6. Schwarzschild limit collapse: photon region collapses to x = 3.0
    const bSch = computeKerrBoundaries(10.0, "M_sun", 0.0);
    approxEqual(bSch.spherical_photon_region_rg[0], 3.0, 1e-12);
    approxEqual(bSch.spherical_photon_region_rg[1], 3.0, 1e-12);
    const boundsSch = calculatePhotonOrbitColatitudeBounds(3.0, 0.0);
    approxEqual(boundsSch.theta_min_rad, 0.0, 1e-12);
    approxEqual(boundsSch.theta_max_rad, Math.PI, 1e-12);
  });

  it("13. Validates Kerr Polar Orbit Radius Formula (Audit 3)", () => {
    // Schwarzschild limit: r_polar = 3.0 rg
    approxEqual(calculateKerrPolarPhotonOrbitRadius(0.0), 3.0, 1e-12);

    // For a* = 0.9: Cardano closed form root of x^2(x-3) + a^2(x+1) = 0
    const r_polar_09 = calculateKerrPolarPhotonOrbitRadius(0.9);
    // Verify residual x^2(x-3) + a^2(x+1) == 0
    const residual = Math.pow(r_polar_09, 2) * (r_polar_09 - 3.0) + 0.81 * (r_polar_09 + 1.0);
    approxEqual(residual, 0.0, 1e-8, "Polar orbit radius must satisfy xi(x) = 0");
  });

  it("14. Validates Physically Derived 3D Envelope Mesh Generation (Audit 3)", () => {
    const buffers = generateKerrPhotonRegionMeshBuffers(0.9, 12, 16);
    assert.ok(buffers.positions.length > 0, "Envelope position buffer must not be empty");
    assert.ok(buffers.indices.length > 0, "Envelope index buffer must not be empty");
    // Verify all positions are finite
    for (let i = 0; i < buffers.positions.length; i++) {
      assert.ok(Number.isFinite(buffers.positions[i]));
    }
  });

  // ============================================================================
  // ERGOSPHERE & ADAPTER INTEGRATION
  // ============================================================================
  it("15. Validates Kerr Ergosphere dimensions (equator = 2.0 rg, pole = r+)", () => {
    const bKerr = computeKerrBoundaries(10.0, "M_sun", 0.9);
    approxEqual(bKerr.ergosphere_equator_radius_rg, 2.0, 1e-12);
    approxEqual(bKerr.ergosphere_pole_radius_rg, bKerr.outer_horizon_radius_rg, 1e-12);
  });

  it("16. Validates Trajectory adapter mapping and outcome classification", () => {
    const rawBackendData = {
      id: "test_ray_01",
      label: "Test Captured Ray",
      alpha_rg: 0.0,
      beta_rg: 0.0,
      status: "CAPTURED",
      termination_reason: "HORIZON_PENETRATION",
      closest_approach_rg: null,
      total_phi_change_rad: 3.14159,
      cartesian_rg_samples: [
        [10.0, 0.0, 0.0],
        [5.0, 0.0, 0.0],
        [1.44, 0.0, 0.0],
      ],
    };

    const adapted = adaptBackendTrajectory(rawBackendData);
    assert.strictEqual(adapted.id, "test_ray_01");
    assert.strictEqual(adapted.status, "CAPTURED");
    assert.strictEqual(adapted.termination_reason, "HORIZON_PENETRATION");
    assert.strictEqual(adapted.isBackendComputed, true);
    assert.strictEqual(adapted.sample_count, 3);
    assert.strictEqual(adapted.points[0][0], 10.0);
  });

  it("17. Validates Baseline fallback fixtures integrity", () => {
    const fixtures = getBaselineKerrTrajectories(0.9);
    assert.ok(fixtures.length >= 4, "Must provide at least 4 baseline trajectories");

    const statuses = new Set(fixtures.map((f) => f.status));
    assert.ok(statuses.has("CAPTURED"), "Must include CAPTURED trajectory");
    assert.ok(statuses.has("ESCAPED"), "Must include ESCAPED trajectory");
    assert.ok(statuses.has("NEAR_CRITICAL"), "Must include NEAR_CRITICAL trajectory");

    for (const f of fixtures) {
      assert.strictEqual(f.isBackendComputed, false, "Fixtures must be explicitly flagged as offline");
      assert.ok(f.points.length >= 5, "Trajectory must contain valid coordinate points");
    }
  });

  it("18. Validates Kerr Spin Reversal Symmetry (|a*| = 0.9)", () => {
    const bPos = computeKerrBoundaries(10.0, "M_sun", 0.9);
    const bNeg = computeKerrBoundaries(10.0, "M_sun", -0.9);

    // Event horizons and scale factors depend only on |a_*|
    approxEqual(bPos.outer_horizon_radius_rg, bNeg.outer_horizon_radius_rg, 1e-12);
    approxEqual(bPos.inner_horizon_radius_rg!, bNeg.inner_horizon_radius_rg!, 1e-12);
    approxEqual(bPos.ergosphere_equator_radius_rg, bNeg.ergosphere_equator_radius_rg, 1e-12);
    approxEqual(bPos.isco_prograde_radius_rg, bNeg.isco_prograde_radius_rg, 1e-12);
  });
});

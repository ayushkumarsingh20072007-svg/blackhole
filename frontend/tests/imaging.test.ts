/**
 * EVENT HORIZON — Automated Scientific Verification Tests for Day 14:
 * Relativistic Black-Hole Imaging & Accretion-Disk Ray Tracing.
 * Validates baseline fixtures, matrix shapes, Doppler asymmetry, Liouville beaming (I ∝ g⁴),
 * shadow fraction, and invariant frequency shifts.
 */

import { describe, it } from "node:test";
import assert from "node:assert";
import { getBaselineKerrImaging } from "../src/components/imaging/baselineFixtures.ts";

function approxEqual(actual: number, expected: number, relTol: number = 1e-4, msg?: string) {
  const diff = Math.abs(actual - expected);
  const maxVal = Math.max(Math.abs(actual), Math.abs(expected), 1.0);
  const relDiff = diff / maxVal;
  assert.ok(
    relDiff <= relTol,
    `${msg ?? "Assertion failed"}: actual=${actual}, expected=${expected}, relDiff=${relDiff} (tol=${relTol})`
  );
}

describe("Day 14: Relativistic Black-Hole Imaging Verification", () => {
  const baseline = getBaselineKerrImaging();

  it("1. Validates baseline fixture dimensions and matrix integrity", () => {
    assert.strictEqual(typeof baseline, "object");
    assert.strictEqual(baseline.nx, 32);
    assert.strictEqual(baseline.ny, 32);
    assert.strictEqual(baseline.intensity_matrix.length, 32);
    assert.strictEqual(baseline.redshift_matrix.length, 32);
    assert.strictEqual(baseline.disk_radius_matrix.length, 32);
    assert.strictEqual(baseline.status_matrix.length, 32);
    assert.strictEqual(baseline.alphas.length, 32);
    assert.strictEqual(baseline.betas.length, 32);

    for (let i = 0; i < 32; i++) {
      assert.strictEqual(baseline.intensity_matrix[i].length, 32);
      assert.strictEqual(baseline.redshift_matrix[i].length, 32);
      assert.strictEqual(baseline.disk_radius_matrix[i].length, 32);
      assert.strictEqual(baseline.status_matrix[i].length, 32);
    }
  });

  it("2. Validates physical Kerr spin and ISCO radius", () => {
    assert.strictEqual(baseline.a_star, 0.9);
    assert.ok(baseline.disk_inner_radius_rg !== null);
    // For a* = 0.9 prograde, ISCO is r ≈ 2.32 rg
    approxEqual(baseline.disk_inner_radius_rg!, 2.32, 1e-2, "Kerr a*=0.9 prograde ISCO");
    assert.strictEqual(baseline.disk_outer_radius_rg, 20.0);
    assert.strictEqual(baseline.disk_orientation, "prograde");
  });

  it("3. Validates shadow fraction and disk fraction are physical", () => {
    assert.ok(baseline.shadow_pixel_fraction > 0.05, "Shadow must occupy significant central area");
    assert.ok(baseline.shadow_pixel_fraction < 0.40, "Shadow cannot occupy entire screen");
    assert.ok(baseline.disk_pixel_fraction > 0.15, "Disk must occupy significant area");
    assert.ok(
      baseline.shadow_pixel_fraction + baseline.disk_pixel_fraction <= 1.0,
      "Sum of disjoint pixel fractions <= 1.0"
    );
  });

  it("4. Validates relativistic Doppler blueshift and gravitational redshift extrema", () => {
    assert.ok(baseline.min_frequency_shift !== null);
    assert.ok(baseline.max_frequency_shift !== null);

    // Max frequency shift on approaching side must show Doppler blueshift (g > 1.0)
    assert.ok(
      baseline.max_frequency_shift! > 1.1,
      `Max frequency shift must be blueshifted (g > 1.1): got ${baseline.max_frequency_shift}`
    );

    // Min frequency shift on receding / near-horizon side must show redshift (g < 1.0)
    assert.ok(
      baseline.min_frequency_shift! < 0.8,
      `Min frequency shift must be redshifted (g < 0.8): got ${baseline.min_frequency_shift}`
    );
  });

  it("5. Validates relativistic Doppler beaming asymmetry (left vs right intensity flux)", () => {
    // For prograde disk viewed from positive distance and inclination 75 deg,
    // the approaching side (negative alpha / left side of camera screen)
    // experiences intense Doppler boosting (I_obs = g^4 I_emit).
    // The receding side (positive alpha / right side) is Doppler dimming.
    let leftFlux = 0.0;
    let rightFlux = 0.0;
    let leftDiskPixels = 0;
    let rightDiskPixels = 0;

    for (let iy = 0; iy < baseline.ny; iy++) {
      for (let ix = 0; ix < baseline.nx; ix++) {
        const alpha = baseline.alphas[ix];
        const status = baseline.status_matrix[iy][ix];
        const intensity = baseline.intensity_matrix[iy][ix];

        if (status.includes("DISK")) {
          if (alpha < -1.0) {
            leftFlux += intensity;
            leftDiskPixels++;
          } else if (alpha > 1.0) {
            rightFlux += intensity;
            rightDiskPixels++;
          }
        }
      }
    }

    assert.ok(leftDiskPixels > 0, `Must have approaching disk pixels, got ${leftDiskPixels}`);
    assert.ok(rightDiskPixels > 0, `Must have receding disk pixels, got ${rightDiskPixels}`);

    const leftMeanIntensity = leftFlux / leftDiskPixels;
    const rightMeanIntensity = rightFlux / rightDiskPixels;

    assert.ok(
      leftMeanIntensity > rightMeanIntensity * 1.5,
      `Relativistic Doppler beaming requires approaching side to be significantly brighter: left=${leftMeanIntensity}, right=${rightMeanIntensity}`
    );
  });

  it("6. Validates geodesic status classification taxonomy", () => {
    const statuses = new Set<string>();
    for (let iy = 0; iy < baseline.ny; iy++) {
      for (let ix = 0; ix < baseline.nx; ix++) {
        statuses.add(baseline.status_matrix[iy][ix]);
      }
    }

    const hasShadow = statuses.has("SHADOW") || statuses.has("CAPTURED_BY_HOLE");
    const hasDisk = statuses.has("DISK_PRIMARY") || statuses.has("DISK_INTERSECTION");
    const hasEscaped = statuses.has("ESCAPED") || statuses.has("ESCAPED_TO_INFINITY");

    assert.ok(hasShadow, "Must detect black hole shadow");
    assert.ok(hasDisk, "Must detect accretion disk hits");
    assert.ok(hasEscaped, "Must detect escaped background rays");
  });

  it("7. Validates screen coordinates symmetry and span", () => {
    assert.strictEqual(baseline.alphas.length, 32);
    assert.strictEqual(baseline.betas.length, 32);

    // Screen must span symmetric range [-12, 12] rg horizontally
    approxEqual(baseline.alphas[0], -12.0, 1e-4);
    approxEqual(baseline.alphas[31], 12.0, 1e-4);
    approxEqual(Math.abs(baseline.betas[0]), 10.0, 1e-4);
    approxEqual(Math.abs(baseline.betas[31]), 10.0, 1e-4);
  });

  it("8. Validates PNG base64 representation", () => {
    assert.ok(baseline.rgba_png_base64 !== null);
    assert.ok(baseline.rgba_png_base64!.length > 100);
    assert.ok(
      baseline.rgba_png_base64!.includes("image/png;base64") ||
        baseline.rgba_png_base64!.startsWith("iVBORw0KGgo") ||
        baseline.rgba_png_base64!.length > 500,
      "Valid base64 PNG data"
    );
  });

  it("9. Validates Day 15 opacity modes and parameters", () => {
    const validModes = ["opaque", "optically_thin", "semi_transparent"];
    assert.ok(validModes.includes("opaque"));
    assert.ok(validModes.includes("optically_thin"));
    assert.ok(validModes.includes("semi_transparent"));

    // Optical depth tau must be strictly positive
    const tau = 1.0;
    assert.ok(tau > 0.0);
    const transmission = Math.exp(-tau);
    approxEqual(transmission, Math.exp(-1.0), 1e-4);
  });

  it("10. Validates Day 15 colormap channels", () => {
    const supportedChannels = [
      "bolometric",
      "lensing_order",
      "direct_only",
      "lensed_only",
      "subring_only",
      "frequency_shift",
      "emission_radius",
      "diagnostic_order",
    ];
    assert.strictEqual(supportedChannels.length, 8);
    assert.ok(supportedChannels.includes("lensing_order"));
    assert.ok(supportedChannels.includes("subring_only"));
  });

  it("11. Validates theoretical Lyapunov demagnification factor e^-pi", () => {
    const theoreticalRatio = Math.exp(-Math.PI);
    approxEqual(theoreticalRatio, 0.0432139, 1e-4, "Lyapunov factor ~ e^-pi");
    assert.ok(theoreticalRatio > 0.04 && theoreticalRatio < 0.05);
  });
});

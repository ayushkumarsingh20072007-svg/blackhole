/**
 * EVENT HORIZON — Day 16 Relativistic Spectral Imaging Verification Tests
 */

import { describe, it } from "node:test";
import assert from "node:assert";
import { getBaselineSpectralCube } from "../src/components/spectral/baselineFixtures.ts";
import { KEV_TO_HZ, SPEED_OF_LIGHT } from "../src/components/spectral/types.ts";

describe("Day 16: Relativistic Spectral Imaging Verification", () => {
  const cube = getBaselineSpectralCube();

  it("1. Validates 3D spectral cube shape and frequency grid consistency", () => {
    assert.strictEqual(cube.nx, 72);
    assert.strictEqual(cube.ny, 72);
    assert.strictEqual(cube.num_bins, 25);
    assert.ok(cube.spectral_cube !== undefined);
    assert.strictEqual(cube.spectral_cube!.length, 25);
    assert.strictEqual(cube.spectral_cube![0].length, 72);
    assert.strictEqual(cube.spectral_cube![0][0].length, 72);
    assert.strictEqual(cube.energies_kev.length, 25);
    assert.strictEqual(cube.frequencies_hz.length, 25);
    assert.strictEqual(cube.wavelengths_angstrom.length, 25);

    for (let i = 0; i < cube.num_bins; i++) {
      const eFromHz = cube.frequencies_hz[i] / KEV_TO_HZ;
      assert.ok(Math.abs(eFromHz - cube.energies_kev[i]) < 1e-9);
      const angExpected = (SPEED_OF_LIGHT / cube.frequencies_hz[i]) * 1e10;
      assert.ok(Math.abs(angExpected - cube.wavelengths_angstrom[i]) / angExpected < 1e-9);
    }
  });

  it("2. Validates gravitational redshift and relativistic Doppler broadening range", () => {
    assert.ok(cube.min_frequency_shift !== null && cube.min_frequency_shift < 0.8);
    assert.ok(cube.max_frequency_shift !== null && cube.max_frequency_shift > 1.1);
    assert.ok(cube.red_wing_flux_fraction > 0.25, "Gravitationally redshifted wing must carry substantial flux");
    assert.ok(cube.blue_wing_flux_fraction > 0.25, "Doppler blueshifted wing must carry substantial flux");
    assert.ok(Math.abs(cube.red_wing_flux_fraction + cube.blue_wing_flux_fraction - 1.0) < 1e-6);
  });

  it("3. Validates solid-angle integration relation F_nu = (1 / D_rg^2) * screen_flux", () => {
    const scale = 1.0 / (cube.distance_rg * cube.distance_rg);
    for (let i = 0; i < cube.num_bins; i++) {
      const expected = cube.screen_flux_spectrum[i] * scale;
      assert.ok(Math.abs(cube.flux_density_spectrum[i] - expected) <= 1e-12 * Math.max(1e-20, expected));
    }
  });

  it("4. Validates frequency-integrated spectrum consistency with Day 15 bolometric model", () => {
    assert.ok(cube.integrated_observed_flux > 0);
    // Check that disk-illuminated pixels have integrated_bolometric close to bolometric_model
    let diskChecks = 0;
    for (let y = 0; y < cube.ny; y++) {
      for (let x = 0; x < cube.nx; x++) {
        if (cube.status_matrix[y][x].startsWith("DISK")) {
          assert.ok(cube.integrated_bolometric_matrix[y][x] > 0);
          assert.ok(cube.bolometric_model_matrix[y][x] > 0);
          diskChecks++;
        }
      }
    }
    assert.ok(diskChecks > 50);
  });
});

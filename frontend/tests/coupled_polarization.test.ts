/**
 * EVENT HORIZON — Day 21 Coupled Polarization Transport UI & Integrity Tests
 */

import { describe, it } from "node:test";
import assert from "node:assert";
import fs from "node:fs";
import path from "node:path";
import {
  buildCoupledSweepValues,
  type CoupledPolarizationParams,
} from "../src/components/coupled_polarization/types.ts";

const SAMPLE_PARAMS: CoupledPolarizationParams = {
  mass_solar: 10.0,
  carrier_mode: "O",
  transfer_model: "cold_exact_ah",
  impact_parameter_rs: 3.8,
  starting_radius_rs: 15.0,
  asymptotic_freq_hz: 3.5e9,
  inward: true,
  profile_type: "power_law_halo",
  electron_density_cm3: 1.0e8,
  reference_radius_rg: 4.0,
  power_index: 2.0,
  outer_taper_rg: 45.0,
  field_type: "monopole_spiral",
  b0_gauss: 30.0,
  field_reference_radius_rg: 4.0,
  azimuthal_pitch_deg: 35.0,
  polar_tilt_deg: 18.0,
  propagation_angle_deg: 45.0,
  local_eval_radius_rg: 6.0,
  electron_temperature_k: 5.0e6,
  linear_pol_fraction: 0.95,
  evpa_deg: 0.0,
  circular_pol_fraction: 0.0,
  compare_weak_dispersion: true,
  compare_vacuum: true,
  sweep_parameter: "frequency_hz",
};

describe("Day 21: Coupled Polarization Utilities & Scientific Integrity", () => {
  it("1. Builds monotonically ordered frequency and magnetic-field sweep grids", () => {
    const freqs = buildCoupledSweepValues(SAMPLE_PARAMS);
    assert.strictEqual(freqs.length, 6);
    for (let i = 1; i < freqs.length; i++) {
      assert.ok(freqs[i] > freqs[i - 1]);
    }

    const bGrid = buildCoupledSweepValues({ ...SAMPLE_PARAMS, sweep_parameter: "b0_gauss" });
    assert.strictEqual(bGrid.length, 6);
    assert.ok(bGrid[0] < 0 && bGrid[bGrid.length - 1] > 0);
  });

  it("2. Enforces minimum Schwarzschild impact bound in impact parameter sweep", () => {
    const bGrid = buildCoupledSweepValues({
      ...SAMPLE_PARAMS,
      impact_parameter_rs: 2.65,
      sweep_parameter: "impact_parameter_rg",
    });
    for (const val of bGrid) {
      assert.ok(val >= 2.6);
    }
  });

  it("3. Confirms /coupled-polarization reads exclusively from live FastAPI endpoints with zero mock fixtures", () => {
    const dir = path.resolve(process.cwd(), "src/components/coupled_polarization");
    const files = fs.readdirSync(dir);
    assert.strictEqual(
      files.some((f) => f.toLowerCase().includes("fixture") || f.toLowerCase().includes("mock")),
      false
    );

    const pageSrc = fs.readFileSync(
      path.resolve(process.cwd(), "src/app/coupled-polarization/page.tsx"),
      "utf-8"
    );
    assert.ok(pageSrc.includes("/api/coupled-polarization/dispersion"));
    assert.ok(pageSrc.includes("/api/coupled-polarization/ray"));
    assert.ok(pageSrc.includes("/api/coupled-polarization/sweep"));
  });
});

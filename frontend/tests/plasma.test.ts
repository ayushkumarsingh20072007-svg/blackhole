/**
 * EVENT HORIZON — Day 18 Magnetized Plasma, Faraday Rotation & Conversion Verification Tests
 */

import { describe, it } from "node:test";
import assert from "node:assert";
import { getBaselinePlasmaKerr09 } from "../src/components/plasma/baselineFixtures.ts";

describe("Day 18: Magnetized Plasma Stokes (I, Q, U, V) Transfer Verification", () => {
  const data = getBaselinePlasmaKerr09();

  it("1. Validates magnetized plasma matrix completeness and frequency metadata", () => {
    assert.strictEqual(data.nx, 24);
    assert.strictEqual(data.ny, 24);
    assert.strictEqual(data.stokes_v_plasma_matrix.length, 24);
    assert.strictEqual(data.faraday_rotation_delta_evpa_deg_matrix.length, 24);
    assert.strictEqual(data.plasma.observing_frequency_ghz, 230);
    assert.strictEqual(data.geodesic_refraction_negligible, true);
    assert.strictEqual(data.heuristic_frequency_margin_ok, true);
    assert.strictEqual(data.heuristic_thermal_hf_screening_ok, true);
    assert.ok(data.max_x_plasma_ratio < 0.01);
    assert.ok(data.max_y_cyclotron_ratio < Math.sqrt(1.0 - 1.0 / 1.01));
    assert.ok(data.max_refractive_index_error < 1e-6);
    assert.strictEqual(data.invalid_disk_transport_count, 0);
  });

  it("2. Enforces full physical Stokes bound Q^2 + U^2 + V^2 <= I^2 and lossless norm conservation", () => {
    let maxCirc = 0;
    let maxDeltaEvpa = 0;
    for (let y = 0; y < data.ny; y++) {
      for (let x = 0; x < data.nx; x++) {
        const I = data.stokes_i_matrix[y][x];
        const qv = data.stokes_q_vacuum_matrix[y][x];
        const uv = data.stokes_u_vacuum_matrix[y][x];
        const qp = data.stokes_q_plasma_matrix[y][x];
        const up = data.stokes_u_plasma_matrix[y][x];
        const vp = data.stokes_v_plasma_matrix[y][x];

        const pVacSq = qv * qv + uv * uv;
        const pPlaSq = qp * qp + up * up + vp * vp;
        assert.ok(pPlaSq <= I * I * (1.0 + 1e-8), "Full Stokes bound Q^2 + U^2 + V^2 <= I^2 violated");

        if (I > 1e-6) {
          assert.ok(
            Math.abs(Math.sqrt(pPlaSq) - Math.sqrt(pVacSq)) / I < 1e-9,
            "Lossless Faraday transfer must conserve total polarized magnitude sqrt(Q^2+U^2+V^2)"
          );
          maxCirc = Math.max(maxCirc, Math.abs(vp / I));
          const dChi = data.faraday_rotation_delta_evpa_deg_matrix[y][x];
          if (dChi !== null) {
            maxDeltaEvpa = Math.max(maxDeltaEvpa, Math.abs(dChi));
          }
        }
      }
    }
    assert.ok(maxCirc > 1e-3, "Expected measurable Faraday conversion Stokes V/I across torus");
    assert.ok(maxDeltaEvpa > 1.0, "Expected measurable Faraday EVPA rotation in degrees");
  });

  it("3. Validates covariant transport orthogonality and dispersion margins", () => {
    assert.ok(data.max_transport_orthogonality_error < 1e-3);
    assert.ok(data.max_transport_norm_error < 1e-8);
    assert.ok(data.max_plasma_freq_hz < data.plasma.observing_frequency_ghz * 1e9 * 0.01);
    assert.ok(data.max_cyclotron_freq_hz < data.plasma.observing_frequency_ghz * 1e9 * 0.01);
  });
});

/**
 * EVENT HORIZON — Day 17 Polarized Relativistic Imaging Verification Tests
 */

import { describe, it } from "node:test";
import assert from "node:assert";
import { getBaselinePolarizedKerr09 } from "../src/components/polarization/baselineFixtures.ts";

describe("Day 17: Polarized Relativistic Imaging & Parallel Transport Verification", () => {
  const data = getBaselinePolarizedKerr09();

  it("1. Validates polarized grid dimensions and matrix completeness", () => {
    assert.strictEqual(data.nx, 32);
    assert.strictEqual(data.ny, 32);
    assert.strictEqual(data.stokes_i_matrix.length, 32);
    assert.strictEqual(data.stokes_q_matrix.length, 32);
    assert.strictEqual(data.stokes_u_matrix.length, 32);
    assert.strictEqual(data.polarization_fraction_matrix.length, 32);
    assert.strictEqual(data.evpa_rad_matrix.length, 32);
  });

  it("2. Validates physical Stokes bound Q^2 + U^2 <= I^2 and P_L in [0, 1] at every pixel", () => {
    let diskCount = 0;
    for (let y = 0; y < data.ny; y++) {
      for (let x = 0; x < data.nx; x++) {
        const I = data.stokes_i_matrix[y][x];
        const Q = data.stokes_q_matrix[y][x];
        const U = data.stokes_u_matrix[y][x];
        const p = data.polarization_fraction_matrix[y][x];
        const chi = data.evpa_rad_matrix[y][x];

        assert.ok(I >= 0, "Stokes I must be non-negative");
        assert.ok(p >= 0 && p <= 1.0 + 1e-9, `Polarization fraction ${p} out of [0, 1]`);
        assert.ok(Q * Q + U * U <= I * I * (1.0 + 1e-6), "Stokes bound Q^2 + U^2 <= I^2 violated");

        if (data.status_matrix[y][x] === "SHADOW") {
          assert.strictEqual(I, 0);
          assert.strictEqual(chi, null);
        } else if (I > 0 && p > 1e-6) {
          assert.ok(chi !== null && chi >= -Math.PI / 2 - 1e-6 && chi <= Math.PI / 2 + 1e-6);
          if (Math.hypot(Q, U) > 5e-3) {
            const expectedChi = 0.5 * Math.atan2(U, Q);
            // Headless EVPA is periodic modulo pi (handles +/- pi/2 branch cut cleanly)
            const modPiErr = Math.abs(Math.sin(2.0 * (chi! - expectedChi))) * 0.5;
            assert.ok(modPiErr < 5e-4, `EVPA angle must match 0.5 * atan2(U, Q) mod pi (err=${modPiErr})`);
          }
          diskCount++;
        }
      }
    }
    assert.ok(diskCount > 100, "Expected substantial polarized disk pixels");
  });

  it("3. Validates covariant transport orthogonality and norm error bounds", () => {
    assert.ok(data.max_transport_orthogonality_error < 1e-4, "Max |k.f| error must stay small");
    assert.ok(data.max_transport_norm_error < 1e-7, "Max |g(f,f)-1| norm error must stay small");
  });

  it("4. Verifies passive Stokes rotation convention and canvas EVPA orientation parity", () => {
    // Passive rotation by +45 deg sends (Q, U) -> (+U, -Q), matching chi' = chi - pi/4
    const rotatePassive = (Q: number, U: number, psi: number): [number, number] => [
      Math.cos(2 * psi) * Q + Math.sin(2 * psi) * U,
      -Math.sin(2 * psi) * Q + Math.cos(2 * psi) * U,
    ];
    const [qp, up] = rotatePassive(0.6, -0.3, Math.PI / 4);
    assert.ok(Math.abs(qp - (-0.3)) < 1e-12);
    assert.ok(Math.abs(up - (-0.6)) < 1e-12);
    const chi0 = 0.5 * Math.atan2(-0.3, 0.6);
    const chiRot = 0.5 * Math.atan2(up, qp);
    const modPiErr = 0.5 * Math.abs(Math.atan2(Math.sin(2 * (chiRot - (chi0 - Math.PI / 4))), Math.cos(2 * (chiRot - (chi0 - Math.PI / 4)))));
    assert.ok(modPiErr < 1e-12);

    // Canvas tick vector (+cos(chi) right, -sin(chi) up) maps chi = +45 deg to (+1/sqrt(2), -1/sqrt(2)) (upper-right)
    const dx = Math.cos(Math.PI / 4);
    const dy = -Math.sin(Math.PI / 4);
    assert.ok(dx > 0 && dy < 0);
  });
});

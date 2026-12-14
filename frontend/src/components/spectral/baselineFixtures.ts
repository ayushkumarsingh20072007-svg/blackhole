/**
 * EVENT HORIZON — Baseline Offline Spectral Imaging Fixtures
 * Pre-computed via the Python Day 16 relativistic spectral ray-tracing engine
 * (72x72 rays x 25 energy bins, FOV [-22.8, +22.8] rg).
 */

import type { SpectralCubeResult } from "./types.ts";
import { BASELINE_SPECTRAL_RAW } from "./baseline_spectral_kerr_09.ts";
import { BASELINE_SCHWARZSCHILD_RAW } from "./baseline_schwarzschild_00.ts";

export const BASELINE_SPECTRAL_CUBE: SpectralCubeResult = {
  ...(BASELINE_SPECTRAL_RAW as unknown as SpectralCubeResult),
  isOfflineFallback: true,
};

export const BASELINE_SCHWARZSCHILD_CUBE: SpectralCubeResult & { r_isco_rg: number } = {
  ...(BASELINE_SCHWARZSCHILD_RAW as unknown as SpectralCubeResult & { r_isco_rg: number }),
  isOfflineFallback: true,
};

export function getBaselineSpectralCube(): SpectralCubeResult {
  return BASELINE_SPECTRAL_CUBE;
}

export function getBaselineSchwarzschildSpectrum(): SpectralCubeResult & { r_isco_rg: number } {
  return BASELINE_SCHWARZSCHILD_CUBE;
}

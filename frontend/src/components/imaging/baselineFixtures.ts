/**
 * EVENT HORIZON — Baseline Offline Imaging Fixtures
 * Verified pre-computed 2D ray-traced relativistic images
 * for seamless offline operation and fallback when API is disconnected.
 */

import type { ImagingResult } from "./types.ts";
import { BASELINE_KERR_RAW } from "./baseline_kerr_09.ts";

export const BASELINE_KERR_IMAGE: ImagingResult = {
  ...(BASELINE_KERR_RAW as unknown as ImagingResult),
  isOfflineFallback: true,
};

export function getBaselineKerrImaging(): ImagingResult {
  return BASELINE_KERR_IMAGE;
}

export function getFallbackImage(a_star: number = 0.9): ImagingResult {
  return {
    ...BASELINE_KERR_IMAGE,
    a_star,
    isOfflineFallback: true,
  };
}

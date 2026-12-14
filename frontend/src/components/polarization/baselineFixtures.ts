import type { PolarizationImageResult } from "./types";
import { BASELINE_POLARIZED_KERR_09 } from "./baseline_polarized_kerr_09.ts";

export function getBaselinePolarizedKerr09(): PolarizationImageResult {
  return BASELINE_POLARIZED_KERR_09 as unknown as PolarizationImageResult;
}

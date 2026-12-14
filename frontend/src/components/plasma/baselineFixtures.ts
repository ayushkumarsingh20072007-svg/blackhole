import baselineJson from "./baseline_plasma_kerr_09.json" with { type: "json" };
import type { MagnetizedPlasmaImageResult } from "./types";

export function getBaselinePlasmaKerr09(): MagnetizedPlasmaImageResult {
  return baselineJson as unknown as MagnetizedPlasmaImageResult;
}

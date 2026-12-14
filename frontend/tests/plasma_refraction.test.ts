/**
 * EVENT HORIZON — Day 19 Plasma Refraction & Magnetoionic Ray Tracing Frontend Tests
 */

import { describe, it } from "node:test";
import assert from "node:assert";
import fs from "node:fs";
import path from "node:path";
import {
  computeBundleImpactParametersRs,
  formatFrequencyHz,
} from "../src/components/plasma_refraction/types.ts";

describe("Day 19: Plasma Refraction & Magnetoionic UI Utilities & Scientific Honesty", () => {
  it("1. Formats physical SI frequency ranges accurately", () => {
    assert.strictEqual(formatFrequencyHz(1.4e9), "1.400 GHz");
    assert.strictEqual(formatFrequencyHz(89.8e6), "89.80 MHz");
    assert.strictEqual(formatFrequencyHz(45.0e3), "45.00 kHz");
    assert.strictEqual(formatFrequencyHz(500), "500.0 Hz");
    assert.strictEqual(formatFrequencyHz(-1), "—");
  });

  it("2. Generates bounded monotonic impact parameter bundles centered on active ray", () => {
    const bun = computeBundleImpactParametersRs(3.35);
    assert.ok(bun.includes(3.35));
    assert.ok(bun.length <= 8);
    for (let i = 1; i < bun.length; i++) {
      assert.ok(bun[i] > bun[i - 1], "Bundle impact parameters must be strictly sorted");
    }

    const clampedLow = computeBundleImpactParametersRs(0.1);
    assert.ok(clampedLow.includes(1.5));
  });

  it("3. Ensures /plasma-refraction components contain no hardcoded simulation fixtures", () => {
    const dir = path.resolve(process.cwd(), "src/components/plasma_refraction");
    const files = fs.readdirSync(dir);
    assert.strictEqual(
      files.some((f) => f.toLowerCase().includes("fixture") || f.toLowerCase().includes("baseline")),
      false,
      "Day 19 UI must derive values exclusively from live backend physics calls"
    );

    const pageSrc = fs.readFileSync(
      path.resolve(process.cwd(), "src/app/plasma-refraction/page.tsx"),
      "utf-8"
    );
    assert.ok(pageSrc.includes("/api/plasma-refraction/dispersion"));
    assert.ok(pageSrc.includes("/api/plasma-refraction/magnetoionic"));
    assert.ok(pageSrc.includes("/api/plasma-refraction/ray"));
    assert.ok(pageSrc.includes("/api/plasma-refraction/bundle"));
  });
});

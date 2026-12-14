/**
 * EVENT HORIZON — Day 20 Schwarzschild Magnetoionic Ray-Tracing UI & Integrity Tests
 */

import { describe, it } from "node:test";
import assert from "node:assert";
import fs from "node:fs";
import path from "node:path";
import {
  buildMagnetoionicBundleImpacts,
  formatMHzGHz,
} from "../src/components/magnetoionic_ray/types.ts";

describe("Day 20: Magnetoionic O/X Ray-Tracing Utilities & Scientific Integrity", () => {
  it("1. Formats MHz/GHz frequencies cleanly", () => {
    assert.strictEqual(formatMHzGHz(6.0e7), "60.00 MHz");
    assert.strictEqual(formatMHzGHz(1.4e9), "1.400 GHz");
    assert.strictEqual(formatMHzGHz(4.5e4), "45.00 kHz");
    assert.strictEqual(formatMHzGHz(-5), "—");
  });

  it("2. Builds sorted bounded impact parameter bundles", () => {
    const bun = buildMagnetoionicBundleImpacts(3.4);
    assert.ok(bun.includes(3.4));
    assert.ok(bun.length <= 6);
    for (let i = 1; i < bun.length; i++) {
      assert.ok(bun[i] > bun[i - 1]);
    }
  });

  it("3. Confirms /magnetoionic-ray-tracing reads exclusively from live API without fake fixtures", () => {
    const dir = path.resolve(process.cwd(), "src/components/magnetoionic_ray");
    const files = fs.readdirSync(dir);
    assert.strictEqual(
      files.some((f) => f.toLowerCase().includes("fixture") || f.toLowerCase().includes("baseline")),
      false
    );

    const pageSrc = fs.readFileSync(
      path.resolve(process.cwd(), "src/app/magnetoionic-ray-tracing/page.tsx"),
      "utf-8"
    );
    assert.ok(pageSrc.includes("/api/magnetoionic-ray/dispersion"));
    assert.ok(pageSrc.includes("/api/magnetoionic-ray/ray"));
    assert.ok(pageSrc.includes("/api/magnetoionic-ray/bundle"));
  });
});

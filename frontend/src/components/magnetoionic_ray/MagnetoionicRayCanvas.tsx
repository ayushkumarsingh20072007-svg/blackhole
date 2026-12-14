"use client";

import React, { useEffect, useRef } from "react";
import type {
  Day20BundleResponse,
  Day20IsotropicBaseline,
  Day20RayComparisonResponse,
  Day20RayPayload,
} from "./types";

interface MagnetoionicRayCanvasProps {
  rayComparison: Day20RayComparisonResponse | null;
  bundle: Day20BundleResponse | null;
  showBundle: boolean;
  isLoading: boolean;
}

function drawCartesianRay(
  ctx: CanvasRenderingContext2D,
  xRg: number[],
  yRg: number[],
  cx: number,
  cy: number,
  scalePxPerRg: number,
  color: string,
  width: number,
  dashed: boolean
) {
  if (!xRg || !yRg || xRg.length < 2) return;
  ctx.save();
  ctx.beginPath();
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  if (dashed) ctx.setLineDash([5, 4]);
  for (let i = 0; i < xRg.length; i++) {
    const px = cx + xRg[i] * scalePxPerRg;
    const py = cy - yRg[i] * scalePxPerRg;
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  }
  ctx.stroke();

  const last = xRg.length - 1;
  ctx.setLineDash([]);
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(cx + xRg[last] * scalePxPerRg, cy - yRg[last] * scalePxPerRg, dashed ? 2.5 : 4, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function drawPolarBaseline(
  ctx: CanvasRenderingContext2D,
  iso: Day20IsotropicBaseline,
  cx: number,
  cy: number,
  scalePxPerRg: number
) {
  const { phi_rad, radius_rg } = iso.samples;
  if (!phi_rad || !radius_rg || phi_rad.length < 2) return;
  const xRg = radius_rg.map((r, idx) => r * Math.cos(phi_rad[idx]));
  const yRg = radius_rg.map((r, idx) => r * Math.sin(phi_rad[idx]));
  drawCartesianRay(ctx, xRg, yRg, cx, cy, scalePxPerRg, "rgba(148, 163, 184, 0.72)", 1.6, true);
}

export default function MagnetoionicRayCanvas({
  rayComparison,
  bundle,
  showBundle,
  isLoading,
}: MagnetoionicRayCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const width = canvas.width;
    const height = canvas.height;
    const cx = width / 2;
    const cy = height / 2;

    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = "#030712";
    ctx.fillRect(0, 0, width, height);

    const viewMaxRg = Math.min(
      52.0,
      Math.max(24.0, (rayComparison?.primary_ray.starting_radius_rg ?? 50.0) * 0.56)
    );
    const scalePxPerRg = (Math.min(width, height) * 0.44) / viewMaxRg;

    // Subtle magnetized plasma corona halo
    const grad = ctx.createRadialGradient(cx, cy, 2.0 * scalePxPerRg, cx, cy, 24.0 * scalePxPerRg);
    grad.addColorStop(0.0, "rgba(56, 189, 248, 0.16)");
    grad.addColorStop(0.45, "rgba(244, 63, 94, 0.08)");
    grad.addColorStop(1.0, "rgba(3, 7, 18, 0.0)");
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(cx, cy, 24.0 * scalePxPerRg, 0, Math.PI * 2);
    ctx.fill();

    // Radial grid rings every 10 r_g
    ctx.strokeStyle = "rgba(51, 65, 85, 0.42)";
    ctx.lineWidth = 1;
    for (const rRing of [10, 20, 30, 40]) {
      if (rRing > viewMaxRg) continue;
      ctx.beginPath();
      ctx.arc(cx, cy, rRing * scalePxPerRg, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Axes
    ctx.strokeStyle = "rgba(51, 65, 85, 0.35)";
    ctx.beginPath();
    ctx.moveTo(0, cy);
    ctx.lineTo(width, cy);
    ctx.moveTo(cx, 0);
    ctx.lineTo(cx, height);
    ctx.stroke();

    // Vacuum photon sphere reference r = 3 r_g
    ctx.save();
    ctx.setLineDash([5, 5]);
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.arc(cx, cy, 3.0 * scalePxPerRg, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    // Multi-ray O vs X bundle
    if (showBundle && bundle) {
      for (const rO of bundle.o_rays) {
        drawCartesianRay(
          ctx,
          rO.samples.x_rg,
          rO.samples.y_rg,
          cx,
          cy,
          scalePxPerRg,
          "rgba(56, 189, 248, 0.45)",
          1.4,
          false
        );
      }
      for (const rX of bundle.x_rays) {
        drawCartesianRay(
          ctx,
          rX.samples.x_rg,
          rX.samples.y_rg,
          cx,
          cy,
          scalePxPerRg,
          "rgba(244, 63, 94, 0.45)",
          1.4,
          true
        );
      }
    }

    // Day 19 isotropic reference (B=0 limit)
    if (rayComparison?.isotropic_ray) {
      drawPolarBaseline(ctx, rayComparison.isotropic_ray, cx, cy, scalePxPerRg);
    }

    // Highlight O-mode (cyan solid) and X-mode (rose solid)
    const primary = rayComparison?.primary_ray;
    const comp = rayComparison?.complementary_ray;
    const raysToDraw: Day20RayPayload[] = [];
    if (comp) raysToDraw.push(comp);
    if (primary) raysToDraw.push(primary);

    for (const r of raysToDraw) {
      const color = r.mode === "O" ? "#38bdf8" : "#fb7185";
      drawCartesianRay(ctx, r.samples.x_rg, r.samples.y_rg, cx, cy, scalePxPerRg, color, 2.8, false);
    }

    // Event Horizon r_s = 2 r_g
    ctx.fillStyle = "#000000";
    ctx.strokeStyle = "#f97316";
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.arc(cx, cy, 2.0 * scalePxPerRg, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Legend
    ctx.font = "11px monospace";
    ctx.fillStyle = "#38bdf8";
    ctx.fillText("O-mode Anisotropic Ray", 14, height - 52);
    ctx.fillStyle = "#fb7185";
    ctx.fillText("X-mode Anisotropic Ray", 14, height - 35);
    ctx.fillStyle = "#94a3b8";
    ctx.fillText("--- Day 19 Isotropic (B=0)", 14, height - 18);
  }, [rayComparison, bundle, showBundle]);

  const outPlane = rayComparison?.primary_ray.max_out_of_plane_rad ?? 0.0;

  return (
    <div className="relative rounded-2xl border border-slate-800/90 bg-slate-950/90 overflow-hidden shadow-2xl">
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 border-b border-slate-800/80 bg-slate-900/60">
        <div className="flex items-center gap-2 text-xs font-mono text-slate-300">
          <span className="inline-block w-2 h-2 rounded-full bg-rose-400" />
          <span>SCHWARZSCHILD ANISOTROPIC O/X RAY PROJECTION (r/r_g)</span>
        </div>
        <div className="flex items-center gap-3 text-[11px] font-mono">
          <span className="text-sky-300">Cyan: O-mode</span>
          <span className="text-rose-300">Rose: X-mode</span>
          {outPlane > 1e-4 && (
            <span className="px-2 py-0.5 rounded bg-violet-500/20 border border-violet-400/40 text-violet-200">
              3D Out-of-Plane: {(outPlane * 180 / Math.PI).toFixed(2)} deg
            </span>
          )}
        </div>
      </div>

      <div className="relative flex items-center justify-center bg-slate-950 p-2">
        <canvas
          ref={canvasRef}
          width={680}
          height={460}
          aria-label="Schwarzschild O-mode versus X-mode anisotropic magnetoionic ray trajectories"
          className="w-full max-w-[680px] h-auto rounded-lg"
        />
        {isLoading && (
          <div className="absolute inset-0 flex items-center justify-center bg-slate-950/60 backdrop-blur-[1px]">
            <div className="px-4 py-2 rounded-lg border border-sky-500/40 bg-slate-900/90 text-xs font-mono text-sky-200">
              Integrating 6D Magnetoionic Hamiltonian DOP853...
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

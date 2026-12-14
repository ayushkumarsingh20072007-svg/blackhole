"use client";

import React, { useEffect, useRef } from "react";
import type { PlasmaBundleResponse, PlasmaRayComparisonResponse, PlasmaRayPayload } from "./types";

interface PlasmaRefractionCanvasProps {
  rayComparison: PlasmaRayComparisonResponse | null;
  bundle: PlasmaBundleResponse | null;
  showBundle: boolean;
  isLoading: boolean;
}

function drawPolarRay(
  ctx: CanvasRenderingContext2D,
  ray: PlasmaRayPayload,
  cx: number,
  cy: number,
  scalePxPerRg: number,
  strokeStyle: string,
  lineWidth: number,
  dashed: boolean
) {
  const { phi_rad, radius_rg } = ray.samples;
  if (!phi_rad || !radius_rg || phi_rad.length < 2) return;

  ctx.save();
  ctx.beginPath();
  ctx.strokeStyle = strokeStyle;
  ctx.lineWidth = lineWidth;
  if (dashed) {
    ctx.setLineDash([6, 4]);
  }
  for (let i = 0; i < phi_rad.length; i++) {
    const r = radius_rg[i];
    const phi = phi_rad[i];
    const px = cx + r * scalePxPerRg * Math.cos(phi);
    const py = cy - r * scalePxPerRg * Math.sin(phi);
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  }
  ctx.stroke();

  const lastIdx = phi_rad.length - 1;
  const ex = cx + radius_rg[lastIdx] * scalePxPerRg * Math.cos(phi_rad[lastIdx]);
  const ey = cy - radius_rg[lastIdx] * scalePxPerRg * Math.sin(phi_rad[lastIdx]);
  ctx.setLineDash([]);
  ctx.fillStyle = strokeStyle;
  ctx.beginPath();
  ctx.arc(ex, ey, dashed ? 3 : 4, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

export default function PlasmaRefractionCanvas({
  rayComparison,
  bundle,
  showBundle,
  isLoading,
}: PlasmaRefractionCanvasProps) {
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
      Math.max(24.0, (rayComparison?.plasma_ray.starting_radius_rg ?? 50.0) * 0.56)
    );
    const scalePxPerRg = (Math.min(width, height) * 0.44) / viewMaxRg;

    // Subtle plasma halo shading around black hole
    const haloGrad = ctx.createRadialGradient(cx, cy, 2.0 * scalePxPerRg, cx, cy, 22.0 * scalePxPerRg);
    haloGrad.addColorStop(0.0, "rgba(14, 165, 233, 0.24)");
    haloGrad.addColorStop(0.35, "rgba(6, 182, 212, 0.09)");
    haloGrad.addColorStop(1.0, "rgba(3, 7, 18, 0.0)");
    ctx.fillStyle = haloGrad;
    ctx.beginPath();
    ctx.arc(cx, cy, 22.0 * scalePxPerRg, 0, Math.PI * 2);
    ctx.fill();

    // Polar reference rings every 10 r_g
    ctx.strokeStyle = "rgba(51, 65, 85, 0.45)";
    ctx.lineWidth = 1;
    for (const ringRg of [10, 20, 30, 40]) {
      if (ringRg > viewMaxRg) continue;
      ctx.beginPath();
      ctx.arc(cx, cy, ringRg * scalePxPerRg, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Crosshairs
    ctx.strokeStyle = "rgba(51, 65, 85, 0.35)";
    ctx.beginPath();
    ctx.moveTo(0, cy);
    ctx.lineTo(width, cy);
    ctx.moveTo(cx, 0);
    ctx.lineTo(cx, height);
    ctx.stroke();

    // Vacuum photon sphere r = 3 r_g
    ctx.save();
    ctx.setLineDash([5, 5]);
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.arc(cx, cy, 3.0 * scalePxPerRg, 0, Math.PI * 2);
    ctx.stroke();

    // Plasma-modified photon sphere if different and resolved
    const plasmaPhRg = rayComparison?.plasma_ray.photon_sphere_rg;
    if (plasmaPhRg !== null && plasmaPhRg !== undefined && Math.abs(plasmaPhRg - 3.0) > 1e-3) {
      ctx.strokeStyle = "#34d399";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(cx, cy, plasmaPhRg * scalePxPerRg, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();

    // Optional multi-ray bundle comparison
    if (showBundle && bundle) {
      for (const vRay of bundle.vacuum_rays) {
        drawPolarRay(ctx, vRay, cx, cy, scalePxPerRg, "rgba(56, 189, 248, 0.42)", 1.3, true);
      }
      for (const pRay of bundle.plasma_rays) {
        const col =
          pRay.trajectory_type === "CAPTURED"
            ? "rgba(244, 63, 94, 0.72)"
            : "rgba(251, 146, 60, 0.80)";
        drawPolarRay(ctx, pRay, cx, cy, scalePxPerRg, col, 1.8, false);
      }
    }

    // Primary selected vacuum vs plasma ray
    if (rayComparison?.vacuum_ray) {
      drawPolarRay(ctx, rayComparison.vacuum_ray, cx, cy, scalePxPerRg, "#38bdf8", 2.2, true);
    }
    if (rayComparison?.plasma_ray) {
      const pRay = rayComparison.plasma_ray;
      const col = pRay.trajectory_type === "CAPTURED" ? "#fb7185" : "#fbbf24";
      drawPolarRay(ctx, pRay, cx, cy, scalePxPerRg, col, 2.8, false);
    }

    // Event Horizon r_s = 2 r_g
    ctx.fillStyle = "#000000";
    ctx.strokeStyle = "#f97316";
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.arc(cx, cy, 2.0 * scalePxPerRg, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Minimalist HUD legend inside canvas bottom-left
    ctx.font = "11px monospace";
    ctx.fillStyle = "#e2e8f0";
    ctx.fillText("r_s = 2 r_g Horizon", 14, height - 52);
    ctx.fillStyle = "#38bdf8";
    ctx.fillText("--- Vacuum GR Null Geodesic", 14, height - 35);
    ctx.fillStyle = "#fbbf24";
    ctx.fillText("--- Cold Plasma Hamiltonian Ray", 14, height - 18);
  }, [rayComparison, bundle, showBundle]);

  return (
    <div className="relative rounded-2xl border border-slate-800/90 bg-slate-950/90 overflow-hidden shadow-2xl">
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 border-b border-slate-800/80 bg-slate-900/60">
        <div className="flex items-center gap-2 text-xs font-mono text-slate-300">
          <span className="inline-block w-2 h-2 rounded-full bg-amber-400" />
          <span>SCHWARZSCHILD EQUATORIAL PLANE (X = r/r_g)</span>
        </div>
        <div className="flex items-center gap-3 text-[11px] font-mono text-slate-400">
          <span className="text-sky-300">Cyan Dashed: Vacuum (n=1)</span>
          <span className="text-amber-300">Amber Solid: Plasma Ray</span>
          <span className="text-emerald-300">Green Ring: x_ph(omega)</span>
        </div>
      </div>

      <div className="relative flex items-center justify-center bg-slate-950 p-2">
        <canvas
          ref={canvasRef}
          width={680}
          height={460}
          aria-label="Equatorial Schwarzschild vacuum versus cold isotropic plasma ray trajectory map"
          className="w-full max-w-[680px] h-auto rounded-lg"
        />
        {isLoading && (
          <div className="absolute inset-0 flex items-center justify-center bg-slate-950/60 backdrop-blur-[1px]">
            <div className="px-4 py-2 rounded-lg border border-cyan-500/40 bg-slate-900/90 text-xs font-mono text-cyan-200">
              Integrating Cold-Plasma Hamiltonian DOP853...
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

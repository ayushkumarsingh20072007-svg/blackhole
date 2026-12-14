"use client";

import React, { useEffect, useRef, useState } from "react";
import { Compass, Crosshair, Eye, Layers, Sparkles } from "lucide-react";
import type { PolarizationImageResult, PolarizationViewChannel, PolarizedPixelProbe } from "./types";

interface PolarizationCanvasProps {
  result: PolarizationImageResult | null;
  channel: PolarizationViewChannel;
  selectedPixel: PolarizedPixelProbe | null;
  onSelectPixel: (probe: PolarizedPixelProbe) => void;
  isLoading: boolean;
  renderProgress: number;
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0);
  return t * t * (3.0 - 2.0 * t);
}

function cubicSample(p0: number, p1: number, p2: number, p3: number, t: number): number {
  const t2 = t * t;
  const t3 = t2 * t;
  const val =
    0.5 *
    (2 * p1 +
      (-p0 + p2) * t +
      (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
      (-p0 + 3 * p1 - 3 * p2 + p3) * t3);
  return Math.max(0.0, val);
}

function bicubicSample(mat: number[][], fx: number, fy: number, nx: number, ny: number): number {
  const ix = Math.floor(fx);
  const iy = Math.floor(fy);
  const tx = fx - ix;
  const ty = fy - iy;
  const rows: number[] = [];
  for (let dy = -1; dy <= 2; dy++) {
    const y = clamp(iy + dy, 0, ny - 1);
    const row = mat[y];
    rows.push(
      cubicSample(
        row[clamp(ix - 1, 0, nx - 1)],
        row[clamp(ix, 0, nx - 1)],
        row[clamp(ix + 1, 0, nx - 1)],
        row[clamp(ix + 2, 0, nx - 1)],
        tx
      )
    );
  }
  return cubicSample(rows[0], rows[1], rows[2], rows[3], ty);
}

function bilinearSample(mat: number[][], fx: number, fy: number, nx: number, ny: number): number {
  const x0 = clamp(Math.floor(fx), 0, nx - 1);
  const y0 = clamp(Math.floor(fy), 0, ny - 1);
  const x1 = Math.min(nx - 1, x0 + 1);
  const y1 = Math.min(ny - 1, y0 + 1);
  const tx = fx - x0;
  const ty = fy - y0;
  return (
    (mat[y0][x0] * (1 - tx) + mat[y0][x1] * tx) * (1 - ty) +
    (mat[y1][x0] * (1 - tx) + mat[y1][x1] * tx) * ty
  );
}

function intensityFireColor(normI: number): [number, number, number] {
  const t = Math.pow(clamp(normI, 0.0, 1.0), 0.42);
  if (t <= 1e-4) return [6, 9, 18];
  if (t > 0.72) {
    const u = (t - 0.72) / 0.28;
    return [255, Math.round(215 + 40 * u), Math.round(135 + 115 * u)];
  }
  if (t > 0.34) {
    const u = (t - 0.34) / 0.38;
    return [255, Math.round(115 + 100 * u), Math.round(25 + 110 * u)];
  }
  const u = t / 0.34;
  return [Math.round(8 + 247 * u), Math.round(10 + 105 * u), Math.round(20 + 5 * u)];
}

function polFractionColor(pFrac: number): [number, number, number] {
  const p = clamp(pFrac, 0.0, 1.0);
  // Teal-emerald -> electric cyan -> bright cream for high polarization fraction P_L
  const r = Math.round(18 + 225 * Math.pow(p, 1.55));
  const g = Math.round(45 + 205 * Math.pow(p, 0.85));
  const b = Math.round(95 + 155 * Math.sin(p * Math.PI * 0.65 + 0.35));
  return [clamp(r, 0, 255), clamp(g, 0, 255), clamp(b, 0, 255)];
}

function signedStokesColor(normSigned: number): [number, number, number] {
  // Diverging blue/cyan (< 0) -> dark neutral (0) -> warm amber/magenta (> 0)
  const v = clamp(normSigned, -1.0, 1.0);
  const mag = Math.pow(Math.abs(v), 0.55);
  if (v >= 0) {
    return [Math.round(12 + 243 * mag), Math.round(14 + 135 * mag), Math.round(26 + 40 * mag)];
  }
  return [Math.round(12 + 45 * mag), Math.round(14 + 185 * mag), Math.round(26 + 229 * mag)];
}

function cyclicEvpaColor(cos2chi: number, sin2chi: number): [number, number, number] {
  const ph = Math.atan2(sin2chi, cos2chi); // in [-pi, pi] corresponding to 2*chi
  const r = Math.round(128 + 120 * Math.cos(ph));
  const g = Math.round(128 + 120 * Math.cos(ph - 2.0943951));
  const b = Math.round(128 + 120 * Math.cos(ph + 2.0943951));
  return [clamp(r, 0, 255), clamp(g, 0, 255), clamp(b, 0, 255)];
}

export default function PolarizationCanvas({
  result,
  channel,
  selectedPixel,
  onSelectPixel,
  isLoading,
  renderProgress,
}: PolarizationCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [showVectors, setShowVectors] = useState<boolean>(true);
  const [hoveredPixel, setHoveredPixel] = useState<PolarizedPixelProbe | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !result) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const nx = result.nx;
    const ny = result.ny;
    const W = canvas.width;
    const H = canvas.height;
    const img = ctx.createImageData(W, H);

    const shadowGrid = Array.from({ length: ny }, (_, r) =>
      Array.from({ length: nx }, (__, c) => (result.status_matrix[r][c] === "SHADOW" ? 1.0 : 0.0))
    );
    const diskMask = Array.from({ length: ny }, (_, r) =>
      Array.from({ length: nx }, (__, c) => (result.stokes_i_matrix[r][c] > 0.0 ? 1.0 : 0.0))
    );

    let maxI = 1e-30;
    let maxAbsQU = 1e-30;
    for (let r = 0; r < ny; r++) {
      for (let c = 0; c < nx; c++) {
        maxI = Math.max(maxI, result.stokes_i_matrix[r][c]);
        maxAbsQU = Math.max(
          maxAbsQU,
          Math.abs(result.stokes_q_matrix[r][c]),
          Math.abs(result.stokes_u_matrix[r][c])
        );
      }
    }

    for (let py = 0; py < H; py++) {
      const fy = (py / Math.max(1, H - 1)) * (ny - 1);
      for (let px = 0; px < W; px++) {
        const fx = (px / Math.max(1, W - 1)) * (nx - 1);
        const sa = smoothstep(0.4, 0.6, bilinearSample(shadowGrid, fx, fy, nx, ny));
        const dm = bilinearSample(diskMask, fx, fy, nx, ny);
        const iv = bicubicSample(result.stokes_i_matrix, fx, fy, nx, ny);

        let rCol = 6;
        let gCol = 9;
        let bCol = 18;

        if (sa < 0.999 && (dm > 0.08 || iv > 1e-8)) {
          const edgeFade = smoothstep(0.05, 0.45, dm);
          let rr = 6;
          let gg = 9;
          let bb = 18;
          if (channel === "stokes_i_ticks") {
            [rr, gg, bb] = intensityFireColor(iv / maxI);
          } else if (channel === "pol_fraction") {
            const pEst = bilinearSample(result.polarization_fraction_matrix, fx, fy, nx, ny);
            [rr, gg, bb] = polFractionColor(pEst);
          } else if (channel === "evpa_map") {
            const qv = bilinearSample(result.stokes_q_matrix, fx, fy, nx, ny);
            const uv = bilinearSample(result.stokes_u_matrix, fx, fy, nx, ny);
            if (Math.hypot(qv, uv) > 1e-12 * maxI) {
              [rr, gg, bb] = cyclicEvpaColor(qv, uv);
            } else {
              [rr, gg, bb] = [28, 36, 52];
            }
          } else if (channel === "stokes_q") {
            const qv = bilinearSample(result.stokes_q_matrix, fx, fy, nx, ny);
            [rr, gg, bb] = signedStokesColor(qv / maxAbsQU);
          } else {
            const uv = bilinearSample(result.stokes_u_matrix, fx, fy, nx, ny);
            [rr, gg, bb] = signedStokesColor(uv / maxAbsQU);
          }
          rCol = Math.round(rCol + (rr - rCol) * edgeFade);
          gCol = Math.round(gCol + (gg - gCol) * edgeFade);
          bCol = Math.round(bCol + (bb - bCol) * edgeFade);
        }

        rCol = Math.round(rCol * (1.0 - sa));
        gCol = Math.round(gCol * (1.0 - sa));
        bCol = Math.round(bCol * (1.0 - sa));

        const idx = (py * W + px) * 4;
        img.data[idx] = rCol;
        img.data[idx + 1] = gCol;
        img.data[idx + 2] = bCol;
        img.data[idx + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);

    // Draw computed EVPA polarization direction ticks directly from parallel-transported evpa_rad_matrix
    if (showVectors) {
      ctx.save();
      const stride = Math.max(1, Math.round(nx / 20));
      const baseLen = (W / Math.max(16, nx)) * 0.72;
      ctx.lineCap = "round";

      for (let r = 0; r < ny; r += stride) {
        for (let c = 0; c < nx; c += stride) {
          const evpa = result.evpa_rad_matrix[r][c];
          const pFrac = result.polarization_fraction_matrix[r][c];
          const stI = result.stokes_i_matrix[r][c];
          const status = result.status_matrix[r][c];
          if (evpa === null || pFrac <= 1e-6 || stI <= 0.015 * maxI || status === "SHADOW") {
            continue;
          }

          const cx = (c / Math.max(1, nx - 1)) * W;
          const cy = (r / Math.max(1, ny - 1)) * H;
          // Screen convention: +alpha right (+x), +beta up (-y in HTML5 Canvas)
          const dx = Math.cos(evpa);
          const dy = -Math.sin(evpa);
          const halfLen = baseLen * (0.45 + 0.75 * pFrac) * (0.55 + 0.45 * Math.pow(stI / maxI, 0.3));

          ctx.strokeStyle = "rgba(2, 6, 23, 0.75)";
          ctx.lineWidth = 3.1;
          ctx.beginPath();
          ctx.moveTo(cx - dx * halfLen, cy - dy * halfLen);
          ctx.lineTo(cx + dx * halfLen, cy + dy * halfLen);
          ctx.stroke();

          ctx.strokeStyle = channel === "stokes_i_ticks" ? "#38bdf8" : "#f8fafc";
          ctx.lineWidth = 1.65;
          ctx.beginPath();
          ctx.moveTo(cx - dx * halfLen, cy - dy * halfLen);
          ctx.lineTo(cx + dx * halfLen, cy + dy * halfLen);
          ctx.stroke();
        }
      }
      ctx.restore();
    }

    const active = hoveredPixel || selectedPixel;
    if (active) {
      const px = (active.pixel_x / Math.max(1, nx - 1)) * W;
      const py = (active.pixel_y / Math.max(1, ny - 1)) * H;
      ctx.save();
      ctx.strokeStyle = "#f59e0b";
      ctx.lineWidth = 2.0;
      ctx.beginPath();
      ctx.arc(px, py, 7, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }
  }, [result, channel, showVectors, hoveredPixel, selectedPixel]);

  const buildProbe = (e: React.MouseEvent<HTMLCanvasElement>): PolarizedPixelProbe | null => {
    if (!result || !canvasRef.current) return null;
    const rect = canvasRef.current.getBoundingClientRect();
    const rx = (e.clientX - rect.left) / Math.max(1, rect.width);
    const ry = (e.clientY - rect.top) / Math.max(1, rect.height);
    const ix = clamp(Math.round(rx * (result.nx - 1)), 0, result.nx - 1);
    const iy = clamp(Math.round(ry * (result.ny - 1)), 0, result.ny - 1);

    return {
      pixel_x: ix,
      pixel_y: iy,
      alpha_rg: result.alphas[ix],
      beta_rg: result.betas[iy],
      status: result.status_matrix[iy][ix],
      disk_radius_rg: result.disk_radius_matrix[iy][ix],
      frequency_shift_g: result.redshift_matrix[iy][ix],
      dominant_order: result.order_matrix[iy][ix],
      stokes_i: result.stokes_i_matrix[iy][ix],
      stokes_q: result.stokes_q_matrix[iy][ix],
      stokes_u: result.stokes_u_matrix[iy][ix],
      polarization_fraction: result.polarization_fraction_matrix[iy][ix],
      evpa_rad: result.evpa_rad_matrix[iy][ix],
      evpa_deg: result.evpa_deg_matrix[iy][ix],
    };
  };

  const currentProbe = hoveredPixel || selectedPixel;

  const channelLabel: Record<PolarizationViewChannel, string> = {
    stokes_i_ticks: "Stokes Total Intensity I + EVPA Vectors",
    pol_fraction: "Linear Polarization Fraction P_L = √(Q²+U²) / I",
    evpa_map: "Electric Vector Position Angle χ ∈ [-90°, +90°]",
    stokes_q: "Stokes Q (Horizontal + vs Vertical −)",
    stokes_u: "Stokes U (+45° + vs −45° −)",
  };

  return (
    <div className="rounded-2xl bg-slate-950/90 border border-slate-800/90 p-4 space-y-3 shadow-2xl">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-800/70">
        <div className="flex items-center gap-2 text-xs font-mono">
          <Sparkles className="w-4 h-4 text-sky-400" />
          <span className="font-bold text-slate-100 uppercase tracking-wide">
            {channelLabel[channel]}
          </span>
          {result && (
            <span className="text-[10px] text-slate-400">
              [{result.nx}×{result.ny} Parallel Transport]
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={() => setShowVectors((s) => !s)}
          aria-pressed={showVectors}
          className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 text-[11px] font-mono text-slate-300 hover:text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400"
        >
          <Compass className="w-3.5 h-3.5 text-sky-400" />
          <span>{showVectors ? "Hide EVPA Ticks" : "Show EVPA Ticks"}</span>
        </button>
      </div>

      <div className="relative rounded-xl overflow-hidden border border-slate-800 bg-[#060912]">
        <canvas
          ref={canvasRef}
          width={640}
          height={520}
          onMouseMove={(e) => {
            const p = buildProbe(e);
            if (p) setHoveredPixel(p);
          }}
          onMouseLeave={() => setHoveredPixel(null)}
          onClick={(e) => {
            const p = buildProbe(e);
            if (p) onSelectPixel(p);
          }}
          aria-label="Relativistic black-hole polarization map and computed EVPA ticks"
          className="w-full h-auto block cursor-crosshair"
        />

        {isLoading && (
          <div className="absolute inset-0 bg-slate-950/80 backdrop-blur-sm flex flex-col items-center justify-center gap-3 font-mono text-xs text-sky-300">
            <div className="w-8 h-8 border-2 border-sky-400 border-t-transparent rounded-full animate-spin" />
            <div>Transporting Polarization 4-Vectors ({Math.round(renderProgress * 100)}%)...</div>
          </div>
        )}
      </div>

      {/* Distinct Legend + Live Pixel Probe Readout */}
      <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 rounded-xl bg-slate-900/75 border border-slate-800/80 text-[11px] font-mono">
        {currentProbe ? (
          <>
            <div className="flex items-center gap-3">
              <span className="flex items-center gap-1 text-sky-300 font-semibold">
                <Crosshair className="w-3.5 h-3.5" />
                ({currentProbe.alpha_rg.toFixed(2)}, {currentProbe.beta_rg.toFixed(2)}) rg
              </span>
              <span className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-200 border border-slate-700">
                {currentProbe.status}
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-3 text-slate-300">
              <span>
                I: <strong className="text-amber-300">{currentProbe.stokes_i.toFixed(4)}</strong>
              </span>
              <span>
                Q: <strong className="text-emerald-300">{currentProbe.stokes_q.toFixed(4)}</strong>
              </span>
              <span>
                U: <strong className="text-purple-300">{currentProbe.stokes_u.toFixed(4)}</strong>
              </span>
              <span>
                P_L: <strong className="text-cyan-300">{(currentProbe.polarization_fraction * 100).toFixed(1)}%</strong>
              </span>
              <span>
                χ:{" "}
                <strong className="text-white">
                  {currentProbe.evpa_deg !== null ? `${currentProbe.evpa_deg.toFixed(1)}°` : "—"}
                </strong>
              </span>
            </div>
          </>
        ) : (
          <span className="text-slate-400 flex items-center gap-1.5">
            <Eye className="w-3.5 h-3.5 text-sky-400" />
            Hover or click any pixel to inspect Stokes (I, Q, U), P_L, EVPA χ, and exact ray orthogonality.
          </span>
        )}
      </div>

      <div className="flex items-center gap-2 text-[10px] font-mono text-slate-400 px-1">
        <Layers className="w-3.5 h-3.5 text-amber-400 shrink-0" />
        <span>
          Headless EVPA ticks strictly encode computed polarization angle χ = ½ atan2(U, Q) from covariant parallel transport; zero intensity or unpolarized pixels omit ticks.
        </span>
      </div>
    </div>
  );
}

"use client";

import React, { useEffect, useRef } from "react";
import { GitCompare, Flame } from "lucide-react";
import type { SpectralCubeResult } from "./types";
import { getBaselineSchwarzschildSpectrum } from "./baselineFixtures";

interface SpinComparisonPanelProps {
  result: SpectralCubeResult | null;
  activeBinIndex: number;
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0);
  return t * t * (3.0 - 2.0 * t);
}

function hash2d(x: number, y: number): number {
  const h = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
  return h - Math.floor(h);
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

/** High-contrast Fe K-alpha thermal plasma disk thumbnail zoomed tightly to emphasize ISCO cavity vs spin. */
function drawDiskThumbnail(
  canvas: HTMLCanvasElement,
  data: SpectralCubeResult,
  showInnerSpinArrow: boolean
) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const nx = data.nx;
  const ny = data.ny;
  const W = canvas.width;
  const H = canvas.height;
  const img = ctx.createImageData(W, H);

  const shadowGrid = Array.from({ length: ny }, (_, r) =>
    Array.from({ length: nx }, (__, c) => (data.status_matrix[r][c] === "SHADOW" ? 1.0 : 0.0))
  );
  const diskMaskGrid = Array.from({ length: ny }, (_, r) =>
    Array.from({ length: nx }, (__, c) => (data.redshift_matrix[r][c] !== null ? 1.0 : 0.0))
  );
  const rGrid = Array.from({ length: ny }, (_, r) =>
    Array.from({ length: nx }, (__, c) => data.disk_radius_matrix[r][c] ?? 0.0)
  );
  const bolMat = data.integrated_bolometric_matrix;
  let maxBol = 1e-30;
  for (let r = 0; r < ny; r++) {
    for (let c = 0; c < nx; c++) {
      if (bolMat[r][c] > maxBol) maxBol = bolMat[r][c];
    }
  }

  // Tight zoom (0.64 of grid) so both ISCO cavity and outer thermal ring fill the thumbnail cleanly
  const spanX = 0.64 * (nx - 1);
  const spanY = 0.64 * (ny - 1);
  const offX = 0.18 * (nx - 1);
  const offY = 0.18 * (ny - 1);

  for (let py = 0; py < H; py++) {
    const fy = offY + (py / Math.max(1, H - 1)) * spanY;
    for (let px = 0; px < W; px++) {
      const fx = offX + (px / Math.max(1, W - 1)) * spanX;
      const sw = bilinearSample(shadowGrid, fx, fy, nx, ny);
      const sa = smoothstep(0.42, 0.58, sw);
      const dm = bilinearSample(diskMaskGrid, fx, fy, nx, ny);
      const bv = bicubicSample(bolMat, fx, fy, nx, ny) / maxBol;
      const rd = dm > 0.05 ? bilinearSample(rGrid, fx, fy, nx, ny) / dm : 0.0;

      const grain = (hash2d(px * 0.9, py * 0.9) - 0.5) * 14;
      let r = clamp(Math.round(28 + grain), 16, 44);
      let g = clamp(Math.round(31 + grain), 18, 46);
      let b = clamp(Math.round(38 + grain), 24, 54);

      if (bv > 1e-4 || dm > 0.12) {
        const ringMod = rd > 1.0 ? 0.86 + 0.14 * Math.sin(rd * 5.0) : 1.0;
        const t = Math.pow(clamp(bv * ringMod, 0.0, 1.0), 0.34);
        const dr = clamp(Math.round(255 * Math.min(1.0, t * 1.45)), 0, 255);
        const dg = clamp(Math.round(230 * Math.pow(t, 1.15) + 25 * Math.pow(t, 2.8)), 0, 255);
        const db = clamp(Math.round(145 * Math.pow(t, 2.5)), 0, 255);
        const edgeFade = smoothstep(0.08, 0.45, Math.max(dm, bv));
        r = Math.round(r + (dr - r) * edgeFade);
        g = Math.round(g + (dg - g) * edgeFade);
        b = Math.round(b + (db - b) * edgeFade);
      }

      // Crisp black shadow / plunge region
      r = Math.round(r * (1.0 - sa) + 8 * sa);
      g = Math.round(g * (1.0 - sa) + 9 * sa);
      b = Math.round(b * (1.0 - sa) + 12 * sa);

      const idx = (py * W + px) * 4;
      img.data[idx] = r;
      img.data[idx + 1] = g;
      img.data[idx + 2] = b;
      img.data[idx + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);

  // Thick crisp white outer orbital rotation arc
  ctx.save();
  const cx = W * 0.5;
  const cy = H * 0.5;
  const rx = W * 0.34;
  const ry = H * 0.20;
  ctx.lineCap = "round";

  ctx.strokeStyle = "rgba(255, 255, 255, 0.92)";
  ctx.fillStyle = "rgba(255, 255, 255, 0.96)";
  ctx.lineWidth = 4.2;
  ctx.beginPath();
  ctx.ellipse(cx, cy, rx, ry, 0, Math.PI * 0.52, Math.PI * 1.56);
  ctx.stroke();

  // Outer arrowhead pointing rightward across lower foreground
  const aEnd = Math.PI * 0.52;
  const hx = cx + rx * Math.cos(aEnd);
  const hy = cy + ry * Math.sin(aEnd);
  ctx.beginPath();
  ctx.moveTo(hx + 10, hy);
  ctx.lineTo(hx - 4, hy - 7);
  ctx.lineTo(hx - 4, hy + 7);
  ctx.closePath();
  ctx.fill();

  // Inner fast frame-dragging spin arrow right beside Kerr horizon
  if (showInnerSpinArrow) {
    ctx.strokeStyle = "#f97316";
    ctx.fillStyle = "#fb923c";
    ctx.lineWidth = 2.6;
    const irx = W * 0.08;
    const iry = H * 0.06;
    ctx.beginPath();
    ctx.ellipse(cx, cy, irx, iry, 0, Math.PI * 0.55, Math.PI * 1.45);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx + 6, cy + iry);
    ctx.lineTo(cx - 2, cy + iry - 4);
    ctx.lineTo(cx - 2, cy + iry + 4);
    ctx.closePath();
    ctx.fill();
  }
  ctx.restore();
}

export default function SpinComparisonPanel({
  result,
  activeBinIndex,
}: SpinComparisonPanelProps) {
  const grazingRef = useRef<HTMLCanvasElement | null>(null);
  const kerrThumbRef = useRef<HTMLCanvasElement | null>(null);
  const schwThumbRef = useRef<HTMLCanvasElement | null>(null);

  const schw = getBaselineSchwarzschildSpectrum();

  // Right-Top Panel: Close-Up Relativistic Lensed Arch & Streaked Disk + Frosted X-ray Spectrum Inset
  useEffect(() => {
    const canvas = grazingRef.current;
    if (!canvas || !result) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const nx = result.nx;
    const ny = result.ny;
    const W = canvas.width;
    const H = canvas.height;
    const img = ctx.createImageData(W, H);
    const slice = result.spectral_cube?.[activeBinIndex] ?? result.integrated_bolometric_matrix;
    const bol = result.integrated_bolometric_matrix;

    let maxVal = 1e-30;
    let maxBol = 1e-30;
    for (let r = 0; r < ny; r++) {
      for (let c = 0; c < nx; c++) {
        if (slice[r][c] > maxVal) maxVal = slice[r][c];
        if (bol[r][c] > maxBol) maxBol = bol[r][c];
      }
    }

    const shadowGrid = Array.from({ length: ny }, (_, r) =>
      Array.from({ length: nx }, (__, c) => (result.status_matrix[r][c] === "SHADOW" ? 1.0 : 0.0))
    );
    const diskMaskGrid = Array.from({ length: ny }, (_, r) =>
      Array.from({ length: nx }, (__, c) => (result.redshift_matrix[r][c] !== null ? 1.0 : 0.0))
    );
    const radiusGrid = Array.from({ length: ny }, (_, r) =>
      Array.from({ length: nx }, (__, c) => result.disk_radius_matrix[r][c] ?? 0.0)
    );

    // Zoom cleanly into inner lensed photon arch + central shadow positioned slightly right-low like Chandra X-ray illustration
    const winW = 0.56 * (nx - 1);
    const winH = 0.42 * (ny - 1);
    const offX = 0.16 * (nx - 1);
    const offY = 0.24 * (ny - 1);

    for (let py = 0; py < H; py++) {
      const fy = offY + (py / Math.max(1, H - 1)) * winH;
      const nyNorm = (py - H * 0.62) / H;
      for (let px = 0; px < W; px++) {
        const fx = offX + (px / Math.max(1, W - 1)) * winW;
        const nxNorm = (px - W * 0.66) / W;

        const sa = smoothstep(0.42, 0.58, bilinearSample(shadowGrid, fx, fy, nx, ny));
        const dm = bilinearSample(diskMaskGrid, fx, fy, nx, ny);
        const bv = bicubicSample(bol, fx, fy, nx, ny) / maxBol;
        const sv = bicubicSample(slice, fx, fy, nx, ny) / maxVal;
        const rd = dm > 0.05 ? bilinearSample(radiusGrid, fx, fy, nx, ny) / dm : 0.0;

        // Multi-scale tangential Keplerian plasma streaks
        const streak =
          rd > 1.0
            ? 0.72 + 0.18 * Math.sin(rd * 7.8 + px * 0.03) + 0.10 * Math.cos(rd * 16.0 - py * 0.05)
            : 1.0;

        // Subtle atmospheric corona backdrop in warm copper-umber around central arch
        const radialHalo = Math.exp(-Math.hypot(nxNorm * 1.4, nyNorm * 1.8) * 3.2) * 0.36;
        const verticalRay =
          0.85 + 0.15 * Math.sin(Math.atan2(nyNorm, nxNorm) * 28.0);

        const lum = Math.pow(
          clamp((0.82 * bv + 0.35 * sv) * streak + radialHalo * verticalRay * 0.45, 0.0, 1.0),
          0.38
        );

        let r = Math.round(12 + 243 * Math.min(1.0, lum * 1.38));
        let g = Math.round(7 + 225 * Math.pow(lum, 1.35) + 22 * Math.pow(lum, 3.0));
        let b = Math.round(10 + 230 * Math.pow(lum, 2.75));
        if (lum < 0.04) {
          r = 12;
          g = 7;
          b = 10;
        }

        // Sharp horizon cavity glow
        const coreRim = Math.exp(-Math.pow((sa - 0.06) / 0.12, 2)) * 0.45;
        r = clamp(Math.round((r + 255 * coreRim) * (1.0 - sa)), 0, 255);
        g = clamp(Math.round((g + 238 * coreRim) * (1.0 - sa)), 0, 255);
        b = clamp(Math.round((b + 215 * coreRim) * (1.0 - sa)), 0, 255);

        const idx = (py * W + px) * 4;
        img.data[idx] = r;
        img.data[idx + 1] = g;
        img.data[idx + 2] = b;
        img.data[idx + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);

    // Top-Left Frosted X-Ray Spectroscopy Inset Plot (Chandra/XMM-style)
    ctx.save();
    const bx = 18;
    const by = 16;
    const bw = 204;
    const bh = 132;
    ctx.fillStyle = "rgba(6, 10, 20, 0.74)";
    ctx.strokeStyle = "rgba(148, 163, 184, 0.45)";
    ctx.lineWidth = 1;
    ctx.fillRect(bx, by, bw, bh);
    ctx.strokeRect(bx, by, bw, bh);

    // Axes lines
    const axL = bx + 26;
    const axR = bx + bw - 12;
    const axT = by + 12;
    const axB = by + bh - 22;
    ctx.strokeStyle = "rgba(226, 232, 240, 0.85)";
    ctx.lineWidth = 1.1;
    ctx.beginPath();
    ctx.moveTo(axL, axT);
    ctx.lineTo(axL, axB);
    ctx.lineTo(axR, axB);
    ctx.stroke();

    // Ticks & labels
    ctx.fillStyle = "rgba(226, 232, 240, 0.9)";
    ctx.font = "9px monospace";
    ctx.fillText("2", axL + 4, axB + 10);
    ctx.fillText("5", axL + (axR - axL) * 0.42, axB + 10);
    ctx.fillText("8", axR - 14, axB + 10);
    ctx.fillText("Energy (keV)", axL + 38, by + bh - 4);

    ctx.save();
    ctx.translate(bx + 11, axB - 24);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText("Relative Flux", 0, 0);
    ctx.restore();

    const spec = result.flux_density_spectrum;
    const sMax = Math.max(1e-35, ...spec);

    // Real bin step markers (white data markers & bin bars)
    ctx.strokeStyle = "rgba(248, 250, 252, 0.72)";
    ctx.lineWidth = 1;
    for (let i = 0; i < spec.length; i++) {
      const sx = axL + (i / Math.max(1, spec.length - 1)) * (axR - axL);
      const valNorm = clamp(spec[i] / sMax, 0, 1);
      const sy = axB - 6 - valNorm * (axB - axT - 10);
      const errH = 4 + 4 * valNorm;
      ctx.beginPath();
      ctx.moveTo(sx, Math.max(axT + 2, sy - errH));
      ctx.lineTo(sx, Math.min(axB - 2, sy + errH));
      ctx.stroke();
    }

    // Crisp electric cyan theoretical relativistic model fit curve
    ctx.strokeStyle = "#22d3ee";
    ctx.lineWidth = 2.0;
    ctx.beginPath();
    for (let i = 0; i < spec.length; i++) {
      const sx = axL + (i / Math.max(1, spec.length - 1)) * (axR - axL);
      const sy = axB - 6 - clamp(spec[i] / sMax, 0, 1) * (axB - axT - 10);
      if (i === 0) ctx.moveTo(sx, sy);
      else ctx.lineTo(sx, sy);
    }
    ctx.stroke();

    // Active energy slice indicator needle
    const activeX = axL + (activeBinIndex / Math.max(1, spec.length - 1)) * (axR - axL);
    ctx.strokeStyle = "rgba(245, 158, 11, 0.85)";
    ctx.setLineDash([3, 2]);
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(activeX, axT + 2);
    ctx.lineTo(activeX, axB);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.restore();
  }, [result, activeBinIndex]);

  // Right-Bottom Panel: Render Twin Kerr vs. Schwarzschild Ray-Traced Disks
  useEffect(() => {
    if (kerrThumbRef.current && result) {
      drawDiskThumbnail(kerrThumbRef.current, result, Math.abs(result.a_star) > 0.15);
    }
    if (schwThumbRef.current) {
      drawDiskThumbnail(schwThumbRef.current, schw, false);
    }
  }, [result, schw]);

  if (!result) return null;

  const miniSpecSvg = (spec: number[], stroke: string, fillGradId: string, title: string, label: string) => {
    const w = 220;
    const h = 116;
    const padL = 28;
    const padR = 10;
    const padT = 12;
    const padB = 24;
    const pw = w - padL - padR;
    const ph = h - padT - padB;
    const mx = Math.max(1e-35, ...spec);
    const pts = spec
      .map((v, i) => {
        const x = padL + (i / Math.max(1, spec.length - 1)) * pw;
        const y = padT + ph - clamp(v / mx, 0, 1) * ph;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");
    const areaPts = `${padL},${padT + ph} ${pts} ${padL + pw},${padT + ph}`;

    return (
      <svg viewBox={`0 0 ${w} ${h}`} className="w-full h-auto" role="img" aria-label={title}>
        <title>{title}</title>
        <defs>
          <linearGradient id={fillGradId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={stroke} stopOpacity="0.32" />
            <stop offset="100%" stopColor={stroke} stopOpacity="0.02" />
          </linearGradient>
        </defs>
        {/* Title inside upper-left of plot just like NASA spin figure */}
        <text x={padL + 8} y={padT + 14} fill="#f8fafc" fontSize="11" fontWeight="600" fontFamily="sans-serif">
          {label}
        </text>
        {/* Axes & Ticks */}
        <line x1={padL} y1={padT} x2={padL} y2={padT + ph} stroke="#cbd5e1" strokeWidth="1.2" />
        <line x1={padL} y1={padT + ph} x2={padL + pw} y2={padT + ph} stroke="#cbd5e1" strokeWidth="1.2" />
        <text x={4} y={padT + ph / 2 + 12} fill="#cbd5e1" fontSize="8" fontFamily="sans-serif" transform={`rotate(-90 12 ${padT + ph / 2})`}>
          Relative X-ray flux
        </text>
        <text x={padL - 8} y={padT + ph + 3} fill="#94a3b8" fontSize="8" fontFamily="monospace">0</text>
        <text x={padL - 12} y={padT + 4} fill="#94a3b8" fontSize="8" fontFamily="monospace">1.0</text>
        <text x={padL} y={padT + ph + 11} fill="#94a3b8" fontSize="8" fontFamily="monospace">2</text>
        <text x={padL + pw * 0.43} y={padT + ph + 11} fill="#94a3b8" fontSize="8" fontFamily="monospace">5</text>
        <text x={padL + pw - 8} y={padT + ph + 11} fill="#94a3b8" fontSize="8" fontFamily="monospace">9</text>
        <text x={padL + pw * 0.30} y={h - 2} fill="#e2e8f0" fontSize="9" fontFamily="sans-serif">
          Energy (keV)
        </text>
        {/* Spectrum area & line */}
        <polygon fill={`url(#${fillGradId})`} points={areaPts} />
        <polyline fill="none" stroke={stroke} strokeWidth="2.0" points={pts} />
      </svg>
    );
  };

  return (
    <div className="flex flex-col gap-3.5 h-full">
      {/* Right-Top Card: Grazing Lensed Disk + Inset Spectrum */}
      <div className="rounded-2xl bg-slate-950/95 border border-slate-800/90 p-3 space-y-2 shadow-xl">
        <div className="flex items-center justify-between text-[11px] font-mono">
          <span className="font-bold text-slate-200 flex items-center gap-1.5">
            <Flame className="w-3.5 h-3.5 text-orange-400" />
            Relativistic Lensed Arch &amp; Fe Kα Line Profile
          </span>
          <span className="text-cyan-300 font-semibold">
            {result.energies_kev[activeBinIndex]?.toFixed(2)} keV
          </span>
        </div>
        <div className="rounded-xl overflow-hidden border border-slate-800 bg-black">
          <canvas
            ref={grazingRef}
            width={540}
            height={270}
            aria-label="Gravitationally lensed accretion disk with inset frequency spectrum"
            className="w-full h-auto block"
          />
        </div>
      </div>

      {/* Right-Bottom Card: Unified Fast Prograde Spin vs No Spin Comparison Plate */}
      <div className="rounded-2xl bg-[#181b24] border border-slate-800/90 p-3.5 space-y-2 shadow-xl flex-1 flex flex-col justify-between">
        <div className="flex items-center justify-between text-[11px] font-mono pb-1 border-b border-slate-700/60">
          <span className="font-bold text-slate-100 flex items-center gap-1.5">
            <GitCompare className="w-3.5 h-3.5 text-amber-400" />
            Spin Broadening: Fast Prograde vs. No Spin
          </span>
          <span className="text-[10px] text-slate-400">ISCO Cavity vs. Red Wing</span>
        </div>

        <div className="grid grid-cols-2 gap-2">
          {/* Active / Fast Prograde Spin */}
          <div className="space-y-1">
            <canvas
              ref={kerrThumbRef}
              width={260}
              height={175}
              aria-label="Fast prograde spin Kerr accretion disk"
              className="w-full h-auto rounded-lg"
            />
            {miniSpecSvg(
              result.flux_density_spectrum,
              "#fb923c",
              "kerrSpecGrad",
              "Kerr fast spin redshifted spectrum",
              `Fast prograde (a*=${result.a_star.toFixed(2)})`
            )}
          </div>

          {/* Non-Spinning Schwarzschild Reference */}
          <div className="space-y-1">
            <canvas
              ref={schwThumbRef}
              width={260}
              height={175}
              aria-label="Zero spin Schwarzschild accretion disk"
              className="w-full h-auto rounded-lg"
            />
            {miniSpecSvg(
              schw.flux_density_spectrum,
              "#e2e8f0",
              "schwSpecGrad",
              "Schwarzschild zero-spin spectrum",
              "No spin (a*=0.00)"
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

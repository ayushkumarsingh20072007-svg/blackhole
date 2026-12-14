"use client";

import React, { useEffect, useRef, useState } from "react";
import { Layers, Sparkles, Crosshair, Tag } from "lucide-react";
import type { SpectralCubeResult, SpectralPixelProbe, SpectralViewMode } from "./types";

interface SpectralCanvasProps {
  result: SpectralCubeResult | null;
  activeBinIndex: number;
  viewMode: SpectralViewMode;
  selectedPixel: SpectralPixelProbe | null;
  onSelectPixel: (probe: SpectralPixelProbe) => void;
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

function hash2d(x: number, y: number): number {
  const h = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
  return h - Math.floor(h);
}

function valueNoise(x: number, y: number): number {
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  const fx = x - ix;
  const fy = y - iy;
  const ux = fx * fx * (3.0 - 2.0 * fx);
  const uy = fy * fy * (3.0 - 2.0 * fy);
  const a = hash2d(ix, iy);
  const b = hash2d(ix + 1, iy);
  const c = hash2d(ix, iy + 1);
  const d = hash2d(ix + 1, iy + 1);
  return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy;
}

function fbm(x: number, y: number): number {
  let v = 0.0;
  let amp = 0.5;
  let freq = 1.0;
  for (let i = 0; i < 4; i++) {
    v += amp * valueNoise(x * freq, y * freq);
    freq *= 2.04;
    amp *= 0.5;
  }
  return v;
}

/** Smooth relativistic Doppler-shifted disk color with Keplerian spiral plasma shear. */
function observatoryDiskColor(
  normBrightness: number,
  gFactor: number,
  rDisk: number,
  screenPhi: number,
  sliceHighlight: number
): [number, number, number] {
  const b = Math.pow(clamp(normBrightness, 0.0, 1.0), 0.36);
  if (b <= 1e-4 && sliceHighlight <= 1e-4) return [4, 6, 14];

  // Differential Keplerian shear filaments keyed directly to real geodesic r_disk & screen azimuth
  const omegaShear = rDisk > 1.2 ? 3.8 / Math.sqrt(rDisk) : 2.0;
  const ring1 = Math.sin(rDisk * 5.2 + 2.0 * Math.cos(screenPhi - omegaShear));
  const ring2 = Math.cos(rDisk * 11.5 - 3.0 * screenPhi);
  const stream = 0.78 + 0.14 * ring1 + 0.08 * ring2;
  const effB = clamp(b * stream, 0.0, 1.0);

  let hr = 255;
  let hg = 205;
  let hb = 95;

  if (gFactor >= 1.0) {
    // Broad Line Region blueshifted inner/approaching plasma: white-gold -> luminous emerald-cyan
    const t = clamp((gFactor - 1.0) / 0.42, 0.0, 1.0);
    hr = Math.round(248 - 135 * t);
    hg = Math.round(242 + 12 * t);
    hb = Math.round(165 + 90 * t);
  } else {
    // Gravitational + receding redshift: gold -> amber -> warm rust-copper outer torus
    const t = clamp((1.0 - gFactor) / 0.52, 0.0, 1.0);
    hr = Math.round(255 - 45 * Math.max(0.0, t - 0.50));
    hg = Math.round(220 * Math.pow(1.0 - t, 1.18));
    hb = Math.round(92 * Math.pow(1.0 - t, 2.2));
  }

  // Blinding inner-ISCO white-hot core saturation
  const core = Math.pow(effB, 2.1);
  let r = hr * effB + 255 * 0.42 * core;
  let g = hg * effB + 253 * 0.40 * core;
  let bl = hb * effB + 245 * 0.38 * core;

  // Monochromatic frequency resonance highlight
  if (sliceHighlight > 0.04) {
    const hl = Math.pow(clamp(sliceHighlight, 0.0, 1.0), 0.6) * 0.25;
    r = r * (1.0 - hl * 0.2) + 255 * hl;
    g = g * (1.0 - hl * 0.2) + 245 * hl;
    bl = bl * (1.0 - hl * 0.2) + 205 * hl;
  }

  return [
    clamp(Math.round(r), 0, 255),
    clamp(Math.round(g), 0, 255),
    clamp(Math.round(bl), 0, 255),
  ];
}

function spectralFireColor(normVal: number): [number, number, number] {
  const n = clamp(normVal, 0.0, 1.0);
  if (n <= 1e-4) return [4, 6, 14];
  const t = Math.pow(n, 0.42);
  if (t > 0.75) {
    const u = (t - 0.75) / 0.25;
    return [255, Math.round(230 + 25 * u), Math.round(170 + 85 * u)];
  }
  if (t > 0.35) {
    const u = (t - 0.35) / 0.40;
    return [255, Math.round(125 + 105 * u), Math.round(25 + 145 * u)];
  }
  const u = t / 0.35;
  return [Math.round(4 + 251 * u), Math.round(6 + 119 * u), Math.round(14 + 11 * u)];
}

function redshiftColor(gFactor: number | null): [number, number, number] {
  if (gFactor === null) return [4, 6, 14];
  if (gFactor >= 1.0) {
    const t = clamp((gFactor - 1.0) / 0.52, 0.0, 1.0);
    return [Math.round(235 - 165 * t), Math.round(242 - 42 * t), 255];
  }
  const t = clamp((1.0 - gFactor) / 0.55, 0.0, 1.0);
  return [255, Math.round(215 - 155 * t), Math.round(170 - 150 * t)];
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

export default function SpectralCanvas({
  result,
  activeBinIndex,
  viewMode,
  selectedPixel,
  onSelectPixel,
  isLoading,
  renderProgress,
}: SpectralCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [hoveredPixel, setHoveredPixel] = useState<SpectralPixelProbe | null>(null);
  const [showCallouts, setShowCallouts] = useState<boolean>(true);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !result) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const nx = result.nx;
    const ny = result.ny;
    const cube = result.spectral_cube;
    const activeSlice = cube && cube[activeBinIndex] ? cube[activeBinIndex] : null;

    const shadowGrid: number[][] = Array.from({ length: ny }, (_, r) =>
      Array.from({ length: nx }, (__, c) => (result.status_matrix[r][c] === "SHADOW" ? 1.0 : 0.0))
    );
    const diskMaskGrid: number[][] = Array.from({ length: ny }, (_, r) =>
      Array.from({ length: nx }, (__, c) => (result.redshift_matrix[r][c] !== null ? 1.0 : 0.0))
    );
    const gWeightedGrid: number[][] = Array.from({ length: ny }, (_, r) =>
      Array.from({ length: nx }, (__, c) => result.redshift_matrix[r][c] ?? 0.0)
    );
    const rWeightedGrid: number[][] = Array.from({ length: ny }, (_, r) =>
      Array.from({ length: nx }, (__, c) => result.disk_radius_matrix[r][c] ?? 0.0)
    );

    // Find true peak blueshifted and redshifted inner-disk pixels for diagram arrows
    let bluePix = { x: nx * 0.36, y: ny * 0.52, score: -1 };
    let redPix = { x: nx * 0.64, y: ny * 0.52, score: -1 };
    for (let r = 0; r < ny; r++) {
      for (let c = 0; c < nx; c++) {
        const g = result.redshift_matrix[r][c];
        const bVal = result.integrated_bolometric_matrix[r][c];
        if (g !== null && bVal > 0) {
          if (g > 1.02) {
            const sc = (g - 1.0) * Math.sqrt(bVal);
            if (sc > bluePix.score) bluePix = { x: c, y: r, score: sc };
          } else if (g < 0.96) {
            const sc = (1.0 - g) * Math.sqrt(bVal);
            if (sc > redPix.score) redPix = { x: c, y: r, score: sc };
          }
        }
      }
    }

    let sliceMax = 1e-30;
    if (activeSlice) {
      for (let r = 0; r < ny; r++) {
        for (let c = 0; c < nx; c++) {
          if (activeSlice[r][c] > sliceMax) sliceMax = activeSlice[r][c];
        }
      }
    }
    let globalMax = 1e-30;
    if (cube) {
      for (let b = 0; b < cube.length; b++) {
        for (let r = 0; r < ny; r++) {
          for (let c = 0; c < nx; c++) {
            if (cube[b][r][c] > globalMax) globalMax = cube[b][r][c];
          }
        }
      }
    }
    const displayNorm = Math.max(sliceMax, globalMax * 0.18);

    let maxBol = 1e-30;
    for (let r = 0; r < ny; r++) {
      for (let c = 0; c < nx; c++) {
        if (result.integrated_bolometric_matrix[r][c] > maxBol) {
          maxBol = result.integrated_bolometric_matrix[r][c];
        }
      }
    }

    const W = canvas.width;
    const H = canvas.height;
    const imgData = ctx.createImageData(W, H);
    const splitMode = viewMode === "spectral_comparison";
    const halfW = Math.floor(W / 2);

    for (let py = 0; py < H; py++) {
      const fy = (py / Math.max(1, H - 1)) * (ny - 1);
      const nyNorm = (py - H * 0.50) / H;
      for (let px = 0; px < W; px++) {
        const fx = (px / Math.max(1, W - 1)) * (nx - 1);
        const nxNorm = (px - W * 0.50) / W;

        const shadowWeight = bilinearSample(shadowGrid, fx, fy, nx, ny);
        const shadowAlpha = smoothstep(0.42, 0.58, shadowWeight);
        const dm = bilinearSample(diskMaskGrid, fx, fy, nx, ny);

        // Cosmic Milky-Way nebula & warm dusty outer halo strictly behind vacuum ESCAPED pixels
        const bandCoord = nyNorm - nxNorm * 0.42;
        const nebNoise = fbm(px * 0.011 + 2.3, py * 0.011 + 5.1);
        const dustCloud = fbm(px * 0.022 + 11.7, py * 0.022 + 3.9);
        const galaxyRibbon = Math.exp(-Math.pow((bandCoord - (nebNoise - 0.5) * 0.18) / 0.24, 2));
        const rRad = Math.hypot(nxNorm * 1.15, nyNorm * 1.55);
        const outerTorusDust = Math.exp(-Math.pow((rRad - 0.36) / 0.17, 2)) * dustCloud;

        let rCol = Math.round(5 + 32 * galaxyRibbon * nebNoise + 135 * outerTorusDust);
        let gCol = Math.round(7 + 28 * galaxyRibbon * nebNoise + 58 * outerTorusDust);
        let bCol = Math.round(14 + 62 * galaxyRibbon * nebNoise + 34 * outerTorusDust);

        const useRightCompare = splitMode && px >= halfW;

        if (shadowAlpha < 0.999) {
          if (viewMode === "doppler_spectrum") {
            const bVal = bicubicSample(result.integrated_bolometric_matrix, fx, fy, nx, ny);
            const sVal = activeSlice ? bicubicSample(activeSlice, fx, fy, nx, ny) : 0.0;
            if (bVal > 1e-8 || dm > 0.08) {
              const gEst = dm > 0.05 ? bilinearSample(gWeightedGrid, fx, fy, nx, ny) / dm : 1.0;
              const rEst = dm > 0.05 ? bilinearSample(rWeightedGrid, fx, fy, nx, ny) / dm : 6.0;
              const screenPhi = Math.atan2(nyNorm / 0.27, nxNorm);
              const [dr, dg, db] = observatoryDiskColor(
                bVal / maxBol,
                gEst,
                rEst,
                screenPhi,
                sVal / displayNorm
              );
              const edgeFade = smoothstep(0.06, 0.42, Math.max(dm, bVal / maxBol));
              rCol = Math.round(rCol + (dr - rCol) * edgeFade);
              gCol = Math.round(gCol + (dg - gCol) * edgeFade);
              bCol = Math.round(bCol + (db - bCol) * edgeFade);
            }
          } else if (viewMode === "redshift_map" || useRightCompare) {
            if (dm > 0.2) {
              const gw = bilinearSample(gWeightedGrid, fx, fy, nx, ny);
              const gEst = gw / dm;
              const [rr, gg, bb] = redshiftColor(gEst);
              const edgeFade = smoothstep(0.2, 0.75, dm);
              rCol = Math.round(rCol + (rr - rCol) * edgeFade);
              gCol = Math.round(gCol + (gg - gCol) * edgeFade);
              bCol = Math.round(bCol + (bb - bCol) * edgeFade);
            }
          } else if (viewMode === "bolometric_map") {
            const bVal = bicubicSample(result.integrated_bolometric_matrix, fx, fy, nx, ny);
            if (bVal > 1e-9) [rCol, gCol, bCol] = spectralFireColor(bVal / maxBol);
          } else if (activeSlice) {
            const sVal = bicubicSample(activeSlice, fx, fy, nx, ny);
            if (sVal > 1e-9) [rCol, gCol, bCol] = spectralFireColor(sVal / displayNorm);
          }
        }

        // Sharp blinding inner photon ring hugging the Kerr black hole shadow
        const photonRim =
          Math.exp(-Math.pow((shadowAlpha - 0.08) / 0.11, 2)) * (dm > 0.06 ? 0.36 : 0.0);
        rCol = clamp(Math.round((rCol + 255 * photonRim) * (1.0 - shadowAlpha)), 0, 255);
        gCol = clamp(Math.round((gCol + 240 * photonRim) * (1.0 - shadowAlpha)), 0, 255);
        bCol = clamp(Math.round((bCol + 215 * photonRim) * (1.0 - shadowAlpha)), 0, 255);

        const idx = (py * W + px) * 4;
        imgData.data[idx] = rCol;
        imgData.data[idx + 1] = gCol;
        imgData.data[idx + 2] = bCol;
        imgData.data[idx + 3] = 255;
      }
    }

    ctx.putImageData(imgData, 0, 0);

    // Draw crisp multi-size glowing background stars strictly in outer space (not over central shadow)
    ctx.save();
    for (let s = 0; s < 220; s++) {
      const sx = hash2d(s, 1.37) * W;
      const sy = hash2d(s, 9.71) * H;
      const fx = clamp((sx / W) * (nx - 1), 0, nx - 1);
      const fy = clamp((sy / H) * (ny - 1), 0, ny - 1);
      const sw = bilinearSample(shadowGrid, fx, fy, nx, ny);
      const dm = bilinearSample(diskMaskGrid, fx, fy, nx, ny);
      if (sw > 0.1 || dm > 0.15) continue;
      const mag = hash2d(s, 4.19);
      const radius = mag > 0.92 ? 1.9 : mag > 0.7 ? 1.15 : 0.7;
      const tint = hash2d(s, 7.83);
      ctx.fillStyle =
        tint > 0.65
          ? `rgba(186, 230, 253, ${0.45 + 0.55 * mag})`
          : tint > 0.3
            ? `rgba(255, 255, 255, ${0.4 + 0.6 * mag})`
            : `rgba(254, 240, 199, ${0.4 + 0.5 * mag})`;
      ctx.beginPath();
      ctx.arc(sx, sy, radius, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();

    // Split view divider
    if (splitMode) {
      ctx.save();
      ctx.strokeStyle = "rgba(56, 189, 248, 0.75)";
      ctx.setLineDash([4, 4]);
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(halfW, 0);
      ctx.lineTo(halfW, H);
      ctx.stroke();

      ctx.fillStyle = "rgba(2, 6, 23, 0.85)";
      ctx.fillRect(8, 8, 175, 22);
      ctx.fillRect(halfW + 8, 8, 185, 22);
      ctx.fillStyle = "#fde68a";
      ctx.font = "11px monospace";
      ctx.fillText(`Slice: ${result.energies_kev[activeBinIndex]?.toFixed(2)} keV`, 14, 23);
      ctx.fillStyle = "#7dd3fc";
      ctx.fillText("Shift Map: g = ν_obs / ν_emit", halfW + 14, 23);
      ctx.restore();
    }

    // Crisp Observatory Schematic Overlay matching the astrophysics reference figure
    if (showCallouts && !splitMode) {
      ctx.save();
      const cx = W * 0.50;
      const cy = H * 0.50;

      // Helper for sharp text with dark contrast outline
      const drawHaloText = (text: string, x: number, y: number, color = "#f8fafc", font = "bold 12px sans-serif") => {
        ctx.font = font;
        ctx.lineWidth = 3.2;
        ctx.strokeStyle = "rgba(4, 6, 14, 0.88)";
        ctx.strokeText(text, x, y);
        ctx.fillStyle = color;
        ctx.fillText(text, x, y);
      };

      const drawCrispArrow = (
        x1: number,
        y1: number,
        x2: number,
        y2: number,
        color: string,
        width = 2.6,
        headLen = 10
      ) => {
        ctx.lineCap = "round";
        ctx.strokeStyle = "rgba(2, 6, 23, 0.7)";
        ctx.lineWidth = width + 2.4;
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();

        ctx.strokeStyle = color;
        ctx.fillStyle = color;
        ctx.lineWidth = width;
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();

        const ang = Math.atan2(y2 - y1, x2 - x1);
        ctx.beginPath();
        ctx.moveTo(x2, y2);
        ctx.lineTo(x2 - headLen * Math.cos(ang - 0.36), y2 - headLen * Math.sin(ang - 0.36));
        ctx.lineTo(x2 - headLen * Math.cos(ang + 0.36), y2 - headLen * Math.sin(ang + 0.36));
        ctx.closePath();
        ctx.fill();
      };

      // 1. Vertical Spin Axis & Tilted Normal showing Inclination Angle
      ctx.strokeStyle = "rgba(241, 245, 249, 0.72)";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(cx, cy - 205);
      ctx.lineTo(cx, cy + 205);
      ctx.stroke();

      const losTilt = 0.24;
      ctx.strokeStyle = "rgba(241, 245, 249, 0.65)";
      ctx.beginPath();
      ctx.moveTo(cx + Math.sin(losTilt) * 120, cy + Math.cos(losTilt) * 120);
      ctx.lineTo(cx - Math.sin(losTilt) * 145, cy - Math.cos(losTilt) * 145);
      ctx.stroke();

      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.arc(cx, cy, 46, -Math.PI / 2 - losTilt, -Math.PI / 2);
      ctx.stroke();

      drawCrispArrow(cx - 56, cy - 110, cx - 12, cy - 48, "#e2e8f0", 1.2, 6);
      drawHaloText("Inclination", cx - 102, cy - 130, "#f8fafc", "600 11px sans-serif");
      drawHaloText(`Angle (${result.inclination_deg.toFixed(0)}°)`, cx - 102, cy - 116, "#bae6fd", "600 11px sans-serif");

      // 2. Curved Accretion Disk Rotation Arrows wrapping the front and back limbs
      const drawArcWithHead = (
        startA: number,
        endA: number,
        rx: number,
        ry: number,
        headAtEnd: boolean
      ) => {
        ctx.strokeStyle = "rgba(2, 6, 23, 0.55)";
        ctx.lineWidth = 4.0;
        ctx.beginPath();
        ctx.ellipse(cx, cy, rx, ry, 0, startA, endA);
        ctx.stroke();

        ctx.strokeStyle = "rgba(248, 250, 252, 0.88)";
        ctx.lineWidth = 2.0;
        ctx.beginPath();
        ctx.ellipse(cx, cy, rx, ry, 0, startA, endA);
        ctx.stroke();

        const ha = headAtEnd ? endA : startA;
        const hx = cx + rx * Math.cos(ha);
        const hy = cy + ry * Math.sin(ha);
        const tx = -rx * Math.sin(ha);
        const ty = ry * Math.cos(ha);
        const dir = headAtEnd ? 1 : -1;
        const ang = Math.atan2(ty * dir, tx * dir);
        ctx.fillStyle = "#f8fafc";
        ctx.beginPath();
        ctx.moveTo(hx, hy);
        ctx.lineTo(hx - 9 * Math.cos(ang - 0.42), hy - 9 * Math.sin(ang - 0.42));
        ctx.lineTo(hx - 9 * Math.cos(ang + 0.42), hy - 9 * Math.sin(ang + 0.42));
        ctx.closePath();
        ctx.fill();
      };

      drawArcWithHead(Math.PI * 0.62, Math.PI * 1.18, W * 0.31, H * 0.21, false);
      drawArcWithHead(-Math.PI * 0.24, Math.PI * 0.22, W * 0.31, H * 0.21, false);

      drawHaloText("Accretion Disk", cx - 178, cy + 122, "#e2e8f0", "600 11px sans-serif");
      drawHaloText("Rotation", cx - 165, cy + 136, "#e2e8f0", "600 11px sans-serif");

      // Broad Line Region callout pointing into the inner glowing cyan-gold belt
      const blrX = (bluePix.x / Math.max(1, nx - 1)) * W;
      const blrY = (bluePix.y / Math.max(1, ny - 1)) * H;
      drawCrispArrow(cx + 115, cy + 72, cx + 62, cy + 32, "#e2e8f0", 1.3, 6);
      drawHaloText("Broad Line", cx + 104, cy + 87, "#f8fafc", "600 11px sans-serif");
      drawHaloText("Region", cx + 112, cy + 101, "#f8fafc", "600 11px sans-serif");

      drawHaloText("Observer", 16, H * 0.62, "#f8fafc", "bold 13px sans-serif");

      // 3. Upper-Left Floating Clean White Relativistic Spectral Line Curve (No Opaque Box!)
      const spX = 24;
      const spW = 212;
      const blY = 128;

      // White horizontal spectral baseline
      ctx.strokeStyle = "rgba(255, 255, 255, 0.85)";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(spX, blY);
      ctx.lineTo(spX + spW, blY);
      ctx.stroke();

      // Continuum-subtracted relativistic emission profile plotted crisply in glowing white
      const fSpec = result.flux_density_spectrum;
      const floorVal = Math.min(...fSpec) * 0.92;
      const netSpec = fSpec.map((v) => Math.max(0.0, v - floorVal));
      const fMax = Math.max(1e-35, ...netSpec);

      // Build screen-space points on wavelength axis (blueshifted high energy on left -> redshifted on right)
      const curvePts: Array<{ x: number; y: number }> = [];
      let peakBluePt = { x: spX + 54, y: blY - 58, val: -1 };
      let shoulderRedPt = { x: spX + 128, y: blY - 38, val: -1 };
      for (let i = 0; i < netSpec.length; i++) {
        const frac = 1.0 - i / Math.max(1, netSpec.length - 1);
        const sx = spX + 12 + frac * (spW - 24);
        const normY = clamp(netSpec[i] / fMax, 0.0, 1.0);
        const sy = blY - 6 - Math.pow(normY, 0.82) * 74;
        curvePts.push({ x: sx, y: sy });
        if (frac < 0.45 && normY > peakBluePt.val) {
          peakBluePt = { x: sx, y: sy, val: normY };
        }
        if (frac >= 0.48 && frac <= 0.78 && normY > shoulderRedPt.val) {
          shoulderRedPt = { x: sx, y: sy, val: normY };
        }
      }

      // Draw smooth glowing white line curve
      ctx.save();
      ctx.shadowColor = "rgba(255, 255, 255, 0.65)";
      ctx.shadowBlur = 6;
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      for (let i = 0; i < curvePts.length; i++) {
        if (i === 0) ctx.moveTo(curvePts[i].x, curvePts[i].y);
        else {
          const prev = curvePts[i - 1];
          const midX = (prev.x + curvePts[i].x) * 0.5;
          const midY = (prev.y + curvePts[i].y) * 0.5;
          ctx.quadraticCurveTo(prev.x, prev.y, midX, midY);
        }
      }
      ctx.lineTo(curvePts[curvePts.length - 1].x, curvePts[curvePts.length - 1].y);
      ctx.stroke();
      ctx.restore();

      // "<- Wavelength ->" double-colored label under the white baseline
      drawCrispArrow(spX + 66, blY + 20, spX + 22, blY + 20, "#00d8ff", 2.4, 8);
      drawHaloText("Wavelength", spX + 74, blY + 24, "#f8fafc", "bold 12px sans-serif");
      drawCrispArrow(spX + 148, blY + 20, spX + 192, blY + 20, "#ef4444", 2.4, 8);

      // 4. Electric Cyan & Bright Red Arrows connecting spectral peaks straight to the physical Doppler disk limbs!
      const redTargetX = (redPix.x / Math.max(1, nx - 1)) * W;
      const redTargetY = (redPix.y / Math.max(1, ny - 1)) * H;

      drawCrispArrow(peakBluePt.x, peakBluePt.y + 4, blrX, blrY, "#00d8ff", 2.6, 10);
      drawCrispArrow(shoulderRedPt.x, shoulderRedPt.y + 4, redTargetX, redTargetY, "#ef4444", 2.6, 10);

      ctx.restore();
    }

    const activeProbe = hoveredPixel || selectedPixel;
    if (activeProbe) {
      const px = (activeProbe.pixel_x / Math.max(1, nx - 1)) * W;
      const py = (activeProbe.pixel_y / Math.max(1, ny - 1)) * H;
      ctx.save();
      ctx.strokeStyle = "#38bdf8";
      ctx.lineWidth = 2.0;
      ctx.beginPath();
      ctx.arc(px, py, 7, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }
  }, [result, activeBinIndex, viewMode, showCallouts, hoveredPixel, selectedPixel]);

  const buildProbe = (e: React.MouseEvent<HTMLCanvasElement>): SpectralPixelProbe | null => {
    if (!result || !canvasRef.current) return null;
    const rect = canvasRef.current.getBoundingClientRect();
    const rx = (e.clientX - rect.left) / Math.max(1, rect.width);
    const ry = (e.clientY - rect.top) / Math.max(1, rect.height);
    const ix = clamp(Math.round(rx * (result.nx - 1)), 0, result.nx - 1);
    const iy = clamp(Math.round(ry * (result.ny - 1)), 0, result.ny - 1);

    const gVal = result.redshift_matrix[iy][ix];
    const restKev = result.line_model.rest_frequency_hz / ((1000.0 * 1.602176634e-19) / 6.62607015e-34);
    const sliceInt = result.spectral_cube?.[activeBinIndex]?.[iy]?.[ix] ?? 0.0;
    const pixelSpectrum = result.spectral_cube
      ? result.spectral_cube.map((plane) => plane[iy][ix])
      : undefined;

    return {
      pixel_x: ix,
      pixel_y: iy,
      alpha_rg: result.alphas[ix],
      beta_rg: result.betas[iy],
      status: result.status_matrix[iy][ix],
      disk_radius_rg: result.disk_radius_matrix[iy][ix],
      frequency_shift_g: gVal,
      dominant_order: result.order_matrix[iy][ix],
      slice_specific_intensity: sliceInt,
      bolometric_radiance: result.integrated_bolometric_matrix[iy][ix],
      shifted_line_peak_kev: gVal !== null ? gVal * restKev : null,
      pixel_spectrum: pixelSpectrum,
    };
  };

  const activeKev = result?.energies_kev[activeBinIndex] ?? 6.4;
  const activeAng = result?.wavelengths_angstrom[activeBinIndex] ?? 1.937;
  const currentProbe = hoveredPixel || selectedPixel;

  return (
    <div className="rounded-2xl bg-slate-950/95 border border-slate-800/90 p-3.5 space-y-2.5 shadow-2xl h-full flex flex-col justify-between">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-1.5 border-b border-slate-800/70">
        <div className="flex items-center gap-2 text-xs font-mono">
          <Sparkles className="w-4 h-4 text-amber-400" />
          <span className="font-bold text-slate-100 uppercase tracking-wide">
            Observatory Spectral &amp; Doppler Disk
          </span>
          <span className="px-2 py-0.5 rounded bg-amber-500/15 border border-amber-500/30 text-amber-300 font-semibold">
            {activeKev.toFixed(2)} keV ({activeAng.toFixed(3)} Å)
          </span>
          {result && (
            <span className="text-[10px] text-slate-400">
              [{result.nx}×{result.ny} Kerr Geodesics]
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={() => setShowCallouts((s) => !s)}
          aria-pressed={showCallouts}
          className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 text-[11px] font-mono text-slate-300 hover:text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400"
        >
          <Tag className="w-3.5 h-3.5 text-sky-400" />
          <span>{showCallouts ? "Hide Diagram Overlay" : "Show Diagram Overlay"}</span>
        </button>
      </div>

      <div className="relative rounded-xl overflow-hidden border border-slate-800/90 bg-[#04060e] flex-1 flex items-center">
        <canvas
          ref={canvasRef}
          width={800}
          height={600}
          onMouseMove={(e) => {
            const p = buildProbe(e);
            if (p) setHoveredPixel(p);
          }}
          onMouseLeave={() => setHoveredPixel(null)}
          onClick={(e) => {
            const p = buildProbe(e);
            if (p) onSelectPixel(p);
          }}
          aria-label="Interactive relativistic accretion disk spectral and Doppler visualization"
          className="w-full h-auto block cursor-crosshair"
        />

        {isLoading && (
          <div className="absolute inset-0 bg-slate-950/80 backdrop-blur-sm flex flex-col items-center justify-center gap-3 font-mono text-xs text-sky-300">
            <div className="w-8 h-8 border-2 border-sky-400 border-t-transparent rounded-full animate-spin" />
            <div>Computing Kerr Geodesic &amp; Spectral Cube ({Math.round(renderProgress * 100)}%)...</div>
          </div>
        )}
      </div>

      {/* Live Probe Footer */}
      <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 rounded-xl bg-slate-900/70 border border-slate-800/80 text-[11px] font-mono">
        {currentProbe ? (
          <>
            <div className="flex items-center gap-3">
              <span className="flex items-center gap-1 text-sky-300 font-semibold">
                <Crosshair className="w-3.5 h-3.5" />
                (α, β) = ({currentProbe.alpha_rg.toFixed(2)}, {currentProbe.beta_rg.toFixed(2)}) rg
              </span>
              <span className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-200 border border-slate-700">
                {currentProbe.status}
              </span>
            </div>
            <div className="flex items-center gap-4 text-slate-300">
              <span>
                g:{" "}
                <strong className={(currentProbe.frequency_shift_g ?? 1) >= 1 ? "text-cyan-300" : "text-orange-400"}>
                  {currentProbe.frequency_shift_g?.toFixed(3) ?? "—"}
                </strong>
              </span>
              <span>
                Peak E_obs:{" "}
                <strong className="text-amber-300">
                  {currentProbe.shifted_line_peak_kev ? `${currentProbe.shifted_line_peak_kev.toFixed(2)} keV` : "—"}
                </strong>
              </span>
              <span>
                I_ν:{" "}
                <strong className="text-emerald-300">
                  {currentProbe.slice_specific_intensity.toExponential(2)}
                </strong>
              </span>
            </div>
          </>
        ) : (
          <span className="text-slate-400 flex items-center gap-1.5">
            <Layers className="w-3.5 h-3.5 text-sky-400" />
            Hover or click any disk pixel to inspect its local shifted spectrum (E_peak = g · E₀).
          </span>
        )}
      </div>
    </div>
  );
}

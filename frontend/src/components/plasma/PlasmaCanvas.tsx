"use client";

import React, { useEffect, useRef, useState } from "react";
import { Activity, Crosshair, Eye, Layers } from "lucide-react";
import type { MagnetizedPlasmaImageResult, PlasmaPixelProbe, PlasmaViewChannel } from "./types";

interface PlasmaCanvasProps {
  result: MagnetizedPlasmaImageResult | null;
  channel: PlasmaViewChannel;
  selectedPixel: PlasmaPixelProbe | null;
  onSelectPixel: (probe: PlasmaPixelProbe) => void;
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
  const r = Math.round(18 + 225 * Math.pow(p, 1.55));
  const g = Math.round(45 + 205 * Math.pow(p, 0.85));
  const b = Math.round(95 + 155 * Math.sin(p * Math.PI * 0.65 + 0.35));
  return [clamp(r, 0, 255), clamp(g, 0, 255), clamp(b, 0, 255)];
}

function divergingColor(normSigned: number, warmTone: "amber" | "magenta"): [number, number, number] {
  const v = clamp(normSigned, -1.0, 1.0);
  const mag = Math.pow(Math.abs(v), 0.6);
  if (v >= 0) {
    if (warmTone === "magenta") {
      return [Math.round(18 + 232 * mag), Math.round(18 + 52 * mag), Math.round(36 + 198 * mag)];
    }
    return [Math.round(14 + 241 * mag), Math.round(18 + 132 * mag), Math.round(32 + 24 * mag)];
  }
  return [Math.round(14 + 34 * mag), Math.round(18 + 198 * mag), Math.round(32 + 220 * mag)];
}

export default function PlasmaCanvas({
  result,
  channel,
  selectedPixel,
  onSelectPixel,
  isLoading,
  renderProgress,
}: PlasmaCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [showPlasmaTicks, setShowPlasmaTicks] = useState<boolean>(true);
  const [hoveredPixel, setHoveredPixel] = useState<PlasmaPixelProbe | null>(null);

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

    let maxI = 1e-30;
    let maxAbsQ = 1e-30;
    let maxAbsU = 1e-30;
    let maxAbsV = 1e-30;
    let maxAbsVCirc = 1e-4;
    const shadowMask: number[][] = [];
    const diskMask: number[][] = [];

    for (let r = 0; r < ny; r++) {
      const srow: number[] = [];
      const drow: number[] = [];
      for (let c = 0; c < nx; c++) {
        maxI = Math.max(maxI, result.stokes_i_matrix[r][c]);
        maxAbsQ = Math.max(maxAbsQ, Math.abs(result.stokes_q_plasma_matrix[r][c]));
        maxAbsU = Math.max(maxAbsU, Math.abs(result.stokes_u_plasma_matrix[r][c]));
        maxAbsV = Math.max(maxAbsV, Math.abs(result.stokes_v_plasma_matrix[r][c]));
        maxAbsVCirc = Math.max(maxAbsVCirc, Math.abs(result.circular_polarization_fraction_matrix[r][c]));
        const st = result.status_matrix[r][c];
        srow.push(st === "SHADOW" ? 1.0 : 0.0);
        drow.push(result.stokes_i_matrix[r][c] > 0.0 && st !== "SHADOW" ? 1.0 : 0.0);
      }
      shadowMask.push(srow);
      diskMask.push(drow);
    }

    const deltaDegMat: number[][] = result.faraday_rotation_delta_evpa_deg_matrix.map((row) =>
      row.map((val) => (val === null ? 0.0 : val))
    );

    for (let py = 0; py < H; py++) {
      const fy = (py / Math.max(1, H - 1)) * (ny - 1);
      for (let px = 0; px < W; px++) {
        const fx = (px / Math.max(1, W - 1)) * (nx - 1);
        const sa = smoothstep(0.32, 0.72, bilinearSample(shadowMask, fx, fy, nx, ny));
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

          if (channel === "plasma_i_ticks" || channel === "vacuum_vs_plasma") {
            [rr, gg, bb] = intensityFireColor(iv / maxI);
          } else if (channel === "faraday_rotation") {
            const dchi = bilinearSample(deltaDegMat, fx, fy, nx, ny);
            [rr, gg, bb] = divergingColor(dchi / 90.0, "amber");
          } else if (channel === "faraday_conversion") {
            const vc = bilinearSample(result.circular_polarization_fraction_matrix, fx, fy, nx, ny);
            [rr, gg, bb] = divergingColor(vc / maxAbsVCirc, "magenta");
          } else if (channel === "pol_fraction") {
            const pEst = bilinearSample(result.polarization_fraction_plasma_matrix, fx, fy, nx, ny);
            [rr, gg, bb] = polFractionColor(pEst);
          } else if (channel === "stokes_q") {
            const qv = bilinearSample(result.stokes_q_plasma_matrix, fx, fy, nx, ny);
            [rr, gg, bb] = divergingColor(qv / maxAbsQ, "amber");
          } else if (channel === "stokes_u") {
            const uv = bilinearSample(result.stokes_u_plasma_matrix, fx, fy, nx, ny);
            [rr, gg, bb] = divergingColor(uv / maxAbsU, "amber");
          } else {
            const vv = bilinearSample(result.stokes_v_plasma_matrix, fx, fy, nx, ny);
            [rr, gg, bb] = divergingColor(vv / maxAbsV, "magenta");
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

    // Draw computed EVPA polarization direction vectors directly from backend matrices
    const drawTicks = showPlasmaTicks || channel === "vacuum_vs_plasma";
    if (drawTicks) {
      ctx.save();
      const stride = Math.max(1, Math.round(nx / 18));
      const baseLen = (W / Math.max(16, nx)) * 0.72;
      ctx.lineCap = "round";

      for (let r = 0; r < ny; r += stride) {
        for (let c = 0; c < nx; c += stride) {
          const status = result.status_matrix[r][c];
          const stI = result.stokes_i_matrix[r][c];
          if (status === "SHADOW" || stI <= 0.015 * maxI) continue;

          const cx = (c / Math.max(1, nx - 1)) * W;
          const cy = (r / Math.max(1, ny - 1)) * H;

          // If Vacuum vs Plasma comparison mode, draw subtle vacuum reference ticks underneath
          if (channel === "vacuum_vs_plasma") {
            const evVacDeg = result.evpa_vacuum_deg_matrix[r][c];
            const pVac = result.polarization_fraction_vacuum_matrix[r][c];
            if (evVacDeg !== null && pVac > 1e-6) {
              const radV = (evVacDeg * Math.PI) / 180.0;
              const dxv = Math.cos(radV);
              const dyv = -Math.sin(radV);
              const lenV = baseLen * (0.45 + 0.7 * pVac) * (0.55 + 0.45 * Math.pow(stI / maxI, 0.3));
              ctx.strokeStyle = "rgba(251, 191, 36, 0.85)";
              ctx.lineWidth = 2.0;
              ctx.setLineDash([4, 3]);
              ctx.beginPath();
              ctx.moveTo(cx - dxv * lenV, cy - dyv * lenV);
              ctx.lineTo(cx + dxv * lenV, cy + dyv * lenV);
              ctx.stroke();
              ctx.setLineDash([]);
            }
          }

          const evPlaDeg = result.evpa_plasma_deg_matrix[r][c];
          const pPla = result.polarization_fraction_plasma_matrix[r][c];
          if (evPlaDeg !== null && pPla > 1e-6) {
            const radP = (evPlaDeg * Math.PI) / 180.0;
            const dxp = Math.cos(radP);
            const dyp = -Math.sin(radP);
            const lenP = baseLen * (0.45 + 0.75 * pPla) * (0.55 + 0.45 * Math.pow(stI / maxI, 0.3));

            ctx.strokeStyle = "rgba(2, 6, 23, 0.8)";
            ctx.lineWidth = 3.2;
            ctx.beginPath();
            ctx.moveTo(cx - dxp * lenP, cy - dyp * lenP);
            ctx.lineTo(cx + dxp * lenP, cy + dyp * lenP);
            ctx.stroke();

            ctx.strokeStyle = "#38bdf8";
            ctx.lineWidth = 1.7;
            ctx.beginPath();
            ctx.moveTo(cx - dxp * lenP, cy - dyp * lenP);
            ctx.lineTo(cx + dxp * lenP, cy + dyp * lenP);
            ctx.stroke();
          }
        }
      }
      ctx.restore();
    }

    // Subtle astronomical reticle
    ctx.save();
    ctx.strokeStyle = "rgba(148, 163, 184, 0.14)";
    ctx.setLineDash([4, 5]);
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(W / 2, 0);
    ctx.lineTo(W / 2, H);
    ctx.moveTo(0, H / 2);
    ctx.lineTo(W, H / 2);
    ctx.stroke();
    ctx.restore();

    if (selectedPixel) {
      const px = (selectedPixel.pixel_x / Math.max(1, nx - 1)) * W;
      const py = (selectedPixel.pixel_y / Math.max(1, ny - 1)) * H;
      ctx.save();
      ctx.strokeStyle = "#22d3ee";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(px, py, 9, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }
  }, [result, channel, selectedPixel, showPlasmaTicks]);

  const probeAtEvent = (e: React.MouseEvent<HTMLCanvasElement>): PlasmaPixelProbe | null => {
    const canvas = canvasRef.current;
    if (!canvas || !result) return null;
    const rect = canvas.getBoundingClientRect();
    const u = clamp((e.clientX - rect.left) / rect.width, 0, 1);
    const v = clamp((e.clientY - rect.top) / rect.height, 0, 1);
    const ix = clamp(Math.round(u * (result.nx - 1)), 0, result.nx - 1);
    const iy = clamp(Math.round(v * (result.ny - 1)), 0, result.ny - 1);
    return {
      pixel_x: ix,
      pixel_y: iy,
      alpha_rg: result.alphas[ix],
      beta_rg: result.betas[iy],
      status: result.status_matrix[iy][ix],
      disk_radius_rg: result.disk_radius_matrix[iy][ix],
      frequency_shift_g: result.redshift_matrix[iy][ix],
      stokes_i: result.stokes_i_matrix[iy][ix],
      stokes_q_vacuum: result.stokes_q_vacuum_matrix[iy][ix],
      stokes_u_vacuum: result.stokes_u_vacuum_matrix[iy][ix],
      stokes_q_plasma: result.stokes_q_plasma_matrix[iy][ix],
      stokes_u_plasma: result.stokes_u_plasma_matrix[iy][ix],
      stokes_v_plasma: result.stokes_v_plasma_matrix[iy][ix],
      polarization_fraction_vacuum: result.polarization_fraction_vacuum_matrix[iy][ix],
      polarization_fraction_plasma: result.polarization_fraction_plasma_matrix[iy][ix],
      circular_polarization_fraction: result.circular_polarization_fraction_matrix[iy][ix],
      evpa_vacuum_deg: result.evpa_vacuum_deg_matrix[iy][ix],
      evpa_plasma_deg: result.evpa_plasma_deg_matrix[iy][ix],
      faraday_rotation_delta_evpa_deg: result.faraday_rotation_delta_evpa_deg_matrix[iy][ix],
      faraday_rotation_depth_rad: result.faraday_rotation_depth_matrix[iy][ix],
      faraday_conversion_depth_rad: result.faraday_conversion_depth_matrix[iy][ix],
    };
  };

  const activeProbe = hoveredPixel ?? selectedPixel;

  const channelLabel =
    channel === "plasma_i_ticks"
      ? "Stokes I + Magnetized Plasma EVPA Ticks"
      : channel === "vacuum_vs_plasma"
      ? "Vacuum (Dashed Gold) vs Plasma (Solid Cyan) EVPA Comparison"
      : channel === "faraday_rotation"
      ? "Faraday Rotation Map Δχ = χ_plasma − χ_vac [−90°, +90°]"
      : channel === "faraday_conversion"
      ? "Faraday Conversion Map V / I (Circular Polarization)"
      : channel === "pol_fraction"
      ? "Plasma Linear Polarization Fraction P_L = √(Q²+U²)/I"
      : channel === "stokes_q"
      ? "Plasma Stokes Q (+0° / −90°)"
      : channel === "stokes_u"
      ? "Plasma Stokes U (+45° / −45°)"
      : "Plasma Stokes V (Circular)";

  return (
    <div className="bg-slate-950/90 border border-slate-800/90 rounded-2xl p-4 flex flex-col gap-3 shadow-2xl relative">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-800/80">
        <div className="flex items-center gap-2 text-xs font-mono">
          <Activity className="w-4 h-4 text-emerald-400" />
          <span className="font-bold text-slate-200">{channelLabel}</span>
          {result && (
            <span className="px-2 py-0.5 rounded bg-slate-900 border border-slate-700 text-[10px] text-cyan-300">
              {result.plasma.observing_frequency_ghz.toFixed(0)} GHz · B = {result.plasma.magnetic_field_gauss.toFixed(1)} G
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={() => setShowPlasmaTicks((v) => !v)}
          className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg border text-[11px] font-mono transition-colors ${
            showPlasmaTicks
              ? "bg-sky-500/15 border-sky-500/40 text-sky-300"
              : "bg-slate-900 border-slate-700 text-slate-400"
          }`}
        >
          <Eye className="w-3.5 h-3.5" />
          <span>{showPlasmaTicks ? "EVPA Vectors: On" : "EVPA Vectors: Off"}</span>
        </button>
      </div>

      <div className="relative rounded-xl overflow-hidden border border-slate-800/90 bg-slate-950 aspect-[6/5] w-full flex items-center justify-center">
        <canvas
          ref={canvasRef}
          width={640}
          height={533}
          onMouseMove={(e) => setHoveredPixel(probeAtEvent(e))}
          onMouseLeave={() => setHoveredPixel(null)}
          onClick={(e) => {
            const p = probeAtEvent(e);
            if (p) onSelectPixel(p);
          }}
          className="w-full h-full object-contain cursor-crosshair"
        />

        {isLoading && (
          <div className="absolute inset-0 bg-slate-950/75 backdrop-blur-sm flex flex-col items-center justify-center gap-2 text-xs font-mono text-sky-300">
            <div className="w-8 h-8 rounded-full border-2 border-sky-400 border-t-transparent animate-spin" />
            <span>Solving Kerr Parallel Transport + Faraday Transfer ({Math.round(renderProgress * 100)}%)</span>
          </div>
        )}
      </div>

      {/* Live Pixel Probe Telemetry Strip */}
      <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 rounded-xl bg-slate-900/75 border border-slate-800 text-[11px] font-mono">
        <div className="flex items-center gap-2 text-slate-300">
          <Crosshair className="w-3.5 h-3.5 text-cyan-400" />
          {activeProbe ? (
            <span>
              ({activeProbe.alpha_rg.toFixed(2)}, {activeProbe.beta_rg.toFixed(2)}) r_g ·{" "}
              <strong className="text-sky-300">{activeProbe.status}</strong> ·{" "}
              EVPA_vac:{" "}
              <strong className="text-amber-300">
                {activeProbe.evpa_vacuum_deg !== null ? `${activeProbe.evpa_vacuum_deg.toFixed(1)}°` : "—"}
              </strong>{" "}
              → EVPA_pla:{" "}
              <strong className="text-cyan-300">
                {activeProbe.evpa_plasma_deg !== null ? `${activeProbe.evpa_plasma_deg.toFixed(1)}°` : "—"}
              </strong>{" "}
              (Δχ ={" "}
              <strong className="text-emerald-300">
                {activeProbe.faraday_rotation_delta_evpa_deg !== null
                  ? `${activeProbe.faraday_rotation_delta_evpa_deg >= 0 ? "+" : ""}${activeProbe.faraday_rotation_delta_evpa_deg.toFixed(1)}°`
                  : "—"}
              </strong>
              ) · V/I:{" "}
              <strong className="text-fuchsia-300">
                {(activeProbe.circular_polarization_fraction * 100).toFixed(2)}%
              </strong>
            </span>
          ) : (
            <span className="text-slate-400 flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5" />
              Hover or click any screen pixel to compare Vacuum vs Magnetized Plasma Stokes (I, Q, U, V)
            </span>
          )}
        </div>
      </div>
    </div>
  );
}

"use client";

import React, { useMemo } from "react";
import type { Day21RayPayload } from "./types";

interface Props {
  primaryRay: Day21RayPayload | null;
  vacuumRay: Day21RayPayload | null;
}

export default function CoupledPolarizationCanvas({ primaryRay, vacuumRay }: Props) {
  const { width, height, viewExtentRg, toPx, polMarkers, poincarePath, initPoincare, finPoincare } = useMemo(() => {
    const w = 580;
    const h = 420;
    const maxR = primaryRay
      ? Math.max(
          16.0,
          Math.min(
            36.0,
            Math.max(
              ...primaryRay.samples.x_rg.map((v) => Math.abs(v)),
              ...primaryRay.samples.y_rg.map((v) => Math.abs(v))
            ) * 1.15
          )
        )
      : 32.0;

    const scale = Math.min(w, h) / (2.0 * maxR);
    const mapPt = (x: number, y: number): [number, number] => [w * 0.5 + x * scale, h * 0.5 - y * scale];

    const markers: Array<{
      x: number;
      y: number;
      evpaDeg: number;
      pl: number;
      pv: number;
      bx: number;
      by: number;
    }> = [];

    if (primaryRay && primaryRay.samples.x_rg.length > 0) {
      const s = primaryRay.samples;
      const n = s.x_rg.length;
      const stride = Math.max(1, Math.floor(n / 12));
      for (let i = 0; i < n; i += stride) {
        const [px, py] = mapPt(s.x_rg[i], s.y_rg[i]);
        const phi = s.phi_rad[i];
        const bLoc = s.b_hat_loc[i] || [0, 0, 0];
        // Project orthonormal (b_r, b_phi) in equatorial orbital plane (x, y)
        const bx = bLoc[0] * Math.cos(phi) - bLoc[2] * Math.sin(phi);
        const by = bLoc[0] * Math.sin(phi) + bLoc[2] * Math.cos(phi);
        markers.push({
          x: px,
          y: py,
          evpaDeg: s.evpa_deg[i] ?? 0,
          pl: s.linear_pol_fraction[i],
          pv: s.circular_pol_fraction[i],
          bx,
          by,
        });
      }
    }

    const pPts: string[] = [];
    let pStart: [number, number] = [0, 0];
    let pEnd: [number, number] = [0, 0];
    if (primaryRay && primaryRay.samples.stokes_q.length > 0) {
      const s = primaryRay.samples;
      const si = Math.max(1e-12, primaryRay.initial_stokes.i);
      for (let i = 0; i < s.stokes_q.length; i++) {
        const q = s.stokes_q[i] / si;
        const u = s.stokes_u[i] / si;
        const cx = 80 + q * 62;
        const cy = 80 - u * 62;
        pPts.push(`${cx.toFixed(1)},${cy.toFixed(1)}`);
        if (i === 0) pStart = [cx, cy];
        if (i === s.stokes_q.length - 1) pEnd = [cx, cy];
      }
    }

    return {
      width: w,
      height: h,
      viewExtentRg: maxR,
      toPx: mapPt,
      polMarkers: markers,
      poincarePath: pPts.join(" "),
      initPoincare: pStart,
      finPoincare: pEnd,
    };
  }, [primaryRay]);

  const rayPathStr = useMemo(() => {
    if (!primaryRay) return "";
    const s = primaryRay.samples;
    return s.x_rg
      .map((x, idx) => {
        const [px, py] = toPx(x, s.y_rg[idx]);
        return `${px.toFixed(1)},${py.toFixed(1)}`;
      })
      .join(" ");
  }, [primaryRay, toPx]);

  const vacPathStr = useMemo(() => {
    if (!vacuumRay) return "";
    const s = vacuumRay.samples;
    return s.x_rg
      .map((x, idx) => {
        const [px, py] = toPx(x, s.y_rg[idx]);
        return `${px.toFixed(1)},${py.toFixed(1)}`;
      })
      .join(" ");
  }, [vacuumRay, toPx]);

  const [bhX, bhY] = toPx(0, 0);
  const scalePxPerRg = Math.min(width, height) / (2.0 * viewExtentRg);
  const horizonPx = 2.0 * scalePxPerRg;
  const photonSpherePx = 3.0 * scalePxPerRg;

  return (
    <div className="bg-slate-900/75 border border-slate-800 rounded-2xl p-4 shadow-xl space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-slate-100">
            Refracted Ray, Local B-Field & Evolving Polarization Ellipses
          </h3>
          <p className="text-[11px] text-slate-400">
            Schwarzschild r_s = 2 r_g (black disk), photon sphere 3 r_g (dashed), cyan ray with EVPA ellipses & amber B-vectors.
          </p>
        </div>
        {primaryRay && (
          <div className="flex flex-wrap gap-2 text-[11px] font-mono">
            <span className="px-2 py-0.5 rounded bg-cyan-950/70 border border-cyan-700/50 text-cyan-300">
              {primaryRay.carrier_mode}-Mode ({primaryRay.termination_reason})
            </span>
            {primaryRay.evpa_change_deg !== null && (
              <span className="px-2 py-0.5 rounded bg-slate-950 border border-slate-700 text-amber-300">
                Δχ = {primaryRay.evpa_change_deg >= 0 ? "+" : ""}
                {primaryRay.evpa_change_deg.toFixed(2)}°
              </span>
            )}
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4 items-center">
        <div className="xl:col-span-8 relative rounded-xl overflow-hidden bg-slate-950 border border-slate-800/90">
          <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto block" role="img" aria-label="Refracted ray and evolving polarization vectors">
            <defs>
              <radialGradient id="bhGlow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor="#0f172a" />
                <stop offset="40%" stopColor="#1e1b4b" stopOpacity="0.28" />
                <stop offset="100%" stopColor="#020617" stopOpacity="0" />
              </radialGradient>
            </defs>

            <rect width={width} height={height} fill="#020617" />
            <circle cx={bhX} cy={bhY} r={horizonPx * 4.5} fill="url(#bhGlow)" />

            {/* Coordinate grid rings */}
            {[10, 20, 30].map((ringRg) =>
              ringRg < viewExtentRg ? (
                <circle
                  key={ringRg}
                  cx={bhX}
                  cy={bhY}
                  r={ringRg * scalePxPerRg}
                  fill="none"
                  stroke="#1e293b"
                  strokeWidth="0.75"
                  strokeDasharray="3 4"
                />
              ) : null
            )}

            {/* Photon sphere 3 rg & Event Horizon 2 rg */}
            <circle
              cx={bhX}
              cy={bhY}
              r={photonSpherePx}
              fill="none"
              stroke="#fb923c"
              strokeWidth="1.2"
              strokeDasharray="4 4"
            />
            <circle cx={bhX} cy={bhY} r={horizonPx} fill="#000000" stroke="#f97316" strokeWidth="1.5" />

            {/* Vacuum comparison geodesic */}
            {vacPathStr && (
              <polyline
                fill="none"
                stroke="#94a3b8"
                strokeWidth="1.4"
                strokeDasharray="5 4"
                points={vacPathStr}
                opacity="0.7"
              />
            )}

            {/* Coupled polarization carrier trajectory */}
            {rayPathStr && (
              <polyline fill="none" stroke="#22d3ee" strokeWidth="2.2" points={rayPathStr} />
            )}

            {/* Local magnetic field arrows & EVPA polarization ellipses */}
            {polMarkers.map((m, idx) => {
              const rx = Math.max(2.5, 11.0 * Math.sqrt(Math.max(0.05, m.pl)));
              const ry = Math.max(1.2, rx * Math.min(0.95, Math.abs(m.pv) * 0.9 + 0.12));
              const bLen = Math.hypot(m.bx, m.by);
              const bScale = bLen > 1e-6 ? 15.0 / bLen : 0;
              return (
                <g key={idx}>
                  {bScale > 0 && (
                    <line
                      x1={m.x}
                      y1={m.y}
                      x2={m.x + m.bx * bScale}
                      y2={m.y - m.by * bScale}
                      stroke="#fbbf24"
                      strokeWidth="1.2"
                      opacity="0.78"
                    />
                  )}
                  <ellipse
                    cx={m.x}
                    cy={m.y}
                    rx={rx}
                    ry={ry}
                    transform={`rotate(${-m.evpaDeg} ${m.x} ${m.y})`}
                    fill={m.pv >= 0 ? "rgba(56,189,248,0.16)" : "rgba(244,63,94,0.18)"}
                    stroke={Math.abs(m.pv) > 0.12 ? "#fb7185" : "#38bdf8"}
                    strokeWidth="1.35"
                  />
                </g>
              );
            })}
          </svg>
        </div>

        {/* Poincare Linear Plane (Q/I, U/I) Inset */}
        <div className="xl:col-span-4 bg-slate-950/90 border border-slate-800 rounded-xl p-3 space-y-2">
          <div className="text-xs font-semibold text-slate-200">Poincaré Equatorial Projection (Q/I vs U/I)</div>
          <svg viewBox="0 0 160 160" className="w-full max-w-[200px] mx-auto block" role="img" aria-label="Poincare Stokes Q and U trajectory">
            <circle cx="80" cy="80" r="62" fill="#0f172a" stroke="#334155" strokeWidth="1" />
            <line x1="12" y1="80" x2="148" y2="80" stroke="#1e293b" strokeWidth="1" />
            <line x1="80" y1="12" x2="80" y2="148" stroke="#1e293b" strokeWidth="1" />
            <text x="145" y="76" fontSize="8" fill="#64748b" textAnchor="end">+Q</text>
            <text x="84" y="20" fontSize="8" fill="#64748b">+U</text>
            {poincarePath && <polyline fill="none" stroke="#22d3ee" strokeWidth="2" points={poincarePath} />}
            {primaryRay && (
              <>
                <circle cx={initPoincare[0]} cy={initPoincare[1]} r="3.5" fill="#10b981" />
                <circle cx={finPoincare[0]} cy={finPoincare[1]} r="4" fill="#f43f5e" />
              </>
            )}
          </svg>
          <div className="text-[11px] text-slate-400 space-y-0.5 font-mono">
            <div className="flex justify-between">
              <span className="text-emerald-400">● Launch (Q₀,U₀,V₀)</span>
              <span>
                {primaryRay
                  ? `(${primaryRay.initial_stokes.q.toFixed(2)}, ${primaryRay.initial_stokes.u.toFixed(2)}, ${primaryRay.initial_stokes.v.toFixed(2)})`
                  : "—"}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-rose-400">● Final (Q,U,V)</span>
              <span>
                {primaryRay
                  ? `(${primaryRay.final_stokes.q.toFixed(2)}, ${primaryRay.final_stokes.u.toFixed(2)}, ${primaryRay.final_stokes.v.toFixed(2)})`
                  : "—"}
              </span>
            </div>
            <div className="text-[10px] text-slate-500 pt-1">
              Inward radius inside Poincaré unit disk reflects linear-to-circular conversion (V ≠ 0) while preserving Q²+U²+V².
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

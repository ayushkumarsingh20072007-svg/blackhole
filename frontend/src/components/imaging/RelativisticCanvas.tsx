"use client";

import React, { useRef, useEffect, useState, useCallback } from "react";
import type { ImagingResult, InspectedPixelData, ImageColorMap } from "./types";
import { ZoomIn, ZoomOut, RotateCcw, Crosshair, Layers, Info } from "lucide-react";

interface RelativisticCanvasProps {
  imageResult: ImagingResult | null;
  colormap: ImageColorMap;
  selectedPixel: InspectedPixelData | null;
  onSelectPixel: (pixel: InspectedPixelData) => void;
  isLoading: boolean;
  renderProgress?: number;
  showOverlayGuides: boolean;
  onToggleOverlayGuides: () => void;
}

export default function RelativisticCanvas({
  imageResult,
  colormap,
  selectedPixel,
  onSelectPixel,
  isLoading,
  renderProgress,
  showOverlayGuides,
  onToggleOverlayGuides,
}: RelativisticCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);

  const [hoveredPixel, setHoveredPixel] = useState<InspectedPixelData | null>(null);
  const [zoom, setZoom] = useState<number>(1.0);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState<boolean>(false);
  const [dragStart, setDragStart] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [smoothInterpolation, setSmoothInterpolation] = useState<boolean>(true);

  // Map intensity and redshift to RGBA on client
  const renderCanvas = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas || !imageResult) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const nx = imageResult.nx;
    const ny = imageResult.ny;

    canvas.width = nx;
    canvas.height = ny;

    const imgData = ctx.createImageData(nx, ny);
    const data = imgData.data;

    // Find max intensity for normalization
    let maxI = 1e-6;
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++) {
        const val = imageResult.intensity_matrix[j]?.[i] ?? 0;
        if (val > maxI) maxI = val;
      }
    }

    let ptr = 0;
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++) {
        const status = imageResult.status_matrix[j]?.[i] ?? "ESCAPED";
        const intensity = imageResult.intensity_matrix[j]?.[i] ?? 0;
        const g = imageResult.redshift_matrix[j]?.[i] ?? 1.0;
        const r_disk = imageResult.disk_radius_matrix[j]?.[i] ?? 6.0;

        let r = 6, gCol = 8, b = 16, a = 255;

        if (status === "SHADOW") {
          r = 0; gCol = 0; b = 0;
        } else if (status === "ESCAPED") {
          r = 8; gCol = 12; b = 22;
        } else if (status.startsWith("DISK")) {
          if (colormap === "bolometric") {
            const normI = Math.pow(Math.min(1.0, Math.max(0.0, intensity / maxI)), 0.40);
            if (normI > 0.72) {
              const t = (normI - 0.72) / 0.28;
              r = 255;
              gCol = Math.round(230 + 25 * t);
              b = Math.round(180 + 75 * t);
            } else if (normI > 0.32) {
              const t = (normI - 0.32) / 0.40;
              r = 255;
              gCol = Math.round(140 + 90 * t);
              b = Math.round(20 + 160 * t);
            } else {
              const t = normI / 0.32;
              r = Math.round(50 + 205 * t);
              gCol = Math.round(10 + 130 * t);
              b = Math.round(5 + 15 * t);
            }
          } else if (colormap === "frequency_shift") {
            if (g >= 1.0) {
              // Blueshift: White to Cyan/Blue
              const t = Math.min(1.0, (g - 1.0) / 0.6);
              r = Math.round(255 * (1.0 - 0.75 * t));
              gCol = Math.round(255 * (1.0 - 0.2 * t));
              b = 255;
            } else {
              // Redshift: White to Orange/Red
              const t = Math.min(1.0, (1.0 - g) / 0.6);
              r = 255;
              gCol = Math.round(255 * (1.0 - 0.75 * t));
              b = Math.round(255 * (1.0 - 0.9 * t));
            }
          } else if (colormap === "diagnostic_order") {
            if (status === "DISK_PRIMARY") {
              r = 245; gCol = 158; b = 11; // Amber gold
            } else {
              r = 217; gCol = 70; b = 239; // Magenta for secondary ring
            }
          } else if (colormap === "lensing_order") {
            const order = imageResult.order_matrix?.[j]?.[i] ?? (status === "DISK_PRIMARY" ? 0 : 1);
            if (order === 0) {
              r = 245; gCol = 158; b = 11; // Amber Gold (n=0)
            } else if (order === 1) {
              r = 6; gCol = 182; b = 212;  // Cyan (n=1)
            } else if (order === 2) {
              r = 217; gCol = 70; b = 239; // Fuchsia (n=2)
            } else {
              r = 132; gCol = 204; b = 22; // Lime (n>=3)
            }
          } else if (colormap === "direct_only") {
            const order = imageResult.order_matrix?.[j]?.[i] ?? (status === "DISK_PRIMARY" ? 0 : 1);
            const dirI = imageResult.direct_intensity_matrix?.[j]?.[i] ?? (order === 0 ? intensity : 0);
            if (order === 0 && dirI > 0) {
              const normI = Math.pow(Math.min(1.0, Math.max(0.0, dirI / maxI)), 0.40);
              r = Math.round(245 * normI);
              gCol = Math.round(158 * normI);
              b = Math.round(11 * normI);
            } else {
              r = 8; gCol = 12; b = 22;
            }
          } else if (colormap === "lensed_only") {
            const order = imageResult.order_matrix?.[j]?.[i] ?? (status === "DISK_PRIMARY" ? 0 : 1);
            const lenI = imageResult.lensed_intensity_matrix?.[j]?.[i] ?? (order === 1 ? intensity : 0);
            if (order === 1 && lenI > 0) {
              const normI = Math.pow(Math.min(1.0, Math.max(0.0, lenI / maxI)), 0.40);
              r = Math.round(6 * normI);
              gCol = Math.round(182 * normI);
              b = Math.round(212 * normI);
            } else {
              r = 8; gCol = 12; b = 22;
            }
          } else if (colormap === "subring_only") {
            const order = imageResult.order_matrix?.[j]?.[i] ?? (status === "DISK_PRIMARY" ? 0 : 1);
            const subI = imageResult.subring_intensity_matrix?.[j]?.[i] ?? (order >= 2 ? intensity : 0);
            if (order >= 2 && subI > 0) {
              const normI = Math.pow(Math.min(1.0, Math.max(0.0, subI / maxI)), 0.40);
              r = Math.round(217 * normI);
              gCol = Math.round(70 * normI);
              b = Math.round(239 * normI);
            } else {
              r = 8; gCol = 12; b = 22;
            }
          } else if (colormap === "emission_radius") {
            const t = Math.min(1.0, Math.max(0.0, (r_disk - 2.0) / 18.0));
            r = Math.round(255 * t);
            gCol = Math.round(255 * (1.0 - Math.abs(t - 0.5) * 2.0));
            b = Math.round(255 * (1.0 - t));
          }
        }

        data[ptr] = r;
        data[ptr + 1] = gCol;
        data[ptr + 2] = b;
        data[ptr + 3] = a;
        ptr += 4;
      }
    }

    ctx.putImageData(imgData, 0, 0);
  }, [imageResult, colormap]);

  useEffect(() => {
    renderCanvas();
  }, [renderCanvas]);

  // Convert client mouse coordinates directly against scaled <canvas> bounding box
  const getPixelCoordinates = (e: React.MouseEvent<HTMLDivElement>): { x: number; y: number } | null => {
    const canvas = canvasRef.current;
    if (!canvas || !imageResult) return null;
    const rect = canvas.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return null;
    const nx = imageResult.nx;
    const ny = imageResult.ny;

    const normX = (e.clientX - rect.left) / rect.width;
    const normY = (e.clientY - rect.top) / rect.height;

    const px = Math.floor(normX * nx);
    const py = Math.floor(normY * ny);

    if (px >= 0 && px < nx && py >= 0 && py < ny) {
      return { x: px, y: py };
    }
    return null;
  };

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    if (isDragging) {
      setPan({
        x: e.clientX - dragStart.x,
        y: e.clientY - dragStart.y,
      });
      return;
    }

    const coords = getPixelCoordinates(e);
    if (coords && imageResult) {
      const { x, y } = coords;
      const alpha = imageResult.alphas[x] ?? 0;
      const beta = imageResult.betas[y] ?? 0;
      const status = imageResult.status_matrix[y]?.[x] ?? "ESCAPED";
      const g = imageResult.redshift_matrix[y]?.[x] ?? null;
      const r_disk = imageResult.disk_radius_matrix[y]?.[x] ?? null;
      const intensity = imageResult.intensity_matrix[y]?.[x] ?? 0;

      setHoveredPixel({
        pixel_x: x,
        pixel_y: y,
        alpha_rg: alpha,
        beta_rg: beta,
        status,
        frequency_shift_g: g,
        disk_radius_rg: r_disk,
        observed_intensity: intensity,
        dominant_order: imageResult.order_matrix?.[y]?.[x] ?? null,
      });
    } else {
      setHoveredPixel(null);
    }
  };

  const handleClick = (e: React.MouseEvent<HTMLDivElement>) => {
    const coords = getPixelCoordinates(e);
    if (coords && imageResult) {
      const { x, y } = coords;
      const alpha = imageResult.alphas[x] ?? 0;
      const beta = imageResult.betas[y] ?? 0;
      const status = imageResult.status_matrix[y]?.[x] ?? "ESCAPED";
      const g = imageResult.redshift_matrix[y]?.[x] ?? null;
      const r_disk = imageResult.disk_radius_matrix[y]?.[x] ?? null;
      const intensity = imageResult.intensity_matrix[y]?.[x] ?? 0;

      onSelectPixel({
        pixel_x: x,
        pixel_y: y,
        alpha_rg: alpha,
        beta_rg: beta,
        status,
        frequency_shift_g: g,
        disk_radius_rg: r_disk,
        observed_intensity: intensity,
        dominant_order: imageResult.order_matrix?.[y]?.[x] ?? null,
      });
    }
  };

  const handleMouseDown = (e: React.MouseEvent<HTMLDivElement>) => {
    if (e.button === 0 && e.shiftKey) {
      setIsDragging(true);
      setDragStart({ x: e.clientX - pan.x, y: e.clientY - pan.y });
    }
  };

  const handleMouseUp = () => setIsDragging(false);

  const resetView = () => {
    setZoom(1.0);
    setPan({ x: 0, y: 0 });
  };

  const currentInspector = hoveredPixel || selectedPixel;

  return (
    <div className="relative flex flex-col items-center justify-center w-full h-full min-h-[500px] bg-slate-950/80 rounded-2xl border border-slate-800 overflow-hidden shadow-2xl">
      {/* Top Left Status & Provenance Badges */}
      <div className="absolute top-4 left-4 z-20 flex flex-wrap items-center gap-2 pointer-events-auto">
        <div className="px-3 py-1 rounded-full bg-slate-900/90 border border-slate-700/60 backdrop-blur-md text-xs font-mono flex items-center gap-1.5 shadow-lg">
          <span
            className={`w-2 h-2 rounded-full ${
              imageResult?.isOfflineFallback
                ? "bg-amber-400 animate-pulse"
                : "bg-emerald-400"
            }`}
          />
          <span className="text-slate-300">
            {imageResult?.isOfflineFallback ? "Offline Baseline Fixture" : "Live Kerr DOP853 Ray Tracer"}
          </span>
        </div>

        <div className="px-3 py-1 rounded-full bg-slate-900/90 border border-slate-700/60 backdrop-blur-md text-xs font-mono text-slate-300">
          Grid: {imageResult?.nx ?? 0} × {imageResult?.ny ?? 0} ({imageResult?.render_time_seconds.toFixed(2)}s)
        </div>

        <button
          type="button"
          onClick={onToggleOverlayGuides}
          className={`px-3 py-1 rounded-full border text-xs font-medium transition-colors flex items-center gap-1.5 ${
            showOverlayGuides
              ? "bg-sky-950/80 border-sky-500/50 text-sky-300"
              : "bg-slate-900/80 border-slate-700/60 text-slate-400 hover:text-white"
          }`}
        >
          <Layers className="w-3.5 h-3.5" />
          {showOverlayGuides ? "Guides ON" : "Guides OFF"}
        </button>

        <button
          type="button"
          onClick={() => setSmoothInterpolation((s) => !s)}
          className={`px-3 py-1 rounded-full border text-xs font-mono transition-colors ${
            smoothInterpolation
              ? "bg-cyan-950/70 border-cyan-500/40 text-cyan-300"
              : "bg-slate-900/80 border-slate-700/60 text-slate-300 hover:text-white"
          }`}
          title="Switch between smooth display interpolation and raw simulation grid pixels"
        >
          {smoothInterpolation ? "Smooth Upscale" : "Raw Pixels"}
        </button>
      </div>

      {/* Top Right Zoom Controls */}
      <div className="absolute top-4 right-4 z-20 flex items-center gap-1.5 bg-slate-900/90 border border-slate-700/60 rounded-xl p-1 backdrop-blur-md shadow-lg">
        <button
          onClick={() => setZoom((z) => Math.min(3.5, z + 0.25))}
          className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-300 hover:text-white transition-colors"
          title="Zoom In"
        >
          <ZoomIn className="w-4 h-4" />
        </button>
        <span className="text-xs font-mono px-1.5 text-slate-400">
          {(zoom * 100).toFixed(0)}%
        </span>
        <button
          onClick={() => setZoom((z) => Math.max(0.75, z - 0.25))}
          className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-300 hover:text-white transition-colors"
          title="Zoom Out"
        >
          <ZoomOut className="w-4 h-4" />
        </button>
        <button
          onClick={resetView}
          className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-300 hover:text-white transition-colors ml-1 border-l border-slate-700/50 pl-2"
          title="Reset View"
        >
          <RotateCcw className="w-4 h-4" />
        </button>
      </div>

      {/* Main Interactive Canvas Container */}
      <div
        ref={containerRef}
        onMouseMove={handleMouseMove}
        onClick={handleClick}
        onMouseDown={handleMouseDown}
        onMouseUp={handleMouseUp}
        onMouseLeave={() => setHoveredPixel(null)}
        className="relative w-full h-full flex items-center justify-center cursor-crosshair select-none overflow-hidden"
        style={{ minHeight: "520px" }}
      >
        {isLoading && (
          <div className="absolute inset-0 z-30 flex flex-col items-center justify-center bg-slate-950/80 backdrop-blur-sm p-4">
            <div className="w-12 h-12 rounded-full border-2 border-orange-500/20 border-t-orange-500 animate-spin mb-3"></div>
            <p className="text-sm font-mono text-orange-400 tracking-wider font-semibold">
              NUMERICAL RAY TRACING IN PROGRESS...
            </p>
            {renderProgress !== undefined && renderProgress > 0 && (
              <div className="w-64 max-w-full mt-3 flex flex-col items-center gap-1.5">
                <div className="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden border border-slate-700">
                  <div
                    className="bg-gradient-to-r from-orange-500 to-amber-400 h-2.5 rounded-full transition-all duration-300"
                    style={{ width: `${Math.min(100, Math.max(2, Math.round(renderProgress * 100)))}%` }}
                  />
                </div>
                <span className="text-xs font-mono font-bold text-orange-300">
                  {Math.min(100, Math.round(renderProgress * 100))}% Complete
                </span>
              </div>
            )}
            <p className="text-xs text-slate-400 mt-2 font-mono">
              Solving Carter Mino-Time Geodesics (DOP853)
            </p>
          </div>
        )}

        <div
          className="relative transition-transform duration-75 w-[min(90%,500px)] aspect-square"
          style={{
            transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`,
          }}
        >
          <canvas
            ref={canvasRef}
            className="w-full h-full block rounded-xl shadow-2xl border border-slate-800/80"
            style={{ imageRendering: smoothInterpolation ? "auto" : "pixelated" }}
          />

          {/* Optional Scientific Overlay Guides */}
          {showOverlayGuides && imageResult && (
            <div className="absolute inset-0 pointer-events-none">
              {/* Critical Schwarzschild Shadow Reference Circle: diameter 2*sqrt(27) ~ 10.3923 rg */}
              {(() => {
                const spanRg =
                  imageResult.alphas.length > 1
                    ? Math.abs(imageResult.alphas[imageResult.alphas.length - 1] - imageResult.alphas[0])
                    : 24.0;
                const shadowPct = Math.min(95, Math.max(8, (10.3923048 / Math.max(1e-3, spanRg)) * 100));
                return (
                  <div
                    className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 rounded-full border border-dashed border-red-500/45 pointer-events-none"
                    style={{ width: `${shadowPct}%`, height: `${shadowPct}%` }}
                    title="Critical Schwarzschild Shadow Circle (b = 3√3 r_g)"
                  />
                );
              })()}
              {/* Celestial Coordinate Crosshairs */}
              <div className="absolute left-0 right-0 top-1/2 h-[1px] bg-sky-500/20" />
              <div className="absolute top-0 bottom-0 left-1/2 w-[1px] bg-sky-500/20" />
            </div>
          )}

          {/* Selected Pixel Reticle */}
          {selectedPixel && imageResult && (
            <div
              className="absolute pointer-events-none w-3 h-3 -translate-x-1/2 -translate-y-1/2 border border-sky-400 rounded-sm shadow-md shadow-sky-500/50"
              style={{
                left: `${((selectedPixel.pixel_x + 0.5) / imageResult.nx) * 100}%`,
                top: `${((selectedPixel.pixel_y + 0.5) / imageResult.ny) * 100}%`,
              }}
            />
          )}
        </div>
      </div>

      {/* Bottom Floating Telemetry Bar */}
      <div className="absolute bottom-4 left-4 right-4 z-20 pointer-events-none">
        <div className="mx-auto max-w-4xl bg-slate-900/90 border border-slate-700/80 rounded-xl p-3 backdrop-blur-md shadow-2xl pointer-events-auto flex flex-wrap items-center justify-between gap-3 text-xs font-mono">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-1.5 text-slate-300">
              <Crosshair className="w-4 h-4 text-sky-400" />
              <span>
                Screen (α, β):{" "}
                <span className="text-white font-bold">
                  {currentInspector
                    ? `(${currentInspector.alpha_rg.toFixed(2)}, ${currentInspector.beta_rg.toFixed(2)}) rg`
                    : "Hover pixel to inspect"}
                </span>
              </span>
            </div>

            <div className="hidden sm:flex items-center gap-1 text-slate-400">
              Status:{" "}
              <span
                className={`font-semibold px-2 py-0.5 rounded text-[11px] ${
                  currentInspector?.status === "SHADOW"
                    ? "bg-slate-800 text-red-400 border border-red-900/50"
                    : currentInspector?.status.startsWith("DISK")
                    ? "bg-amber-950/60 text-amber-300 border border-amber-800/50"
                    : "bg-slate-800 text-emerald-400 border border-emerald-900/50"
                }`}
              >
                {currentInspector?.status ?? "—"}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-4 text-slate-300">
            {currentInspector?.frequency_shift_g !== null && currentInspector?.frequency_shift_g !== undefined ? (
              <>
                <div>
                  Shift g:{" "}
                  <span
                    className={`font-bold ${
                      currentInspector.frequency_shift_g > 1.0
                        ? "text-sky-300"
                        : "text-orange-400"
                    }`}
                  >
                    {currentInspector.frequency_shift_g.toFixed(3)}
                    {currentInspector.frequency_shift_g > 1.0 ? " (Blueshift)" : " (Redshift)"}
                  </span>
                </div>
                <div>
                  Radius r:{" "}
                  <span className="text-amber-300 font-bold">
                    {currentInspector.disk_radius_rg?.toFixed(2)} rg
                  </span>
                </div>
                <div>
                  Obs I:{" "}
                  <span className="text-emerald-300 font-bold">
                    {currentInspector.observed_intensity.toFixed(3)}
                  </span>
                </div>
              </>
            ) : (
              <span className="text-slate-400 italic">
                {currentInspector?.status === "SHADOW"
                  ? "Event Horizon Trapped Ray (Zero Flux)"
                  : "Escaped to Asymptotic Boundary"}
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}


"use client";

import React, { useEffect, useRef } from "react";

interface SpacetimeHeroProps {
  dilationFactor: number;
  radiusMultiple: number;
}

export default function SpacetimeHero({ dilationFactor, radiusMultiple }: SpacetimeHeroProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let animationFrameId: number;
    let time = 0;

    const render = () => {
      time += 0.02;
      const width = canvas.width;
      const height = canvas.height;

      ctx.clearRect(0, 0, width, height);

      // 1. Draw subtle background stars
      ctx.fillStyle = "#ffffff";
      for (let i = 0; i < 40; i++) {
        const sx = (Math.sin(i * 123.4 + time * 0.05) * 0.5 + 0.5) * width;
        const sy = (Math.cos(i * 321.7 + time * 0.03) * 0.5 + 0.5) * height;
        const radius = (Math.sin(i + time) * 0.5 + 0.5) * 1.5 + 0.5;
        ctx.beginPath();
        ctx.arc(sx, sy, radius, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(255, 255, 255, ${0.3 + (i % 5) * 0.15})`;
        ctx.fill();
      }

      // 2. Center coordinates for the Black Hole
      const cx = width * 0.52;
      const cy = height * 0.48;
      const bhRadius = 46;

      // 3. Accretion Disk Glow (Warped Lensing Profile)
      const gradGlow = ctx.createRadialGradient(cx, cy, bhRadius * 0.9, cx, cy, bhRadius * 3.8);
      gradGlow.addColorStop(0, "rgba(255, 255, 255, 0.95)");
      gradGlow.addColorStop(0.12, "rgba(251, 146, 60, 0.85)"); // bright orange
      gradGlow.addColorStop(0.35, "rgba(234, 88, 12, 0.45)");  // deep fiery orange
      gradGlow.addColorStop(0.65, "rgba(180, 83, 9, 0.18)");
      gradGlow.addColorStop(1, "rgba(0, 0, 0, 0)");

      // Outer elliptical disk
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(-0.15);
      ctx.scale(1.0, 0.38);
      ctx.beginPath();
      ctx.arc(0, 0, bhRadius * 3.5, 0, Math.PI * 2);
      ctx.fillStyle = gradGlow;
      ctx.fill();
      ctx.restore();

      // Top gravitational lensing halo
      ctx.save();
      ctx.beginPath();
      ctx.ellipse(cx, cy - 8, bhRadius * 1.5, bhRadius * 1.8, 0, Math.PI, 0);
      ctx.lineWidth = 14;
      ctx.strokeStyle = "rgba(251, 146, 60, 0.45)";
      ctx.stroke();
      ctx.restore();

      // 4. Photon Sphere (r = 1.5 * r_s)
      ctx.beginPath();
      ctx.arc(cx, cy, bhRadius * 1.5, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(56, 189, 248, 0.6)";
      ctx.lineWidth = 1.8;
      ctx.setLineDash([4, 4]);
      ctx.stroke();
      ctx.setLineDash([]);

      // 5. Black Hole Event Horizon (Shadow)
      ctx.beginPath();
      ctx.arc(cx, cy, bhRadius, 0, Math.PI * 2);
      ctx.fillStyle = "#000000";
      ctx.shadowColor = "#f97316";
      ctx.shadowBlur = 18;
      ctx.fill();
      ctx.shadowBlur = 0; // reset
      ctx.lineWidth = 2;
      ctx.strokeStyle = "rgba(255, 255, 255, 0.8)";
      ctx.stroke();

      // 6. Earth Position (Distant Observer, Far Left)
      const earthX = width * 0.14;
      const earthY = height * 0.45;

      // Earth Body
      const earthGrad = ctx.createRadialGradient(earthX - 6, earthY - 6, 2, earthX, earthY, 24);
      earthGrad.addColorStop(0, "#38bdf8");
      earthGrad.addColorStop(0.6, "#0284c7");
      earthGrad.addColorStop(1, "#0f172a");
      ctx.beginPath();
      ctx.arc(earthX, earthY, 22, 0, Math.PI * 2);
      ctx.fillStyle = earthGrad;
      ctx.fill();
      ctx.strokeStyle = "rgba(56, 189, 248, 0.4)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      // Earth Clock Badge
      ctx.fillStyle = "#ffffff";
      ctx.font = "bold 11px system-ui, sans-serif";
      ctx.fillText("EARTH (NORMAL TIME)", earthX - 60, earthY - 32);

      // Earth Clock Face
      const clockR = 12;
      const clockX = earthX;
      const clockY = earthY + 44;
      ctx.beginPath();
      ctx.arc(clockX, clockY, clockR, 0, Math.PI * 2);
      ctx.fillStyle = "#0f172a";
      ctx.fill();
      ctx.strokeStyle = "#38bdf8";
      ctx.stroke();
      // Clock hands moving at normal speed
      const earthHandAngle = time * 2;
      ctx.beginPath();
      ctx.moveTo(clockX, clockY);
      ctx.lineTo(clockX + Math.cos(earthHandAngle) * 8, clockY + Math.sin(earthHandAngle) * 8);
      ctx.strokeStyle = "#38bdf8";
      ctx.lineWidth = 2;
      ctx.stroke();

      // 7. Astronaut Spacecraft hovering near Black Hole
      // Position scales based on radiusMultiple (clamped between 1.1 and 15)
      const distFromBh = Math.min(220, Math.max(75, bhRadius * radiusMultiple * 0.55));
      const astroX = cx + distFromBh * 0.85;
      const astroY = cy + distFromBh * 0.35;

      // Draw connection line
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(astroX, astroY);
      ctx.strokeStyle = "rgba(56, 189, 248, 0.25)";
      ctx.setLineDash([3, 3]);
      ctx.stroke();
      ctx.setLineDash([]);

      // Draw Astronaut Ship (Futuristic icon)
      ctx.fillStyle = "#f8fafc";
      ctx.beginPath();
      ctx.arc(astroX, astroY, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = "#f97316";
      ctx.stroke();

      // Astronaut Label
      ctx.fillStyle = "#f97316";
      ctx.font = "bold 11px system-ui, sans-serif";
      ctx.fillText("ASTRONAUT SHIP", astroX - 35, astroY - 18);
      ctx.font = "10px system-ui, sans-serif";
      ctx.fillStyle = "#e2e8f0";
      ctx.fillText(`r = ${radiusMultiple.toFixed(2)} rs`, astroX - 22, astroY - 6);

      // Astronaut Clock Face
      const astroClockX = astroX;
      const astroClockY = astroY + 28;
      ctx.beginPath();
      ctx.arc(astroClockX, astroClockY, clockR, 0, Math.PI * 2);
      ctx.fillStyle = "#0f172a";
      ctx.fill();
      ctx.strokeStyle = "#f97316";
      ctx.stroke();
      // Clock hands moving at dilated speed (dtau/dt * normal speed)
      const astroHandAngle = time * 2 * Math.max(0.05, dilationFactor);
      ctx.beginPath();
      ctx.moveTo(astroClockX, astroClockY);
      ctx.lineTo(astroClockX + Math.cos(astroHandAngle) * 8, astroClockY + Math.sin(astroHandAngle) * 8);
      ctx.strokeStyle = "#f97316";
      ctx.lineWidth = 2;
      ctx.stroke();

      // 8. Time Dilation Wave Comparison (Infographic Style at the bottom)
      const waveY1 = height - 60;
      const waveY2 = height - 25;
      const waveStartX = width * 0.08;
      const waveEndX = width * 0.92;

      // Normal Time Wave (Fast, tightly spaced oscillations)
      ctx.beginPath();
      ctx.strokeStyle = "#38bdf8";
      ctx.lineWidth = 1.8;
      for (let x = waveStartX; x <= waveEndX; x += 2) {
        const y = waveY1 + Math.sin((x - waveStartX) * 0.06 - time * 3) * 6;
        if (x === waveStartX) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();

      ctx.fillStyle = "#38bdf8";
      ctx.font = "bold 11px system-ui, sans-serif";
      ctx.fillText("NORMAL TIME (Distant Observer / Earth) — Rapid ticks", waveStartX, waveY1 - 10);

      // Slower Time Wave (Stretched by factor: 1/dilationFactor wavelength)
      ctx.beginPath();
      ctx.strokeStyle = "#f97316";
      ctx.lineWidth = 2.2;
      const stretch = Math.max(0.1, dilationFactor);
      for (let x = waveStartX; x <= waveEndX; x += 2) {
        const y = waveY2 + Math.sin(((x - waveStartX) * 0.06 * stretch) - time * 3 * stretch) * 6;
        if (x === waveStartX) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();

      ctx.fillStyle = "#f97316";
      ctx.font = "bold 11px system-ui, sans-serif";
      ctx.fillText(
        `SLOWER TIME NEAR BLACK HOLE (Astronaut Clock slowed by ${( (1 - dilationFactor) * 100 ).toFixed(1)}%)`,
        waveStartX,
        waveY2 - 10
      );

      animationFrameId = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animationFrameId);
    };
  }, [dilationFactor, radiusMultiple]);

  return (
    <div className="relative w-full rounded-2xl overflow-hidden glass-panel border border-slate-700/50 my-6 shadow-2xl">
      <div className="absolute top-4 left-6 z-10 flex items-center gap-2">
        <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse"></span>
        <span className="text-xs uppercase tracking-widest text-slate-300 font-semibold">
          Spacetime Curvature & Geodesic Time Dilation
        </span>
      </div>

      <canvas
        ref={canvasRef}
        width={960}
        height={380}
        className="w-full h-[320px] md:h-[380px] block"
      />

      <div className="bg-slate-950/80 px-6 py-3 border-t border-slate-800 flex flex-wrap items-center justify-between text-xs text-slate-400">
        <div>
          <span className="text-slate-200 font-medium">Strong gravity slows down time:</span> Light and signals climbing out undergo gravitational redshift.
        </div>
        <div className="font-mono text-cyan-400">
          dτ/dt = √(1 - r_s / r) = {dilationFactor.toFixed(6)}
        </div>
      </div>
    </div>
  );
}


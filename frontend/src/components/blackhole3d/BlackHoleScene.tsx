"use client";

import React, { useState, useEffect } from "react";
import { Canvas } from "@react-three/fiber";
import * as THREE from "three";
import { AlertTriangle, Compass } from "lucide-react";
import SceneLighting from "./SceneLighting";
import BlackHoleCamera from "./BlackHoleCamera";
import BlackHole from "./BlackHole";
import {
  KerrPhysicalBoundaries,
  PhotonTrajectory3D,
  SceneVisualSettings,
} from "./types";

interface BlackHoleSceneProps {
  aStar: number;
  boundaries: KerrPhysicalBoundaries | null;
  trajectories: PhotonTrajectory3D[];
  settings: SceneVisualSettings;
  onSelectTrajectory: (id: string) => void;
}

/**
 * Checks whether WebGL / WebGL2 context is supported by the client browser.
 */
function isWebGLAvailable(): boolean {
  if (typeof window === "undefined") return false;
  try {
    const canvas = document.createElement("canvas");
    return !!(
      window.WebGLRenderingContext &&
      (canvas.getContext("webgl") || canvas.getContext("experimental-webgl"))
    );
  } catch (e) {
    return false;
  }
}

/**
 * BlackHoleScene Component
 * 
 * Top-level Three.js Canvas container for the interactive 3D laboratory.
 * - Handles client-side WebGL detection & graceful fallback.
 * - Caps DPR at 2.0 to conserve GPU memory and prevent overheating.
 * - Houses camera controls, lighting, and relativistic black-hole entities.
 */
export default function BlackHoleScene({
  aStar,
  boundaries,
  trajectories,
  settings,
  onSelectTrajectory,
}: BlackHoleSceneProps) {
  const [webGLSupported, setWebGLSupported] = useState<boolean>(true);
  const [mounted, setMounted] = useState<boolean>(false);

  useEffect(() => {
    setMounted(true);
    setWebGLSupported(isWebGLAvailable());
  }, []);

  if (!mounted) {
    return (
      <div className="w-full h-full min-h-[500px] flex items-center justify-center bg-slate-950 text-slate-400 font-mono text-xs">
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 border-2 border-sky-400 border-t-transparent rounded-full animate-spin" />
          <span>Initializing Relativistic 3D Engine...</span>
        </div>
      </div>
    );
  }

  if (!webGLSupported) {
    return (
      <div className="w-full h-full min-h-[500px] flex flex-col items-center justify-center bg-slate-950 border border-amber-500/30 rounded-2xl p-8 text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-amber-500/10 border border-amber-500/40 flex items-center justify-center text-amber-400">
          <AlertTriangle className="w-6 h-6" />
        </div>
        <div className="max-w-md space-y-2">
          <h3 className="text-slate-100 font-bold font-mono text-base">
            WebGL Hardware Acceleration Unavailable
          </h3>
          <p className="text-xs text-slate-400 font-sans leading-relaxed">
            Your browser or device does not support WebGL hardware acceleration. The 3D
            general relativistic simulation requires WebGL to render spacetime horizons,
            accretion disks, and 4D null-geodesic trajectories.
          </p>
        </div>
      </div>
    );
  }

  if (!boundaries) {
    return (
      <div className="w-full h-full min-h-[500px] flex items-center justify-center bg-slate-950 text-slate-400 font-mono text-xs">
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 border-2 border-sky-400 border-t-transparent rounded-full animate-spin" />
          <span>Calculating Kerr Spacetime Boundaries...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="relative w-full h-full min-h-[500px] rounded-2xl overflow-hidden bg-black select-none">
      <Canvas
        camera={{ position: [0, 8, 30], fov: 45, near: 0.1, far: 500 }}
        dpr={[1, Math.min(2, typeof window !== "undefined" ? window.devicePixelRatio : 1)]}
        gl={{
          antialias: true,
          alpha: false,
          powerPreference: "high-performance",
        }}
        onCreated={({ gl }) => {
          gl.setClearColor(new THREE.Color("#020617"), 1);
        }}
      >
        {/* Deep space illumination & starfield */}
        <SceneLighting showStars={true} />

        {/* Orbit Controls & Camera Preset Handler */}
        <BlackHoleCamera preset={settings.cameraPreset} />

        {/* Central Black Hole Physics System */}
        <BlackHole
          aStar={aStar}
          boundaries={boundaries}
          trajectories={trajectories}
          settings={settings}
          onSelectTrajectory={onSelectTrajectory}
        />
      </Canvas>

      {/* Floating Viewport Legend Overlay */}
      <div className="absolute top-4 left-4 pointer-events-none flex items-center gap-3 bg-slate-950/60 backdrop-blur-md px-3 py-1.5 rounded-lg border border-slate-800/80 font-mono text-[11px] text-slate-300">
        <div className="flex items-center gap-1.5">
          <Compass className="w-3.5 h-3.5 text-sky-400" />
          <span>Interactive Orbit: Left Click + Drag to Rotate | Scroll to Zoom</span>
        </div>
      </div>
    </div>
  );
}


"use client";

import React from "react";
import { Stars } from "@react-three/drei";

interface SceneLightingProps {
  showStars?: boolean;
}

/**
 * SceneLighting Component
 * 
 * Provides calibrated space lighting and an ambient cosmic starfield:
 * - Subtle deep-space ambient illumination.
 * - Central accretion disk point light providing warm radial falloff.
 * - Distant directional starlight for subtle rim highlights.
 */
export default function SceneLighting({ showStars = true }: SceneLightingProps) {
  return (
    <>
      {/* Deep space ambient base */}
      <ambientLight intensity={0.25} color="#0f172a" />

      {/* Accretion disk core glow */}
      <pointLight
        position={[0, 0, 0]}
        intensity={2.0}
        color="#f59e0b"
        distance={45}
        decay={1.8}
      />

      {/* Secondary fill light */}
      <pointLight
        position={[0, 4, 0]}
        intensity={0.6}
        color="#38bdf8"
        distance={30}
        decay={2.0}
      />

      {/* Distant stellar key light */}
      <directionalLight
        position={[25, 20, 15]}
        intensity={0.5}
        color="#e2e8f0"
      />

      {/* Cosmic background starfield */}
      {showStars && (
        <Stars
          radius={120}
          depth={60}
          count={2500}
          factor={4}
          saturation={0.1}
          fade={true}
          speed={0.4}
        />
      )}
    </>
  );
}


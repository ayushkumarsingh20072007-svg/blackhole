"use client";

import React, { useEffect, useRef } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import { CameraPreset } from "./types";

interface BlackHoleCameraProps {
  preset: CameraPreset;
  observerInclinationDeg?: number;
}

const PRESET_POSITIONS: Record<CameraPreset, [number, number, number]> = {
  cinematic: [0, 8, 30],
  equatorial: [0, 1.0, 32],
  polar: [0.1, 35, 0.1],
  perspective: [22, 14, 24],
};

/**
 * BlackHoleCamera Component
 * 
 * Manages responsive OrbitControls, distance clamps, damping, and preset camera switches.
 */
export default function BlackHoleCamera({ preset }: BlackHoleCameraProps) {
  const controlsRef = useRef<OrbitControlsImpl>(null);
  const { camera } = useThree();

  // Smoothly transition camera when preset changes
  useEffect(() => {
    const targetPos = PRESET_POSITIONS[preset] || PRESET_POSITIONS.cinematic;
    camera.position.set(targetPos[0], targetPos[1], targetPos[2]);
    camera.lookAt(0, 0, 0);

    if (controlsRef.current) {
      controlsRef.current.target.set(0, 0, 0);
      controlsRef.current.update();
    }
  }, [preset, camera]);

  return (
    <OrbitControls
      ref={controlsRef}
      makeDefault={true}
      enableDamping={true}
      dampingFactor={0.06}
      minDistance={3.5}
      maxDistance={90.0}
      rotateSpeed={0.8}
      zoomSpeed={0.9}
    />
  );
}


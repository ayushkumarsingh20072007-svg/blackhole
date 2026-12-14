"use client";

import React, { useMemo, useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { PhotonTrajectory3D } from "./types";

interface PhotonTrajectoriesProps {
  trajectories: PhotonTrajectory3D[];
  selectedId: string | null;
  onSelectTrajectory: (id: string) => void;
  visible?: boolean;
  isPaused?: boolean;
  speed?: number;
}

/**
 * Returns distinct styling color for physical trajectory status.
 */
function getTrajectoryColor(status: string, isSelected: boolean): string {
  if (isSelected) return "#38bdf8"; // Highlighted sky blue
  switch (status) {
    case "CAPTURED":
      return "#ef4444"; // Vivid red
    case "ESCAPED":
      return "#10b981"; // Emerald green
    case "NEAR_CRITICAL":
      return "#e879f9"; // Fuchsia / magenta
    default:
      return "#f59e0b"; // Amber warning
  }
}

/**
 * Single Animated Trajectory Curve with photon pulse
 */
function SingleTrajectory({
  trajectory,
  isSelected,
  onSelect,
  isPaused,
  speed,
}: {
  trajectory: PhotonTrajectory3D;
  isSelected: boolean;
  onSelect: (id: string) => void;
  isPaused: boolean;
  speed: number;
}) {
  const pulseRef = useRef<THREE.Mesh>(null);
  const progressRef = useRef<number>(Math.random());

  const color = useMemo(
    () => getTrajectoryColor(trajectory.status, isSelected),
    [trajectory.status, isSelected]
  );

  // Convert points to Vector3 array and Curve
  const { lineGeometry, curve } = useMemo(() => {
    const vectors = trajectory.points.map((p) => new THREE.Vector3(p[0], p[1], p[2]));
    const geo = new THREE.BufferGeometry().setFromPoints(vectors);
    const spline = vectors.length >= 2 ? new THREE.CatmullRomCurve3(vectors) : null;
    return { lineGeometry: geo, curve: spline };
  }, [trajectory.points]);

  // Construct Three.js Line object safely using primitive to avoid SVG line conflict
  const lineObject = useMemo(() => {
    const mat = new THREE.LineBasicMaterial({
      color: new THREE.Color(color),
      linewidth: isSelected ? 3 : 1,
      transparent: true,
      opacity: isSelected ? 0.95 : 0.65,
    });
    return new THREE.Line(lineGeometry, mat);
  }, [lineGeometry, color, isSelected]);

  // Animate the photon pulse along the curve
  useFrame((_, delta) => {
    if (!curve || !pulseRef.current || isPaused) return;

    progressRef.current = (progressRef.current + delta * 0.25 * speed) % 1.0;
    const pt = curve.getPointAt(progressRef.current);
    pulseRef.current.position.set(pt.x, pt.y, pt.z);
  });

  if (trajectory.points.length < 2) return null;

  return (
    <group name={`trajectory-${trajectory.id}`}>
      {/* 1. Trajectory Path Line */}
      <primitive
        object={lineObject}
        onClick={(e: any) => {
          e.stopPropagation();
          onSelect(trajectory.id);
        }}
      />

      {/* 2. Traveling Photon Pulse */}
      {curve && (
        <mesh ref={pulseRef}>
          <sphereGeometry args={[isSelected ? 0.22 : 0.14, 16, 16]} />
          <meshBasicMaterial color={color} />
        </mesh>
      )}
    </group>
  );
}

/**
 * PhotonTrajectories Component
 * 
 * Renders multiple numerical Kerr null geodesics:
 * - Color-coded by physical outcome (CAPTURED, ESCAPED, NEAR_CRITICAL).
 * - Interactive ray selection.
 * - Smooth traveling photon animation along 3D curves.
 */
export default function PhotonTrajectories({
  trajectories,
  selectedId,
  onSelectTrajectory,
  visible = true,
  isPaused = false,
  speed = 1.0,
}: PhotonTrajectoriesProps) {
  if (!visible || !trajectories || trajectories.length === 0) return null;

  return (
    <group name="numerical-photon-trajectories">
      {trajectories.map((traj) => (
        <SingleTrajectory
          key={traj.id}
          trajectory={traj}
          isSelected={selectedId === traj.id}
          onSelect={onSelectTrajectory}
          isPaused={isPaused}
          speed={speed}
        />
      ))}
    </group>
  );
}


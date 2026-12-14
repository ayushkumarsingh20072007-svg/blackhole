"use client";

import React from "react";
import * as THREE from "three";
import EventHorizon from "./EventHorizon";
import PhotonSphere from "./PhotonSphere";
import Ergosphere from "./Ergosphere";
import AccretionDisk from "./AccretionDisk";
import PhotonTrajectories from "./PhotonTrajectories";
import { KerrPhysicalBoundaries, PhotonTrajectory3D, SceneVisualSettings } from "./types";

interface BlackHoleProps {
  aStar: number;
  boundaries: KerrPhysicalBoundaries;
  trajectories: PhotonTrajectory3D[];
  settings: SceneVisualSettings;
  onSelectTrajectory: (id: string) => void;
}

/**
 * Coordinate Reference Grid & Spin Vector
 */
function CoordinateGrid({
  show,
  aStar,
  outerHorizonRg,
}: {
  show: boolean;
  aStar: number;
  outerHorizonRg: number;
}) {
  if (!show) return null;

  return (
    <group name="coordinate-grid">
      {/* Subtle equatorial reference grid */}
      <gridHelper
        args={[50, 50, "#334155", "#1e293b"]}
        position={[0, -0.01, 0]}
      />

      {/* Spin Angular Momentum Vector Arrow (aligned with +Y axis) */}
      {Math.abs(aStar) > 0.05 && (
        <group position={[0, 0, 0]}>
          {/* Shaft */}
          <mesh position={[0, outerHorizonRg + 3.0, 0]}>
            <cylinderGeometry args={[0.08, 0.08, 5.0, 16]} />
            <meshStandardMaterial
              color="#38bdf8"
              emissive="#0284c7"
              emissiveIntensity={0.6}
            />
          </mesh>
          {/* Arrowhead */}
          <mesh position={[0, outerHorizonRg + 5.8, 0]}>
            <coneGeometry args={[0.3, 0.8, 16]} />
            <meshStandardMaterial
              color="#38bdf8"
              emissive="#0284c7"
              emissiveIntensity={0.8}
            />
          </mesh>
        </group>
      )}
    </group>
  );
}

/**
 * BlackHole Master Component
 * Combines all geometric and optical layers into a unified general-relativistic system.
 */
export default function BlackHole({
  aStar,
  boundaries,
  trajectories,
  settings,
  onSelectTrajectory,
}: BlackHoleProps) {
  return (
    <group name="black-hole-system">
      {/* 1. Coordinate Grid & Spin Axis */}
      <CoordinateGrid
        show={settings.showCoordinateGrid}
        aStar={aStar}
        outerHorizonRg={boundaries.outer_horizon_radius_rg}
      />

      {/* 2. Event Horizon */}
      {settings.showEventHorizon && (
        <EventHorizon
          aStar={aStar}
          outerHorizonRg={boundaries.outer_horizon_radius_rg}
        />
      )}

      {/* 3. Static Limit / Ergosphere (Kerr only) */}
      <Ergosphere
        aStar={aStar}
        visible={settings.showErgosphere}
      />

      {/* 4. Photon Sphere (Schwarzschild) / Photon Region (Kerr) */}
      <PhotonSphere
        aStar={aStar}
        rPhProRg={boundaries.photon_orbit_prograde_radius_rg}
        rPhRetroRg={boundaries.photon_orbit_retrograde_radius_rg}
        visible={settings.showPhotonSphere}
      />

      {/* 5. Procedural Accretion Disk */}
      <AccretionDisk
        aStar={aStar}
        iscoRg={boundaries.isco_prograde_radius_rg}
        outerRadiusRg={22.0}
        visible={settings.showAccretionDisk}
        isPaused={settings.isPaused}
        speed={settings.animationSpeed}
      />

      {/* 6. Numerical 4D Photon Trajectories */}
      <PhotonTrajectories
        trajectories={trajectories}
        selectedId={settings.selectedTrajectoryId}
        onSelectTrajectory={onSelectTrajectory}
        visible={settings.showTrajectories}
        isPaused={settings.isPaused}
        speed={settings.animationSpeed}
      />
    </group>
  );
}


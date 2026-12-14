"use client";

import React, { useMemo } from "react";
import * as THREE from "three";

interface EventHorizonProps {
  aStar: number;
  outerHorizonRg: number;
  showBoundaryGlow?: boolean;
}

/**
 * EventHorizon Component
 * 
 * Renders the event horizon in dimensionless units (r_g = GM/c^2).
 * 
 * Geometry:
 * - Schwarzschild (a* = 0): Exact spherical surface of radius r_s = 2.0 r_g.
 * - Kerr (|a*| > 0): Oblate spheroidal coordinate surface in Kerr-Schild Cartesian space:
 *     Equatorial radius: R_eq = sqrt(r_+^2 + a_*^2)
 *     Polar radius: R_pole = r_+
 * 
 * Material:
 * - Completely dark interior (infinite gravitational redshift, zero local reflectance).
 * - Subtle grazing Fresnel edge glow to demarcate the horizon boundary in 3D space.
 */
export default function EventHorizon({
  aStar,
  outerHorizonRg,
  showBoundaryGlow = true,
}: EventHorizonProps) {
  const isKerr = Math.abs(aStar) > 0.05;
  const a_sq = aStar * aStar;

  // Compute exact oblate dimensions in Kerr-Schild visualization coordinates
  const { equatorialRadius, polarRadius } = useMemo(() => {
    const rPlus = Math.max(1.0, outerHorizonRg);
    const rEq = Math.sqrt(rPlus * rPlus + a_sq);
    const rPole = rPlus;
    return {
      equatorialRadius: rEq,
      polarRadius: rPole,
    };
  }, [outerHorizonRg, a_sq]);

  return (
    <group name="event-horizon-group">
      {/* 1. True Event Horizon (Absorptive Black Core) */}
      <mesh scale={[equatorialRadius, polarRadius, equatorialRadius]}>
        <sphereGeometry args={[1, 64, 64]} />
        <meshBasicMaterial color="#000000" />
      </mesh>

      {/* 2. Grazing Horizon Boundary Wire/Glow (Visual demarcation) */}
      {showBoundaryGlow && (
        <mesh scale={[equatorialRadius * 1.002, polarRadius * 1.002, equatorialRadius * 1.002]}>
          <sphereGeometry args={[1, 48, 48]} />
          <meshStandardMaterial
            color={isKerr ? "#38bdf8" : "#94a3b8"}
            emissive={isKerr ? "#0284c7" : "#475569"}
            emissiveIntensity={isKerr ? 0.35 : 0.2}
            roughness={0.8}
            metalness={0.2}
            wireframe={true}
            transparent={true}
            opacity={0.12}
          />
        </mesh>
      )}

      {/* 3. Equatorial Silhouette Ring (For Kerr spin identification) */}
      {isKerr && (
        <mesh rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry
            args={[equatorialRadius * 0.995, equatorialRadius * 1.015, 64]}
          />
          <meshBasicMaterial
            color="#38bdf8"
            transparent={true}
            opacity={0.3}
            side={THREE.DoubleSide}
          />
        </mesh>
      )}
    </group>
  );
}


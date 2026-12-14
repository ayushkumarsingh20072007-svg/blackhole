"use client";

import React, { useMemo } from "react";
import * as THREE from "three";

interface ErgosphereProps {
  aStar: number;
  visible?: boolean;
}

/**
 * Ergosphere Component
 * 
 * Renders the Kerr static limit boundary (ergosphere):
 *   r_static(theta) = r_g * (1 + sqrt(1 - a_*^2 * cos^2(theta)))
 * 
 * Key Geometric Properties:
 * - At the poles (theta = 0, pi): r_static = r_+, touching the outer event horizon.
 * - At the equator (theta = pi/2): r_static = 2.0 r_g, irrespective of spin.
 * - In this region, g_tt > 0 forces all timelike observers to co-rotate with spacetime
 *   (Lense-Thirring frame dragging).
 */
export default function Ergosphere({ aStar, visible = true }: ErgosphereProps) {
  if (!visible || Math.abs(aStar) < 0.05) return null;

  const a_sq = aStar * aStar;

  // Build exact parametric geometry for r_static(theta) in Kerr-Schild Cartesian space
  const geometry = useMemo(() => {
    const uSegments = 48; // polar colatitude theta from 0 to pi
    const vSegments = 48; // azimuth phi from 0 to 2*pi
    const positions: number[] = [];
    const indices: number[] = [];

    for (let i = 0; i <= uSegments; i++) {
      const theta = (i / uSegments) * Math.PI;
      const cos_th = Math.cos(theta);
      const sin_th = Math.sin(theta);

      // r_static(theta) in units of r_g
      const r_static = 1.0 + Math.sqrt(Math.max(0, 1.0 - a_sq * cos_th * cos_th));
      const rho = Math.sqrt(r_static * r_static + a_sq);

      for (let j = 0; j <= vSegments; j++) {
        const phi = (j / vSegments) * 2.0 * Math.PI;
        const x = rho * sin_th * Math.cos(phi);
        const z = rho * sin_th * Math.sin(phi);
        const y = r_static * cos_th;

        positions.push(x, y, z);
      }
    }

    // Triangular indices
    for (let i = 0; i < uSegments; i++) {
      for (let j = 0; j < vSegments; j++) {
        const a = i * (vSegments + 1) + j;
        const b = (i + 1) * (vSegments + 1) + j;
        const c = (i + 1) * (vSegments + 1) + (j + 1);
        const d = i * (vSegments + 1) + (j + 1);

        indices.push(a, b, d);
        indices.push(b, c, d);
      }
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
    geo.setIndex(indices);
    geo.computeVertexNormals();
    return geo;
  }, [a_sq]);

  return (
    <group name="kerr-ergosphere">
      <mesh geometry={geometry}>
        <meshStandardMaterial
          color="#06b6d4"
          emissive="#0891b2"
          emissiveIntensity={0.2}
          transparent={true}
          opacity={0.12}
          side={THREE.DoubleSide}
          wireframe={true}
        />
      </mesh>
    </group>
  );
}


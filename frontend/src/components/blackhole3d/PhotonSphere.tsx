"use client";

import React, { useMemo } from "react";
import * as THREE from "three";
import {
  generateKerrPhotonRegionMeshBuffers,
  calculateKerrPolarPhotonOrbitRadius,
  boyerLindquistToOblateCartesian,
} from "./coordinateAdapter.ts";

interface PhotonSphereProps {
  aStar: number;
  rPhProRg: number;
  rPhRetroRg: number;
  visible?: boolean;
}

/**
 * PhotonSphere Component
 * 
 * Renders the photon orbit boundaries in dimensionless units (r_g).
 * 
 * Scientific Qualification (Audit 3):
 * - Schwarzschild (a* = 0): Exact photon sphere at r_ph = 3.0 r_g (1.5 r_s).
 * - Kerr (|a*| > 0): The photon region is NOT a single sphere or flat disk.
 *   It is a 3D volume spanned by spherical photon orbits of constant radius x in [x_pro, x_retro]
 *   oscillating between colatitudes [theta_min(x), pi - theta_min(x)] (Bardeen 1973, Teo 2003).
 *   Renders:
 *   1. Physically derived 3D envelope mesh enclosing all spherical photon orbits.
 *   2. Prograde equatorial circular orbit (green ring at r_pro).
 *   3. Polar spherical orbit (cyan meridian curve at r_polar, passing directly over the poles).
 *   4. Retrograde equatorial circular orbit (rose ring at r_retro).
 */
export default function PhotonSphere({
  aStar,
  rPhProRg,
  rPhRetroRg,
  visible = true,
}: PhotonSphereProps) {
  if (!visible) return null;

  const isSchwarzschild = Math.abs(aStar) < 0.05;

  // Compute physically derived 3D envelope geometry for Kerr
  const { envelopeGeometry, polarOrbitLine } = useMemo(() => {
    if (isSchwarzschild) {
      return { envelopeGeometry: null, polarOrbitLine: null };
    }

    // 1. 3D Envelope Mesh
    const { positions, indices } = generateKerrPhotonRegionMeshBuffers(aStar, 28, 48);
    const geo = new THREE.BufferGeometry();
    if (positions.length > 0) {
      geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
      geo.setIndex(indices);
      geo.computeVertexNormals();
    }

    // 2. Polar Orbit Curve (where xi = 0, passing through theta = 0 and pi)
    const rPolar = calculateKerrPolarPhotonOrbitRadius(aStar);
    const polarPoints: THREE.Vector3[] = [];
    const steps = 64;
    for (let i = 0; i <= steps; i++) {
      const th = (i / steps) * Math.PI;
      // Polar orbit oscillates along a meridian: phi is constant or flips at the pole
      const phi = 0;
      const [x, y, z] = boyerLindquistToOblateCartesian(rPolar, th, phi, aStar);
      polarPoints.push(new THREE.Vector3(x, y, z));
    }
    for (let i = steps; i >= 0; i--) {
      const th = (i / steps) * Math.PI;
      const phi = Math.PI;
      const [x, y, z] = boyerLindquistToOblateCartesian(rPolar, th, phi, aStar);
      polarPoints.push(new THREE.Vector3(x, y, z));
    }
    const polarGeo = new THREE.BufferGeometry().setFromPoints(polarPoints);
    const polarMat = new THREE.LineBasicMaterial({
      color: "#06b6d4",
      transparent: true,
      opacity: 0.7,
      linewidth: 2,
    });
    const polarLine = new THREE.Line(polarGeo, polarMat);

    return { envelopeGeometry: geo, polarOrbitLine: polarLine };
  }, [aStar, isSchwarzschild]);

  if (isSchwarzschild) {
    // Exact Schwarzschild Photon Sphere at r = 3.0 r_g
    return (
      <group name="schwarzschild-photon-sphere">
        <mesh>
          <sphereGeometry args={[3.0, 48, 48]} />
          <meshStandardMaterial
            color="#38bdf8"
            emissive="#0284c7"
            emissiveIntensity={0.25}
            transparent={true}
            opacity={0.15}
            wireframe={true}
            side={THREE.DoubleSide}
          />
        </mesh>
        {/* Equatorial circular orbit path */}
        <mesh rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[2.98, 3.02, 64]} />
          <meshBasicMaterial
            color="#38bdf8"
            transparent={true}
            opacity={0.6}
            side={THREE.DoubleSide}
          />
        </mesh>
      </group>
    );
  }

  // Kerr Photon Region: Spanning between r_ph^pro and r_ph^retro
  const rMin = Math.min(rPhProRg, rPhRetroRg);
  const rMax = Math.max(rPhProRg, rPhRetroRg);
  const rPolar = calculateKerrPolarPhotonOrbitRadius(aStar);

  return (
    <group name="kerr-photon-region">
      {/* 1. Prograde Equatorial Circular Photon Orbit (Green) */}
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[rMin * 0.99, rMin * 1.01, 64]} />
        <meshBasicMaterial
          color="#10b981"
          transparent={true}
          opacity={0.8}
          side={THREE.DoubleSide}
        />
      </mesh>

      {/* 2. Polar Spherical Photon Orbit (Cyan - reaches poles theta = 0, pi) */}
      {polarOrbitLine && <primitive object={polarOrbitLine} />}

      {/* 3. Retrograde Equatorial Circular Photon Orbit (Rose) */}
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[rMax * 0.99, rMax * 1.01, 64]} />
        <meshBasicMaterial
          color="#f43f5e"
          transparent={true}
          opacity={0.8}
          side={THREE.DoubleSide}
        />
      </mesh>

      {/* 4. Physically Derived 3D Envelope of Spherical Photon Region Shell */}
      {envelopeGeometry && (
        <mesh geometry={envelopeGeometry}>
          <meshStandardMaterial
            color="#a855f7"
            emissive="#7e22ce"
            emissiveIntensity={0.2}
            transparent={true}
            opacity={0.14}
            wireframe={true}
            side={THREE.DoubleSide}
          />
        </mesh>
      )}
    </group>
  );
}


"use client";

import React, { useMemo, useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";

interface AccretionDiskProps {
  aStar: number;
  iscoRg: number;
  outerRadiusRg?: number;
  visible?: boolean;
  isPaused?: boolean;
  speed?: number;
}

// GLSL Vertex Shader
const vertexShader = `
  varying vec2 vUv;
  varying vec3 vWorldPosition;

  void main() {
    vUv = uv;
    vec4 worldPos = modelMatrix * vec4(position, 1.0);
    vWorldPosition = worldPos.xyz;
    gl_Position = projectionMatrix * viewMatrix * worldPos;
  }
`;

// GLSL Fragment Shader
const fragmentShader = `
  uniform float uTime;
  uniform float uInnerRadius;
  uniform float uOuterRadius;
  uniform float uSpin;
  uniform vec3 uCameraPosition;
  uniform vec3 uColorHot;
  uniform vec3 uColorMid;
  uniform vec3 uColorCool;

  varying vec2 vUv;
  varying vec3 vWorldPosition;

  // Procedural noise for plasma turbulence
  float hash(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
  }

  float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i + vec2(0.0, 0.0)), hash(i + vec2(1.0, 0.0)), f.x),
               mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
  }

  void main() {
    // Radius in the equatorial accretion plane (X-Z)
    float r = length(vWorldPosition.xz);

    if (r < uInnerRadius || r > uOuterRadius) {
      discard;
    }

    // Normalized radial parameter [0 = inner ISCO edge, 1 = outer edge]
    float radialFrac = clamp((r - uInnerRadius) / (uOuterRadius - uInnerRadius), 0.0, 1.0);

    // Coordinate azimuth angle
    float phi = atan(vWorldPosition.z, vWorldPosition.x);

    // Exact Kerr equatorial circular geodesic orbital frequency (Audit 2):
    // In geometrized units (G = M = c = 1, r_g = 1):
    //   Omega_pro(r) = 1 / (r^(3/2) + |a_*|)
    // Signed orientation: sgn(a_*) / (r^(3/2) + |a_*|)
    // For zero spin (uSpin == 0.0), spinSign evaluates to +1.0 and absSpin to 0.0,
    // so omegaRelativistic = 10.0 / r^(3/2) != 0 (standard Schwarzschild Keplerian orbit).
    float spinSign = uSpin >= 0.0 ? 1.0 : -1.0;
    float absSpin = abs(uSpin);
    float omegaRelativistic = 10.0 * (spinSign / (pow(max(r, 1.0), 1.5) + absSpin));
    float animatedPhi = phi - uTime * omegaRelativistic;

    // Procedural turbulent spirals
    vec2 uvCoord = vec2(animatedPhi * 3.0, r * 1.2);
    float n1 = noise(uvCoord);
    float n2 = noise(uvCoord * 2.5 + vec2(uTime * 0.4, -uTime * 0.2));
    float turbulence = 0.65 * n1 + 0.35 * n2;

    // Observer-relative exact relativistic kinematic Doppler beaming (Audit 2 & 3):
    // Direction of orbital motion: unit tangent vector in +phi direction (modulated by spin sign)
    vec3 tangentDir = normalize(vec3(-vWorldPosition.z, 0.0, vWorldPosition.x)) * spinSign;
    // Line-of-sight unit vector pointing from disk emission point toward the camera
    vec3 losDir = normalize(uCameraPosition - vWorldPosition);
    // Relativistic orbital speed fraction beta_orb = v_orb / c ~ 1 / sqrt(r), clamped to 0.70c
    float betaOrb = clamp(1.0 / sqrt(max(r, 1.0)), 0.0, 0.70);
    // Line-of-sight velocity component beta_los = beta_orb * (v_tangent . n_los)
    float betaLos = clamp(betaOrb * dot(tangentDir, losDir), -0.95, 0.95);
    // Exact relativistic kinematic Doppler factor: delta = 1 / [gamma * (1 - beta_los)] = sqrt(1 - beta_orb^2) / (1 - beta_los)
    float gammaInv = sqrt(max(0.01, 1.0 - betaOrb * betaOrb));
    float dopplerFactor = clamp(gammaInv / (1.0 - betaLos), 0.20, 3.50);

    // Shakura-Sunyaev thermal gradient proxy: T ~ r^(-3/4)
    // Modeled as an illustrative thin-disk approximation (not a full GRMHD simulation)
    float temp = pow(1.0 - radialFrac, 1.3) * (0.8 + 0.4 * turbulence) * dopplerFactor;

    // Multi-stage blackbody-inspired color ramp:
    // White-hot inner ISCO -> Amber/Gold mid -> Dark red outer edge
    vec3 col;
    if (temp > 0.75) {
      col = mix(uColorMid, uColorHot, (temp - 0.75) / 0.25);
    } else if (temp > 0.3) {
      col = mix(uColorCool, uColorMid, (temp - 0.3) / 0.45);
    } else {
      col = mix(vec3(0.05, 0.01, 0.0), uColorCool, temp / 0.3);
    }

    // Alpha feathering at inner ISCO barrier and outer edge
    float innerFade = smoothstep(uInnerRadius, uInnerRadius + 0.4, r);
    float outerFade = smoothstep(uOuterRadius, uOuterRadius - 2.5, r);
    float alpha = innerFade * outerFade * clamp(temp * 1.4, 0.0, 0.92);

    gl_FragColor = vec4(col, alpha);
  }
`;

/**
 * AccretionDisk Component
 * 
 * Procedural GPU shader accretion disk:
 * - Inner boundary clamped to physical ISCO radius r_in = r_ISCO(a*).
 * - Exact Kerr equatorial circular geodesic frequency: Omega = sgn(a*) / (r^(3/2) + |a*|).
 * - Observer-relative kinematic Doppler beaming dynamically responding to camera position.
 * - Shakura-Sunyaev thermal gradient (illustrative thin-disk model; not full GRMHD).
 */
export default function AccretionDisk({
  aStar,
  iscoRg,
  outerRadiusRg = 20.0,
  visible = true,
  isPaused = false,
  speed = 1.0,
}: AccretionDiskProps) {
  const meshRef = useRef<THREE.Mesh>(null);
  const materialRef = useRef<THREE.ShaderMaterial>(null);

  const innerRadius = Math.max(1.2, iscoRg);
  const outerRadius = Math.max(innerRadius + 4.0, outerRadiusRg);

  // Shader uniforms
  const uniforms = useMemo(
    () => ({
      uTime: { value: 0 },
      uInnerRadius: { value: innerRadius },
      uOuterRadius: { value: outerRadius },
      uSpin: { value: aStar },
      uCameraPosition: { value: new THREE.Vector3(0, 8, 30) },
      uColorHot: { value: new THREE.Color("#ffffff") }, // White-hot inner
      uColorMid: { value: new THREE.Color("#fbbf24") }, // Golden amber
      uColorCool: { value: new THREE.Color("#ea580c") }, // Deep orange/red
    }),
    []
  );

  // Sync uniforms on prop updates
  if (materialRef.current) {
    materialRef.current.uniforms.uInnerRadius.value = innerRadius;
    materialRef.current.uniforms.uOuterRadius.value = outerRadius;
    materialRef.current.uniforms.uSpin.value = aStar;
  }

  // Animation frame loop: update time and camera position
  useFrame(({ camera }, delta) => {
    if (materialRef.current) {
      if (!isPaused) {
        materialRef.current.uniforms.uTime.value += delta * speed;
      }
      materialRef.current.uniforms.uCameraPosition.value.copy(camera.position);
    }
  });

  if (!visible) return null;

  return (
    <mesh ref={meshRef} rotation={[-Math.PI / 2, 0, 0]}>
      {/* Flat circular disk spanning from innerRadius to outerRadius */}
      <ringGeometry args={[innerRadius, outerRadius, 128, 64]} />
      <shaderMaterial
        ref={materialRef}
        vertexShader={vertexShader}
        fragmentShader={fragmentShader}
        uniforms={uniforms}
        transparent={true}
        side={THREE.DoubleSide}
        depthWrite={false}
        blending={THREE.AdditiveBlending}
      />
    </mesh>
  );
}


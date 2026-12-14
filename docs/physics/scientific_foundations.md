# Scientific Foundations of EVENT HORIZON

## 1. Introduction

Welcome to **EVENT HORIZON** — an interactive black hole simulation platform and General Relativity laboratory. This document provides the mathematical and physical foundations underpinning the Phase 1 scientific foundation.

The goal is to demystify relativistic astrophysics for developers, researchers, and students while adhering strictly to the laws of theoretical physics.

---

## 2. Core Concepts Explained

### 2.1. What is a Black Hole?
In everyday intuition, an object with mass pulls on other objects with a gravitational force. If you compress matter into a sufficiently small volume, its gravitational attraction becomes so extreme that the escape velocity exceeds the speed of light ($c$). Because nothing in the universe can travel faster than light, nothing—neither particles of matter nor radiation—can escape from within this critical region. This region of spacetime is called a **black hole**.

### 2.2. What is an Event Horizon?
The **event horizon** is not a physical surface made of matter (like the surface of the Earth or a star). Instead, it is a one-way mathematical and causal boundary in spacetime.
* Events occurring inside the event horizon can never causally affect an outside observer.
* Once a particle or light ray crosses the event horizon from the outside, all future paths in spacetime (its future light cone) point inexorably toward the central singularity at $r = 0$.

### 2.3. What is a Schwarzschild Black Hole?
In 1915, mere months after Albert Einstein published his theory of General Relativity, the German physicist and astronomer Karl Schwarzschild found the first exact, non-trivial solution to Einstein's Field Equations in a vacuum ($R_{\mu\nu} = 0$).

A **Schwarzschild black hole** is characterized by three fundamental physical assumptions:
1. **Static**: Spacetime geometry does not change over time.
2. **Spherically Symmetric**: Spacetime curvature looks identical in all spatial directions from the center.
3. **Vacuum Exterior**: Outside the mass source, the energy-momentum tensor vanishes ($T_{\mu\nu} = 0$).

By Birkhoff's Theorem, any spherically symmetric vacuum gravitational field is static and uniquely given by the Schwarzschild geometry. A Schwarzschild black hole has **zero spin** ($J = 0$) and **zero electric charge** ($Q = 0$), making its mass $M$ its sole defining parameter.

### 2.4. What is the Photon Sphere?
Light is affected by the curvature of spacetime. When photons pass near a black hole, their trajectories bend (gravitational lensing).

At a specific radial distance known as the **photon sphere** ($r_\mathrm{ph}$), the bending is so extreme that light can travel in complete circular orbits around the black hole.
* For a Schwarzschild black hole, $r_\mathrm{ph} = 1.5\, r_s$.
* This circular orbit is an **unstable equilibrium**: the slightest perturbation pushes a photon either to plunge inwards across the event horizon or to escape out to distant space.
* The photon sphere is responsible for the bright silhouette ring (the "black hole shadow") imaged by the Event Horizon Telescope (EHT).

### 2.5. What is Gravitational Time Dilation?
In General Relativity, time is not absolute. Clocks tick at different rates depending on the local gravitational potential.
* A clock placed closer to a massive body runs **slower** relative to an identical clock situated far away in flat space.
* For a stationary observer located at radial distance $r$ outside a Schwarzschild black hole, the elapsed proper time $d\tau$ (measured on the observer's own watch) relates to the coordinate time $dt$ (measured by an observer infinitely far away) by:
  $$\frac{d\tau}{dt} = \sqrt{1 - \frac{r_s}{r}}$$
* As an observer approaches the event horizon ($r \to r_s$), this factor approaches $0$. To a distant observer, any clock falling toward the horizon appears to tick slower and slower, freezing in coordinate time as it reaches $r_s$ (accompanied by infinite gravitational redshift).
* **Important Physical Note**: A physical observer cannot remain stationary at or inside the event horizon ($r \le r_s$). At the horizon, remaining stationary would require an infinite outward acceleration (faster-than-light speed).

---

## 3. Newtonian Gravity vs. General Relativity

| Feature | Newtonian Gravity | General Relativity (Einstein) |
| :--- | :--- | :--- |
| **Physical Nature** | Instantaneous force acting across flat Euclidean space | Spacetime curvature caused by mass and energy |
| **Speed of Gravitational Influence** | Infinite (action-at-a-distance) | Speed of light $c$ (gravitational waves) |
| **Behavior of Light** | Light path unaffected (or treated as corpuscles in Newtonian limits) | Light follows null geodesics bent by spacetime geometry |
| **Time** | Universal, uniform absolute parameter | Relative; distorted by gravitational fields and velocity |
| **Event Horizon** | Dark star (escape velocity $= c$), but particles could hypothetically be hauled out | Absolute causal boundary; interior future points toward singularity |
| **Equations** | Poisson equation: $\nabla^2 \Phi = 4\pi G \rho$ | Einstein Field Equations: $G_{\mu\nu} = \frac{8\pi G}{c^4} T_{\mu\nu}$ |

---

## 4. Phase 1 Equations & Derivations

The Phase 1 physics engine implements three core analytical equations:

### 4.1. Schwarzschild Event Horizon Radius
$$r_s = \frac{2 G M}{c^2}$$

* **$M$**: Mass of the black hole $[\text{kg}]$
* **$G$**: Newtonian gravitational constant $[\text{m}^3\,\text{kg}^{-1}\,\text{s}^{-2}]$
* **$c$**: Speed of light in vacuum $[\text{m}\,\text{s}^{-1}]$
* **$r_s$**: Schwarzschild radius $[\text{m}]$

**Dimensional analysis**:
$$[r_s] = \frac{[\text{m}^3\,\text{kg}^{-1}\,\text{s}^{-2}] \cdot [\text{kg}]}{[\text{m}^2\,\text{s}^{-2}]} = \text{m}$$

### 4.2. Photon Sphere Radius
$$r_\mathrm{ph} = \frac{3 G M}{c^2} = \frac{3}{2} r_s = 1.5\, r_s$$

Derived from the null geodesic equations in Schwarzschild coordinates $\left(g_{\mu\nu} \frac{dx^\mu}{d\lambda}\frac{dx^\nu}{d\lambda} = 0\right)$ for circular orbits where $\frac{dr}{d\lambda} = \frac{d^2r}{d\lambda^2} = 0$.

### 4.3. Gravitational Time Dilation Factor
$$\text{Factor} = \frac{d\tau}{dt} = \sqrt{1 - \frac{r_s}{r}}$$

* **$r$**: Radial distance of the static observer from the black hole center $[\text{m}]$, constrained to $r > r_s$.
* **$\text{Factor}$**: Dimensionless ratio $[0, 1)$.
* **$d\tau$**: Proper time measured by the local static observer $[\text{s}]$.
* **$dt$**: Coordinate time measured by an observer at spatial infinity $[\text{s}]$.

---

## 5. Units Summary

All calculations within EVENT HORIZON adhere to the International System of Units (SI):

| Quantity | Variable | SI Unit | Dimension |
| :--- | :---: | :---: | :---: |
| Gravitating Mass | $M$ | $\text{kg}$ | $[\text{M}]$ |
| Radial Coordinate | $r$, $r_s$, $r_\mathrm{ph}$ | $\text{m}$ | $[\text{L}]$ |
| Speed of Light | $c$ | $\text{m}\cdot\text{s}^{-1}$ | $[\text{L}\,\text{T}^{-1}]$ |
| Gravitational Constant | $G$ | $\text{m}^3\cdot\text{kg}^{-1}\cdot\text{s}^{-2}$ | $[\text{L}^3\,\text{M}^{-1}\,\text{T}^{-2}]$ |
| Coordinate Time | $t$, $dt$ | $\text{s}$ | $[\text{T}]$ |
| Proper Time | $\tau$, $d\tau$ | $\text{s}$ | $[\text{T}]$ |
| Time Dilation Factor | $d\tau/dt$ | Dimensionless | $1$ |


# EVENT HORIZON

> **Interactive Black Hole Simulation & General Relativity Laboratory**

---

## 1. Project Vision

**EVENT HORIZON** is a scientifically grounded, mathematically rigorous simulation platform designed to explore curved spacetime, black hole astrophysics, and General Relativity.

Unlike graphical simulations that rely on artistic shaders or Newtonian approximations, EVENT HORIZON is architected from first principles directly upon Einstein's Field Equations.

---

## 2. Project Objectives

1. **Physical Accuracy**: Solve exact Einstein metric solutions and geodesic differential equations.
2. **Pedagogical Clarity**: Provide transparent, documented implementations with clear physical interpretations.
3. **Decoupled Architecture**: Maintain a pure scientific Python computing core strictly separated from presentation and user interfaces.
4. **Verifiable Physics**: Validate every computational stage against analytical general relativistic benchmarks and astronomical observations (e.g., Event Horizon Telescope measurements).

---

## 3. Current Development Phase

### Phase 1, Week 2, Day 13: Interactive 3D Black Hole Visualization Using Three.js

We render real-time interactive 3D visualizations of curved Kerr and Schwarzschild spacetimes using Three.js, React Three Fiber, and Drei:
* **Dimensionless Normalization ($r_g = GM/c^2$)**: Geometries, horizons, and ray paths are embedded in standardized gravitational radius units.
* **Exact Spheroidal Metric Horizons**: Schwarzschild horizon as an exact sphere ($r_s = 2.0 r_g$); Kerr outer horizon as an oblate spheroid ($R_\mathrm{eq} = \sqrt{r_+^2 + a_*^2}, R_\mathrm{pole} = r_+$).
* **Parametric Ergosphere Mesh**: Static limit surface $r_\mathrm{static}(\theta) = 1 + \sqrt{1 - a_*^2 \cos^2\theta}$ extending to $2.0 r_g$ at the equator and touching the horizon at the rotation poles.
* **Continuous Photon Region Distinction**: Explicitly separates the static Schwarzschild photon sphere ($r_\mathrm{ph} = 3.0 r_g$) from the continuous Kerr spherical orbit shell $[r_\mathrm{ph}^\mathrm{pro}, r_\mathrm{ph}^\mathrm{retro}]$.
* **Procedural Relativistic Accretion Disk**: GPU fragment shader modeling Keplerian differential shear $\Omega(r) \propto r^{-3/2}$, kinematic Doppler beaming, Shakura-Sunyaev thermal gradient ($T \propto r^{-3/4}$), truncated at ISCO.
* **Ingestion of Numerical 4D Trajectories**: Ingests actual numerical null geodesics from the Day 12 Python DOP853 Mino-time integrator with status color-coding and animated photon pulses.

All internal calculations are computed strictly in standard **SI units** ($\text{m}, \text{kg}, \text{s}$) before unit-conversion formatting.

---

## 4. Architecture

```text
EVENT-HORIZON/
│
├── backend/
│   ├── physics_engine/
│   │   ├── __init__.py               # Public API exports
│   │   ├── constants.py              # Scientifically accepted SI constants (G, c, M_sun, M_earth)
│   │   ├── units.py                  # Strict input validation, finiteness & boundary enforcement
│   │   ├── schwarzschild.py          # Analytical scales: r_s, r_ph, horizon diameter (m and km)
│   │   ├── black_hole_calculator.py  # Structured dataclass calculator & reference benchmarks
│   │   ├── time_dilation.py          # Gravitational time dilation, proper & coordinate time intervals
│   │   ├── time_dilation_lab.py      # Standardized TimeDilationExperiment protocol & dataclass
│   │   ├── schwarzschild_metric.py   # Day 4: 4D Metric tensor g_μν, components, and interval ds²
│   │   ├── photon_orbits.py          # Day 5: Effective potential U(r), b_critical, and trajectory classification
│   │   ├── photon_trajectory.py      # Day 6: Numerical DOP853 orbit integration, events & deflection
│   │   ├── gravitational_lensing.py  # Day 7: Weak-field, 2nd-order deflection, Einstein radius & lens equation
│   │   ├── sis_lensing.py            # Day 8: Singular Isothermal Sphere (SIS), multiple images & caustics
│   │   ├── sie_lensing.py            # Day 9: Singular Isothermal Ellipsoid (SIE), shear & 4-image quad
│   │   ├── kerr.py                   # Day 10: Kerr rotating black hole, ergosphere & frame dragging
│   │   ├── kerr_geodesics.py         # Day 11: Kerr null geodesics, Carter constant & black hole shadow
│   │   └── kerr_ray_tracing.py       # Day 12: Numerical Kerr null geodesic ray-tracing & Mino integration
│   │
│   ├── api.py                        # FastAPI scientific endpoints & Kerr 3D ray-tracing bridge
│   │
│   └── tests/
│       ├── __init__.py
│       ├── test_constants.py         # Pytest suite for fundamental physical constants (5 tests)
│       ├── test_schwarzschild.py     # Pytest suite for metric, dilation & boundary conditions (17 tests)
│       ├── test_calculator.py        # Pytest suite for calculator, units, scaling & benchmarks (16 tests)
│       ├── test_time_dilation_lab.py # Pytest suite for Day 3 time dilation laboratory (39 tests)
│       ├── test_schwarzschild_metric.py # Pytest suite for Day 4 Schwarzschild metric & geometry (36 tests)
│       ├── test_photon_orbits.py     # Pytest suite for Day 5 photon sphere & null geodesics (37 tests)
│       ├── test_photon_trajectory.py # Pytest suite for Day 6 numerical orbit integration (43 tests)
│       ├── test_gravitational_lensing.py # Pytest suite for Day 7 gravitational lensing (60 tests)
│       ├── test_sis_lensing.py       # Pytest suite for Day 8 SIS strong lensing & caustics (49 tests)
│       ├── test_sie_lensing.py       # Pytest suite for Day 9 SIE strong lensing & 4 images (30 tests)
│       ├── test_kerr_black_hole.py   # Pytest suite for Day 10 Kerr spacetime & frame dragging (39 tests)
│       ├── test_kerr_geodesics.py    # Pytest suite for Day 11 Kerr geodesics & shadow (43 tests)
│       ├── test_kerr_ray_tracing.py  # Pytest suite for Day 12 Kerr numerical ray tracing (28 tests)
│       └── test_api_kerr.py          # Pytest suite for Day 13 Kerr API endpoints (6 tests)
│
├── docs/
│   ├── physics/
│   │   ├── scientific_foundations.md             # Theoretical guide and equation derivations
│   │   ├── gravitational_time_dilation.md        # In-depth time dilation, proper vs coordinate time
│   │   ├── schwarzschild_metric.md               # 4D metric tensor formulation, units & Kretschmann scalar
│   │   ├── photon_sphere_and_null_geodesics.md   # Day 5: Effective potential, b_critical, and photon orbits
│   │   ├── numerical_photon_trajectories.md      # Day 6: Binet ODE integration, initial values & deflection
│   │   ├── gravitational_lensing.md              # Day 7: Point-mass lens equations, Einstein rings vs photon rings
│   │   ├── advanced_strong_gravitational_lensing.md # Day 8: SIS model, multiple images, critical curves & caustics
│   │   ├── sie_lensing_and_external_shear.md     # Day 9: SIE, external shear, Jacobian, parities & Einstein cross
│   │   ├── kerr_black_holes_and_frame_dragging.md # Day 10: Kerr metric, ergosphere, frame dragging & ISCO
│   │   ├── kerr_geodesics_and_black_hole_shadow.md # Day 11: Kerr geodesics, Carter constant & shadow boundary
│   │   ├── kerr_numerical_ray_tracing.md         # Day 12: Mino-time numerical ray tracing & turning points
│   │   └── interactive_3d_black_hole_visualization.md # Day 13: Three.js WebGL rendering & 4D geodesics
│   └── validation/
│       └── validation_plan.md                    # Long-term scientific verification protocol
│
├── frontend/                         # Next.js 14 + Tailwind CSS interactive laboratory
│   ├── src/
│   │   ├── app/                      # Interactive physics controls & visualizer routes
│   │   │   └── black-hole-3d/        # Day 13: Interactive 3D Black Hole Laboratory
│   │   └── components/
│   │       └── blackhole3d/          # Three.js / R3F modular scene components
│   ├── tests/
│   │   ├── physics.test.ts           # Frontend baseline physics benchmarks (11 tests)
│   │   └── blackhole3d.test.ts       # Day 13: 3D scale and coordinate adapter benchmarks (12 tests)
│   ├── package.json
│   └── tsconfig.json
│
├── pyproject.toml                    # Modern build configuration and pytest discovery
├── requirements.txt                  # Minimal scientific dependencies
└── README.md                         # Project documentation
```

---

## 5. Technology Stack

* **Language**: Python 3.10+, TypeScript 5.7+
* **Scientific Computing Core**: Standard library `math`, `dataclasses`, `enum`, `typing`, `scipy.integrate.solve_ivp`, `scipy.optimize.root`, `scipy.optimize.root_scalar`, `scipy.optimize.brentq`, `numpy` (fully decoupled)
* **API Service**: FastAPI + Uvicorn
* **Frontend 3D & UI**: Next.js 14, React 18, Three.js (`three` 0.187), `@react-three/fiber` 8.18, `@react-three/drei` 9.122, Tailwind CSS
* **Verification & Testing**: Pytest (448 passing backend tests), Node Test Runner (23 passing frontend tests)
* **Type System**: Strict standard Python type hints (`__future__.annotations`) and strict TypeScript

---

## 6. Physics Implemented in Phase 1

### 6.1. Schwarzschild Metric Scales
* **Schwarzschild Event Horizon Radius**:
  $$r_s = \frac{2 G M}{c^2}$$
* **Photon Sphere Radius**:
  $$r_\mathrm{ph} = \frac{3 G M}{c^2} = 1.5\, r_s$$
* **Event Horizon Diameter**:
  $$d_s = 2 r_s = \frac{4 G M}{c^2}$$

### 6.2. Gravitational Time Dilation
* **Time Dilation Factor** (for stationary observer at $r > r_s$):
  $$\frac{d\tau}{dt} = \sqrt{1 - \frac{r_s}{r}}$$
* **Proper Time Interval** ($\Delta\tau$):
  $$\Delta\tau = \Delta t \cdot \sqrt{1 - \frac{r_s}{r}}$$
* **Coordinate Time Interval** ($\Delta t$):
  $$\Delta t = \frac{\Delta\tau}{\sqrt{1 - \frac{r_s}{r}}}$$
* **Clock Rate Comparison Between Two Observers** ($r_1, r_2 > r_s$):
  $$\frac{d\tau_1}{d\tau_2} = \frac{\sqrt{1 - r_s / r_1}}{\sqrt{1 - r_s / r_2}}$$

### 6.3. Schwarzschild Metric & Spacetime Geometry
* **Coordinate Basis**: $(x^0, x^1, x^2, x^3) = (t, r, \theta, \phi)$ with signature $(-, +, +, +)$
* **Line Element**:
  $$ds^2 = -\left(1 - \frac{r_s}{r}\right) c^2 dt^2 + \left(1 - \frac{r_s}{r}\right)^{-1} dr^2 + r^2 d\theta^2 + r^2 \sin^2\theta\, d\phi^2$$
* **Metric Tensor Components**:
  $$g_{tt} = -\left(1 - \frac{r_s}{r}\right) c^2 \quad [\text{m}^2/\text{s}^2]$$
  $$g_{rr} = \left(1 - \frac{r_s}{r}\right)^{-1} \quad [\text{dimensionless}]$$
  $$g_{\theta\theta} = r^2 \quad [\text{m}^2/\text{rad}^2]$$
  $$g_{\phi\phi} = r^2 \sin^2\theta \quad [\text{m}^2/\text{rad}^2]$$
* **Connection to Time Dilation**:
  For a stationary observer ($dr = d\theta = d\phi = 0$):
  $$ds^2 = g_{tt} dt^2 = -c^2 d\tau^2 \implies \frac{d\tau}{dt} = \sqrt{-\frac{g_{tt}}{c^2}} = \sqrt{1 - \frac{r_s}{r}}$$

### 6.4. Photon Sphere & Null Geodesics
* **Radial Equation of Motion** (in equatorial plane for $ds^2 = 0$):
  $$\frac{1}{L^2}\left(\frac{dr}{d\lambda}\right)^2 + U(r) = \frac{1}{b^2}$$
* **Null Geodesic Effective Potential**:
  $$U(r) = \frac{1 - r_s / r}{r^2} = \frac{1}{r^2} - \frac{r_s}{r^3} \quad [\text{m}^{-2}]$$
* **Potential Maximum at Unstable Photon Sphere**:
  $$r_\mathrm{ph} = 1.5\, r_s = \frac{3 G M}{c^2}, \quad U_\mathrm{max} = U(1.5\,r_s) = \frac{4}{27 r_s^2} \quad [\text{m}^{-2}]$$
* **Critical Impact Parameter**:
  $$b_\mathrm{critical} = \frac{3\sqrt{3}}{2} r_s = \sqrt{3}\, r_\mathrm{ph} = \frac{3\sqrt{3} G M}{c^2} \approx 2.598076\, r_s$$
  Note identity: $U_\mathrm{max} = \frac{1}{b_\mathrm{critical}^2}$.
* **Asymptotic Trajectory Classification**:
  * $b < b_\mathrm{critical}$: `CAPTURED` (plunges across event horizon $r_s$ into singularity)
  * $b \approx b_\mathrm{critical}$: `CRITICAL` (asymptotically winds around unstable circular photon sphere orbit)
  * $b > b_\mathrm{critical}$: `SCATTERED` (reaches turning point $r > r_\mathrm{ph}$ and escapes to infinity)
### 6.5. Numerical Null Geodesic Integration
* **Binet-form Orbit Differential Equation** ($u = 1/r$):
  $$\frac{d^2u}{d\phi^2} + u = \frac{3}{2} r_s u^2 = \frac{3 G M}{c^2} u^2$$
* **Initial Conditions for Incoming Ray from $R_0$ with Impact Parameter $b$**:
  $$u(0) = \frac{1}{R_0}, \quad \left(\frac{du}{d\phi}\right)_0 = +\sqrt{\frac{1}{b^2} - \frac{1}{R_0^2} + \frac{r_s}{R_0^3}}$$
* **Weak-field Einstein Light Deflection**:
  $$\Delta\phi_\mathrm{GR} = \frac{4 G M}{b c^2} = \frac{2 r_s}{b}$$
* **Termination & Stopping Events**:
  * Outgoing escape: $u \le 1/R_0$ with $du/d\phi < 0 \implies \text{SCATTERED}$.
  * Event horizon approach: $u \ge 1/((1 + \epsilon) r_s) \implies \text{CAPTURED}$.
  * Angular limit: $\phi \ge \phi_\mathrm{max} \implies \text{CRITICAL}$ (asymptotic winding).

### 6.6. Gravitational Lensing Foundations (Day 7)
* **First-order Weak-field Deflection**:
  $$\hat{\alpha}_1 = \frac{4 G M}{b c^2} = \frac{2 r_s}{b}$$
* **Second-order Asymptotic Deflection**:
  $$\hat{\alpha}_2 = \frac{2 r_s}{b} + \frac{15\pi}{16} \left(\frac{r_s}{b}\right)^2$$
* **Einstein Angular Radius ($\theta_E$) & Physical Radius ($R_E$)**:
  $$\theta_E = \sqrt{\frac{4 G M}{c^2} \frac{D_{LS}}{D_L D_S}} = \sqrt{\frac{2 r_s D_{LS}}{D_L D_S}}, \quad R_E = D_L \theta_E = \sqrt{\frac{2 r_s D_L D_{LS}}{D_S}}$$
* **Point-mass Lens Equation**:
  $$\beta = \theta - \frac{\theta_E^2}{\theta} \implies \theta^2 - \beta \theta - \theta_E^2 = 0$$
* **Dual Image Positions**:
  $$\theta_+ = \frac{\beta + \sqrt{\beta^2 + 4 \theta_E^2}}{2}, \quad \theta_- = \frac{\beta - \sqrt{\beta^2 + 4 \theta_E^2}}{2}$$
* **Image Magnifications**:
  $$\mu_+ = \frac{u^2 + 2}{2 u \sqrt{u^2 + 4}} + \frac{1}{2}, \quad \mu_- = -\left(\frac{u^2 + 2}{2 u \sqrt{u^2 + 4}} - \frac{1}{2}\right), \quad \text{where } u = \frac{|\beta|}{\theta_E}$$
* **Einstein Ring Formation**:
  At perfect alignment ($\beta = 0$), the two signed solutions $\theta_\pm = \pm \theta_E$ represent a single continuous Einstein ring of angular radius $\theta_E$.
  *Distinction*: The Einstein ring is an astronomical weak-field geometric lens ($R_E \sim \text{AU}$), whereas the photon ring is an intrinsic black hole metric orbit ($r_\mathrm{ph} = 1.5\, r_s \sim \text{km}$).

### 6.7. Advanced Strong Gravitational Lensing: SIS Model (Day 8)
* **3D Galactic Density Profile**:
  $$\rho(r) = \frac{\sigma_v^2}{2\pi G r^2} \quad [\text{kg/m}^3]$$
* **Constant Physical Deflection**:
  $$\hat{\alpha} = 4\pi \left(\frac{\sigma_v}{c}\right)^2 = \text{constant} \quad [\text{radians}]$$
* **SIS Einstein Angular Radius ($\theta_E$) & Physical Radius ($R_E$)**:
  $$\theta_E = \alpha_\mathrm{red} = 4\pi \left(\frac{\sigma_v}{c}\right)^2 \frac{D_{LS}}{D_S}, \quad R_E = D_L \theta_E = 4\pi \left(\frac{\sigma_v}{c}\right)^2 \frac{D_L D_{LS}}{D_S}$$
* **Signed SIS Lens Equation**:
  $$\beta = \theta - \theta_E \operatorname{sgn}(\theta)$$
* **Multiple Image Solutions**:
  * For $0 < |\beta| < \theta_E$ (Strong lensing): Exactly **2 physical images** with constant separation $\Delta\theta = 2\theta_E$:
    $$\theta_\mathrm{outer} = \beta + \operatorname{sgn}(\beta)\theta_E \quad (\mu_\mathrm{outer} = 1 + \theta_E / |\beta| > 1)$$
    $$\theta_\mathrm{inner} = \beta - \operatorname{sgn}(\beta)\theta_E \quad (\mu_\mathrm{inner} = 1 - \theta_E / |\beta| < 0)$$
    $$\mu_\mathrm{total} = \frac{2\theta_E}{|\beta|}$$
  * For $|\beta| \ge \theta_E$ (Weak lensing / boundary): Exactly **1 physical image**:
    $$\theta_\mathrm{outer} = \beta + \operatorname{sgn}(\beta)\theta_E, \quad \mu_\mathrm{total} = 1 + \frac{\theta_E}{|\beta|}$$
* **Tangential Critical Curves & Caustics**:
  * Tangential critical curve in image plane: $|\theta| = \theta_E$ (Einstein ring)
  * Tangential caustic in source plane: $\beta = 0$ (optical axis point caustic)
  * Radial critical curve: None (radial eigenvalue $\lambda_r = 1 \neq 0$ everywhere away from the origin)
* **Point-Mass vs SIS Lensing Comparison**:
  Point-mass lenses always form 2 images for $\beta \neq 0$ with variable separation $\sqrt{\beta^2 + 4\theta_E^2}$, whereas SIS lenses form 2 images only within the Einstein radius ($|\beta| < \theta_E$) with constant separation $2\theta_E$, transitioning to 1 image for $|\beta| \ge \theta_E$.

### 6.8. Singular Isothermal Ellipsoid (SIE) & External Shear (Day 9)
* **Elliptical Convergence Profile**:
  $$\kappa(x, y) = \frac{b \sqrt{q}}{2 \sqrt{q^2 x^2 + y^2}}, \quad 0 < q \le 1$$
* **Kormann Deflection Vector**:
  $$\alpha_x = \frac{b \sqrt{q}}{\Delta} \arctan\left(\frac{\Delta x}{\psi}\right), \quad \alpha_y = \frac{b \sqrt{q}}{\Delta} \operatorname{arctanh}\left(\frac{\Delta y}{\psi}\right), \quad \text{where } \Delta = \sqrt{1 - q^2}, \, \psi = \sqrt{q^2 x^2 + y^2}$$
* **Continuous Circular SIS Convergence**:
  $$\lim_{q \to 1} \boldsymbol{\alpha}_\mathrm{SIE}(\boldsymbol{\theta}) = b \frac{\boldsymbol{\theta}}{\|\boldsymbol{\theta}\|}$$
* **Analytical Lens Jacobian & Poisson Trace**:
  $$A = I - \nabla \boldsymbol{\alpha}_\mathrm{SIE} - \Gamma, \quad \operatorname{Tr}(\nabla \boldsymbol{\alpha}_\mathrm{SIE}) = \frac{\partial \alpha_x}{\partial x} + \frac{\partial \alpha_y}{\partial y} = 2 \kappa(x, y)$$
* **External Gravitational Shear Matrix**:
  $$\Gamma = \begin{pmatrix} \gamma_1 & \gamma_2 \\ \gamma_2 & -\gamma_1 \end{pmatrix}, \quad \gamma_1 = \gamma \cos(2\phi_\gamma), \, \gamma_2 = \gamma \sin(2\phi_\gamma), \quad \operatorname{Tr}(\Gamma) = 0, \, \det(\Gamma) = -\gamma^2$$
* **Exact Closed-Form Critical Curves & Astroid Caustics**:
  $$r_\mathrm{crit}(\phi) = \frac{(1 + \gamma_1) D_{11}(\phi) + (1 - \gamma_1) D_{22}(\phi) + 2 \gamma_2 D_{12}(\phi)}{1 - \gamma^2}, \quad \boldsymbol{\beta}_\mathrm{caustic} = \boldsymbol{\theta}_\mathrm{crit} - \boldsymbol{\alpha}_\mathrm{combined}(\boldsymbol{\theta}_\mathrm{crit})$$
* **Multiple Image Topologies**:
  * Inside 4-cusped diamond caustic: **4 images** (Einstein cross / quad), alternating parities ($+1, -1, +1, -1$).
  * Outside caustic: **2 images** (double), one positive parity, one negative parity.
  * Exact source centering ($\boldsymbol{\beta} = (0, 0)$): 4 symmetric axial images with exact analytical coordinates.

### 6.9. Kerr Black Holes, Rotating Spacetime & Frame Dragging (Day 10)
* **Kerr Parameters**:
  $$a = \frac{J}{M c} \quad [\text{m}], \quad a_* = \frac{c J}{G M^2} = \frac{a}{r_g} \in [-1.0, 1.0], \quad r_g = \frac{G M}{c^2} \quad [\text{m}]$$
* **Boyer-Lindquist Metric Functions & Horizons**:
  $$\Delta(r) = r^2 - 2 r_g r + a^2, \quad \Sigma(r, \theta) = r^2 + a^2 \cos^2\theta$$
  $$r_\pm = r_g \left(1 \pm \sqrt{1 - a_*^2}\right) \quad (r_+\text{: outer event horizon, } r_-\text{: inner Cauchy horizon})$$
* **Static Limit & Ergosphere**:
  $$r_\mathrm{static}(\theta) = r_g \left(1 + \sqrt{1 - a_*^2 \cos^2\theta}\right)$$
  Ergosphere region ($r_+ < r < r_\mathrm{static}$) where $g_{tt} > 0$ forces all matter to co-rotate with spacetime ($d\phi/dt > 0$).
* **Kerr Metric Covariant Components**:
  $$g_{tt} = -\left(1 - \frac{2 r_g r}{\Sigma}\right)c^2, \quad g_{t\phi} = -\left(\frac{2 r_g a r \sin^2\theta}{\Sigma}\right)c, \quad g_{rr} = \frac{\Sigma}{\Delta}, \quad g_{\theta\theta} = \Sigma$$
  $$g_{\phi\phi} = \left(r^2 + a^2 + \frac{2 r_g a^2 r \sin^2\theta}{\Sigma}\right)\sin^2\theta$$
* **Frame Dragging (Lense-Thirring Precession)**:
  $$\omega(r, \theta) = -\frac{g_{t\phi}}{g_{\phi\phi}} = \frac{2 r_g a r c}{(r^2 + a^2)^2 - a^2 \Delta \sin^2\theta} \quad [\text{rad/s}], \quad \Omega_H = \frac{a c}{r_+^2 + a^2} \quad [\text{rad/s}]$$
* **Innermost Stable Circular Orbit (ISCO)**:
  $$r_\mathrm{ISCO} = r_g \left[3 + Z_2 \mp \sqrt{(3 - Z_1)(3 + Z_1 + 2 Z_2)}\right]$$
  Schwarzschild: $6 r_g$; Extremal prograde: $1 r_g$ ($\eta \approx 42.26\%$); Extremal retrograde: $9 r_g$ ($\eta \approx 3.77\%$).
* **Equatorial Circular Photon Orbits**:
  $$r_\mathrm{ph}^\mathrm{pro} = 2 r_g \left[1 + \cos\left(\frac{2}{3}\arccos(-|a_*|)\right)\right], \quad r_\mathrm{ph}^\mathrm{retro} = 2 r_g \left[1 + \cos\left(\frac{2}{3}\arccos(|a_*|)\right)\right]$$
  $$b_\mathrm{ph} = -\frac{r_\mathrm{ph}^3 - 3 r_g r_\mathrm{ph}^2 + a^2 r_\mathrm{ph} + a^2 r_g}{a (r_\mathrm{ph} - r_g)} \implies b_\mathrm{pro} \in [2 r_g, 3\sqrt{3} r_g], \quad b_\mathrm{retro} \in [-7 r_g, -3\sqrt{3} r_g]$$

### 6.10. Kerr Null Geodesics, Carter Constant & Black Hole Shadow (Day 11)
* **Carter Constant & Invariants**:
  Separable 4D geodesic motion governed by conserved constants: energy $E$, axial angular momentum $L_z$, and Carter constant $Q$:
  $$\bar{\xi} \equiv \frac{L_z}{E r_g}, \qquad \bar{\eta} \equiv \frac{Q}{E^2 r_g^2}$$
* **Separated Potentials**:
  $$\mathcal{R}(x) = [(x^2 + a_*^2) - a_* \bar{\xi}]^2 - (x^2 - 2x + a_*^2)[\bar{\eta} + (\bar{\xi} - a_*)^2]$$
  $$\Theta(\theta) = \bar{\eta} + a_*^2 \cos^2\theta - \bar{\xi}^2 \cot^2\theta$$
* **Spherical Photon Orbits**:
  Unstable photon orbits defined by $\mathcal{R}(x) = 0$ and $d\mathcal{R}/dx = 0$:
  $$\bar{\xi}(x) = \frac{x^2(x - 3) + a_*^2(x + 1)}{a_*(1 - x)}, \quad \bar{\eta}(x) = \frac{x^3 [4 a_*^2 - x(x - 3)^2]}{a_*^2 (1 - x)^2}$$
* **Celestial Shadow Coordinates (Bardeen 1973)**:
  $$\frac{\alpha}{r_g} = -\frac{\bar{\xi}}{\sin\theta_o}, \quad \frac{\beta}{r_g} = \pm \sqrt{\bar{\eta} + a_*^2 \cos^2\theta_o - \bar{\xi}^2 \cot^2\theta_o}$$
  Schwarzschild limit: circular shadow $R = \sqrt{27} r_g$; Polar observer: circular shadow $R = \sqrt{\bar{\eta}_0 + a_*^2} r_g$; Equatorial observer: prograde flattening ($D$-shaped silhouette).

### 6.11. Numerical Kerr Null Geodesic Ray-Tracing Engine (Day 12)
* **Mino Time Parametrization & Decoupled Trajectories**:
  Using Mino time $\gamma$ defined by $d\lambda = \Sigma\, d\gamma$, the separated geodesic equations become:
  $$\left(\frac{dx}{d\gamma}\right)^2 = \mathcal{R}(x), \qquad \left(\frac{d\theta}{d\gamma}\right)^2 = \Theta(\theta)$$
* **Second-Order Equations of Motion Across Turning Points**:
  Differentiating with respect to Mino time $\gamma$ yields smooth accelerations that traverse turning points ($v_x = 0$, $v_\theta = 0$) continuously:
  $$\frac{d^2x}{d\gamma^2} = \frac{1}{2} \mathcal{R}'(x) = 2x(x^2 + a_*^2 - a_*\bar{\xi}) - (x - 1)[\bar{\eta} + (\bar{\xi} - a_*)^2]$$
  $$\frac{d^2\theta}{d\gamma^2} = \frac{1}{2} \Theta'(\theta) = -a_*^2 \sin\theta\cos\theta + \bar{\xi}^2 \frac{\cos\theta}{\sin^3\theta}$$
* **Azimuthal & Coordinate Time Integration**:
  $$\frac{d\phi}{d\gamma} = \frac{a_*(x^2 + a_*^2 - a_*\bar{\xi})}{\Delta(x)} + \frac{\bar{\xi}}{\sin^2\theta} - a_*$$
  $$\frac{d\tilde{t}}{d\gamma} = \frac{(x^2 + a_*^2)(x^2 + a_*^2 - a_*\bar{\xi})}{\Delta(x)} - a_*^2 \sin^2\theta + a_* \bar{\xi}, \quad \text{where } \tilde{t} = \frac{c\, t}{r_g}$$
* **Observer Screen Mapping & Backward Ray Tracing**:
  A distant pinhole observer at $(r_o, \theta_o, \phi_o)$ defines impact coordinates $(\alpha, \beta)$ on the celestial sky:
  $$\bar{\xi} = -\alpha \sin\theta_o, \qquad \bar{\eta} = \beta^2 + (\alpha^2 - a_*^2)\cos^2\theta_o$$
  $$\left.\frac{dx}{d\gamma}\right|_{\gamma=0} = -\sqrt{\mathcal{R}(x_o)} \quad (\text{inward backward ray}), \qquad \left.\frac{d\theta}{d\gamma}\right|_{\gamma=0} = -\operatorname{sgn}(\beta)\sqrt{\Theta(\theta_o)}$$
* **Adaptive Horizon Buffer & Termination**:
  $$\delta_x = \max\left(0.005, 0.02 - 0.012\sqrt{1 - a_*^2}\right), \quad x_\mathrm{stop} = (1 + \delta_x) x_+$$
  Rays hitting $x \le x_\mathrm{stop}$ (or plunging inward past unstable photon orbits) terminate as `CAPTURED`; rays turning and expanding to $x \ge x_\mathrm{esc}$ terminate as `ESCAPED`. High winding ($\Delta\phi > 16\pi$) near the photon shell terminates as `NEAR_CRITICAL`.

### 6.12. Interactive 3D Black Hole Visualization & Kerr Embeddings (Day 13)
* **Kerr-Schild 3D Cartesian Embedding**:
  Standardized embedding of Boyer-Lindquist coordinates into Euclidean 3D visualization space $(X, Y, Z)$:
  $$X = \sqrt{r^2 + a^2}\sin\theta\cos\phi, \quad Z = \sqrt{r^2 + a^2}\sin\theta\sin\phi, \quad Y = r\cos\theta$$
  where $Y$ is aligned with the positive spin axis $\vec{J}$, recovering spherical polar coordinates for $a = 0$.
* **Oblate Horizon Surface**:
  The outer horizon $r_+$ forms an oblate spheroid in 3D visualization space with equatorial radius $R_\mathrm{eq} = \sqrt{r_+^2 + a_*^2}$ and polar radius $R_\mathrm{pole} = r_+$.
* **Parametric Static Limit (Ergosphere)**:
  $$r_\mathrm{static}(\theta) = r_g \left(1 + \sqrt{1 - a_*^2 \cos^2\theta}\right)$$
  spanning from $r_+$ at the poles ($\theta = 0, \pi$) to $2.0 r_g$ at the equator ($\theta = \pi/2$).
* **Procedural Relativistic Accretion Disk**:
  GPU fragment shader simulating Keplerian differential shear $\Omega(r) \propto r^{-3/2}$, kinematic Doppler beaming on the approaching limb, Shakura-Sunyaev thermal profile ($T \propto r^{-3/4}$), with inner boundary dynamically clamped to the physical ISCO radius $r_\mathrm{ISCO}(a_*)$.
* **Numerical Trajectory Ingestion**:
  Ingestion and 3D rendering of actual 4D null-geodesic trajectories computed by the Day 12 Python DOP853 Mino-time integrator with status color-coding (`CAPTURED`, `ESCAPED`, `NEAR_CRITICAL`) and animated photon pulses.

---

## 7. Canonical Reference Benchmark Calculations

| Benchmark Case | Mass Input | Mass in kg | $r_s$ (km) | $r_\mathrm{ph}$ (km) | $b_\mathrm{critical}$ (km) | Time Dilation at $2 r_s$ ($d\tau/dt$) | Time Dilation at $10 r_s$ ($d\tau/dt$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Earth Mass** | $1.0\ M_\oplus$ | $5.9722 \times 10^{24}$ | $8.87 \times 10^{-6}$ | $1.33 \times 10^{-5}$ | $2.30 \times 10^{-5}$ | $\approx 0.707107$ | $\approx 0.948683$ |
| **Solar Mass** | $1.0\ M_\odot$ | $1.98847 \times 10^{30}$ | $2.953\ \text{km}$ | $4.430\ \text{km}$ | $7.673\ \text{km}$ | $\approx 0.707107$ | $\approx 0.948683$ |
| **10 Solar Masses** | $10.0\ M_\odot$ | $1.98847 \times 10^{31}$ | $29.533\ \text{km}$ | $44.300\ \text{km}$ | $76.730\ \text{km}$ | $\approx 0.707107$ | $\approx 0.948683$ |
| **100 Solar Masses** | $100.0\ M_\odot$ | $1.98847 \times 10^{32}$ | $295.334\ \text{km}$ | $443.001\ \text{km}$ | $767.300\ \text{km}$ | $\approx 0.707107$ | $\approx 0.948683$ |
| **1 Million Solar Masses** | $10^6\ M_\odot$ | $1.98847 \times 10^{36}$ | $2\,953\,339\ \text{km}$ | $4\,430\,009\ \text{km}$ | $7\,673\,001\ \text{km}$ | $\approx 0.707107$ | $\approx 0.948683$ |

---

## 8. Why Escape Velocity is an Intuition, Not a General Relativity Derivation

In Newtonian mechanics, setting $v_\mathrm{esc} = \sqrt{2GM/R} = c$ yields $R = 2GM/c^2$. While this matches the Schwarzschild radius algebraically, **it is a mathematical coincidence, not a derivation**:

1. **Light is Massless**: Newtonian gravity models light as massive corpuscles slowed by gravity. In General Relativity, light has zero rest mass and **always travels locally at speed $c$**. Light loses energy via gravitational redshift, not deceleration.
2. **Causal Directionality**: In Newtonian gravity, a rocket with continuous thrust could escape from any radius. In General Relativity, inside $r < r_s$, the radial coordinate $r$ becomes timelike; escaping would require traveling backwards in time.
3. **Curvature of Spacetime**: Karl Schwarzschild derived $r_s$ in 1915 by solving the vacuum Einstein Field Equations $R_{\mu\nu} = 0$, demonstrating that spacetime itself is curved around mass-energy.

---

## 9. Scientific Assumptions & Limitations of the Phase 1 Model

1. **Stationary Observers Exclusively**: The time dilation equations apply strictly to observers holding fixed spatial coordinates ($dr = d\theta = d\phi = 0$). Infalling geodesic observers cross the horizon in finite proper time.
2. **Static Spacetime ($a = 0, Q = 0$)**: Assumes an uncharged, non-rotating Schwarzschild geometry.
3. **Vacuum Exterior ($T_{\mu\nu} = 0$)**: Idealized vacuum outside the mass source.

---

## 10. Running the Test Suite & Web Laboratory

### 10.1. Run Full Test Suite
```bash
python -m pytest backend/tests/ -v
```

### 10.2. Run Backend API Server
```bash
python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

### 10.3. Run Next.js Laboratory Frontend
```bash
cd frontend
npm run dev
```
Open **`http://localhost:3000`** in your browser.

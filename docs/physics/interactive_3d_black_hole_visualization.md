# Interactive 3D Black Hole Visualization & General Relativity Laboratory

**Phase 1, Week 2, Day 13: Three.js, React Three Fiber, Kerr Spheroids & Numerical 4D Ray Geodesics**

---

## 1. Executive Summary & Scientific Scope

Day 13 introduces an interactive, real-time 3D general relativistic visualization environment for the **EVENT HORIZON** platform.

Rather than relying on generic artist impression shaders or unphysical celestial skyboxes, this 3D environment is built directly upon the authoritative mathematical formulations developed across Days 1–12:
1. **Dimensionless Gravitational Scaling**: All geometric meshes and ray trajectories are parameterized strictly in units of the gravitational radius $r_g = \frac{G M}{c^2}$.
2. **Exact Metric Horizons**: Schwarzschild event horizons are rendered as exact spheres of radius $r_s = 2.0 r_g$. Rotating Kerr horizons are rendered as oblate spheroidal surfaces with equatorial radius $\sqrt{r_+^2 + a_*^2}$ and polar radius $r_+ = 1 + \sqrt{1 - a_*^2}$.
3. **Kerr Ergosphere (Static Limit Surface)**: Parametrically computed from $r_\mathrm{static}(\theta) = 1 + \sqrt{1 - a_*^2 \cos^2\theta}$, extending to $2.0 r_g$ at the equator and touching the horizon $r_+$ at the rotation poles.
4. **Distinct Photon Orbit Regions**: Distinctly differentiates the single Schwarzschild photon sphere ($r_\mathrm{ph} = 3.0 r_g = 1.5 r_s$) from the continuous Kerr photon region shell $[r_\mathrm{ph}^\mathrm{pro}, r_\mathrm{ph}^\mathrm{retro}]$.
5. **Procedural Relativistic Accretion Disk**: A GPU GLSL shader model implementing Keplerian differential shear $\Omega(r) \propto r^{-3/2}$, kinematic Doppler beaming on the approaching limb, Shakura-Sunyaev thermal gradient ($T \propto r^{-3/4}$), with inner truncation strictly at the prograde Innermost Stable Circular Orbit $r_\mathrm{in} = r_\mathrm{ISCO}(a_*)$.
6. **Numerical 4D Trajectory Ingestion**: Ingests actual numerical null-geodesic trajectory data computed by the Day 12 Python DOP853 Mino-time integrator (`backend/physics_engine/kerr_ray_tracing.py`).

---

## 2. Geometric Coordinate Embedding & Scientific Distinctions (Audit 1)

### 2.1. Oblate-Spheroidal Spatial Embedding of Boyer-Lindquist Coordinates
In General Relativity, Kerr black-hole geodesics are canonically integrated in Boyer-Lindquist coordinates $(t, r, \theta, \phi_\mathrm{BL})$.
To visualize these trajectories in 3D Euclidean space $(X, Y, Z)$, we employ the standard **oblate-spheroidal spatial coordinate embedding**:

$$\begin{aligned}
X &= \sqrt{r^2 + a^2} \sin\theta \cos\phi_\mathrm{BL} \\
Z &= \sqrt{r^2 + a^2} \sin\theta \sin\phi_\mathrm{BL} \\
Y &= r \cos\theta
\end{aligned}$$

**Scientific Distinction**:
- This spatial embedding maps $(r, \theta, \phi_\mathrm{BL})$ directly into Cartesian space while accounting for the oblate geometric metric scale factor $\rho = \sqrt{r^2 + a^2}$ in the equatorial plane.
- It is accurately identified as an **oblate-spheroidal spatial embedding of Boyer-Lindquist coordinates**, rather than true Kerr-Schild Cartesian coordinates.

### 2.2. Transformation to Ingoing Kerr-Schild Coordinates
True Kerr-Schild Cartesian coordinates $(X_\mathrm{KS}, Y_\mathrm{KS}, Z_\mathrm{KS})$ require unwinding the Boyer-Lindquist coordinate singularity at the outer horizon $\Delta = 0$ via a radial-dependent azimuth transformation:
$$d\phi_\mathrm{KS} = d\phi_\mathrm{BL} + \frac{a}{\Delta(r)} dr$$

Integrating with reference at asymptotic infinity ($\Delta\phi \to 0$ as $r \to \infty$):
- **Non-extremal Kerr ($|a_*| < 1$)**:
  $$\Delta\phi_\mathrm{KS}(x) = \int_\infty^x \frac{a}{\Delta(r)} dr = \frac{a_*}{2\sqrt{1 - a_*^2}} \ln\left|\frac{x - x_+}{x - x_-}\right|$$
  where $x_\pm = 1 \pm \sqrt{1 - a_*^2}$.
  Properties verified analytically and numerically:
  1. **Zero at zero spin**: For $a_* = 0$, $\Delta\phi \equiv 0$.
  2. **Asymptotic decay**: As $x \to \infty$, $\frac{x - x_+}{x - x_-} \to 1 \implies \ln(1) = 0 \implies \Delta\phi \to 0$.
  3. **Horizon behavior**: For positive spin $a_* > 0$ and $x > x_+$, $\frac{x - x_+}{x - x_-} \in (0, 1)$, so the logarithm is strictly negative and diverges to $-\infty$ as $x \to x_+^+$, unwinding the Boyer-Lindquist coordinate freezing.
  4. **Antisymmetry**: $\Delta\phi(x, -a_*) = -\Delta\phi(x, a_*)$ under spin reversal.
  5. **Numerical agreement**: Agrees to machine precision ($< 10^{-15}$) with numerical quadrature of $\int \frac{a}{\Delta} dr$.
- **Extremal Kerr ($|a_*| = 1$)**:
  $$\Delta = (x - 1)^2 \implies \Delta\phi_\mathrm{KS}(x) = \int_\infty^x \frac{a_*}{(r - 1)^2} dr = -\frac{a_*}{x - 1}$$
- **Schwarzschild ($a_* = 0$)**:
  $$\Delta\phi_\mathrm{KS}(x) \equiv 0 \implies \phi_\mathrm{KS} = \phi_\mathrm{BL}$$

The resulting true Kerr-Schild Cartesian coordinates are:
$$X_\mathrm{KS} = \sqrt{r^2 + a^2} \sin\theta \cos\phi_\mathrm{KS}, \quad Z_\mathrm{KS} = \sqrt{r^2 + a^2} \sin\theta \sin\phi_\mathrm{KS}, \quad Y_\mathrm{KS} = r \cos\theta$$

### 2.3. Event Horizon Oblateness
For Kerr black holes ($|a_*| > 0$), the outer event horizon is located at $r_+ = r_g \left(1 + \sqrt{1 - a_*^2}\right)$.
In the oblate spatial embedding, this forms an **oblate spheroid**:
- Equatorial radius: $R_\mathrm{eq} = \sqrt{r_+^2 + a_*^2}$
- Polar radius: $R_\mathrm{pole} = r_+$
- Oblateness ratio:
  $$\frac{R_\mathrm{pole}}{R_\mathrm{eq}} = \frac{1 + \sqrt{1 - a_*^2}}{\sqrt{(1 + \sqrt{1 - a_*^2})^2 + a_*^2}} \le 1.0$$

---

## 3. Ergosphere & Static Limit Geometry

The static limit boundary (ergosphere surface) is defined by $g_{tt} = 0$:
$$r_\mathrm{static}(\theta) = r_g \left(1 + \sqrt{1 - a_*^2 \cos^2\theta}\right)$$
In the 3D scene, this is synthesized as an exact parametric mesh:
$$\begin{aligned}
x(\theta, \phi) &= \sqrt{r_\mathrm{static}(\theta)^2 + a_*^2} \sin\theta \cos\phi \\
z(\theta, \phi) &= \sqrt{r_\mathrm{static}(\theta)^2 + a_*^2} \sin\theta \sin\phi \\
y(\theta, \phi) &= r_\mathrm{static}(\theta) \cos\theta
\end{aligned}$$
Key physical properties verified by the test suite:
- At the equator ($\theta = \pi/2$): $\cos\theta = 0 \implies r_\mathrm{static} = 2.0\, r_g$ regardless of spin.
- At the poles ($\theta = 0, \pi$): $\cos^2\theta = 1 \implies r_\mathrm{static} = r_+$, touching the event horizon.

---

## 4. Accretion Disk Relativistic Kinematics (Audit 2)

The accretion disk is rendered as a procedural GLSL fragment shader running on the GPU:
1. **Exact Kerr Circular Orbit Frequency**:
   In geometrized units ($G = M = c = 1, r_g = 1$), equatorial circular geodesics have orbital angular velocity:
   $$\Omega(r) = \frac{\operatorname{sgn}(a_*)}{r^{3/2} + |a_*|}$$
   Implemented in TypeScript via `calculateKerrCircularOrbitFrequency(radius_rg, a_star, isPrograde)`.
   - For prograde orbits co-rotating with spin $a_* > 0$: $\Omega_\mathrm{pro} = \frac{1}{r^{3/2} + a_*}$.
   - For retrograde orbits counter-rotating against spin: $\Omega_\mathrm{retro} = -\frac{1}{r^{3/2} - a_*}$.
   - **Zero-Spin Edge Case ($a_* = 0$, Schwarzschild)**:
     The orbital frequency does NOT vanish. At $a_* = 0$, $\Omega_\mathrm{pro} = +r^{-3/2}$ and $\Omega_\mathrm{retro} = -r^{-3/2}$, yielding $|\Omega| = r^{-3/2} = 6^{-1.5} \approx 0.06804138\,\mathrm{rad}/(r_g/c)$ at ISCO ($r = 6 r_g$).
   - **Frame Dragging Comparison**: At any fixed radius $r$, $|\Omega_\mathrm{pro}| < |\Omega_\mathrm{sch}| < |\Omega_\mathrm{retro}|$.
2. **Exact Relativistic Kinematic Doppler Beaming**:
   The local relativistic Doppler factor is computed dynamically relative to the observer camera line-of-sight unit vector $\hat{n}_\mathrm{los} = \frac{\vec{x}_\mathrm{cam} - \vec{x}}{\|\vec{x}_\mathrm{cam} - \vec{x}\|}$:
   $$\beta_\mathrm{orb} = \frac{v_\mathrm{orb}}{c} \approx \min\left(0.70, \frac{1}{\sqrt{r}}\right)$$
   $$\beta_\mathrm{los} = \vec{\beta}_\mathrm{orb} \cdot \hat{n}_\mathrm{los} = \beta_\mathrm{orb} (\hat{v}_\mathrm{tangent} \cdot \hat{n}_\mathrm{los})$$
   $$\delta = \frac{1}{\gamma (1 - \beta_\mathrm{los})} = \frac{\sqrt{1 - \beta_\mathrm{orb}^2}}{1 - \beta_\mathrm{los}}$$
   - **Approaching limb** ($\beta_\mathrm{los} > 0$): boosted and blueshifted ($\delta > 1$).
   - **Receding limb** ($\beta_\mathrm{los} < 0$): dimmed and redshifted ($\delta < 1$).
   - **Transverse motion** ($\beta_\mathrm{los} = 0$): pure relativistic transverse Doppler / time dilation factor $\delta = \sqrt{1 - \beta_\mathrm{orb}^2} = 1/\gamma < 1$.
   As the user rotates or tilts the camera, the bright boosted crescent shifts dynamically to the physical approaching limb.
3. **Illustrative Thin-Disk Temperature Profile**:
   Following Shakura & Sunyaev (1973), effective temperature scales as $T_\mathrm{eff}(r) \propto r^{-3/4}$. This is explicitly qualified as an **illustrative thin-disk visualization approximation**, not a full relativistic magneto-hydrodynamic (GRMHD) or radiative-transfer solution.

---

## 5. Kerr Spherical Photon-Region Envelope Geometry (Audit 3)

The Kerr photon region is NOT a single sphere or flat disk. It is a 3D volume spanned by spherical photon orbits of constant coordinate radius $x = r/r_g \in [x_\mathrm{pro}, x_\mathrm{retro}]$ oscillating across colatitudes (Bardeen 1973, Teo 2003):
1. **Conserved Impact Parameters**:
   $$\bar{\xi}(x) = \frac{x^2(x - 3) + a_*^2(x + 1)}{a_*(1 - x)}, \qquad \bar{\eta}(x) = \frac{x^3 [4 a_*^2 - x(x - 3)^2]}{a_*^2 (1 - x)^2}$$
   - At equatorial boundaries $x_\mathrm{pro}$ and $x_\mathrm{retro}$, $\bar{\eta} \equiv 0$.
   - Throughout the interior $(x_\mathrm{pro}, x_\mathrm{retro})$, $\bar{\eta}(x) > 0$ strictly.
2. **Polar Colatitude Turning Points**:
   Solving $\Theta(\theta) = \bar{\eta} + a_*^2 \cos^2\theta - \bar{\xi}^2 \cot^2\theta = 0$ with $u = \cos^2\theta$:
   $$a_*^2 u^2 + (\bar{\eta} + \bar{\xi}^2 - a_*^2) u - \bar{\eta} = 0 \implies u_+ = \frac{-B + \sqrt{B^2 + 4 a_*^2 \bar{\eta}}}{2 a_*^2}$$
   $$\theta_\mathrm{min}(x) = \arccos\left(\sqrt{u_+}\right), \qquad \theta_\mathrm{max}(x) = \pi - \theta_\mathrm{min}(x)$$
   Residual $|a_*^2 u^2 + (\bar{\eta} + \bar{\xi}^2 - a_*^2)u - \bar{\eta}| < 10^{-10}$ across all interior radii.
3. **Physically Derived 3D Envelope**:
   Revolving the profile curves $(x, \theta_\mathrm{min}(x))$ and $(x, \pi - \theta_\mathrm{min}(x))$ around the spin axis generates the authentic 3D envelope mesh enclosing all bound spherical photon orbits.
4. **Key Reference Orbits Rendered**:
   - **Prograde equatorial circular orbit** ($r = r_\mathrm{pro}, \theta = \pi/2$, green ring).
   - **Polar spherical orbit** ($r = r_\mathrm{polar}$, oscillating directly over the poles $\theta \in [0, \pi]$, cyan curve).
   - **Retrograde equatorial circular orbit** ($r = r_\mathrm{retro}, \theta = \pi/2$, rose ring).
   - **Schwarzschild limit**: At $a_* = 0$, $x_\mathrm{pro} = x_\mathrm{retro} = 3.0$, and the 3D envelope collapses identically to the exact 2-sphere at $r_\mathrm{ph} = 3.0\, r_g$.

---

## 6. Numerical Trajectory Ingestion & Provenance

Trajectories rendered in the 3D scene originate from the authoritative Python physics engine (`backend/physics_engine/kerr_ray_tracing.py`):
1. **API Integration**: FastAPI endpoints (`/api/kerr/ray-trace` and `/api/kerr/bundle`) execute the second-order Mino-time ODE solver on demand.
2. **Scientific Color Coding**:
   - **Captured (`#ef4444`, Crimson)**: Rays that surmount the effective potential barrier and penetrate the outer horizon stopping boundary.
   - **Escaped (`#10b981`, Emerald)**: Rays that encounter a radial turning point (periapsis) and escape to asymptotic infinity.
   - **Near-Critical (`#d946ef`, Fuchsia)**: Rays that linger and wind asymptotically around the unstable spherical photon orbit region.
3. **Explicit Provenance**: The UI displays whether the displayed bundle is computed live by the backend DOP853 solver or loaded from verified offline baseline fixtures.

---

## 7. Verification & Automated Test Matrix

The frontend test suite (`frontend/tests/blackhole3d.test.ts`) validates 19 rigorous scientific benchmarks across 30 automated assertions:
1. Schwarzschild event horizon scale ($r_+ = 2.0 r_g = r_s$ at $a_* = 0$).
2. Schwarzschild photon sphere scale ($r_\mathrm{ph} = 3.0 r_g$ at $a_* = 0$).
3. Kerr outer horizon scale ($r_+ = 1 + \sqrt{0.19} \approx 1.43589 r_g$ at $a_* = 0.9$).
4. Kerr inner Cauchy horizon scale ($r_- = 1 - \sqrt{0.19} \approx 0.56411 r_g$ at $a_* = 0.9$).
5. Extremal Kerr horizon coincidence ($r_+ = r_- = 1.0 r_g$ at $a_* = 1.0$).
6. Spin boundary clamping within $[-1.0, 1.0]$.
7. Oblate-spheroidal spatial coordinate embedding.
8. Radial-dependent Kerr-Schild azimuth transformation, horizon divergence, extremal limit, and numerical quadrature agreement.
9. Kerr-Schild Cartesian transformation consistency and Schwarzschild limit.
10. Kerr circular orbit frequency `calculateKerrCircularOrbitFrequency` covering $a_* > 0$, $a_* < 0$, $a_* = 0$, near-zero $a_* = \pm 10^{-5}$, and Schwarzschild benchmark ($r = 6.0$).
11. Conserved spherical photon orbit parameters ($\bar{\xi}, \bar{\eta}$).
12. Exact colatitude bounds for Kerr spherical photon orbits.
13. Multi-radius polar turning point verification across interior radii, proving $\Theta(\theta_\mathrm{min}) = 0$, $\bar{\eta} > 0$, and colatitude continuity.
14. Kerr polar orbit radius Cardano closed form root.
15. Physically derived 3D envelope mesh buffer generation.
16. Kerr ergosphere equatorial ($2.0 r_g$) and polar ($r_+$) dimensions.
17. Trajectory adapter mapping and outcome classification.
18. Baseline fallback fixtures integrity and offline provenance.
19. Kerr spin reversal reflection symmetry ($a_* \to -a_*$).


# EVENT HORIZON — Scientific Foundations
## Numerical Photon Trajectories & Null Geodesic Integration in Schwarzschild Spacetime

---

### 1. The Schwarzschild Null-Geodesic Orbit Equation

In the exterior vacuum spacetime of a static, uncharged black hole of mass $M$, light rays (massless particles) travel along null geodesics satisfying $ds^2 = 0$. In standard Schwarzschild coordinates $(t, r, \theta, \phi)$ with metric signature $(-, +, +, +)$:

$$ds^2 = -\left(1 - \frac{r_s}{r}\right) c^2 dt^2 + \left(1 - \frac{r_s}{r}\right)^{-1} dr^2 + r^2 \left(d\theta^2 + \sin^2\theta\, d\phi^2\right)$$

where $r_s = \frac{2 G M}{c^2}$ is the Schwarzschild event horizon radius.

By spherical symmetry, any planar photon orbit can be oriented in the equatorial plane $\theta = \pi/2$ ($d\theta = 0, \sin\theta = 1$). Along the geodesic parameterized by affine parameter $\lambda$, spacetime symmetries yield two conserved constants of motion:
* **Energy at infinity**: $E = \left(1 - \frac{r_s}{r}\right) c^2 \frac{dt}{d\lambda}$
* **Orbital angular momentum**: $L = r^2 \frac{d\phi}{d\lambda}$

Substituting into $ds^2 = 0$ yields the first-order radial null-geodesic equation:
$$\left(\frac{1}{r^2} \frac{dr}{d\phi}\right)^2 + \frac{1 - r_s/r}{r^2} = \frac{E^2}{c^2 L^2} = \frac{1}{b^2}$$

where $b \equiv \frac{c L}{E}$ is the **impact parameter**.

#### 1.1. Transformation to Binet Variables
Defining the reciprocal radial coordinate:
$$u \equiv \frac{1}{r}$$
we obtain $\frac{dr}{d\phi} = -\frac{1}{u^2} \frac{du}{d\phi}$, which transforms the first-order equation to:
$$\left(\frac{du}{d\phi}\right)^2 + u^2 - r_s u^3 = \frac{1}{b^2}$$

Differentiating with respect to the azimuthal angle $\phi$:
$$2 \left(\frac{du}{d\phi}\right) \frac{d^2u}{d\phi^2} + 2 u \left(\frac{du}{d\phi}\right) - 3 r_s u^2 \left(\frac{du}{d\phi}\right) = 0$$

Dividing by $2 \frac{du}{d\phi}$ (for non-circular trajectories) yields the **second-order Binet null-geodesic orbit equation**:

$$\frac{d^2 u}{d\phi^2} + u = \frac{3}{2} r_s u^2 = \frac{3 G M}{c^2} u^2$$

In Newtonian gravity, the right-hand side is zero ($\frac{d^2u}{d\phi^2} + u = 0$), giving straight lines $u(\phi) = \frac{\sin\phi}{b}$. The nonlinear term $+\frac{3}{2} r_s u^2$ represents the exact General Relativistic spacetime curvature correction that causes light bending, periapsis advance, photon capture, and the photon sphere.

---

### 2. Initial Conditions for Incoming Photons

For a photon released at a finite initial release radius $r(0) = R_0 \gg b$ with impact parameter $b$:
1. **Initial Reciprocal Radius**:
   $$u_0 = u(0) = \frac{1}{R_0}$$
2. **Initial Derivative $\left(\frac{du}{d\phi}\right)_0$**:
   From the exact first-order energy conservation relation:
   $$\left(\frac{du}{d\phi}\right)_0 = +\sqrt{\frac{1}{b^2} - u_0^2 + r_s u_0^3} = +\sqrt{\frac{1}{b^2} - \frac{1}{R_0^2} + \frac{r_s}{R_0^3}}$$
   The positive sign enforces inward propagation: as $\phi$ increases, $u$ increases, which corresponds to decreasing radius $r = 1/u$ toward the black hole.

#### Geometric Constraint:
Because the incoming ray originates from asymptotic infinity, the release radius must satisfy $R_0 > b$ (so that $\sin\phi_0 = b/R_0 \le 1$). Furthermore, $R_0 > r_s$ is strictly required to remain outside the event horizon.

---

### 3. Impact Parameter vs Closest-Approach Radius

It is physically critical not to conflate the impact parameter $b$ with the distance of closest approach $r_\mathrm{closest}$:
* **Impact Parameter $b = \frac{c L}{E}$**:
  The perpendicular distance at asymptotic spatial infinity ($r \to \infty$) between the unperturbed photon path asymptote and the parallel center-line through the black hole.
* **Closest Approach $r_\mathrm{closest} = r_\mathrm{min}$ (Periapsis)**:
  The minimum radial coordinate attained along the trajectory, occurring where the radial velocity vanishes:
  $$\left.\frac{du}{d\phi}\right|_{r_\mathrm{closest}} = 0 \implies u_\mathrm{max}^2 (1 - r_s u_\mathrm{max}) = \frac{1}{b^2}$$
* **Photon Sphere $r_\mathrm{ph} = 1.5\, r_s$**:
  The unique coordinate radius where circular photon orbits exist.
* **Critical Impact Parameter $b_\mathrm{critical} = \frac{3\sqrt{3}}{2} r_s \approx 2.598076\, r_s = \sqrt{3}\, r_\mathrm{ph} \approx 1.732051\, r_\mathrm{ph}$**:
  The asymptotic threshold dividing capture from scattering.

---

### 4. Numerical Integration Architecture & Event Locators

The second-order ODE is formulated as a first-order dynamical system:
$$\begin{cases}
\frac{du}{d\phi} = v \\
\frac{dv}{d\phi} = -u + \frac{3}{2} r_s u^2
\end{cases}$$

Integration is performed using the adaptive 8th-order Dormand-Prince method (`DOP853`) with dense output and high-order event detection via `scipy.integrate.solve_ivp`.

#### 4.1. Termination Events
1. **Escape Event (`ESCAPED_TO_INFINITY`)**:
   $$g_1(\phi, u, v) = u(\phi) - u_0 = 0 \quad (\text{with } v = \frac{du}{d\phi} < 0)$$
   Detects when a scattered photon, having passed through its turning point ($v = 0$), travels outward and returns to the initial release boundary $r \ge R_0$.
2. **Horizon Buffer Event (`HORIZON_APPROACH`)**:
   $$g_2(\phi, u, v) = u(\phi) - \frac{1}{(1 + \epsilon) r_s} = 0 \quad (\text{with } v > 0)$$
   Where $\epsilon = \text{horizon\_buffer}$ (default $0.01$). The solver terminates cleanly just outside the event horizon, strictly avoiding the Schwarzschild coordinate singularity at $r = r_s$.
3. **Maximum Angle Limit (`MAX_ANGLE_EXCEEDED`)**:
   $$\phi \ge \phi_\mathrm{max} \quad (\text{default } 8\pi\ \text{rad})$$
   Halts integration if a photon enters a near-critical regime and executes multiple orbits without escaping or plunging within the angular budget.

#### 4.2. Near-Critical Trajectory Classification Semantics & Engineering Heuristics
The classification of trajectories in numerical simulations requires a precise semantic distinction between analytical General Relativity and finite-step numerical integration:

1. **Analytical Critical Orbit vs Finite Numerical Integration**:
   * The exact critical orbit is defined analytically by $b = b_\mathrm{critical} = \frac{3\sqrt{3}}{2} r_s$, where the unstable circular photon orbit resides at $r_\mathrm{ph} = 1.5\, r_s$.
   * An exact critical photon takes infinite coordinate time and infinite affine parameter to asymptotically spiral onto $r_\mathrm{ph}$, executing an infinite number of revolutions ($n \to \infty$).
   * Numerical finite-time, finite-angular integration cannot prove an exact asymptotic orbit.
2. **Engineering Heuristics for Near-Critical Identification**:
   When a trajectory terminates due to reaching the angular budget `MAX_ANGLE_EXCEEDED` without reaching escape or the horizon buffer, it is evaluated against three engineering heuristic criteria:
   * **Impact Parameter Proximity**: $|b - b_\mathrm{critical}| / b_\mathrm{critical} \le 0.05$ (within $5\%$ of the analytical threshold).
   * **Photon Sphere Proximity**: $|r_\mathrm{closest} - 1.5\, r_s| / (1.5\, r_s) \le 0.10$ (periapsis approaches within $10\%$ of $r_\mathrm{ph}$).
   * **Winding Threshold**: Cumulative deflection $\phi \ge 2\pi$ (at least one full revolution around the black hole).
3. **Epistemological Status**:
   * A trajectory satisfying these three conditions is classified as a **numerically identified near-critical candidate** (`LightTrajectoryType.CRITICAL`), not mathematical proof of an exact critical orbit.
   * If any of these heuristic criteria are not met, the trajectory remains **unresolved** (`trajectory_type = None`) with termination reason `MAX_ANGLE_EXCEEDED`.
4. **Treatment of Solver Errors & Incomplete Trajectories**:
   * Numerical solver errors or integration anomalies (e.g., step size underflow, numerical instability) are flagged as `SOLVER_ERROR` and must remain unresolved (`trajectory_type = None`) rather than being mistakenly reported as physical critical trajectories.
   * Insufficient evidence never defaults to critical classification.

---

### 5. Weak-Field Gravitational Deflection & Asymptotic Expansions

#### 5.1. Analytical Predictions (Asymptotic Infinity $R_0 \to \infty$)
For photons grazing a mass at large impact parameters $b \gg r_s$, Einstein's leading-order General Relativity deflection formula is:
$$\Delta\phi_\mathrm{leading} = \frac{4 G M}{b c^2} = \frac{2 r_s}{b}$$

Carrying the Schwarzschild geodesic perturbation to second order yields the asymptotic post-post-Newtonian expansion:
$$\Delta\phi_\infty = \frac{2 r_s}{b} + \frac{15\pi}{16}\left(\frac{r_s}{b}\right)^2 + O\left(\left(\frac{r_s}{b}\right)^3\right)$$
For $b = 1000\, r_s$ ($\frac{r_s}{b} = 10^{-3}$):
* Leading-order term: $\Delta\phi_\mathrm{leading} = 0.00200000\ \text{rad}$ ($412.53''$).
* Second-order term: $\frac{15\pi}{16} \times 10^{-6} \approx 2.945243 \times 10^{-6}\ \text{rad}$.
* Asymptotic deflection: $\Delta\phi_\infty \approx 0.00200295\ \text{rad}$.
* Relative 2nd-order correction: $\frac{15\pi}{32} \times 10^{-3} \approx 0.14726\%$.

#### 5.2. Finite-Boundary Numerical Deflection
In numerical simulations, rays are released at a finite radius $R_0$ rather than mathematical infinity.
In Euclidean flat space, a straight chord entering at radius $R_0$ with impact parameter $b$ and exiting at $R_0$ subtends an exact angle:
$$\Delta\phi_\mathrm{flat}(b, R_0) = \pi - 2 \arcsin\left(\frac{b}{R_0}\right)$$
The net numerical gravitational deflection across the finite boundary is:
$$\Delta\phi_\mathrm{num} = \phi_\mathrm{escape} - \Delta\phi_\mathrm{flat}(b, R_0)$$

#### 5.3. Benchmark Reproducibility & Tolerance Scaling
When integrating with $R_0 = 100\, b = 100\,000\, r_s$, the physical reciprocal radial coordinate is initialised at $u_0 = 1/R_0 \approx 3.386 \times 10^{-10}\ \text{m}^{-1}$.
* **Numerical Result**: $\Delta\phi_\mathrm{num} = 0.00200295\ \text{rad}$.
* **Comparison with 2nd-Order Asymptotic Formula**: Difference is only $5.37 \times 10^{-9}\ \text{rad}$ ($0.00027\%$), demonstrating that the finite-boundary correction at $R_0 = 100b$ is $< 10^{-8}\ \text{rad}$.
* **Tolerance Calibration Analysis**:
  In standard adaptive ODE solvers (such as SciPy `solve_ivp`), the local error tolerance vector for state variable $y_i$ is determined by:
  $$\text{tol}_i = \text{atol}_i + \text{rtol} \cdot |y_i|$$
  At the initial release boundary:
  $$u_0 \approx 3.386 \times 10^{-10}\ \text{m}^{-1}$$
  With a requested relative tolerance $\text{rtol} = 10^{-10}$ and an uncalibrated default absolute tolerance $\text{atol} = 10^{-12}$:
  * The relative-tolerance contribution is:
    $$\text{rtol} \cdot u_0 = 10^{-10} \times 3.386 \times 10^{-10}\ \text{m}^{-1} = 3.386 \times 10^{-20}\ \text{m}^{-1}$$
  * The ratio of the absolute tolerance to this relative contribution is:
    $$\frac{\text{atol}}{\text{rtol} \cdot u_0} = \frac{10^{-12}}{3.386 \times 10^{-20}} \approx 2.95 \times 10^7$$
  The uncalibrated absolute tolerance was approximately **29.5 million times larger** than the relative-tolerance contribution at the initial $u$ value (it is incorrect to describe this as merely three orders of magnitude). Consequently, the absolute tolerance completely dominated the local error threshold, relaxing the effective relative error to $\frac{\text{atol}}{u_0} \approx \frac{10^{-12}}{3.386 \times 10^{-10}} \approx 0.295\%$ and permitting premature truncation and numerical inaccuracy.

  By dynamically calibrating the effective absolute tolerance to the boundary scale:
  $$\text{effective\_atol} = u_0 \cdot \text{rtol} \cdot 10^{-3} \approx 3.386 \times 10^{-23}\ \text{m}^{-1}$$
  the solver is governed strictly by the requested $10^{-10}$ relative tolerance across the entire trajectory, reproducing the exact theoretical benchmark of $\Delta\phi_\mathrm{num} = 0.00200295\ \text{rad}$ to eight decimal places.

---

### 6. Reproducible Numerical Example ($10\ M_\odot$ Stellar Black Hole)

Parameters:
* Mass: $M = 10\ M_\odot = 1.98847 \times 10^{31}\ \text{kg}$
* Schwarzschild radius: $r_s \approx 29\,533.394\ \text{m}$ ($29.533\ \text{km}$)
* Critical impact parameter: $b_\mathrm{critical} \approx 76\,730.008\ \text{m}$ ($76.730\ \text{km}$)

#### 6.1. Scattering Trajectory ($b = 2.0\, b_\mathrm{critical} \approx 153\,460.02\ \text{m}$, $R_0 = 50\, r_s$):
* Outcome: `SCATTERED` (`ESCAPED_TO_INFINITY`)
* Closest approach: $r_\mathrm{closest} \approx 135\,743.35\ \text{m} \approx 4.59627\, r_s$ (exact analytical root: $4.5962666\, r_s$, determined via dense continuous root finding)
* Exit angle: $\phi_\mathrm{escape} \approx 3.4903\ \text{rad} \approx 199.98^\circ$
* Deflection angle: $\Delta\phi \approx 0.5569\ \text{rad} \approx 31.91^\circ$

#### 6.2. Captured Trajectory ($b = 0.5\, b_\mathrm{critical} \approx 38\,365.00\ \text{m}$, $R_0 = 50\, r_s$):
* Outcome: `CAPTURED` (`HORIZON_APPROACH`)
* Plunge stopping radius: $r_\mathrm{stop} = 1.01\, r_s \approx 29\,828.73\ \text{m}$
* Angular coordinate at plunge: $\phi_\mathrm{plunge} \approx 1.3806\ \text{rad} \approx 79.10^\circ$

#### 6.3. Near-Critical Winding Trajectory ($b = 1.0001\, b_\mathrm{critical}$, $R_0 = 50\, r_s$):
* Outcome: `SCATTERED` after $1.9$ orbital revolutions ($\phi \approx 11.85\ \text{rad} \approx 3.77\pi$)
* Closest approach: $r_\mathrm{closest} \approx 44\,665.76\ \text{m} \approx 1.51238\, r_s$ (skimming the photon sphere $1.5\, r_s$, matching analytical cubic root to $< 10^{-10}$)

---

### 7. Coordinate Radius vs Radial Proper Distance

In Schwarzschild geometry, the coordinate $r$ is the **areal radius**, defined such that the proper surface area of a sphere at constant $(t, r)$ is $A = 4\pi r^2$.

The physical **proper distance** $d\sigma$ measured by stationary rulers between radial coordinates $r_1$ and $r_2$ is:
$$\Delta\sigma = \int_{r_1}^{r_2} \sqrt{g_{rr}}\, dr = \int_{r_1}^{r_2} \frac{dr}{\sqrt{1 - \frac{r_s}{r}}} > r_2 - r_1$$
As $r \to r_s$, $\sqrt{g_{rr}} \to \infty$. Thus, the spatial distance between concentric spheres is stretched by spacetime curvature relative to coordinate differences.

---

### 8. Numerical & Physical Limitations

1. **Exterior Domain Only**: The numerical integration is formulated strictly in exterior Schwarzschild coordinates ($r > r_s$) and terminates at $r_\mathrm{stop} = (1 + \epsilon) r_s$. It does not integrate through the coordinate singularity at $r_s$ into the interior.
2. **Idealized Spin and Charge ($a = 0, Q = 0$)**: The engine models static Schwarzschild spacetime. It does not incorporate Kerr framedragging or asymmetric equatorial orbits.
3. **Geometric Optics Approximation**: Assumes zero wavelength ($\lambda \to 0$), neglecting diffraction, wave interference, and gravitational wave emission.
4. **Finite Angular Budget & Critical Orbit Heuristics**: The exact critical orbit is defined analytically by $b = b_\mathrm{critical}$ with the photon sphere at $r = 1.5\, r_s$, around which an exact critical ray winds infinitely ($n \to \infty$). Finite numerical integration cannot prove an exact asymptotic orbit; the $5\%$ impact-parameter, $10\%$ photon-sphere proximity, and $2\pi$ winding criteria are engineering heuristics. Trajectories meeting them are classified as numerically identified near-critical candidates, not mathematical proof of an exact critical orbit. Solver errors and insufficient evidence remain strictly unresolved (`None`).


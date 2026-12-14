# Scientific Validation Plan

## 1. Overview and Philosophy

The credibility of **EVENT HORIZON** depends on uncompromising scientific accuracy. We do not use heuristic approximations or visual tricks to simulate relativistic phenomena.

This document defines the formal validation roadmap to verify physical correctness, numerical stability, and mathematical rigor as the simulation platform evolves.

---

## 2. Validation Framework by Phase

### Phase 1: Schwarzschild Foundation (Current)
* **Exact Constant Verification**:
  * Cross-reference $G$, $c$, and $M_\odot$ against BIPM SI definitions and CODATA recommendations.
* **Analytical Invariant Limits**:
  * Verify $r_s(M)$ scales strictly linearly with mass: $r_s(2M) = 2\,r_s(M)$.
  * Verify the exact geometric ratio $\frac{r_\mathrm{ph}}{r_s} = 1.5$ holds across all masses.
  * Verify time dilation factor approaches $1.0$ as $r \to \infty$ and $0.0$ as $r \to r_s^+$.
* **Robust Domain Boundaries**:
  * Reject $M \le 0$, $r \le 0$, $\text{NaN}$, and $\pm\infty$.
  * Reject stationary observer positioning at or within the event horizon ($r \le r_s$).

### Phase 2: Metric Tensor & Curvature Invariants (Planned)
* **Metric Inversion & Orthogonality**:
  * Verify $g_{\mu\alpha} g^{\alpha\nu} = \delta^\nu_\mu$ within floating-point epsilon ($\sim 10^{-15}$).
* **Metric Compatibility**:
  * Confirm vanishing covariant derivative of the metric: $\nabla_\sigma g_{\mu\nu} = 0$.
* **Vacuum Einstein Equations**:
  * Confirm Ricci tensor components vanish identically in vacuum: $R_{\mu\nu} = 0$.
* **Curvature Invariants**:
  * Calculate the Kretschmann scalar for Schwarzschild spacetime:
    $$K = R^{\alpha\beta\gamma\delta} R_{\alpha\beta\gamma\delta} = \frac{48 G^2 M^2}{c^4 r^6}$$
  * Verify $K$ matches the analytical formula and exhibits the expected true physical singularity at $r \to 0$, while remaining completely regular at the coordinate horizon $r = r_s$.

### Phase 3: Geodesics & Numerical Integration (Planned)
* **Constants of Motion Conservation**:
  * Along any integrated geodesic path, Noether's theorem guarantees conservation of quantities associated with Killing vectors:
    * Specific energy at infinity: $e = -g_{00} \dot{t} = \text{constant}$
    * Specific angular momentum: $l = g_{\phi\phi} \dot{\phi} = \text{constant}$
  * Maximum acceptable drift per orbit: $\Delta e / e < 10^{-8}$, $\Delta l / l < 10^{-8}$.
* **4-Velocity Normalization Condition**:
  * Timelike particles: $g_{\mu\nu} \frac{dx^\mu}{d\tau} \frac{dx^\nu}{d\tau} = -c^2$
  * Null rays (photons): $g_{\mu\nu} \frac{dx^\mu}{d\lambda} \frac{dx^\nu}{d\lambda} = 0$
  * Monitor invariant constraint preservation at each integrator step.
* **Precession of Perihelion Benchmark**:
  * Integrate Mercury-like and relativistic stellar orbits (e.g., star S2 around Sagittarius A*).
  * Compare computed periastron advance with the analytical general relativistic formula:
    $$\Delta\phi \approx \frac{6 \pi G M}{c^2 a (1 - e^2)}$$
* **Deflection of Light Benchmark**:
  * Compare photon deflection angle for grazing impact parameters with the weak-field Einstein formula:
    $$\theta \approx \frac{4 G M}{c^2 b}$$
  * Verify strong-field logarithmic divergence as $b \to b_\mathrm{crit} = \sqrt{27} \frac{G M}{c^2}$.

### Phase 4: Observational Astrophysics Benchmarks (Planned)
* **Shadow Radius of Schwarzschild Black Hole**:
  * Verify that the apparent shadow radius measured by a distant observer is:
    $$r_\mathrm{shadow} = \sqrt{27}\,\frac{G M}{c^2} \approx 5.196\,r_g \approx 2.598\,r_s$$
* **Event Horizon Telescope (EHT) Calibration**:
  * Simulate M87* ($M \approx 6.5 \times 10^9\, M_\odot$, distance $D \approx 16.8\,\text{Mpc}$) and Sagittarius A* ($M \approx 4.15 \times 10^6\, M_\odot$, distance $D \approx 8.27\,\text{kpc}$).
  * Confirm that synthetic shadow angular diameters match published EHT observational bounds ($\approx 42 \pm 3\,\mu\text{as}$ for M87* and $\approx 51.8 \pm 2.3\,\mu\text{as}$ for Sgr A*).

---

## 3. Automated Testing Protocol

1. **Continuous Integration (CI)**:
   * Run full test suite on all code changes with strict compiler/type checking (`mypy --strict`).
2. **Tolerance Standards**:
   * Exact analytical matches tested with `rel=1e-12`.
   * Floating-point unit roundtrips tested with `rel=1e-14`.
   * Numerical differential equation integration tests bounded with relative tolerances $< 10^{-6}$.
3. **No Mocks or Hardcoded Values**:
   * Test assertions evaluate independent first-principles expressions rather than mirrored module output.


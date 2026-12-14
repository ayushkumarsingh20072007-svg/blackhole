# Day 19 — Plasma Refraction & Magnetoionic Ray Tracing

## 1. Scientific Scope & Architecture Boundary

Day 19 introduces dispersive plasma propagation physics while keeping all Days 1–18 vacuum geodesic equations (`photon_trajectory.py`, `kerr_geodesics.py`) and Day 18 weakly dispersive Faraday transfer (`magnetized_plasma.py`) unmodified:

- **Implemented & Validated in Day 19**:
  1. Local static Schwarzschild inertial-frame **cold isotropic unmagnetized plasma dispersion** (`backend/physics_engine/plasma_dispersion.py`): exact distinction between conserved asymptotic Killing frequency $\omega_\infty$, locally gravitationally blueshifted frequency $\omega_{\rm local}(r)$, phase refractive index $n_{\rm ph}$, superluminal phase velocity $v_{\rm ph} \ge c$, subluminal group velocity $v_g \le c$, and plasma cutoff $\omega_{\rm local} \le \omega_p$.
  2. Curved-spacetime **Schwarzschild cold isotropic plasma Hamiltonian ray tracing** (`backend/physics_engine/plasma_ray_tracing.py`): `DOP853` adaptive integration of Hamilton's equations, analytical/semi-analytical Perlick–Tsupko–Bisnovatyi-Kogan photon-sphere and shadow-edge solver, cutoff rejection, and a documented composition schema (`RefractedRayTransferNode`, `PlasmaPolarizationCompositionSpec`) for future coupling to Day 18 Stokes transfer.
  3. Local-frame **Appleton–Hartree magnetoionic dispersion diagnostics** (`backend/physics_engine/magnetoionic_dispersion.py`): exact collisionless $O$ and $X$ characteristic modes vs $(X, Y, \theta_B)$, special limits ($B=0$, $X=0$, $\theta_B=0^\circ$ $L/R$, $\theta_B=90^\circ$ $O/X$), cutoff/cyclotron/upper-hybrid resonance detection, group-velocity walkoff diagnostics, and cold-plasma thermal screening ($\Theta_e < 0.05$).
- **Explicitly Deferred (Future Work)**:
  - Anisotropic magnetized Kerr Hamiltonian ray tracing using directional $\partial H_{O/X}/\partial \theta_B$ and $\partial H/\partial K_\mu$ derivatives along spinning Boyer–Lindquist geodesics. In Day 19, anisotropic $O/X$ refractive indices are **never** substituted as isotropic scalars into the ray Hamiltonian.
  - Coupled multi-mode Faraday polarization transfer integrated directly along refracted rays.

---

## 2. Cold Isotropic Plasma Dispersion & Unit Mapping

In Schwarzschild exterior spacetime using metric signature $(-,+,+,+)$, gravitational radius $r_g = G M / c^2$, dimensionless radius $x = r / r_g$, Schwarzschild radius $x_s = r_s / r_g = 2$, and $f(x) = 1 - 2/x$:

### Local Frequency vs Conserved Frequency
For a stationary ray with conserved asymptotic frequency $\nu_\infty = \omega_\infty / (2\pi)$, the frequency measured by a static local orthonormal observer at $x > 2$ is gravitationally blueshifted:

$$
\omega_{\rm local}(x) = \frac{\omega_\infty}{\sqrt{1 - 2/x}}
$$

The local electron plasma angular frequency in SI units is:

$$
\omega_p(r) = \sqrt{\frac{n_e(r) e^2}{\epsilon_0 m_e}}, \qquad \nu_p(r) = \frac{\omega_p(r)}{2\pi}
$$

### Phase vs Group Velocity and Cutoff
Where local dispersion parameter $X_{\rm local}(x) = (\omega_p(x)/\omega_{\rm local}(x))^2 = f(x) \Omega_p^2(x) < 1$ (with $\Omega_p^2(x) \equiv (\omega_p(x)/\omega_\infty)^2$):

$$
n_{\rm ph}(x) = \sqrt{1 - X_{\rm local}(x)}, \qquad
v_{\rm ph}(x) = \frac{c}{n_{\rm ph}(x)} \ge c, \qquad
v_g(x) = c \, n_{\rm ph}(x) \le c, \qquad
v_{\rm ph} v_g = c^2
$$

If $X_{\rm local} \ge 1$ ($\nu_{\rm local} \le \nu_p$), electromagnetic waves are evanescent (below plasma cutoff), $n_{\rm ph}$ is undefined as a propagating real index, $v_g = 0$, and ray launch is rejected (`ValueError` / HTTP 400).

---

## 3. Curved-Spacetime Schwarzschild Hamiltonian Ray Tracing

Starting from the covariant cold isotropic plasma Hamiltonian invariant:

$$
\mathcal{H} = \frac{1}{2}\left( g^{\mu\nu} K_\mu K_\nu + \frac{\omega_p^2(r)}{c^2} \right) = 0
$$

Dividing by $k_\infty^2 = (\omega_\infty / c)^2$ yields dimensionless canonical momenta $p_\mu = K_\mu / k_\infty$ with conserved constants $p_0 = -1$ and $p_\phi = \ell = b / r_g$ in the equatorial plane ($\theta = \pi/2, p_\theta = 0$):

$$
H(x, p_x; \ell) = \frac{1}{2}\left[ -\frac{1}{f(x)} + f(x) p_x^2 + \frac{\ell^2}{x^2} + \Omega_p^2(x) \right] = 0
$$

Hamilton's equations with respect to dimensionless affine parameter $\sigma$:

$$
\frac{dx}{d\sigma} = f(x) p_x, \qquad
\frac{dp_x}{d\sigma} = -\frac{1}{x^2 f(x)^2} - \frac{p_x^2}{x^2} + \frac{\ell^2}{x^3} - \frac{1}{2}\frac{d\Omega_p^2}{dx}, \qquad
\frac{d\phi}{d\sigma} = \frac{\ell}{x^2}
$$

- **Vacuum limit** ($\Omega_p \equiv 0$): $H = 0$ reproduces exact Day 6 Schwarzschild null geodesics ($d^2u/d\phi^2 + u = \frac{3}{2} r_s u^2$).
- **Photon-sphere equation** (Perlick, Tsupko & Bisnovatyi-Kogan 2015): enforcing $p_x = 0$, $H = 0$ gives $\ell^2 = h^2(x) \equiv \frac{x^3}{x - 2} - x^2\Omega_p^2(x)$, and enforcing $\partial H/\partial x = 0$ (equivalently $dh^2/dx = 0$) gives:

$$
\frac{dh^2}{dx} = \frac{2 x^2 (x - 3)}{(x - 2)^2} - \left[2 x \Omega_p^2(x) + x^2 \frac{d\Omega_p^2}{dx}\right] = 0
$$

Multiplying by $\frac{(x-2)^2}{x}$ yields the equivalent polynomial-cleared condition:

$$
2 x (x - 3) - (x - 2)^2 \left[2\Omega_p^2(x) + x\frac{d\Omega_p^2}{dx}\right] = 0
$$

For uniform plasma ($\Omega_p^2 = \beta_p = \text{const}$), this reduces exactly to $x(x-3)/(x-2)^2 = \beta_p$, increasing $x_{\rm ph} > 3$ while decreasing critical shadow impact parameter $b_{\rm crit} < 3\sqrt{3} r_g$. For an untapered $n_e \propto x^{-2}$ power-law halo, $2 x \Omega_p^2 + x^2 (\Omega_p^2)' \equiv 0$ identically, leaving $x_{\rm ph} = 3 r_g$ while still reducing $b_{\rm crit}$.

---

## 4. Local-Frame Appleton–Hartree Magnetoionic Dispersion

For a wave of local frequency $\nu_{\rm local}$ propagating at angle $\theta_B$ to magnetic field $\mathbf{B}$ in a collisionless magnetized electron plasma with $X = (\nu_p/\nu_{\rm local})^2$, $Y = \nu_B / \nu_{\rm local}$, $Y_L = Y\cos\theta_B$, and $Y_T = Y\sin\theta_B$:

$$
n_{\pm}^2 = 1 - \frac{X(1 - X)}{(1 - X) - \frac{1}{2}Y_T^2 \pm \sqrt{\frac{1}{4}Y_T^4 + (1 - X)^2 Y_L^2}}
$$

- **Branch identification & degeneracies**:
  - At $B = 0$ ($Y = 0$) or vacuum ($X = 0$), both branches coincide (`Isotropic Degenerate` / `Vacuum Degenerate`, $n_+^2 = n_-^2 = 1 - X$).
  - At $\theta_B = 90^\circ$ ($Y_L = 0$), $+1$ is strictly the linear $O$-mode ($n_O^2 = 1 - X$) and $-1$ is the hybrid $X$-mode ($n_X^2 = 1 - X(1-X)/(1 - X - Y^2)$).
  - At $\theta_B = 0^\circ$ ($Y_T = 0$), the eigenmodes are purely circular $L/R$ modes ($n_{L/R}^2 = 1 - X/(1 \pm Y)$); note that across the overdense boundary $X = 1$, the algebraic $\pm$ square-root branches interchange $L$ and $R$ correspondence because $\sqrt{(1-X)^2 Y^2} = |1-X| Y$.
  - At $X = 1$ with oblique/perpendicular propagation ($Y_T \ne 0$), $n_+^2 = 0$ (cutoff) and $n_-^2 = 1$ identically.
  - Signed $\mathbf{B} \to -\mathbf{B}$ leaves $n_\pm^2$ strictly invariant while reversing $Y_L = \operatorname{sign}(B) Y\cos\theta_B$ and wave handedness relative to $+\hat{\mathbf{k}}$.
- **Analytical group-ray walkoff**: Group velocity $\mathbf{v}_g = \nabla_{\mathbf{k}}\omega$ diverges from $\hat{\mathbf{k}}$ by $\tan\alpha_{\rm walkoff} = -(1/n)\,\partial n/\partial\theta_B = -(1/(2n^2))\,\partial(n^2)/\partial\theta_B$, evaluated analytically from the Appleton–Hartree equation (identically zero at $\theta_B \in \{0^\circ, 90^\circ, 180^\circ\}$). Cold-plasma validity requires $\Theta_e = k_B T_e / (m_e c^2) < 0.05$.

---

## 5. Measured Numerical & Analytical Benchmarks

Every value below was directly produced by executing the Day 19 physics engine (`M = 10 M_sun`, `n_e0 = 8e9 cm^-3`, `r_ref = 4 r_g`, `k = 2`, `outer_taper = 45 r_g`, `b = 3.5 r_s`, `R_0 = 25 r_s`):

| Test / Regime | Analytical / Reference Result | Numerical Solver Result | Residual / Error |
|---|---|---|---|
| **Uniform Perlick Photon Sphere** ($\beta_p = 0.69387755$) | $x_{\rm ph} = 3.400000\,r_g$, $b_{\rm crit} = 4.478064\,r_g$ | $x_{\rm ph} = 3.400000\,r_g$, $b_{\rm crit} = 4.478064\,r_g$ | Rel. diff $< 10^{-14}$ |
| **Power-Law Halo @ 1.1 GHz** | Dispersive repulsion lowers $\Delta\phi$ | $r_{\min} = 6.255913\,r_g$, $\Delta\phi = 0.635729\text{ rad}$, $b_{\rm crit} = 4.297905\,r_g$ | $\max\|2H\| = 2.74 \times 10^{-10}$ |
| **Power-Law Halo @ 1.8 GHz** | Intermediate dispersion | $r_{\min} = 5.863997\,r_g$, $\Delta\phi = 0.922135\text{ rad}$, $b_{\rm crit} = 4.880077\,r_g$ | $\max\|2H\| = 1.71 \times 10^{-10}$ |
| **Power-Law Halo @ 5.0 GHz** | Approaches vacuum | $r_{\min} = 5.649880\,r_g$, $\Delta\phi = 1.099229\text{ rad}$, $b_{\rm crit} = 5.156282\,r_g$ | $\max\|2H\| = 1.71 \times 10^{-10}$ |
| **Vacuum Limit ($n_e = 0$)** | Day 6 geodesic parity | $r_{\min} = 5.617280\,r_g$, $\Delta\phi = 1.127667\text{ rad}$ | $\max\|2H\| = 6.64 \times 10^{-12}$ |
| **Appleton–Hartree ($X = 0.179148, Y = 0.279925$)** | $\theta_B = 0^\circ: n_L^2 = 0.860033, n_R^2 = 0.751210$; $\theta_B = 90^\circ: n_O^2 = 0.820852, n_X^2 = 0.801946$ | Matches exact analytical formulas | Rel. diff $< 10^{-12}$ |

### Weak-Field Asymptotic Convergence Study ($n_e \propto r^{-2}$, $500\text{ MHz}$)

The $1.182\%$ ($1.196\%$ rel. to 1PN) offset between numerical integration and $\Delta\phi_{1\rm PN} = \frac{4}{b} - \frac{\pi}{2}\Omega_p^2(b)$ at $b = 250\,r_g, R_0 = 20000\,r_g$ is **not** a finite-observer error (changing $R_0$ to $100000\,r_g$ alters $\Delta\phi$ by $< 10^{-8}$). It is the truncated **second-order post-Newtonian (2PN)** Schwarzschild term $+\frac{15\pi}{4}\frac{r_g^2}{b^2}$:

| $b / r_g$ | $R_0 / r_g$ | $\Delta\phi_{\rm num}$ [rad] | $\Delta\phi_{1\rm PN}$ [rad] | 1PN Rel. Err ($\propto 1/b$) | $\Delta\phi_{2\rm PN}$ [rad] | 2PN Rel. Err ($\propto 1/b^2$) |
|---|---|---|---|---|---|---|
| $250.0$ | $20{,}000$ | $1.61093889\times 10^{-2}$ | $1.59189556\times 10^{-2}$ | $1.182\times 10^{-2}$ | $1.61074511\times 10^{-2}$ | $1.203\times 10^{-4}$ |
| $250.0$ | $100{,}000$ | $1.61093889\times 10^{-2}$ | $1.59189556\times 10^{-2}$ | $1.182\times 10^{-2}$ | $1.61074511\times 10^{-2}$ | $1.203\times 10^{-4}$ |
| $500.0$ | $40{,}000$ | $8.02710297\times 10^{-3}$ | $7.97973889\times 10^{-3}$ | $5.901\times 10^{-3}$ | $8.02686278\times 10^{-3}$ | $2.992\times 10^{-5}$ |
| $1000.0$ | $80{,}000$ | $4.00674560\times 10^{-3}$ | $3.99493472\times 10^{-3}$ | $2.948\times 10^{-3}$ | $4.00671570\times 10^{-3}$ | $7.464\times 10^{-6}$ |
| $2000.0$ | $160{,}000$ | $2.00168266\times 10^{-3}$ | $1.99873368\times 10^{-3}$ | $1.473\times 10^{-3}$ | $2.00167892\times 10^{-3}$ | $1.866\times 10^{-6}$ |

---

## 6. Known Limitations

1. Curved-spacetime ray trajectories assume **Schwarzschild spacetime** and an **unmagnetized cold isotropic** electron plasma ($n = \sqrt{1 - X_{\rm local}}$).
2. Magnetoionic birefringence ($O/X$ splitting) and cyclotron/upper-hybrid resonances are computed strictly in the local inertial frame rather than integrated along curved spinning Kerr spacetime.
3. Collisionless absorption, thermal Landau/synchrotron damping, and finite ion-mass whistler/Alfvén terms are omitted.
4. Day 18 Faraday rotation/conversion and Day 19 refracted trajectories remain separated behind `RefractedRayTransferNode` until coupled transport is verified in future work.

---

## 7. References

- Perlick, V., Tsupko, O. Y., & Bisnovatyi-Kogan, G. S. (2015). *Influence of a plasma on the shadow of a spherically symmetric black hole*. Physical Review D, 92(10), 104031.
- Bisnovatyi-Kogan, G. S., & Tsupko, O. Y. (2010). *Gravitational lensing in a non-uniform plasma*. MNRAS, 404(4), 1790–1800.
- Stix, T. H. (1992). *Waves in Plasmas*. American Institute of Physics.

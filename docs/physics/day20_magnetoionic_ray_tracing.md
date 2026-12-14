# Day 20 — Full Magnetoionic Ray Tracing in Schwarzschild Spacetime

## 1. Scientific Scope & Architecture

Day 20 extends Day 19's isotropic plasma Hamiltonian ray tracer and local Appleton–Hartree diagnostics into a **6D anisotropic cold collisionless magnetoionic ($O$-mode / $X$-mode) Hamiltonian ray tracer in Schwarzschild spacetime** ([magnetoionic_ray_tracing.py](file:///d:/event%20horizon/backend/physics_engine/magnetoionic_ray_tracing.py)).

All Days 1–18 physics modules, vacuum geodesics, Day 18 Faraday/Stokes equations, and Day 19 `plasma_ray_tracing.py` / `magnetoionic_dispersion.py` remain completely unmodified.

**Strict Model Boundary**:
- **Schwarzschild spacetime only** ($a_* = 0$; rotating Kerr magnetoionic ray tracing is not implemented or claimed).
- Cold, collisionless electron plasma with stationary heavy ions and zero absorption/collisional damping.
- Non-propagating cutoffs and resonances halt integration cleanly so no ray enters evanescent zones.

---

## 2. Static Orthonormal Frame & Covariant Dispersion Hamiltonian

In Schwarzschild exterior coordinates $x^\mu = (ct/r_g, x, \theta, \phi)$ with $r_g = G M / c^2$, $x = r/r_g$, $x_s = 2$, $f(x) = 1 - 2/x$, and metric signature $(-, +, +, +)$:

The static orthonormal tetrad is:
$$e_{(0)}^\mu = \frac{1}{\sqrt{f(x)}}\delta^\mu_0, \qquad e_{(1)}^\mu = \sqrt{f(x)}\delta^\mu_x, \qquad e_{(2)}^\mu = \frac{1}{x}\delta^\mu_\theta, \qquad e_{(3)}^\mu = \frac{1}{x\sin\theta}\delta^\mu_\phi$$

For a stationary wave with conserved dimensionless Killing frequency $p_0 = -1$ ($\omega_\infty = 2\pi\nu_\infty$) and spatial canonical momenta $\mathbf{p} = (p_x, p_\theta, p_\phi)$:
1. Local static-observer frequency: $\omega_{\rm local}(x) = \omega_\infty / \sqrt{f(x)}$.
2. Local dimensionless spatial wavevector:
   $$\hat{\mathbf{k}} = (\hat{k}_r, \hat{k}_\theta, \hat{k}_\phi) = \left(\sqrt{f(x)}\,p_x,\ \frac{p_\theta}{x},\ \frac{p_\phi}{x\sin\theta}\right), \qquad \hat{k}^2 = |\hat{\mathbf{k}}|^2$$
3. Dimensionless magnetoionic parameters (accounting for gravitational blueshift of $\omega_{\rm local}$):
   $$X(x) = \left(\frac{\omega_p(x)}{\omega_{\rm local}(x)}\right)^2 = f(x)\,\Omega_p^2(x), \qquad Y(q) = \frac{\omega_B(q)}{\omega_{\rm local}(x)} = \sqrt{f(x)}\,\Omega_B(q)$$
   $$\mu(q, \mathbf{p}) = \cos\theta_B = \frac{\hat{\mathbf{k}} \cdot \hat{\mathbf{b}}(q)}{|\hat{\mathbf{k}}|}$$
4. For Appleton–Hartree characteristic branch $s \in \{O (+1), X (-1)\}$, $D_s(x, k) = 0$ maps identically to the Schwarzschild ray Hamiltonian:
   $$H_s(q, \mathbf{p}) = \frac{1}{2}\left[ \hat{k}^2(q, \mathbf{p}) - \frac{n_s^2\big(X(x), Y(q), \mu(q, \mathbf{p})\big)}{f(x)} \right] = 0$$
   - **Vacuum limit** ($n_s = 1$): recovers $\frac{1}{2} g^{\mu\nu} p_\mu p_\nu = 0$.
   - **Unmagnetized limit** ($B = 0 \implies n_s^2 = 1 - f\Omega_p^2$): recovers exact Day 19 isotropic Hamiltonian $\frac{1}{2}[-1/f + \hat{k}^2 + \Omega_p^2] = 0$.

---

## 3. Magnetic-Field Prescriptions & Curved-Space Maxwell $\nabla\cdot\mathbf{B}$ Audit

With Schwarzschild spatial three-metric $\gamma_{ij} = \operatorname{diag}(1/f(x),\, x^2,\, x^2\sin^2\theta)$, $\sqrt{\gamma} = \frac{x^2\sin\theta}{\sqrt{f(x)}}$, and orthonormal components $B^x = \sqrt{f}B_{\hat{r}}, B^\theta = \frac{1}{x}B_{\hat{\theta}}, B^\phi = \frac{1}{x\sin\theta}B_{\hat{\phi}}$, the exact curved-space divergence operator is:

$$\nabla\cdot\mathbf{B} = \frac{\sqrt{f(x)}}{x^2\sin\theta}\left[\partial_x\!\left(x^2\sin\theta\,B_{\hat{r}}\right) + \partial_\theta\!\left(\frac{x\sin\theta}{\sqrt{f(x)}}B_{\hat{\theta}}\right) + \partial_\phi\!\left(\frac{x}{\sqrt{f(x)}}B_{\hat{\phi}}\right)\right]$$

Audit across every implemented prescription (noting $\hat{\mathbf{b}}$ is spatially fixed in the local orthonormal basis $(\hat{e}_r, \hat{e}_\theta, \hat{e}_\phi)$ while $|\mathbf{B}|$ varies spatially):

1. **`monopole_spiral` ($\chi_B = 0$, default $p = 2$, `azimuthal_mod_amp == 0`)**: Radial split-monopole + axisymmetric spiral scaling $(x_{\rm ref}/x)^2$ gives $\nabla\cdot\mathbf{B} \equiv 0$ **identically** in curved Schwarzschild spacetime away from $x = 0$ (as a physical split-monopole hemisphere, an equatorial current sheet separates opposite-sign hemispheres in global magnetospheres, and uniform nonzero $B_{\hat{\phi}}$ has an axial line-vortex singularity along $\theta = 0,\pi$).
2. **`monopole_spiral` with nonzero tilt ($\chi_B \neq 0$) or `azimuthal_mod_amp != 0`**: Off the equatorial plane $\nabla\cdot\mathbf{B} = \frac{\cot\theta}{x}B_{\hat{\theta}} \neq 0$ (and $\propto \partial_\phi B_{\hat{\phi}}$ if non-axisymmetric); intentionally phenomenological for 3D off-equatorial and symmetry-breaking validation.
3. **`vertical_dipole`**: Equatorial-plane restriction $B_{\hat{\theta}} = \pm B_0(x_{\rm ref}/x)^3$: $\nabla\cdot\mathbf{B} = 0$ holds strictly on $\theta = \pi/2$ ($\cot(\pi/2) = 0$) where symmetric equatorial rays remain confined, while omitting the off-equatorial $B_{\hat{r}}\propto\cos\theta$ dipolar return component leaves $\nabla\cdot\mathbf{B} \neq 0$ for $\theta \neq \pi/2$.
4. **`constant_local`**: Intentionally non-divergence-free uniform-$|B|$ diagnostic toy field ($\nabla\cdot\mathbf{B} = \frac{2\sqrt{f}}{x}B_{\hat{r}} + \frac{\cot\theta}{x}B_{\hat{\theta}} \neq 0$).

---

## 4. Phase vs Group Velocity, Walkoff & Branch Continuity

From Hamilton's equations $\dot{q}^i = \partial H_s/\partial p_i$, $\dot{p}_i = -\partial H_s/\partial q^i$:

- **Spatial Ray Velocity $\mathbf{v}_g = d\mathbf{x}_{\rm loc}/dt_{\rm loc}$**:
  $$\frac{\mathbf{v}_g}{c} = \frac{1}{n_{g,s}}\left(\hat{\kappa} - \frac{1}{n_s}\frac{\partial n_s}{\partial\theta_B}\hat{\boldsymbol{\theta}}_B\right), \qquad n_{g,s} = n_s + \omega_{\rm loc}\frac{\partial n_s}{\partial \omega_{\rm loc}} = \frac{n_s^2 - X\frac{\partial(n_s^2)}{\partial X} - \frac{1}{2}Y\frac{\partial(n_s^2)}{\partial Y}}{n_s}$$
- **Walkoff Angle**: Group velocity diverges from wavevector direction $\hat{\kappa} = \hat{\mathbf{k}}/|\hat{\mathbf{k}}|$ by $\tan\alpha_{\rm walkoff} = -\frac{1}{2 n_s^2}\frac{\partial(n_s^2)}{\partial\theta_B}$, evaluated analytically with zero finite-difference noise and exact $\sin\theta_B$-singularity-free $\mu$-derivatives ($\partial n_s^2/\partial \mu$).
- **Root Selection, Branch Continuity & Halting**:
  - Initial radial momentum $p_{x0}$ (`inward=True` or `False`) is solved from $H_s(x_0, \pi/2, 0, p_{x0}, 0, \ell) = 0$ via `brentq`, filtered strictly by the physical **Hamiltonian group velocity** $\operatorname{sign}(dx/d\lambda)$ (`< 0` inward, `> 0` outward), and resolved across multiple anisotropic roots by choosing the minimal-$|p_x|$ regular sheet continuously connected to $B \to 0$. Turning-point `brentq` refinement locates $dx/d\lambda = 0$ (never confusing wavevector sign with ray direction).
  - Across $X = 1$ at strictly parallel propagation ($\sin^2\theta_B \le 10^{-14}$), the algebraic $\pm$ branch swaps to preserve continuous circular $L$-mode vs $R$-mode identity. At exact degeneracies ($B=0$ or $X=0$) or mode conversion ($X=1, \theta_B=0$), linear $O/X$ identity is undefined and labeled explicitly as degenerate or circular.
  - Terminal SciPy `DOP853` events (`rtol=1e-11, atol=1e-13`) monitor the signed Appleton–Hartree denominator $D_s$ smoothly through zero for `MODE_RESONANCE_HIT` (preventing pole-skipping into false cutoffs), halt cleanly at `MODE_CUTOFF_REACHED` ($n_s^2 \to 10^{-6}$ while $|D_s| > 10^{-3}$) or horizon $x_s(1 + \text{buffer})$, and reject non-propagating states.

---

## 5. Measured Validation, Derivative & Symmetry Audit Results

All values below were measured directly from `simulate_schwarzschild_magnetoionic_ray` (`M = 10 M_sun`, `b = 3.4 r_s`, `R_0 = 25 r_s`, `60 MHz`, `POWER_LAW_HALO` with `n_e0 = 1.5e7 cm^-3`, `r_ref = 4 r_g`, `k = 2`, `outer_taper = 45 r_g`, `monopole_spiral` pitch `45 deg`):

| Configuration | O-mode Deflection / $r_{\min}$ / Walkoff | X-mode Deflection / $r_{\min}$ / Walkoff | Reference / Split |
|---|---|---|---|
| **Vacuum ($B=0, n_e=0$)** | $\Delta\phi = 1.206267515\text{ rad}$, $\max\|2H\| = 1.181\times 10^{-11}$ | Same (vacuum parity) | Day 6 $\Delta\phi = 1.206267515\text{ rad}$ |
| **Unmagnetized ($B=0, 60\text{ MHz}$)** | $\Delta\phi = 0.839554338\text{ rad}$, $r_{\min} = 5.820595\,r_g$ | Same ($B=0$ degenerate) | Day 19 $\Delta\phi = 0.839554338\text{ rad}$ |
| **$B_0 = +0.01\text{ G}$ (Weak-field)** | $0.83960622\text{ rad}$, $r_{\min} = 5.82054\,r_g$, $0.0005^\circ$ | $0.83950243\text{ rad}$, $r_{\min} = 5.82065\,r_g$, $0.0005^\circ$ | Split $= +1.038\times 10^{-4}\text{ rad}$ |
| **$B_0 = +2.00\text{ G}$** | $0.84948414\text{ rad}$, $r_{\min} = 5.81058\,r_g$, $0.0901^\circ$ | $0.82868902\text{ rad}$, $r_{\min} = 5.83133\,r_g$, $0.0929^\circ$ | Split $= +2.080\times 10^{-2}\text{ rad}$ |
| **$B_0 = +8.00\text{ G}$** | $0.87458806\text{ rad}$, $r_{\min} = 5.78427\,r_g$, $0.3450^\circ$ | $0.78938300\text{ rad}$, $r_{\min} = 5.86852\,r_g$, $0.3894^\circ$ | Split $= +8.521\times 10^{-2}\text{ rad}$ ($4.88^\circ$) |
| **$B_0 = -8.00\text{ G}$ (Reversed)** | $0.87458806\text{ rad}$, $r_{\min} = 5.78427\,r_g$, $0.3450^\circ$ | $0.78938300\text{ rad}$, $r_{\min} = 5.86852\,r_g$, $0.3894^\circ$ | $n^2$ invariant; LCP/RCP flipped |

**Final Audit — 6D Derivatives, 3D Tetrad Group Velocity & Symmetry Conservation**:
- **Generic off-equatorial 6D derivative check** (`O` and `X` across 3 tilted 3D states): max $|\text{RHS} - \text{FD}| = 2.120\times 10^{-9}$, max rel. error $= 1.142\times 10^{-7}$ (non-axisymmetric $\epsilon_\phi=0.25$: $4.647\times 10^{-10}$).
- **Full 3D tetrad $\mathbf{v}_g$ vs independent $\nabla_{\mathbf{k}}\omega$** at $\theta = 1.12\text{ rad}$:
  - $O$-mode: $|\mathbf{v}_g|/c = 0.912782$, Euclidean vector difference $= 9.709\times 10^{-11}$.
  - $X$-mode: $|\mathbf{v}_g|/c = 0.882123$, Euclidean vector difference $= 6.981\times 10^{-11}$.
- **Conservation vs Symmetry Breaking** (`X`-mode, `60 MHz`):
  - Axisymmetric (`azimuthal_mod_amp=0.0`): $\max|\Delta p_\phi| = 0.00\times 10^0$, Killing $\max|\Delta\nu_\infty|/\nu_\infty = 1.242\times 10^{-16}$, $\max|2H| = 8.377\times 10^{-10}$.
  - Non-axisymmetric (`azimuthal_mod_amp=0.25`): $\max|\Delta p_\phi| = 2.464\times 10^{-2}$ (exact symmetry breaking) while $\max|2H| = 9.595\times 10^{-10}$.
- **Tolerance Convergence (`X-mode, B_0 = +8.0 G`)**:

| Solver Tolerance (`rtol`, `atol`) | $\max\|2 H_s\|$ | $\Delta\phi$ [rad] | RHS Evaluations (`nfev`) |
|---|---|---|---|
| $(10^{-6}, 10^{-8})$ | $1.504\times 10^{-5}$ | $0.7893778288$ | $563$ |
| $(10^{-9}, 10^{-11})$ | $2.005\times 10^{-7}$ | $0.7893829355$ | $1301$ |
| $(10^{-12}, 10^{-14})$ | $1.521\times 10^{-11}$ | $0.7893829953$ | $2456$ |

---

## 6. Known Scientific Limitations

1. Assumes **Schwarzschild geometry** ($a_* = 0$); frame-dragging and Kerr Boyer–Lindquist metric coupling are omitted.
2. Uses the **cold collisionless electron-plasma** Appleton–Hartree tensor ($\Theta_e \ge 0.05$ triggers thermal screening warnings) without ion dynamics, Landau/synchrotron damping, or free-free absorption.
3. Tilted ($\chi_B \neq 0$) and non-axisymmetric ($\epsilon_\phi \neq 0$) magnetic prescriptions, as well as the equatorial vertical dipole off the equatorial plane, do not globally satisfy $\nabla\cdot\mathbf{B} = 0$ and serve as phenomenological test configurations; in all three prescriptions, $\hat{\mathbf{b}}$ is spatially uniform in the static orthonormal basis ($\partial\hat{b}_a/\partial q^i = 0$).
4. Mode-coupling / Faraday polarization rotation along curved magnetoionic trajectories requires WKB coupled transport along $(O, X)$ eigenmodes and is deferred beyond Day 20.

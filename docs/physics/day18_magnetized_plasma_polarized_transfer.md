# Day 18 — Magnetized Plasma, Faraday Rotation & Faraday Conversion

**Project**: Event Horizon (`D:\event horizon`)  
**Module**: [`backend/physics_engine/magnetized_plasma.py`](file:///d:/event%20horizon/backend/physics_engine/magnetized_plasma.py)  
**API Endpoints**: `/api/plasma/ray`, `/api/plasma/render`, `/api/plasma/jobs`  
**Frontend Route**: `/magnetized-plasma`

---

## 1. Physical Scope: Weakly Dispersive Geometric Optics

Photon rays follow the validated Day 12–17 **vacuum Kerr null geodesics** ($k^\mu = dx^\mu/d\lambda_{\rm aff}$) without refractive ray bending. Magnetized plasma modifies the transported polarization Stokes state $\mathbf{S} = (I, Q, U, V)^T$ along those trajectories.

- **Dimensionless Dispersion Ratios & Approximate Screening Diagnostics**:
  Define the magnetoionic plasma and cyclotron frequency ratios:
  $$X \equiv \left(\frac{\nu_p}{\nu_{\rm local}}\right)^2, \qquad Y \equiv \frac{\nu_B}{\nu_{\rm local}}$$
  Three explicit screening diagnostics are tracked:
  1. **Approximate Geodesic Refraction Screening (`geodesic_refraction_negligible` & `refractive_index_error`)**: Estimates an approximate cold screening indicator $\delta n_{\rm est} \approx \frac{X}{2(1 - \min(0.9999, Y))}$ (set to $1.0$ if $X \ge 1$ or $Y \ge 1$) and screens $\delta n_{\rm est} < 10^{-2}$. **Important**: `refractive_index_error` is an **approximate screening estimate**, NOT a rigorous angle-independent upper bound for all magnetoionic modes; the full Appleton–Hartree refractive index $n_{O,X}(\theta_B)$ depends explicitly on propagation direction $\theta_B$ relative to $\vec{B}$ and wave polarization mode, so `geodesic_refraction_negligible` is a screening diagnostic rather than a mathematical proof that refraction is universally negligible.
  2. **Strict $<1\%$ Faraday Dispersive-Error Margin (`heuristic_frequency_margin_ok`)**: Notice $Y < 0.1$ allows $(1 - Y^2)^{-1} - 1 \approx 1.0101\% \ge 1\%$. To keep the cold Faraday dispersion factor strictly below $1\%$, we enforce:
     $$X < 0.01 \qquad \text{and} \qquad Y < \sqrt{1 - \frac{1}{1.01}} \approx 0.0995037$$
     (satisfied conveniently whenever $\nu_{\rm local} > 10.05\,\max(\nu_p, \nu_B)$). This remains a heuristic screening margin, not a dispersive ray solver bound.
  3. **Heuristic High-Frequency Thermal Screening (`heuristic_thermal_hf_screening_ok`)**: Checks $\nu_{\rm local} > 3 \nu_c$, where $\nu_c = \frac{3}{2}\max(1, \Theta_e^2)\nu_B$. This is a **practical heuristic screening threshold** and does **not** independently establish asymptotic accuracy across all optical depths or propagation angles.
- **Non-Goals / Explicit Boundary**: This module does **not** solve dispersive magnetized ray trajectories (eikonal plasma refraction), magnetized thermal synchrotron self-absorption/dichroism ($\alpha_I, \alpha_Q, \alpha_V$), turbulent 3D GRMHD plasma accretion, or full observational VLBI reconstruction.

---

## 2. Stokes Transfer Equations & Sign Conventions

In the forward photon propagation direction ($ds > 0$ from disk crossing toward the observer), relative to the gauge-projected plasma rest-frame orthonormal basis $(\tilde{E}_\alpha^\mu, \tilde{E}_\beta^\mu)$ where the transverse magnetic field lies at screen position angle $\psi_B = \operatorname{atan2}(B_\beta, B_\alpha)$:

$$\frac{d}{ds} \begin{pmatrix} I \\ Q \\ U \\ V \end{pmatrix} = \begin{pmatrix} 0 & 0 & 0 & 0 \\ 0 & 0 & -\rho_V & +\rho_U^{\rm scr} \\ 0 & +\rho_V & 0 & -\rho_Q^{\rm scr} \\ 0 & -\rho_U^{\rm scr} & +\rho_Q^{\rm scr} & 0 \end{pmatrix} \begin{pmatrix} I \\ Q \\ U \\ V \end{pmatrix}$$

with $\rho_Q^{\rm scr} = \rho_Q \cos(2\psi_B)$ and $\rho_U^{\rm scr} = \rho_Q \sin(2\psi_B)$.

- **IAU Faraday Rotation Sign**: When $\vec{B} \cdot \hat{n}_{\rm fwd} > 0$ (magnetic field pointing *toward* the observer), $B_\parallel > 0 \implies \rho_V > 0$, increasing EVPA $\chi = \frac{1}{2}\operatorname{atan2}(U, Q)$ counter-clockwise ($\Delta\chi_{\rm FR} = +\frac{1}{2}\int \rho_V\, ds = \mathrm{RM}\,\lambda^2$). Reversing $\vec{B} \to -\vec{B}$ flips $\rho_V \to -\rho_V$ while keeping $\rho_Q \propto B_\perp^2$ and screen $(\cos 2\psi_B, \sin 2\psi_B)$ even.
- **Conservation Invariant**: The generator $\mathbf{A} \in \mathfrak{so}(3)$ is skew-symmetric, strictly conserving $Q^2 + U^2 + V^2$ and enforcing $Q^2 + U^2 + V^2 \le I^2$. In pure Faraday rotation ($\rho_Q = 0$), linear polarization $P_L = \sqrt{Q^2+U^2}/I$ is strictly invariant.

---

## 3. Local ZAMO Plasma Rest Frame & Frequency Transformation

At every trajectory point $(r, \theta)$ outside the event horizon $r_+$, the local plasma rest frame is tied to Kerr's **Locally Non-Rotating Frame (ZAMO)** $\{u_{\rm ZAMO}^\mu, e_{(r)}^\mu, e_{(\rm up)}^\mu, e_{(\phi)}^\mu\}$ ($\alpha_{\rm ZAMO} = \sqrt{\Sigma\Delta/\mathcal{A}}$, $\omega_{\rm FD} = 2 a_* r / \mathcal{A}$), remaining unit-timelike everywhere outside $r_+$, including inside the ergosphere.

1. **No Double Counting of Gravity**: Day 17's parallel-transported basis $(E_\alpha^\mu, E_\beta^\mu)$ already accounts for gravitational parallel transport (frame dragging & spacetime curvature) and is gauge-projected orthogonally to $u_{\rm ZAMO}$ and $k^\mu$:
   $$\tilde{E}_\alpha^\mu = E_\alpha^\mu - \frac{E_\alpha \cdot u_{\rm ZAMO}}{k \cdot u_{\rm ZAMO}} k^\mu$$
2. **Frequency & Proper Path Length**: Without double-counting gravitational redshift, local frequency and rest-frame physical path length over Mino interval $d\gamma$ are:
   $$\nu_{\rm local} = \nu_{\rm obs} \frac{-k_\mu u_{\rm ZAMO}^\mu}{-k_\mu u_{\rm obs}^\mu}, \qquad ds_{\rm plasma} = (-k_\mu u_{\rm ZAMO}^\mu)\, r_g\, \Sigma\, d\gamma$$
   **Derivation of Proper Path Length**: With $k_{\rm aff}^\mu = \tilde{k}^\mu / \Sigma = dx^\mu/d\lambda_{\rm aff, rg}$ (normalized in dimensionless Boyer–Lindquist units with $r_g = 1$), the physical 4-displacement over $d\gamma$ is $dx_{\rm phys}^\mu = r_g\, k_{\rm aff}^\mu\, \Sigma\, d\gamma$. Projecting orthogonally onto the ZAMO rest-frame spatial hypersurface ($h^\mu{}_\nu = \delta^\mu{}_\nu + u_{\rm ZAMO}^\mu u_{{\rm ZAMO},\nu}$, $k\cdot k = 0$, $u\cdot u = -1$) yields $ds_{\rm plasma} = |h^\mu{}_\nu dx_{\rm phys}^\nu| = (-k_{\rm aff}\cdot u_{\rm ZAMO})\, r_g\, \Sigma\, d\gamma$ in meters, matching the exact Schwarzschild proper radial ruler integral $\int dr / \sqrt{1-2r_g/r}$ without duplicating gravitational redshift.

---

## 4. Analytical Toy Plasma & Faraday Coefficients (SI Units)

### 4.1 Spatial & Magnetic Toy Models
- `power_law_torus`: $n_e(r,\theta) = n_{e0} (r/r_{\rm ref})^{-\alpha_n} \exp(-z^2 / 2H^2)$ with $C^1$ Hermite outer taper to $r_{\rm max}$, $T_e(r) = T_{e0} (r/r_{\rm ref})^{-\alpha_T}$, $B(r) = B_0 (r/r_{\rm ref})^{-\alpha_B}$.
- `uniform_shell`: Analytical constant-density, constant-$B$ shell inside $[r_{\rm min}, r_{\rm max}]$ for direct closed-form verification.
- Magnetic topologies in the ZAMO tetrad: `helical` ($\cos\alpha_h e_\phi + \sin\alpha_h e_{\rm up}$), `toroidal`, `radial`, `vertical`, `line_of_sight`.

### 4.2 Cold vs. Thermal Relativistic Faraday Coefficients
In cold plasma:
$$\rho_V^{\rm cold} = \frac{e^3}{4\pi^2 \varepsilon_0 m_e^2 c}\, \frac{n_e B_\parallel}{\nu_{\rm local}^2} \propto \lambda^2, \qquad \rho_Q^{\rm cold} = \frac{e^4}{16\pi^3 \varepsilon_0 m_e^3 c}\, \frac{n_e B_\perp^2}{\nu_{\rm local}^3} \propto \lambda^3$$
In thermal relativistic mode ($\Theta_e = k_B T_e / (m_e c^2)$, high-frequency asymptotic prescriptions following Shcherbakov 2008 / Dexter 2016):
$$\rho_V^{\rm th} \approx \rho_V^{\rm cold}\, \frac{K_0(1/\Theta_e)}{K_2(1/\Theta_e)}, \qquad \rho_Q^{\rm th} \approx \rho_Q^{\rm cold}\, \left[\frac{K_1(1/\Theta_e)}{K_2(1/\Theta_e)} + 6\Theta_e\right]$$
These expressions are **high-frequency asymptotic approximations** ($\nu_{\rm local} \gg \nu_c = \frac{3}{2}\Theta_e^2 \nu_B$), NOT full finite-frequency kinetic plasma susceptibilities (near $\nu \sim \nu_c$, cyclotron resonances induce oscillatory sign reversals in $\rho_Q$ not captured here). Both reduce identically to $\rho_V^{\rm cold}, \rho_Q^{\rm cold}$ as $\Theta_e \to 0$.

---

## 5. Numerical Integration & Validation Summary

- **Unitary Operator Splitting & Noncommuting Ordering**: Along each DOP853 segment partitioned into adaptive/configurable substeps, forward propagation uses the exact Rodrigues exponential $\mathbf{M}_j = \exp(\mathbf{A}_j \Delta s_j) \in \mathrm{SO}(3)$ composed backward from observer to emitter via right-multiplication $\mathbf{M}_{\rm cum} \leftarrow \mathbf{M}_{\rm cum} \mathbf{M}_j = \mathbf{M}_1 \mathbf{M}_2 \cdots \mathbf{M}_k$. Reversing propagation ($\Delta s \to -\Delta s$) recovers initial $(I, Q, U, V)$ to $< 10^{-12}$, and curved helical trajectories cross-check against independent forward `DOP853` Stokes integration to $< 10^{-5}$.
- **Verified Benchmarks** (`backend/tests/test_magnetized_plasma.py`, 15 tests; `frontend/tests/plasma.test.ts`, 3 tests):
  1. Zero electron density ($n_e = 0$) and zero magnetic field ($B = 0$) reproduce Day 17 vacuum Stokes to $< 10^{-12}$.
  2. Analytical RM slab benchmark matches $\Delta\chi = \mathrm{RM}\,\lambda^2$ and $\lambda^2$/$\lambda^3$ scalings to $10^{-12}$.
  3. Noncommuting multi-segment transfer order ($\mathbf{M}_{\rm obs}\mathbf{M}_{\rm emit} \ne \mathbf{M}_{\rm emit}\mathbf{M}_{\rm obs}$) and curved helical Kerr trajectories match an independent forward `DOP853` ODE solution to $< 10^{-5}$.
  4. Schwarzschild radial ruler integration matches closed-form $\int dr/\sqrt{1-2/r}$ to $< 10^{-6}$ and exact ZAMO gravitational blueshift $\sqrt{(1-2/r_0)/(1-2/r)}$ to $< 10^{-11}$.
  5. Substep refinement (`1 -> 4 -> 16 -> 32`) converges monotonically below $10^{-5}$, while $25\,r_g \le r_{\rm obs} \le 100\,r_g$ and near-horizon `transport_valid` safeguards remain strictly enforced.

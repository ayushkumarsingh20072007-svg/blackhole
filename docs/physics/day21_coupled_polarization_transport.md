# Day 21 — Coupled Polarization Transport Along Refracted Magnetoionic Rays

**Module:** `backend/physics_engine/coupled_polarization.py`  
**API:** `/api/coupled-polarization/{dispersion,ray,sweep}`  
**Frontend:** `/coupled-polarization`

## 1. Scientific Objective & Scope

Day 21 implements coupled Stokes $(I, Q, U, V)$ radiative polarization transport along refracted Schwarzschild magnetoionic ray trajectories computed by Day 20's anisotropic Appleton–Hartree Hamiltonian solver ($a_* = 0$). It separates geometric curved-ray polarization-basis parallel transport from physical magnetized-plasma birefringent mode coupling (Faraday rotation $\rho_V$ and Faraday conversion $\rho_Q$) and provides quantitative diagnostics comparing exact cold Appleton–Hartree dispersion against Day 18's weak-dispersion limit and tracking the adiabatic WKB coupling parameter $\Gamma_{\rm ad}$.

## 2. Eikonal Integration Parameter Along Refracted Rays

In static Schwarzschild coordinates $(x = r/r_g, \theta, \phi)$ with lapse $f(x) = 1 - 2/x$ and Day 20 canonical Hamiltonian

$$H_s = \frac{1}{2}\left[|\mathbf{p}_{\rm loc}|^2 - \frac{n_s^2(X, Y, \mu)}{f(x)}\right] = 0,$$

the normalized wavevector direction is $\hat{\kappa} = \mathbf{p}_{\rm loc}/|\mathbf{p}_{\rm loc}|$, whereas the group ray velocity $\mathbf{u}_{\rm ray} = d\mathbf{x}_{\rm loc}/(r_g\,d\lambda)$ exhibits magnetic walkoff $\alpha_{\rm walkoff} \ne 0$ when $\partial n_s^2/\partial \mu \ne 0$. Because $\partial\mu/\partial\mathbf{p}_{\rm loc} = (\hat{\mathbf{b}} - \mu\hat{\kappa})/|\mathbf{p}_{\rm loc}| \perp \hat{\kappa}$, the projection satisfies $\mathbf{u}_{\rm ray}\cdot\hat{\kappa} = |\mathbf{p}_{\rm loc}| = n_s / \sqrt{f(x)}$ identically. Therefore, the differential eikonal phase path element along $\hat{\kappa}$ is

$$ds_\kappa = r_g (\mathbf{u}_{\rm ray}\cdot\hat{\kappa})\,d\lambda = r_g \frac{n_s}{\sqrt{f(x)}}\,d\lambda = \cos\alpha_{\rm walkoff}\,ds_{\rm ray},$$

while group arc length is $ds_{\rm ray} = r_g \|\mathbf{u}_{\rm ray}\|\,d\lambda$. In the vacuum / weak-dispersion limit ($n_s \to 1$, $\alpha_{\rm walkoff} \to 0$), both recover Day 18's ZAMO proper length $ds_{\rm plasma} = (-k_\mu u^\mu_{\rm obs}) r_g d\lambda_{\rm aff}$ ($E = 1$).

## 3. Curved-Space Fermi–Walker Transverse Basis Transport

In the static Schwarzschild spatial three-metric $ds_3^2 = r_g^2\left(\frac{dx^2}{f} + x^2 d\theta^2 + x^2\sin^2\theta\,d\phi^2\right)$, the exact spin-connection rotation vector for spatial parallel transport along $(x', \theta', \phi')$ is

$$\boldsymbol{\Omega}_{\rm sp} = \left(\cos\theta\,\phi',\ -\sqrt{f}\sin\theta\,\phi',\ \sqrt{f}\,\theta'\right).$$

To isolate curved-ray geometric holonomy from plasma birefringence, an orthonormal transverse triad $(\hat{\mathbf{e}}_1, \hat{\mathbf{e}}_2, \hat{\kappa})$ obeys curved-space Fermi–Walker (Rytov–Vladimirskii) parallel transport:

$$\frac{d\hat{\mathbf{e}}_a}{d\lambda} = -\boldsymbol{\Omega}_{\rm sp} \times \hat{\mathbf{e}}_a - \left(\hat{\mathbf{e}}_a \cdot \frac{D_\gamma \hat{\kappa}}{d\lambda}\right)\hat{\kappa}, \qquad \frac{D_\gamma\hat{\kappa}}{d\lambda} = \frac{d\hat{\kappa}}{d\lambda} + \boldsymbol{\Omega}_{\rm sp} \times \hat{\kappa}.$$

This enforces $\hat{\mathbf{e}}_a\cdot\hat{\kappa} = 0$, $\hat{\mathbf{e}}_a\cdot\hat{\mathbf{e}}_b = \delta_{ab}$, and zero instantaneous twist ($\hat{\mathbf{e}}_1\cdot D_\gamma\hat{\mathbf{e}}_2/d\lambda = 0$). Cross-checking against Day 17's 4D Boyer–Lindquist Christoffel transport (projected to radiation gauge $f_{\rm rad} = f - (f^t/k^t)k$) on an inclined curved vacuum geodesic ($\alpha = 6r_g, \beta = 4r_g, \theta_0 = 60^\circ$) gives agreement to `3.87e-10`.

## 4. Exact Cold Appleton–Hartree Coupled Stokes Transfer Vector

In the local orthonormal propagation frame with $\hat{\kappa}$ along $+3$ and $\mathbf{B}_\perp$ along $+1$ (making angle $\psi_B = \operatorname{atan2}(\mathbf{B}\cdot\hat{\mathbf{e}}_2, \mathbf{B}\cdot\hat{\mathbf{e}}_1)$ with the transported $\hat{\mathbf{e}}_1$ axis), eliminating the longitudinal electric field from the $3\times 3$ Hermitian cold-electron Stix dielectric tensor yields the $2\times 2$ transverse tensor $\boldsymbol{\varepsilon}_\perp$. For propagating waves ($X < 1$, both $n_O^2 > 0$ and $n_X^2 > 0$), the exact phase beat wavenumber is

$$\Delta k = \frac{2\pi\nu_{\rm loc}}{c}\left(n_O - n_X\right) \quad [\text{rad/m}],$$

and the exact closed-form O-mode unit Stokes eigenvector in the IAU convention ($+e^{ikz - i\omega t}$, $V = +2\operatorname{Im}(E_1 E_2^*)$) is

$$q_O^{(B)} = \frac{\frac{1}{2} Y \sin^2\theta_B}{D_{\rm eig}}, \qquad u_O^{(B)} = 0, \qquad v_O^{(B)} = \frac{(1 - X)\cos\theta_B}{D_{\rm eig}},$$

with $D_{\rm eig} = \sqrt{\left(\frac{1}{2} Y \sin^2\theta_B\right)^2 + (1 - X)^2\cos^2\theta_B}$. Transforming from the local $\mathbf{B}_\perp$-aligned basis into the Fermi–Walker frame $(\hat{\mathbf{e}}_1, \hat{\mathbf{e}}_2)$ gives:

$$\rho_V = \Delta k\,v_O^{(B)}, \qquad \rho_{Q,\rm fw} = \Delta k\,q_O^{(B)}\cos(2\psi_B), \qquad \rho_{U,\rm fw} = \Delta k\,q_O^{(B)}\sin(2\psi_B),$$

evolving $\mathbf{S}_{\rm fw} = (Q, U, V)^T$ via adaptive-substepped $SO(3)$ Rodrigues rotation matrices $d\mathbf{S}_{\rm fw}/ds_\kappa = \boldsymbol{\Omega}_{\rm fw} \times \mathbf{S}_{\rm fw}$. Independent comparison against exact unitary $3\times 3$ Stix Maxwell eigenmode propagation at strong dispersion ($X = 0.25, Y = 0.45$, $\theta_B = 45^\circ$, and $Y = 1.5$) agrees to $< 10^{-12}$.

## 5. Adiabatic Coupling & Physical Limitations

Along each substep we evaluate the local adiabaticity ratio

$$\Gamma_{\rm ad} = \frac{|\Delta k|}{\left\|d\hat{\mathbf{s}}_O^{\rm fw}/ds_\kappa\right\|}.$$

Near quasi-transverse ($\theta_B = 90^\circ$) crossings where $\mathbf{k}\cdot\mathbf{B}$ changes sign, $\Gamma_{\rm ad}$ can drop below $1$ (e.g., $\min\Gamma_{\rm ad} \approx 1.02 \times 10^{-3}$ in a 1.5 GHz tilted split-monopole halo), triggering non-adiabatic linear-to-circular conversion into Stokes $V$.

### Approximations & Unresolved Regimes
- **Static Schwarzschild geometry ($a_* = 0$) only:** Frame-dragging coupling along refracted Kerr plasma rays is not claimed here.
- **Common-carrier eikonal WKB approximation:** Polarization transfers along one chosen Day 20 characteristic ray trajectory ($O$ or $X$); this holds when O/X wave-packet spatial walkoff divergence across the plasma is small relative to beam/gradient scales.
- **Both-mode propagation requirement:** Coupled $(Q, U, V)$ interference ceases to apply across single-mode cutoffs or magnetoionic resonances (`both_modes_propagating == False`, optionally halted via `halt_on_single_mode_cutoff=True`). Non-WKB Budden linear tunneling and collisional/synchrotron absorption or emission ($I$-transfer) are not modeled.

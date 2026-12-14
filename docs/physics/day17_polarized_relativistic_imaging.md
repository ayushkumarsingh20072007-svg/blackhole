# Day 17 — Polarized Relativistic Imaging & Gravitational Polarization Transport

**Project**: Event Horizon (`D:\event horizon`)  
**Module**: [`backend/physics_engine/polarized_imaging.py`](file:///d:/event%20horizon/backend/physics_engine/polarized_imaging.py)  
**API Endpoints**: `/api/polarization/ray`, `/api/polarization/render`, `/api/polarization/jobs`  
**Frontend Route**: `/polarized-imaging`

---

## 1. Stokes Intensity Definitions & Physical Constraints

At every screen pixel $(\bar{\alpha}, \bar{\beta})$ (and per-frequency slice in specific-intensity mode), linear polarization is described by the three linear Stokes parameters $(I, Q, U)$ measured in the observer screen orthonormal basis $(\hat{e}_\alpha, \hat{e}_\beta)$:

$$P_L = \frac{\sqrt{Q^2 + U^2}}{I} \in [0, 1], \qquad \chi = \frac{1}{2}\operatorname{atan2}(U, Q) \in \left[-\frac{\pi}{2}, +\frac{\pi}{2}\right]$$

- **Physical Stokes Bound**: $Q^2 + U^2 \le I^2$ holds strictly across opaque and multi-crossing superpositions.
- **Zero-Intensity / Unpolarized Safe Handling**: When $I \le 0$ or $\sqrt{Q^2 + U^2}/I \le 10^{-12}$, $P_L = 0$ and $\chi$ is returned as `None` (no EVPA tick rendered).
- **Circular Polarization ($V$)**: Intentionally omitted ($V = 0$); this vacuum transport model does not include magnetized Faraday conversion or non-thermal synchrotron circular emission.
- **Screen Basis Rotation Law (Passive Basis Convention)**: EVPA $\chi = \frac{1}{2}\operatorname{atan2}(U, Q)$ is measured counter-clockwise from screen $+\alpha$ (sky Right, $\hat{e}_\alpha$) toward screen $+\beta$ (sky North/Up, $\hat{e}_\beta$), identical in both the backend (`polarized_imaging.py`) and frontend canvas (`PolarizationCanvas.tsx`, `dx = cos(chi)`, `dy = -sin(chi)`). Under a **passive rotation** of the screen basis axes counter-clockwise by $+\psi$, polarization angles relative to the new basis shift as $\chi' = \chi - \psi$, giving:
  $$\begin{pmatrix} Q' \\ U' \end{pmatrix} = \begin{pmatrix} \cos(2\psi) & \sin(2\psi) \\ -\sin(2\psi) & \cos(2\psi) \end{pmatrix} \begin{pmatrix} Q \\ U \end{pmatrix}$$
  At $\psi = +45^\circ$, this passive basis rotation transforms $(Q, U) \mapsto (+U, -Q)$ (whereas an active $+45^\circ$ rotation of the electric vector itself would transform $\chi' = \chi + 45^\circ$ and $(Q, U) \mapsto (-U, +Q)$). Note that an earlier draft report prose note misstated the $+45^\circ$ tuple as $(-U, Q)$; both the backend and frontend code implement the passive $(+U, -Q)$ convention consistently.

---

## 2. Observer Screen Basis & Comoving Emitter Tetrad

### 2.1 Observer Screen Orthonormal Basis
Starting from the stationary Kerr observer tetrad $\{ e_{(0)}, e_{(1)}, e_{(2)}, e_{(3)} \}$ at $(r_0, \theta_o)$ (`25 <= r_0/r_g <= 100` numerical safeguard):
- Let $n_{\mathrm{obs}}^\mu$ be the unit spatial propagation direction in the observer's rest frame along the Carter geodesic tangent $\tilde{k}^\mu_0$.
- Screen horizontal basis $\hat{e}_\alpha$ (+$\alpha$ right on sky) is constructed by projecting $-e_{(3)}$ ($-\hat{\phi}$, matching Carter's backward trajectory $\dot{\phi} = +\Phi(\xi_{\mathrm{bar}})$ with $\xi_{\mathrm{bar}} = -\alpha\sin\theta_o$) perpendicular to $n_{\mathrm{obs}}$ via Gram–Schmidt.
- Screen vertical basis $\hat{e}_\beta$ (+$\beta$ North / up on sky) is constructed from $+e_{(2)}$ ($-\hat{\theta}$) orthogonal to $n_{\mathrm{obs}}$ and $\hat{e}_\alpha$.

### 2.2 Comoving Emitter Orthonormal Tetrad
At equatorial crossing $(r_{\mathrm{emit}}, \theta_{\mathrm{cross}} = \pm\pi/2)$ on a Keplerian circular orbit $u^\mu_{\mathrm{emit}} = (u^t, 0, 0, \Omega u^t)$:
- $e_{(r)}^{\mathrm{emit}} = (0, \sqrt{\Delta}/r, 0, 0)$ (outward radial)
- $e_{(\mathrm{up})}^{\mathrm{emit}} = (0, 0, -\mathrm{sgn}(\sin\theta_{\mathrm{cross}})/r, 0)$ (consistent $+z$ disk normal across polar crossings)
- $e_{(\phi)}^{\mathrm{emit}} = \alpha_\phi(\ell, 0, 0, 1)$ normalized and strictly orthogonal to $u^\mu_{\mathrm{emit}}$.

---

## 3. Covariant Polarization-Vector Transport & Benchmarks

### 3.1 Parallel Transport Equations (`DOP853`)
Because Mino time $d\lambda_{\mathrm{aff}} = \Sigma\, d\gamma$ simply rescales the geodesic tangent $\tilde{k}^\mu = dx^\mu/d\gamma = \Sigma\, k^\mu$, parallel transport of a polarization four-vector $f^\mu$ obeys the affine-covariant equation with no extra conformal factor on $f^\mu$:

$$\frac{df^\mu}{d\gamma} = -\Gamma^\mu_{\alpha\beta}(x, \theta)\,\tilde{k}^\alpha\, f^\beta$$

The orthonormal screen basis $(\hat{e}_\alpha^\mu, \hat{e}_\beta^\mu)$ is transported backward alongside Carter's geodesic state `[x, vx, th, vth, phi, t_tilde, E_alpha^0..3, E_beta^0..3]`. At each physical disk crossing, the local emitter-frame unit polarization vector $f^\mu_{\mathrm{emit}}$ ($u_{\mathrm{emit}}\cdot f_{\mathrm{emit}} = 0$, $k\cdot f_{\mathrm{emit}} = 0$, $f_{\mathrm{emit}}\cdot f_{\mathrm{emit}} = 1$) projects gauge-invariantly onto the transported screen basis:

$$f_\alpha = g_{\mu\nu} f_{\mathrm{emit}}^\mu E_\alpha^\nu, \qquad f_\beta = g_{\mu\nu} f_{\mathrm{emit}}^\mu E_\beta^\nu$$

yielding screen-basis Stokes components $Q_k = p_0 I_k (f_\alpha^2 - f_\beta^2)$ and $U_k = p_0 I_k (2 f_\alpha f_\beta)$ without arbitrary post-hoc spin rotation or double-counted redshift factors. For frequency-resolved specific intensities, $S_{\nu,\mathrm{obs}}(\nu_{\mathrm{obs}}) = \sum_k w_k g_k^3 S_{\nu,\mathrm{emit}}(\nu_{\mathrm{obs}}/g_k)$ preserves $(I_\nu, Q_\nu, U_\nu)/\nu^3 = \mathrm{invariant}$.

### 3.2 Independent Type-D Kerr Analytical Cross-Check (Walker & Penrose 1970)
Alongside orthogonality ($|k_\mu f^\mu| < 3.4 \times 10^{-5}$ across disk pixels; $< 10^{-5}$ at `rtol=1e-10`) and norm preservation ($|g_{\mu\nu}f^\mu f^\nu - 1| < 1.2 \times 10^{-9}$), we evaluate the exact complex Walker–Penrose constant $\kappa_{\mathrm{WP}}$ in Carter's tetrad:

$$\kappa_{\mathrm{WP}} = (r - i\, a_*\cos\theta)\left[\left(k^{(0)}f^{(1)} - k^{(1)}f^{(0)}\right) + i\left(k^{(2)}f^{(3)} - k^{(3)}f^{(2)}\right)\right]$$

verified conserved to $|\Delta\kappa_{\mathrm{WP}}|/|\kappa_{\mathrm{WP}}| < 4 \times 10^{-5}$ (`< 1e-7` at `rtol=1e-11`) along curved $a_*=0.9$ Kerr geodesics.

---

## 4. Idealized Local Polarized Emission Models (`PolarizationEmissionModel`)

1. **`toroidal`** ($\vec{B}_{\mathrm{emit}} = \hat{e}_{(\phi)}$): $\vec{f}_{\mathrm{emit}} \propto \hat{n}_{\mathrm{emit}} \times \hat{e}_{(\phi)}$. In the Schwarzschild face-on limit ($\theta_o \to 0$), yields a radially outward EVPA pattern ($\chi = +45^\circ, -45^\circ$ in opposing quadrants).
2. **`radial`** ($\vec{B}_{\mathrm{emit}} = \hat{e}_{(r)}$): $\vec{f}_{\mathrm{emit}} \propto \hat{n}_{\mathrm{emit}} \times \hat{e}_{(r)}$.
3. **`vertical`** ($\vec{B}_{\mathrm{emit}} = \hat{e}_{(\mathrm{up})}$): $\vec{f}_{\mathrm{emit}} \propto \hat{n}_{\mathrm{emit}} \times \hat{e}_{(\mathrm{up})}$.
4. **`scattering`** (Chandrasekhar slab): $\vec{f}_{\mathrm{emit}} \propto \hat{e}_{(\mathrm{up})} \times \hat{n}_{\mathrm{emit}}$ (disk-plane tangent).

---

## 5. Exact vs. Idealized Components & Limitations

- **Exact / Numerical GR**: Null geodesic ray tracing, observer/emitter orthonormal tetrads, 4D covariant parallel transport ($k^\nu\nabla_\nu f^\mu = 0$), Walker–Penrose invariant verification, and gravitational aberration/frame-dragging EVPA rotation in Kerr spacetime.
- **Numerical Transport Validity Thresholds**: Every ray records `max_orthogonality_error = max|k_mu f^mu|`, `max_norm_error = max|g_uv f^u f^v - 1|`, and `transport_valid` checked against `MAX_TRANSPORT_ORTHOGONALITY_TOLERANCE = 1e-3` and `MAX_TRANSPORT_NORM_TOLERANCE = 1e-5`. For disk-emitting rays, validity is checked up to/at valid disk crossings so post-emission plunges never discard physical disk emission, while any ray whose transport error prior to/at emission exceeds tolerance has $(Q, U)$ and EVPA explicitly masked (`Q = U = 0`, `evpa_rad = None`, `transport_valid = False`). Captured `SHADOW` rays terminating at $r_{\mathrm{stop}} = x_+(1+\epsilon)$ can reach $|k\cdot f| \sim 8\times 10^{-3}$ near the Boyer–Lindquist $\Delta \to 0$ horizon and are explicitly flagged `transport_valid = False` with zero emitted Stokes parameters.
- **Idealized Physics**: Constant local emission degree $p_0 \in [0, 1]$ and ordered magnetic/scattering geometry on an infinitesimally thin equatorial disk; **no plasma Faraday rotation ($\propto \lambda^2 \mathrm{RM}$), Faraday conversion (Stokes $V$), optical-depth depolarization gradients, or 3D GRMHD turbulence**.
- **Observer Starting-Radius Bound**: Reuses Day 16 numerical safeguard enforcing $25\,r_g \le r_{\mathrm{observer}} \le 100\,r_g$.

# Day 16 — Relativistic Spectral Imaging & Doppler Spectroscopy

**Project**: Event Horizon (`D:\event horizon`)  
**Module**: [`backend/physics_engine/spectral_imaging.py`](file:///d:/event%20horizon/backend/physics_engine/spectral_imaging.py)  
**API Endpoints**: `/api/spectral/render`, `/api/spectral/spectrum`, `/api/spectral/ray`, `/api/spectral/jobs`  
**Frontend Route**: `/spectral-imaging`

---

## 1. Exact General Relativistic Foundation

Every ray traced in the Day 16 spectral engine reuses the Day 12–15 Carter Mino-time backward null-geodesic solver (`scipy.integrate.solve_ivp`, DOP853) in Boyer–Lindquist coordinates of Kerr spacetime.

### 1.1 Invariant Frequency Shift ($g$-Factor)

For an emitter moving on a circular equatorial Keplerian orbit with angular velocity $\Omega = (r^{3/2} \pm a_*)^{-1}$ (4-velocity $u_{\mathrm{emit}}^\mu$) and an observer with 4-velocity $u_{\mathrm{obs}}^\mu$, the ratio of observed to emitted photon frequency is:

$$g = \frac{\nu_{\mathrm{obs}}}{\nu_{\mathrm{emit}}} = \frac{(-k_\mu u^\mu)_{\mathrm{obs}}}{(-k_\mu u^\mu)_{\mathrm{emit}}} = \frac{u^t_{\mathrm{obs}}}{u^t_{\mathrm{emit}}\, (1 - \Omega\, \bar{\xi})}$$

This captures **exact gravitational redshift** (from $u^t_{\mathrm{obs}}/u^t_{\mathrm{emit}}$) and **exact relativistic Doppler shift & beaming** (from $(1 - \Omega\bar{\xi})^{-1}$). No Newtonian or Day-13 visualization approximations are used.

### 1.2 Liouville Specific-Intensity Transformation

Along a vacuum null geodesic, phase-space photon density is conserved:

$$\frac{I_\nu}{\nu^3} = \mathrm{invariant}$$

Consequently, the specific intensity (spectral radiance) $I_{\nu,\mathrm{obs}}$ measured at observer frequency $\nu_{\mathrm{obs}}$ relates to the local comoving rest-frame specific intensity $I_{\nu,\mathrm{emit}}$ evaluated at $\nu_{\mathrm{emit}} = \nu_{\mathrm{obs}} / g$ by:

$$I_{\nu,\mathrm{obs}}(\nu_{\mathrm{obs}}) = g^3\, I_{\nu,\mathrm{emit}}\!\left(\frac{\nu_{\mathrm{obs}}}{g}\right)$$

---

## 2. Distinction of Radiometric Quantities & Units

| Quantity | Symbol | Mathematical Definition | Units (SI Equivalent) |
| :--- | :---: | :--- | :---: |
| **Disk Surface Radiant Flux** | $F_{\mathrm{emit}}(r)$ | Page–Thorne (1974) / power-law surface flux | $[\mathrm{W\,m^{-2}}]$ |
| **Emitted Bolometric Radiance** | $I_{\mathrm{bol,emit}}(r)$ | $F_{\mathrm{emit}}(r) / \pi$ (Day 15 Lambertian law) | $[\mathrm{W\,m^{-2}\,sr^{-1}}]$ |
| **Emitted Specific Intensity** | $I_{\nu,\mathrm{emit}}(\nu_{\mathrm{emit}}, r)$ | $I_{\mathrm{bol,emit}}(r)\, [A_{\mathrm{line}}\phi_{\mathrm{line}}(\nu) + A_{\mathrm{cont}}\phi_{\mathrm{cont}}(\nu)]$ | $[\mathrm{W\,m^{-2}\,sr^{-1}\,Hz^{-1}}]$ |
| **Observed Specific Intensity** | $I_{\nu,\mathrm{obs}}(\nu_{\mathrm{obs}}, \alpha, \beta)$ | $\sum_{k=0}^{m-1} w_k\, g_k^3\, I_{\nu,\mathrm{emit}}(\nu_{\mathrm{obs}}/g_k, r_k)$ | $[\mathrm{W\,m^{-2}\,sr^{-1}\,Hz^{-1}}]$ |
| **Observed Spectral Flux Density** | $F_{\nu,\mathrm{obs}}(\nu_{\mathrm{obs}})$ | $\int_{\mathrm{screen}} I_{\nu,\mathrm{obs}}\, d\Omega \approx \frac{\Delta\bar{\alpha}\Delta\bar{\beta}}{D_{\mathrm{rg}}^2}\sum_{i,j} I_{\nu,\mathrm{obs}}$ | $[\mathrm{W\,m^{-2}\,Hz^{-1}}]$ |
| **Integrated Bolometric Radiance** | $I_{\mathrm{bol,obs}}(\alpha, \beta)$ | $\int_0^\infty I_{\nu,\mathrm{obs}}(\nu_{\mathrm{obs}})\, d\nu_{\mathrm{obs}} = \sum w_k g_k^4 I_{\mathrm{bol,emit}}$ (exact for $A_{\mathrm{line}}=1, A_{\mathrm{cont}}=0$) | $[\mathrm{W\,m^{-2}\,sr^{-1}}]$ |
| **Band-Limited Observed Integral** | `integrated_bolometric_matrix` | $\int_{\nu_{\min}}^{\nu_{\max}} I_{\nu,\mathrm{obs}}\,d\nu_{\mathrm{obs}} = \sum w_k g_k^4 \int_{\nu_{\min}/g_k}^{\nu_{\max}/g_k} I_{\nu,\mathrm{emit}}\,d\nu_{\mathrm{emit}}$ | $[\mathrm{W\,m^{-2}\,sr^{-1}}]$ |
| **Band-Integrated Observed Flux** | $F_{\mathrm{obs}}$ | $\int_{\nu_{\min}}^{\nu_{\max}} F_{\nu,\mathrm{obs}}(\nu_{\mathrm{obs}})\, d\nu_{\mathrm{obs}}$ | $[\mathrm{W\,m^{-2}}]$ |

Unit conversions obey exact 2019 SI definitions:
- $h = 6.62607015 \times 10^{-34}\,\mathrm{J\cdot s}$, $e = 1.602176634 \times 10^{-19}\,\mathrm{C}$
- $\nu\,[\mathrm{Hz}] = E\,[\mathrm{keV}] \times (1000\, e / h)$, $\lambda\,[\text{\AA}] = (c / \nu) \times 10^{10}$.

---

## 3. Simplified Local Emission Spectrum

The illustrative default emission line is a positive-frequency normalized Gaussian profile centered on neutral iron K$\alpha$ ($E_0 = 6.4\,\mathrm{keV}$, $\nu_0 \approx 1.5475 \times 10^{18}\,\mathrm{Hz}$) with configurable width $\sigma_\nu > 0$ and optional power-law continuum ($\nu > 0$):

$$I_{\nu,\mathrm{emit}}(\nu, r) = I_{\mathrm{bol,emit}}(r) \left[ \frac{A_{\mathrm{line}}}{Z_+(\nu_0,\sigma_\nu)\sqrt{2\pi}\,\sigma_\nu} \exp\!\left(-\frac{(\nu - \nu_0)^2}{2\sigma_\nu^2}\right) + \frac{A_{\mathrm{cont}}}{\nu_0}\left(\frac{\nu}{\nu_0}\right)^{-\alpha_c} \right], \quad Z_+ = \frac{1}{2}\left[1 + \mathrm{erf}\!\left(\frac{\nu_0}{\sqrt{2}\,\sigma_\nu}\right)\right]$$

- Because of the truncated-Gaussian normalization factor $Z_+(\nu_0, \sigma_\nu)$, for $A_{\mathrm{line}} = 1, A_{\mathrm{cont}} = 0$ (`bolometric_consistent=True`), the exact positive-frequency integral $\int_0^\infty I_{\nu,\mathrm{obs}}(\nu_{\mathrm{obs}})\, d\nu_{\mathrm{obs}} = g^4 I_{\mathrm{bol,emit}}(r)$ holds identically for **all** positive widths (e.g., $\sigma_\nu/\nu_0 \in \{0.01, 0.1, 0.6\}$), while reducing to $Z_+ = 1$ within float64 precision for narrow Fe K$\alpha$.
- The continuum term $\phi_{\mathrm{cont}}(\nu) = \frac{1}{\nu_0}(\nu/\nu_0)^{-\alpha_c}$ carries $[\mathrm{Hz^{-1}}]$ units via $1/\nu_0$, **not** unit total integral: its integral diverges over $(0,\infty)$ and depends on $[\nu_{\min}, \nu_{\max}]$ and $\alpha_c$ (e.g., $\ln(9/2) \approx 1.5041$ on $[2, 9]\,\mathrm{keV}$ at $\alpha_c=1$).
- Whenever $A_{\mathrm{cont}} > 0$ or the observer bandpass clips a $g$-shifted wing (e.g., at $g=1.38$, $g E_0 = 8.832\,\mathrm{keV}$ spills ~20.85% above $9.0\,\mathrm{keV}$), numerical frequency integrals over $[\nu_{\min}, \nu_{\max}]$ satisfy the exact **bandpass-mapped Liouville theorem**:
  $$\int_{\nu_{\min}}^{\nu_{\max}} I_{\nu,\mathrm{obs}}(\nu_{\mathrm{obs}})\,d\nu_{\mathrm{obs}} = g^4 \int_{\nu_{\min}/g}^{\nu_{\max}/g} I_{\nu,\mathrm{emit}}(\nu_{\mathrm{emit}})\,d\nu_{\mathrm{emit}}$$
  verified analytically by `analytical_observed_band_integral`.
- Optical depth across crossings $k = 0, \dots, m-1$ preserves Day 15 weights without double counting: $w_0 = 1, w_{k>0} = 0$ (`OPAQUE`), $w_k = 1$ (`OPTICALLY_THIN`), $w_k = e^{-k\tau}$ (`SEMI_TRANSPARENT`).

---

## 4. Computational Architecture & Bounded Memory

Because vacuum Kerr null geodesics are achromatic, `render_spectral_cube`:
1. Traces all $N_x \times N_y$ geodesics **once** in parallel.
2. Evaluates all $N_{\mathrm{bins}}$ frequency slices analytically across the cached intersection records `(r_cross, frequency_shift_g, order)` with zero redundant ODE solves.
3. Enforces bounded limits: spatial grid $16 \le N_x, N_y \le 96$, frequency bins $5 \le N_{\mathrm{bins}} \le 81$, total voxels $N_x N_y N_{\mathrm{bins}} \le 400{,}000$.

---

## 5. Validation Benchmarks (`backend/tests/test_spectral_imaging.py`)

1. **Liouville Invariance**: Verifies $|I_{\nu,\mathrm{obs}}/\nu_{\mathrm{obs}}^3 - I_{\nu,\mathrm{emit}}/\nu_{\mathrm{emit}}^3| / (I_{\nu,\mathrm{emit}}/\nu_{\mathrm{emit}}^3) < 10^{-12}$ across redshifted ($g=0.65$), unshifted ($g=1.0$), and blueshifted ($g=1.38$) rays.
2. **Line Shift & Width Scaling**: Verifies $\nu_{\mathrm{peak,obs}} = g\nu_0$, $\sigma_{\nu,\mathrm{obs}} = g\sigma_\nu$, and $I_{\mathrm{peak,obs}} = g^3 I_{\mathrm{peak,emit}}$.
3. **Bolometric & Band-Limited Quadrature**: Over wide $[0.05, 25]\,\mathrm{keV}$, pure line emission ($A_{\mathrm{line}}=1, A_{\mathrm{cont}}=0$) matches $g^4 I_{\mathrm{bol,emit}}$ to $< 10^{-6}$ across $g \in \{0.65, 1.0, 1.38\}$. On finite $[2, 9]\,\mathrm{keV}$, trapezoidal quadrature across line-only, continuum-only ($\alpha_c=2$), and combined ($A_{\mathrm{line}}=1, A_{\mathrm{cont}}=0.15$) regimes converges $\mathcal{O}(h^2)$ to `analytical_observed_band_integral` with $< 2 \times 10^{-5}$ residual at $1601$ bins.
4. **Solid-Angle Distance Scaling**: `F_nu_obs` scales identically as $D^{-2}$ across $D = 50\,r_g$ and $D = 100\,r_g$ while `screen_flux_spectrum` remains distance-invariant.
5. **Optical-Depth Limits**: `SEMI_TRANSPARENT` at $\tau=0$ matches `OPTICALLY_THIN` ($< 10^{-10}$) and at $\tau=50$ matches `OPAQUE` ($< 10^{-10}$).

---

## 6. Known Limitations

1. **Simplified Local Emission Law**: Uses an analytical Gaussian line + power-law continuum with isotropic Lambertian emission. Real relativistic Fe K$\alpha$ reflection lines in AGN and X-ray binaries depend on disk ionization state, limb darkening/brightening laws, fluorescent yields, and Compton reflection continua.
2. **No Volumetric Radiative Transfer or GRMHD**: Assumes an infinitesimally thin equatorial plane ($z=0$) in stationary circular Keplerian rotation, without finite scale height $H/R$, turbulence, or magnetic reconnection.
3. **Band-Limited Continuum Integral**: A pure power-law continuum does not converge over $\nu \in (0, \infty)$; frequency integrations are performed strictly over the configured finite spectral bandpass $[\nu_{\min}, \nu_{\max}]$.
4. **Enforced Observer Starting-Radius Stability Band ($r_0 \in [25, 100]\,r_g$)**: Because the Day 12–16 DOP853 solver integrates the second-order Mino-time radial equation with default `rtol = 1e-7` (or `1e-10` in Day 12), starting ray tracing at very large radii ($r_0 \gtrsim 200\text{–}400\,r_g$, where $R(r_0) \sim r_0^4 \gtrsim 10^9$) accumulates artificial $\mathcal{O}(\mathrm{rtol}\cdot r_0^4)$ radial potential drift. All numerical ray-tracing entry points (`ray_trace_kerr_screen_photon`, `trace_single_imaging_ray`, `render_relativistic_image`, `trace_spectral_ray`, `render_spectral_cube`), FastAPI request validators, and frontend camera controls enforce $r_0 \in [25.0, 100.0]\,r_g$ and reject unsupported distances cleanly rather than silently returning drifted trajectories.

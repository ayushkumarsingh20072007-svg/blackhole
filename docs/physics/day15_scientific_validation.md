# Day 15 Final Scientific Validation & Benchmark Report
## Higher-Order Photon Rings, Relativistic Lensing, Radiative Transfer & Kerr Shadow Analysis

**Project**: Event Horizon (`D:\event horizon`)  
**Milestone**: Day 15 Final Scientific Validation  
**Spacetime Metric**: Kerr ($a_* \in [-1, 1]$) & Schwarzschild ($a_* = 0$) in Boyer-Lindquist Coordinates  
**Geodesic Solver**: Carter Constant Mino-Time Null Geodesic Integrator (`scipy.integrate.solve_ivp`, DOP853)  
**Emission Law**: Geometrically Thin Equatorial Disk with Local Isotropic (Lambertian) Emission ($I_{\mathrm{emit}} = F_{\mathrm{emit}} / \pi$)

---

## 1. Schwarzschild Shadow Analytical Benchmark

In Schwarzschild spacetime ($a_* = 0$), the black hole shadow is an exact Euclidean circle on the observer's celestial screen. The critical impact parameter $b_c$ corresponds to the unstable circular photon orbit at $r_{\mathrm{ph}} = 3\, r_g$:

$$b_c = 3\sqrt{3}\, r_g \approx 5.1961524227\, r_g$$

| Parameter | Analytical Value | Engine Analytical Boundary (`calculate_kerr_shadow_boundary`) | Discrepancy |
| :--- | :---: | :---: | :---: |
| $\alpha_{\min}, \beta_{\min}$ | $-5.196152\, r_g$ | $-5.196152\, r_g$ | $< 10^{-6}\, r_g$ |
| $\alpha_{\max}, \beta_{\max}$ | $+5.196152\, r_g$ | $+5.196152\, r_g$ | $< 10^{-6}\, r_g$ |
| Width / Height ($\Delta\alpha, \Delta\beta$) | $10.392305\, r_g$ | $10.392305\, r_g$ | $< 10^{-6}\, r_g$ |
| Horizontal Shift $\alpha_{\mathrm{cen}}$ | $0.000000\, r_g$ | $0.000000\, r_g$ | $0.000000\, r_g$ |
| Circularity | `True` | `True` | Identical |

> **Shadow vs. Photon Sub-Rings**:  
> The black hole shadow boundary separates asymptotically captured null geodesics from scattered geodesics. Photon sub-rings are lensed images of matter outside the ISCO ($r \ge 6\, r_g$ in Schwarzschild) and lie strictly outside $b_c$.

---

## 2. Higher-Order Schwarzschild Photon Sub-Rings ($n = 1 \dots 4$)

Using `trace_single_imaging_ray` along the vertical axis ($\alpha = 0$, $\theta_o = 75^\circ$, camera at $r_0 = 50\, r_g$, `OPTICALLY_THIN` disk), sub-ring boundaries were isolated with adaptive logarithmic scanning followed by 24–50 step bisection.

### 2.1 Truncated Disk ($r \in [6, 20]\, r_g$): Default (`rtol=1e-7`) vs. High-Precision (`rtol=1e-10`)

| Order $n$ | Default Solver ($\mathrm{rtol}=10^{-7}, \gamma_{\max}=25$) $[\beta_{\min}, \beta_{\max}]$ | Width $\Delta w_n$ ($\mathrm{rtol}=10^{-7}$) | Successive Ratio $\Delta w_n/\Delta w_{n-1}$ | High-Precision ($\mathrm{rtol}=10^{-10}, \gamma_{\max}=50$) $[\beta_{\min}, \beta_{\max}]$ | Width $\Delta w_n$ ($\mathrm{rtol}=10^{-10}$) | Successive Ratio $\Delta w_n/\Delta w_{n-1}$ | Relative Error vs. $e^{-\pi}$ ($0.043214$) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **$n = 1$** | $[5.262881371, 5.337985018]\, r_g$ | $7.510365 \times 10^{-2}\, r_g$ | — | $[5.263445394, 5.338526522]\, r_g$ | $7.508113 \times 10^{-2}\, r_g$ | — | — |
| **$n = 2$** | $[5.198420708, 5.208436718]\, r_g$ | $1.001601 \times 10^{-2}\, r_g$ | $0.133363$ | $[5.199024433, 5.202024318]\, r_g$ | $2.999886 \times 10^{-3}\, r_g$ | $0.039955$ | $-7.54\%$ (near-field) |
| **$n = 3$** | $[5.196185261, 5.196405376]\, r_g$ | $2.201152 \times 10^{-4}\, r_g$ | $0.021976$ | $[5.196274984, 5.196404010]\, r_g$ | $1.290260 \times 10^{-4}\, r_g$ | $0.043010$ | $-0.47\%$ |
| **$n = 4$** | **UNRESOLVED** | **UNRESOLVED** | N/A | $[5.196156291, 5.196161865]\, r_g$ | $5.574158 \times 10^{-6}\, r_g$ | $0.043202$ | **$-0.028\%$** |
| **$n = 5$** | **UNRESOLVED** | **UNRESOLVED** | N/A | **UNRESOLVED** ($\delta b \sim 2.4 \times 10^{-7}\, r_g$) | **UNRESOLVED** | N/A | Below solver floor |

### 2.2 Finite-Source Effects vs. Asymptotic Photon-Sphere Behavior

Comparing the truncated disk ($r \in [6, 20]\, r_g$) against an extended disk ($r \in [6, 45]\, r_g$, $\mathrm{rtol}=10^{-9}/10^{-10}$, $\theta_o = 75^\circ$):

| Order $n$ | Extended Disk $[6, 45]\, r_g$ Boundaries | Extended Width $\Delta w_n$ | Extended Ratio $\Delta w_n/\Delta w_{n-1}$ | Physical Distinction |
| :---: | :---: | :---: | :---: | :--- |
| **$n = 1$** | $[5.263435954, 5.363015488]\, r_g$ | $9.957953 \times 10^{-2}\, r_g$ | — | Strongly extended outer bound ($+0.0245\, r_g$) because $n=1$ probes outer disk geometry directly |
| **$n = 2$** | $[5.199014329, 5.202947739]\, r_g$ | $3.933410 \times 10^{-3}\, r_g$ | $0.039500$ | Finite-source $r_{\mathrm{out}}$ expands width by $+31.1\%$ over $[6,20]\, r_g$, yet ratio remains $\approx 0.040$ |
| **$n = 3$** | $[5.196264840, 5.196433917]\, r_g$ | $1.690761 \times 10^{-4}\, r_g$ | $0.042985$ | Near-logarithmic asymptotic scaling regime reached ($0.53\%$ from $e^{-\pi}$) |
| **$n = 4$** ($\mathrm{rtol}=10^{-10}$) | $[5.196156484, 5.196163042]\, r_g$ (24-pt scan) | $\approx 6.557 \times 10^{-6}\, r_g$ | $\approx 0.039$–$0.043$ | Note: at $\mathrm{rtol}=10^{-9}$, ODE truncation drift corrupted $[6, 45]$ $n=4$ to $3.04 \times 10^{-7}\, r_g$; increasing to $\mathrm{rtol}=10^{-10}$ restored physical resolution |

- **Key Physical Insight**: For low-order lensing ($n = 0 \to 1 \to 2$), sub-ring boundaries and widths depend heavily on source geometry ($r_{\mathrm{in}}, r_{\mathrm{out}}$) and observer inclination $\theta_o$. By $n = 2 \to 3 \to 4$, trajectories wind tightly near the unstable photon sphere $r_{\mathrm{ph}} = 3\, r_g$ where the radial potential satisfies $R(r) \approx \frac{1}{2} R''(3)(r-3)^2$, causing successive width ratios to converge monotonically toward $e^{-\pi} \approx 0.0432139$ ($0.47\%$ error at $n=3/n=2$, $0.028\%$ error at $n=4/n=3$ for $r \in [6, 20]\, r_g$).
- **Peak Radiance vs. Width**: Peak observed radiance $I_{\mathrm{peak}}$ along the $\alpha=0$ slice remains nearly constant across orders ($0.04496 \to 0.04483 \to 0.04483 \to 0.04513$) in accordance with Liouville's theorem ($I_{\mathrm{obs}} = g^4 I_{\mathrm{emit}}$). Exponential demagnification manifests in **sub-ring angular width** $\Delta w_n$ and **integrated flux** $F_n \propto I_{\mathrm{peak}} \Delta w_n$, not single-ray brightness.

### 2.3 2D Screen Resolution Convergence Table (Schwarzschild, $\theta_o = 75^\circ$, `OPTICALLY_THIN`, FOV $[-12, 12] \times [-10, 10]$)

Executed via parallel worker processes calling `trace_single_imaging_ray` with physical solid-angle integrated flux $F_n = \sum_{(i,j)\in n} I_{ij} \Delta\alpha \Delta\beta$:

| Grid Resolution ($N \times N$) | Pixel Size $(\Delta\alpha, \Delta\beta)\, r_g$ | Wall Time (12 Procs) | Shadow Fraction | Disk Fraction | Pixel Counts $(n=0 / 1 / 2 / \ge 3)$ | Physical Flux $(F_0 / F_1 / F_2)$ | Ratio $F_1 / F_0$ | Ratio $F_2 / F_1$ | Higher Orders ($n \ge 3$) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **$64 \times 64$** | $(0.3810, 0.3175)$ | $12.98\,\mathrm{s}$ | $0.11768$ | $0.64014$ | $2598 / 22 / 2 / 0$ | $16.6848 / 0.09567 / 0.01028$ | $0.005734$ | $0.10742$ | **UNRESOLVED** (0 px) |
| **$128 \times 128$** | $(0.1890, 0.1575)$ | $40.50\,\mathrm{s}$ | $0.11951$ | $0.64307$ | $10438 / 92 / 6 / 0$ | $16.5225 / 0.10006 / 0.00475$ | $0.006056$ | $0.04745$ | **UNRESOLVED** (0 px) |
| **$256 \times 256$** | $(0.0941, 0.0784)$ | $163.25\,\mathrm{s}$ | $0.12106$ | $0.64456$ | $41874 / 358 / 10 / 0$ | $16.4368 / 0.09963 / 0.00279$ | $0.006061$ | $0.02799$ | **UNRESOLVED** (0 px) |

- **2D Grid Nyquist Resolution Limit**: On the full $[-12, 12] \times [-10, 10]\, r_g$ celestial field of view, even $256 \times 256$ has pixel spacing $\Delta\beta = 0.0784\, r_g$, which is $26\times$ wider than the $n=2$ sub-ring ($\Delta w_2 \approx 0.0030\, r_g$) and $608\times$ wider than the $n=3$ sub-ring ($\Delta w_3 \approx 1.29 \times 10^{-4}\, r_g$). Consequently, $n=0$ and $n=1$ area-integrated fluxes converge tightly ($F_0 \to 16.44$, $F_1 \to 0.0996$, $F_1/F_0 \approx 0.00606$), while $n=2$ suffers severe sub-pixel aliasing ($10$ scattered pixels at $256\times 256$) and $n \ge 3$ cannot be resolved on uniform 2D Cartesian grids without targeted sub-pixel zoom or 1D radial bisection.

---

## 3. Kerr Photon-Orbit Shadow & Sub-Ring Validation ($a_* = \pm 0.9, \theta_o = 75^\circ$)

### 3.1 Theoretical Kerr Instability Prediction (Lyapunov Exponent $\gamma_L$)

In Kerr spacetime, $e^{-\pi}$ is **not** valid in general. Following Johnson et al. (2020), the Lyapunov exponent per polar half-orbit at critical spherical photon orbit radius $x_c$ is:

$$\gamma_L(x_c, a_*) = \sqrt{\frac{1}{2} R''(x_c)} \int_{\theta_-}^{\theta_+} \frac{d\theta}{\sqrt{\Theta(\theta)}} = \sqrt{\frac{1}{2} R''(x_c)} \cdot 2\int_0^{\pi/2} \frac{d\psi}{\sqrt{a_*^2(|u_-| + u_+ \sin^2\psi)}}$$

Computed via `calculate_kerr_lyapunov_exponent` for $a_* = \pm 0.9$, $\theta_o = 75^\circ$:

| Spin ($a_*$) | Critical Screen Location ($\theta_o = 75^\circ$) | Spherical Orbit $x_c$ | Lyapunov Exponent $\gamma_L$ | Predicted Ratio $e^{-\gamma_L}$ | Comparison to Schwarzschild $e^{-\pi}$ ($0.043214$) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **$+0.9$** | Prograde Left Edge ($\alpha = -2.906446, \beta = 0$) | $1.5722\, r_g$ | $3.05501$ | **$0.047122$** | $+9.04\%$ wider per half-orbit |
| **$+0.9$** | Retrograde Right Edge ($\alpha = +6.770874, \beta = 0$) | $3.8651\, r_g$ | $3.12732$ | **$0.043835$** | $+1.44\%$ wider per half-orbit |
| **$+0.9$** | Upper Limb ($\beta_{\max} = +5.179995, \alpha \approx +1.93$) | $2.9634\, r_g$ | $2.80442$ | **$0.060542$** | $+40.10\%$ wider per half-orbit |
| **$-0.9$** | Retrograde Left Edge ($\alpha = -6.770874, \beta = 0$) | $3.8651\, r_g$ | $3.12732$ | **$0.043835$** | Exact spin-reversal reflection |
| **$-0.9$** | Prograde Right Edge ($\alpha = +2.906446, \beta = 0$) | $1.5722\, r_g$ | $3.05501$ | **$0.047122$** | Exact spin-reversal reflection |

### 3.2 Numerical Kerr 1D Sub-Ring Measurements ($\beta = 0$, $\theta_o = 75^\circ$, Prograde Disk $r \in [r_{\mathrm{ISCO}}, 20]\, r_g$, $r_{\mathrm{ISCO}} = 2.32088\, r_g$, $\mathrm{rtol}=10^{-9}$)

*Note: An audit correction fixed `calculate_disk_flux_emitted` so that co-rotating (`PROGRADE`) disks around negative-spin Kerr black holes ($a_* = -0.9$) properly evaluate the Page–Thorne profile with effective spin $a_{\mathrm{eff}} = +|a_*|$ and $r_{\mathrm{in}} = r_{\mathrm{ISCO}}(\text{PROGRADE}) = 2.32088\, r_g$, preserving physical parity under spin reversal ($a_* \to -a_*, \alpha \to -\alpha$).*

| Configuration | Limb ($\beta = 0$) | Order $n$ | Measured Screen Bounds $[\alpha_{\mathrm{in}}, \alpha_{\mathrm{out}}]\, r_g$ | Width $\Delta w_n\, (r_g)$ | Measured Ratio $\Delta w_n / \Delta w_{n-1}$ | Kerr Prediction $e^{-\gamma_L}$ | Error vs. Theory | Peak Radiance $I_{\mathrm{peak}}$ |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **$a_* = +0.9$** | **Prograde ($\alpha < 0$)** | $n=1$ | $[-3.77890806, -3.08535260]$ | $6.935555 \times 10^{-1}$ | — | — | — | $2.208992$ |
| **$a_* = +0.9$** | **Prograde ($\alpha < 0$)** | $n=2$ | $[-2.94453894, -2.91614500]$ | $2.839394 \times 10^{-2}$ | $0.040940$ | $0.047122$ | $-13.1\%$ (finite ISCO) | $1.510502$ |
| **$a_* = +0.9$** | **Prograde ($\alpha < 0$)** | $n=3$ | $[-2.90804790, -2.90672060]$ | $1.327299 \times 10^{-3}$ | **$0.046746$** | **$0.047122$** | **$-0.80\%$** | $1.478634$ |
| **$a_* = +0.9$** | **Prograde ($\alpha < 0$)** | $n=4$ | **UNRESOLVED** (not probed at $\mathrm{rtol}=10^{-10}$) | **UNRESOLVED** | N/A | — | Step tolerance | — |
| **$a_* = +0.9$** | **Retrograde ($\alpha > 0$)** | $n=1$ | $[+6.83397002, +7.30080758]$ | $4.668376 \times 10^{-1}$ | — | — | — | $0.084807$ |
| **$a_* = +0.9$** | **Retrograde ($\alpha > 0$)** | $n=2$ | $[+6.77403657, +6.79127900]$ | $1.724243 \times 10^{-2}$ | $0.036935$ | $0.043835$ | $-15.7\%$ | $0.087320$ |
| **$a_* = +0.9$** | **Retrograde ($\alpha > 0$)** | $n=3$ | $[+6.77097429, +6.77175710]$ | $7.828127 \times 10^{-4}$ | **$0.045400$** | **$0.043835$** | **$+3.57\%$** | $0.086735$ |
| **$a_* = -0.9$** | **Retrograde ($\alpha < 0$)** | $n=1..3$ | Mirrored: $[-\alpha_{\mathrm{out}}, -\alpha_{\mathrm{in}}]$ | Identical to $+0.9$ Retrograde | Identical ($0.036935 \to 0.045400$) | $0.043835$ | $+3.57\%$ | $0.0848 \dots 0.0873$ |
| **$a_* = -0.9$** | **Prograde ($\alpha > 0$)** | $n=1..3$ | Mirrored: $[-\alpha_{\mathrm{out}}, -\alpha_{\mathrm{in}}]$ | Identical to $+0.9$ Prograde | Identical ($0.040940 \to 0.046746$) | $0.047122$ | $-0.80\%$ | $2.209 \dots 1.479$ |

- **Vertical Axis Note ($\alpha = 0$)**: For Kerr $a_* = \pm 0.9$ at $\theta_o = 75^\circ$, the vertical line $\alpha = 0$ intersects the upper shadow boundary at $\beta_{\mathrm{crit}}(\alpha=0) = +4.836326\, r_g$ ($x_c = 2.5585\, r_g$), shifted inward from the global vertical extremum $\beta_{\max} = +5.179995\, r_g$ (which sits at $\alpha \approx \pm 1.93\, r_g$).

### 3.3 2D Kerr Multi-Resolution Intensity & Integrated Flux ($a_* = \pm 0.9, \theta_o = 75^\circ$, `OPTICALLY_THIN`)

| Config | Resolution | Shadow Fraction | Disk Fraction | Dominant Order Counts $(0/1/2/\ge 3)$ | Max Radiance $(I_0 / I_1 / I_2)$ | Integrated Flux $(F_0 / F_1 / F_2)$ | $F_1 / F_0$ | $F_2 / F_1$ (2D Sub-Pixel) | Peak Ratio $I_2 / I_1$ |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **$a_* = +0.9$** | $64 \times 64$ ($10.48\,\mathrm{s}$) | $0.06543$ | $0.75269$ | $3076 / 6 / 1 / 0$ | $8.0120 / 1.2325 / 0.7232$ | $147.956 / 0.4883 / 0.0875$ | $0.003300$ | $0.17913$ | $0.5868$ |
| **$a_* = +0.9$** | $128 \times 128$ ($42.09\,\mathrm{s}$) | $0.06659$ | $0.75928$ | $12412 / 24 / 4 / 0$ | $8.0707 / 1.9303 / 1.1669$ | $147.468 / 0.6176 / 0.0820$ | $0.004188$ | $0.13284$ | $0.6045$ |
| **$a_* = -0.9$** | $64 \times 64$ ($10.98\,\mathrm{s}$) | $0.06543$ | $0.75269$ | $3076 / 6 / 1 / 0$ | $8.0120 / 1.2325 / 0.7232$ | $147.956 / 0.4883 / 0.0875$ | $0.003300$ | $0.17913$ | $0.5868$ |
| **$a_* = -0.9$** | $128 \times 128$ ($46.78\,\mathrm{s}$) | $0.06659$ | $0.75928$ | $12412 / 24 / 4 / 0$ | $8.0707 / 1.9303 / 1.1669$ | $147.468 / 0.6176 / 0.0820$ | $0.004188$ | $0.13284$ | $0.6045$ |

- Notice why $F_2 / F_1$ on $64\times 64$ and $128\times 128$ full-FOV 2D grids exceeds the asymptotic 1D critical-curve value ($\sim 0.047$ prograde, $\sim 0.044$ retrograde): on Kerr prograde disks with $r_{\mathrm{ISCO}} = 2.32\, r_g$, the `n=1` ring lies largely inside the `n=0` direct image silhouette (`dominant_order = 0`), leaving only `24` un-occulted `dominant_order = 1` pixels and `4` sub-pixel-aliased `dominant_order = 2` pixels at $128 \times 128$.

---

## 4. Flux vs. Radiance Audit & Corrected Equations

### 4.1 Audit Finding
Prior to this correction, `trace_single_imaging_ray` evaluated:
$$I_{\mathrm{obs,old}} = g^4\, F_{\mathrm{emit}}$$
directly multiplying the Page–Thorne surface radiant energy flux $F_{\mathrm{emit}}$ by $g^4$ without converting emitted surface flux to local rest-frame bolometric radiance (specific intensity) $I_{\mathrm{emit}}$.

### 4.2 Emission Law, Conversion & Dimensional Consistency
1. **Assumed Angular Distribution**: Isotropic (**Lambertian**) emission over the upper local comoving hemisphere ($\theta_{\mathrm{em}} \in [0, \pi/2], \phi_{\mathrm{em}} \in [0, 2\pi)$), where $I_{\mathrm{emit}}$ is independent of emission angle $\theta_{\mathrm{em}}$:
   $$F_{\mathrm{emit}}(r) = \int_0^{2\pi} d\phi_{\mathrm{em}} \int_0^{\pi/2} I_{\mathrm{emit}}(r) \cos\theta_{\mathrm{em}} \sin\theta_{\mathrm{em}}\, d\theta_{\mathrm{em}} = \pi\, I_{\mathrm{emit}}(r)$$
   Therefore (`calculate_lambertian_bolometric_radiance`):
   $$I_{\mathrm{emit}}(r) = \frac{F_{\mathrm{emit}}(r)}{\pi}$$
2. **Relativistic Transformation (Liouville's Theorem)**: Because $I_\nu / \nu^3$ is conserved along null geodesics and $g = \nu_{\mathrm{obs}} / \nu_{\mathrm{emit}}$ is dimensionless:
   $$I_{\mathrm{obs}} = g^4\, I_{\mathrm{emit}} = g^4\, \frac{F_{\mathrm{emit}}(r)}{\pi}$$
3. **Dimensional Verification**:
   - $F_{\mathrm{emit}}$: $[\mathrm{W\,m^{-2}}]$ (radiant exitance / flux per unit proper disk area)
   - $\pi$: $[\mathrm{sr}]$ (projected hemisphere solid angle)
   - $I_{\mathrm{emit}} = F_{\mathrm{emit}}/\pi$: $[\mathrm{W\,m^{-2}\,sr^{-1}}]$ (bolometric radiance)
   - $I_{\mathrm{obs}} = g^4 I_{\mathrm{emit}}$: $[\mathrm{W\,m^{-2}\,sr^{-1}}]$ (observed bolometric radiance)
4. **Optical-Depth Attenuation & No Double Counting**:
   - Each transverse equatorial disk crossing ($|v_\theta| > 10^{-7}$ inside $[r_{\mathrm{in}}, r_{\mathrm{out}}]$) advances the integrator strictly past the event (`g_cur = t_ev + 1e-4`), guaranteeing each encounter is recorded once.
   - Under `SEMI_TRANSPARENT` optical depth $\tau$ across crossings $k = 0, \dots, m-1$ ordered observer-to-emitter:
     $$I_{\mathrm{obs}} = \sum_{k=0}^{m-1} e^{-k\tau}\, g_k^4\, \frac{F_{\mathrm{emit}}(r_k)}{\pi}$$
   - Verified limits (`test_day15_radiative_transfer_opacity_limits`): $\tau = 0 \implies I_{\mathrm{thin}}$ ($< 10^{-7}$) and $\tau = 50 \implies I_{\mathrm{opaque}}$ ($< 10^{-7}$).

---

## 5. Explicitly Unresolved Numerical Results & Scientific Limitations

1. **Schwarzschild $n \ge 4$ at Default Solver Tolerance ($\mathrm{rtol}=10^{-7}$)**: Unresolved ($n=4$ falls below ODE truncation error). Tightening to $\mathrm{rtol}=10^{-10}, \mathrm{atol}=10^{-12}, \gamma_{\max}=50$ resolves $n=4$ with $\Delta w_4 / \Delta w_3 = 0.043202$, whereas **$n \ge 5$ ($\delta b \sim 2.4 \times 10^{-7}\, r_g$) remains unresolved**.
2. **Extended Disk $n=4$ at $\mathrm{rtol}=10^{-9}$**: Numerical phase drift at $\gamma \gtrsim 15$ reduces accuracy on $[6, 45]\, r_g$; $\mathrm{rtol}=10^{-10}$ restores resolution.
3. **Kerr $n \ge 4$**: Not probed/unresolved in the $\mathrm{rtol}=10^{-9}$ Kerr 1D scan; requires higher-precision integration ($\mathrm{rtol} \le 10^{-10}$) and ultra-fine critical-curve localization.
4. **Full-FOV 2D Higher-Order Rings ($n \ge 3$)**: Explicitly unresolved ($0$ pixels) at $64 \times 64$, $128 \times 128$, and $256 \times 256$ over $[-12, 12] \times [-10, 10]\, r_g$ because $\Delta w_3 \sim 10^{-4}\, r_g \ll \Delta\beta_{256} = 0.0784\, r_g$.
5. **Astrophysical Idealizations**: Assumes an infinitesimally thin equatorial disk ($z = 0$), stationary distant observer, isotropic Lambertian emission (neglecting limb darkening/brightening $f(\mu_{\mathrm{em}})$), vacuum Kerr metric (no disk self-gravity or magnetic fields), and no volumetric synchrotron emission/absorption or Compton scattering.

# EVENT HORIZON — Scientific Foundations
## Advanced Strong Gravitational Lensing: Singular Isothermal Sphere (SIS) Model

---

### 1. Strong Gravitational Lensing Overview

In General Relativity, when background light passes through the strong gravitational field of an intervening astronomical structure (a massive galaxy or galaxy cluster), the spacetime curvature deflects light rays sufficiently to produce multiple discrete images, highly magnified arcs, and complete Einstein rings. This regime is known as **strong gravitational lensing**.

While Day 7 investigated the point-mass (Schwarzschild) lens—an idealized representation of isolated, compact bodies such as stars and black holes—Day 8 extends the physics engine to extended mass distributions using the **Singular Isothermal Sphere (SIS)** model. The SIS is the foundational astrophysical paradigm for modeling the mass distribution and gravitational lensing of elliptical and spiral galaxies with flat rotation curves.

---

### 2. Physical Foundations & Mass Density Profile

#### 2.1. Hydrostatic Equilibrium & Isothermal Gas Analogy
An isothermal sphere describes a self-gravitating, spherically symmetric ensemble of collisionless particles (stars and cold dark matter) with an isotropic velocity dispersion tensor $\sigma_{ij} = \sigma_v^2 \delta_{ij}$, corresponding to a uniform "temperature" or 1D velocity dispersion $\sigma_v$:

$$p(r) = \rho(r) \sigma_v^2$$

The condition for hydrostatic equilibrium under Newtonian gravity is:

$$\frac{dp}{dr} = -\frac{G M(r) \rho(r)}{r^2}$$

Differentiating and seeking a scale-free power-law solution $\rho(r) \propto r^{-2}$ yields the unique **Singular Isothermal Sphere 3D density profile**:

$$\rho(r) = \frac{\sigma_v^2}{2\pi G r^2} \quad [\text{kg/m}^3]$$

where:
* $\sigma_v$: one-dimensional line-of-sight velocity dispersion in $\text{m/s}$
* $G = 6.67430 \times 10^{-11}\ \text{m}^3\ \text{kg}^{-1}\ \text{s}^{-2}$ (Newtonian gravitational constant)
* $r$: physical radius from the galaxy center in meters

#### 2.2. Enclosed 3D Mass & Flat Rotation Curves
Integrating $\rho(r)$ within a sphere of radius $r$:

$$M(r) = \int_0^r 4\pi r'^2 \rho(r')\, dr' = \frac{2 \sigma_v^2}{G} r \quad [\text{kg}]$$

The circular orbital velocity $v_c(r)$ of test particles orbiting within this potential is:

$$v_c(r) = \sqrt{\frac{G M(r)}{r}} = \sqrt{2} \sigma_v = \text{constant}$$

This directly reproduces the celebrated empirical property of astronomical galaxies: **flat rotation curves** at large radii, providing foundational evidence for dark matter halos.

---

### 3. Surface Mass Density & Deflection Angles

#### 3.1. Projected Surface Mass Density $\Sigma(\xi)$
Under the thin-lens approximation, the 3D density $\rho(r)$ is projected along the line-of-sight coordinate $z$:

$$\Sigma(\xi) = \int_{-\infty}^{+\infty} \rho\left(\sqrt{\xi^2 + z^2}\right)\, dz = \frac{\sigma_v^2}{2\pi G} \int_{-\infty}^{+\infty} \frac{dz}{\xi^2 + z^2} = \frac{\sigma_v^2}{2 G \xi} \quad [\text{kg/m}^2]$$

where $\xi$ is the physical impact parameter (radius in the lens plane).

The enclosed 2D cylindrical mass $M_\mathrm{2D}(\xi)$ within radius $\xi$ is:

$$M_\mathrm{2D}(\xi) = \int_0^\xi 2\pi \xi' \Sigma(\xi')\, d\xi' = \frac{\pi \sigma_v^2}{G} \xi \quad [\text{kg}]$$

#### 3.2. Physical Deflection Angle $\hat{\alpha}$
In General Relativity, the physical deflection angle for a circularly symmetric mass distribution is:

$$\hat{\alpha}(\xi) = \frac{4 G M_\mathrm{2D}(\xi)}{c^2 \xi} = \frac{4 G}{c^2 \xi} \left(\frac{\pi \sigma_v^2 \xi}{G}\right) = 4\pi \left(\frac{\sigma_v}{c}\right)^2 \quad [\text{radians}]$$

**Crucial Physical Discovery**:
Unlike a point-mass lens where the deflection $\hat{\alpha} = \frac{4GM}{c^2 b}$ scales inversely with impact parameter, **the physical deflection angle of an SIS is strictly constant**:

$$\hat{\alpha} = 4\pi \left(\frac{\sigma_v}{c}\right)^2 = \text{constant}$$

Every light ray passing through the lens is deflected toward the center by the identical angle, irrespective of its distance from the core.

#### 3.3. Reduced Deflection Angle $\alpha_\mathrm{red}$
In thin-lens geometry, the reduced deflection angle in the observer's sky is related to the physical deflection by the angular-diameter distance ratio:

$$\alpha_\mathrm{red} = \frac{D_{LS}}{D_S} \hat{\alpha} = 4\pi \left(\frac{\sigma_v}{c}\right)^2 \frac{D_{LS}}{D_S} \quad [\text{radians}]$$

where:
* $D_L$: observer-to-lens distance
* $D_S$: observer-to-source distance
* $D_{LS}$: lens-to-source distance

---

### 4. SIS Einstein Angular and Physical Radii

Because $\alpha_\mathrm{red}$ is constant across the entire lens plane, the reduced deflection angle is identically equal to the **SIS Einstein angular radius $\theta_E$**:

$$\theta_E = \alpha_\mathrm{red} = 4\pi \left(\frac{\sigma_v}{c}\right)^2 \frac{D_{LS}}{D_S} \quad [\text{radians}]$$

The physical Einstein radius $R_E$ in the transverse lens plane is:

$$R_E = D_L \theta_E = 4\pi \left(\frac{\sigma_v}{c}\right)^2 \frac{D_L D_{LS}}{D_S} \quad [\text{meters}]$$

**Galactic Benchmark**:
For an early-type galaxy with velocity dispersion $\sigma_v = 200\ \text{km/s} = 200\,000\ \text{m/s}$ at cosmological distances $D_L = 1\ \text{Gpc}$, $D_S = 2\ \text{Gpc}$, $D_{LS} = 1\ \text{Gpc}$ ($D_{LS} / D_S = 0.5$):

$$\theta_E = 4\pi \left(\frac{200\,000}{299\,792\,458}\right)^2 \times 0.5 \approx 2.796395 \times 10^{-6}\ \text{rad} \approx 0.5768''$$
$$R_E = D_L \theta_E \approx 1\ \text{Gpc} \times 2.7964 \times 10^{-6} \approx 8.6288 \times 10^{19}\ \text{m} \approx 2.796\ \text{kpc}$$

---

### 5. The One-Dimensional SIS Lens Equation

The one-dimensional signed gravitational lens equation for true source position $\beta$ and observed image position $\theta$ is:

$$\beta = \theta - \theta_E \operatorname{sgn}(\theta)$$

where:
$$\operatorname{sgn}(\theta) = \begin{cases} +1 & \text{if } \theta > 0 \\ -1 & \text{if } \theta < 0 \end{cases}$$

#### 5.1. Regimes of Image Multiplicity
1. **Strong-Lensing Multiple-Image Regime ($0 < |\beta| < \theta_E$)**:
   The source lies inside the Einstein radius. Two physical images are formed on opposite sides of the lens:
   * **Outer Image** (on the same side as the source):
     $$\theta_\mathrm{outer} = \beta + \operatorname{sgn}(\beta) \theta_E \quad (|\theta_\mathrm{outer}| > \theta_E)$$
   * **Inner Image** (on the opposite side of the lens):
     $$\theta_\mathrm{inner} = \beta - \operatorname{sgn}(\beta) \theta_E \quad (|\theta_\mathrm{inner}| < \theta_E)$$
   * **Fixed Separation**:
     $$\Delta\theta = |\theta_\mathrm{outer} - \theta_\mathrm{inner}| = 2\theta_E = \text{constant!}$$
     In an SIS lens, the angular separation between the two images is always exactly $2\theta_E$, independent of the source position $\beta$.

2. **Weak-Lensing Single-Image Regime ($|\beta| > \theta_E$)**:
   The source lies outside the Einstein radius. Only **one physical image** exists:
   $$\theta_\mathrm{outer} = \beta + \operatorname{sgn}(\beta) \theta_E$$
   The second candidate root $\theta = \beta - \operatorname{sgn}(\beta) \theta_E$ would have a sign conflicting with the inward deflection direction (requiring unphysical repulsive gravity). Hence, no secondary image forms.

3. **Critical Cutoff Boundary ($|\beta| = \theta_E$)**:
   Exactly one physical image at $\theta = 2\beta$. The candidate secondary root falls exactly at the coordinate origin $\theta = 0$, where the density diverges to infinity; the central mass singularity absorbs/scatters light, preventing image formation.

4. **Perfect Alignment ($\beta = 0$)**:
   Rotational symmetry around the optical axis projects the point source into a complete, unbroken circular **Einstein ring** of angular radius $|\theta| = \theta_E$.

---

### 6. Magnification and Image Parity

The Jacobian matrix $J = \frac{\partial \boldsymbol{\beta}}{\partial \boldsymbol{\theta}}$ for an axisymmetric lens in polar coordinates $(\theta, \phi)$ has eigenvalues:
* Radial eigenvalue: $\lambda_r = \frac{d\beta}{d\theta} = \frac{d}{d\theta} (\theta - \theta_E \operatorname{sgn}(\theta)) = 1$
* Tangential eigenvalue: $\lambda_t = \frac{\beta}{\theta} = 1 - \frac{\theta_E}{|\theta|}$

The Jacobian determinant is:

$$\det J = \lambda_r \lambda_t = 1 - \frac{\theta_E}{|\theta|}$$

The local flux magnification is the reciprocal of the Jacobian determinant:

$$\mu(\theta) = \frac{1}{\det J} = \frac{1}{1 - \theta_E / |\theta|} = \frac{|\theta|}{|\theta| - \theta_E}$$

#### 6.1. Outer Image ($\theta_\mathrm{outer} = \beta + \operatorname{sgn}(\beta)\theta_E$)
Because $|\theta_\mathrm{outer}| = |\beta| + \theta_E > \theta_E$:

$$\mu_\mathrm{outer} = \frac{|\beta| + \theta_E}{(|\beta| + \theta_E) - \theta_E} = 1 + \frac{\theta_E}{|\beta|} > 1 \quad (\text{positive parity, non-inverted})$$

#### 6.2. Inner Image ($\theta_\mathrm{inner} = \beta - \operatorname{sgn}(\beta)\theta_E$, when $0 < |\beta| < \theta_E$)
Because $|\theta_\mathrm{inner}| = \theta_E - |\beta| < \theta_E$:

$$\mu_\mathrm{inner} = \frac{\theta_E - |\beta|}{(\theta_E - |\beta|) - \theta_E} = -\left(\frac{\theta_E}{|\beta|} - 1\right) = 1 - \frac{\theta_E}{|\beta|} < 0 \quad (\text{negative parity, inverted})$$

#### 6.3. Total Magnification
The total observed flux magnification $\mu_\mathrm{total}$ is the sum of the absolute magnifications of all physical images:

$$\mu_\mathrm{total} = \sum_i |\mu_i| = \begin{cases} \mu_\mathrm{outer} + |\mu_\mathrm{inner}| = \left(1 + \frac{\theta_E}{|\beta|}\right) + \left(\frac{\theta_E}{|\beta|} - 1\right) = \frac{2\theta_E}{|\beta|} & \text{for } 0 < |\beta| < \theta_E \\ \mu_\mathrm{outer} = 1 + \frac{\theta_E}{|\beta|} & \text{for } |\beta| \ge \theta_E \\ +\infty & \text{for } \beta = 0 \end{cases}$$

At exact alignment ($\beta \to 0$), geometric optics predicts infinite magnification ($\mu_\mathrm{total} \to \infty$). In reality, finite astrophysical source size and wave-optical diffraction limit the observed magnification to a large but finite peak.

---

### 7. Critical Curves and Caustics

In gravitational lensing:
* **Critical Curves**: Loci in the **image plane** ($\boldsymbol{\theta}$) where the Jacobian determinant vanishes ($\det J = 0$), producing formal infinite magnification.
* **Caustics**: Loci in the **source plane** ($\boldsymbol{\beta}$) obtained by mapping the critical curves through the lens equation ($\boldsymbol{\beta} = \boldsymbol{\theta} - \boldsymbol{\alpha}(\boldsymbol{\theta})$).

#### 7.1. Tangential Critical Curve & Caustic
Vanishing tangential eigenvalue:

$$\lambda_t = 0 \implies 1 - \frac{\theta_E}{|\theta|} = 0 \implies |\theta| = \theta_E$$

In the image plane, the **tangential critical curve** is a circle of radius $\theta = \theta_E$ (the Einstein ring).
Mapping $|\theta| = \theta_E$ to the source plane:

$$\beta = \theta_E - \theta_E \operatorname{sgn}(\theta) = 0$$

The tangential critical curve collapses to a single **point caustic** located directly on the optical axis at $\beta = 0$. When a source crosses $\beta = 0$, the number of images changes topology into an Einstein ring.

#### 7.2. Absence of a Radial Critical Curve
The radial eigenvalue is:

$$\lambda_r = \frac{d\beta}{d\theta} = 1 \quad (\text{for all } \theta \neq 0)$$

Because $\lambda_r = 1$ is strictly non-zero everywhere away from the central origin, **an ideal SIS possesses NO radial critical curve and NO radial caustic**. Any claim of a non-zero radial critical curve in an ideal SIS is scientifically incorrect.

---

### 8. Rigorous Comparison: Point-Mass vs SIS Lensing

| Physical Property | Point-Mass (Schwarzschild) Lens | Singular Isothermal Sphere (SIS) Lens |
| :--- | :--- | :--- |
| **Astrophysical Model** | Compact body (star, black hole) | Extended galactic halo (stars + dark matter) |
| **Physical Deflection $\hat{\alpha}$** | Variable: $\hat{\alpha} = \frac{4GM}{c^2 b} \propto \frac{1}{b}$ | Constant: $\hat{\alpha} = 4\pi \left(\frac{\sigma_v}{c}\right)^2$ |
| **Lens Equation** | $\beta = \theta - \frac{\theta_E^2}{\theta}$ (quadratic) | $\beta = \theta - \theta_E \operatorname{sgn}(\theta)$ (piecewise linear) |
| **Image Multiplicity** | Always **2 images** for any $\beta \neq 0$ | **2 images** for $|\beta| < \theta_E$; **1 image** for $|\beta| \ge \theta_E$ |
| **Image Separation $\Delta\theta$** | $\sqrt{\beta^2 + 4\theta_E^2} > 2\theta_E$ (source-dependent) | Strictly constant: $\Delta\theta = 2\theta_E$ |
| **Total Magnification** | $\mu_\mathrm{tot} = \frac{u^2 + 2}{u\sqrt{u^2 + 4}} \quad (u = |\beta|/\theta_E)$ | $\mu_\mathrm{tot} = \frac{2\theta_E}{|\beta|}$ (for $u < 1$); $1 + \frac{1}{u}$ (for $u \ge 1$) |
| **Demagnification of Inner Image** | Continuous: $\mu_- \to 0$ as $u \to \infty$ | Discontinuous cutoff: inner image vanishes at $u = 1$ |
| **Tangential Critical Curve** | Circle at $|\theta| = \theta_E$ | Circle at $|\theta| = \theta_E$ |
| **Caustic** | Point caustic at $\beta = 0$ | Point caustic at $\beta = 0$ |
| **Radial Critical Curve** | None (away from origin) | None (away from origin) |
| **Einstein Ring ($\beta = 0$)** | Circle at $|\theta| = \theta_E$, $\mu \to \infty$ | Circle at $|\theta| = \theta_E$, $\mu \to \infty$ |

---

### 9. Model Assumptions & Limitations

1. **Central Density Singularity**: The SIS assumes $\rho(r) \propto r^{-2}$ down to $r = 0$, giving an infinite central volume density. Real galaxies exhibit finite core radii $r_\mathrm{core}$ (Non-Singular Isothermal Sphere) or central supermassive black holes.
2. **Infinite Total Extent**: Integrating $\rho(r)$ to infinity gives unbounded mass ($M(R) \propto R$). Realistic galactic models truncate at the virial radius $r_{200}$ or incorporate Navarro-Frenk-White (NFW) profiles.
3. **Spherical Symmetry & Zero Ellipticity**: Real elliptical lenses possess non-zero ellipticity (Singular Isothermal Ellipsoid, SIE) and external shear $\gamma$ from surrounding clusters, which break circular symmetry to produce 4 images (quads) and astroid caustics.
4. **Thin-Lens Approximation**: Assumes the lensing galaxy's line-of-sight thickness is negligible relative to cosmological distances $D_L, D_S, D_{LS}$.
5. **Geometric Optics Approximation**: Assumes zero photon wavelength ($\lambda \to 0$), neglecting diffraction and wave interference near caustics.

---

### 10. References & Theoretical Context

1. **Schneider, P., Ehlers, J., & Falco, E. E. (1992)**. *Gravitational Lenses*. Springer-Verlag.
2. **Narayan, R., & Bartelmann, M. (1996)**. *Lectures on Gravitational Lensing*. arXiv:astro-ph/9606001.
3. **Binney, J., & Tremaine, S. (2008)**. *Galactic Dynamics* (2nd ed.). Princeton University Press.
4. **Keeton, C. R. (2001)**. *Computational Methods for Gravitational Lensing*. arXiv:astro-ph/0102340.


# EVENT HORIZON — Scientific Foundations
## Gravitational Lensing Foundations for Schwarzschild Spacetimes

---

### 1. Introduction: Physical Meaning of Gravitational Lensing

In General Relativity, mass curves the surrounding spacetime geometry. When light from a distant background source passes near a massive object (a star, galaxy, or black hole), its path is bent by the curvature of spacetime. This phenomenon—**gravitational lensing**—acts as a cosmic natural lens, shifting the observed angular positions of background sources, distorting their morphology, splitting their light into multiple images, and magnifying their apparent brightness.

Unlike an optical glass lens, which refracts light through a material refractive index $n(x)$, a gravitational lens deflects light because the Riemannian null geodesics ($ds^2 = 0$) in curved spacetime bend toward the gravitating mass.

---

### 2. Weak-Field Light Deflection

#### 2.1. Einstein's Linear Formula (First-Order Deflection)
For a light ray grazing a point-mass or spherically symmetric lens of mass $M$ with impact parameter $b \gg r_s = \frac{2GM}{c^2}$, Einstein's 1915 geometric optics formula gives the asymptotic deflection angle $\hat{\alpha}$:

$$\hat{\alpha}_1 = \frac{4 G M}{b c^2} = \frac{2 r_s}{b} \quad [\text{radians}]$$

where:
* $G = 6.67430 \times 10^{-11}\ \text{m}^3\ \text{kg}^{-1}\ \text{s}^{-2}$ (Newtonian gravitational constant)
* $c = 299\,792\,458\ \text{m/s}$ (speed of light in vacuum)
* $r_s = \frac{2 G M}{c^2}$ (Schwarzschild radius)
* $b = \frac{c L}{E}$ (impact parameter: asymptotic perpendicular distance of the light ray from the lens center)

**The Historical 1919 Solar Eclipse Benchmark**:
For the Sun ($M_\odot = 1.98847 \times 10^{30}\ \text{kg}$, $R_\odot = 6.9634 \times 10^8\ \text{m}$):
$$r_{s,\odot} \approx 2953.339\ \text{m}$$
$$\hat{\alpha}_\odot = \frac{2 \times 2953.339\ \text{m}}{6.9634 \times 10^8\ \text{m}} \approx 8.4828 \times 10^{-6}\ \text{rad} \approx 1.7497'' \approx 1.75''$$
This is exactly twice the Newtonian corpuscular deflection predicted by Soldner in 1801 ($\hat{\alpha}_\mathrm{Newton} = \frac{2GM}{bc^2} \approx 0.875''$), confirming the spatial curvature contribution predicted by Einstein.

#### 2.2. Second-Order Asymptotic Schwarzschild Deflection
Carrying the Schwarzschild geodesic perturbation theory to post-post-Newtonian order in the expansion parameter $\epsilon = \frac{r_s}{b}$ yields:

$$\hat{\alpha}_2 = \frac{2 r_s}{b} + \frac{15\pi}{16} \left(\frac{r_s}{b}\right)^2 + O\left(\left(\frac{r_s}{b}\right)^3\right)$$

The second-order term $+\frac{15\pi}{16} \left(\frac{r_s}{b}\right)^2$ is the leading nonlinear curvature correction.
For a $10\ M_\odot$ black hole ($r_s \approx 29\,533.39\ \text{m}$) grazed at $b = 1000\, r_s$ ($\epsilon = 10^{-3}$):
* Leading order: $\hat{\alpha}_1 = 0.0020000000\ \text{rad}$
* Second-order correction: $\frac{15\pi}{16} \times 10^{-6} \approx 2.94524 \times 10^{-6}\ \text{rad}$
* Total second-order deflection: $\hat{\alpha}_2 \approx 0.0020029452\ \text{rad}$
* Relative increase: $\frac{15\pi}{32} \times 10^{-3} \approx 0.14726\%$

---

### 3. Strong-Field Limitations

Both $\hat{\alpha}_1$ and $\hat{\alpha}_2$ are **asymptotic weak-field approximations** valid only when $b \gg r_s$.
They fail completely in the strong-field regime:
1. **Critical Impact Parameter**:
   $$b_\mathrm{critical} = \frac{3\sqrt{3}}{2} r_s \approx 2.598076\, r_s$$
   As $b \to b_\mathrm{critical}^+$, the actual deflection angle diverges logarithmically:
   $$\hat{\alpha}(b) \to -\bar{a} \ln\left(\frac{b}{b_\mathrm{critical}} - 1\right) + \bar{b}$$
   Light rays loop around the photon sphere ($r_\mathrm{ph} = 1.5\, r_s$) multiple times before escaping to infinity.
2. **Photon Capture**:
   For $b < b_\mathrm{critical}$, light rays plunge through the event horizon into the singularity; no asymptotic deflection angle exists.
3. **Requirement**: The asymptotic formulas must never be used as substitutes for numerical geodesic integration (Day 6) when $b \lesssim 10\, r_s$.

---

### 4. Thin-Lens Geometry & The Einstein Radius

#### 4.1. Geometric Configuration and Assumptions
We consider a standard gravitational lensing configuration:
* **Observer** at $O$
* **Deflecting Lens** of mass $M$ at distance $D_L$ from $O$
* **Source** at distance $D_S$ from $O$
* **Lens-Source Separation** $D_{LS}$

```
               Source S (true position beta)
               *
              /|
             / |
            /  | 
  Image 1  /   |
    *     /    |
     \   /     |
      \ /      |
       * Lens L (distance D_L)
      /
     /
    /
   * Observer O (distance D_S to source plane)
```

**Underlying Assumptions**:
1. **Thin-Lens Approximation**: The deflection occurs abruptly across a thin lens plane perpendicular to the optical axis, since $r_s \ll D_L, D_S, D_{LS}$.
2. **Small-Angle Approximation**: All angular positions and deflection angles satisfy $\theta, \beta, \hat{\alpha} \ll 1\ \text{rad}$, allowing $\tan\theta \approx \theta$ and $\sin\theta \approx \theta$.
3. **Euclidean Thin-Lens Distance Consistency**: In non-expanding Euclidean space, $D_S = D_L + D_{LS}$ and $D_S > D_L$.

#### 4.2. Einstein Angular Radius $\theta_E$
The characteristic angular scale of gravitational lensing is the **Einstein angular radius**:

$$\theta_E = \sqrt{\frac{4 G M}{c^2} \frac{D_{LS}}{D_L D_S}} = \sqrt{\frac{2 r_s D_{LS}}{D_L D_S}} \quad [\text{radians}]$$

#### 4.3. Physical Einstein Radius $R_E$
The physical radius of the Einstein ring in the transverse lens plane at distance $D_L$ is:

$$R_E = D_L \times \theta_E = \sqrt{\frac{4 G M}{c^2} \frac{D_L D_{LS}}{D_S}} = \sqrt{\frac{2 r_s D_L D_{LS}}{D_S}} \quad [\text{meters}]$$

**Astrophysical Benchmark (Galactic Microlensing)**:
For a stellar-mass lens ($M = 1.0\ M_\odot$, $r_s \approx 2953.34\ \text{m}$) located in the Galactic disc ($D_L = 4\ \text{kpc}$) lensing a Galactic bulge star ($D_S = 8\ \text{kpc}$, $D_{LS} = 4\ \text{kpc}$):
$$\theta_E = \sqrt{\frac{2 \times 2953.34\ \text{m} \times 4\ \text{kpc}}{4\ \text{kpc} \times 8 \times 3.08568 \times 10^{19}\ \text{m}}} \approx 4.8916 \times 10^{-9}\ \text{rad} \approx 1.009\ \text{milliarcseconds (mas)}$$
$$R_E = D_L \times \theta_E \approx 6.0375 \times 10^{11}\ \text{m} \approx 4.036\ \text{Astronomical Units (AU)}$$

---

### 5. Point-Mass Lens Equation & Dual Image Solutions

#### 5.1. The Lens Equation
Using thin-lens geometry, the true angular position $\beta$ of the source is related to the apparent angular position $\theta$ of the image by:

$$\beta = \theta - \alpha(\theta)$$

where the reduced deflection angle is $\alpha(\theta) = \frac{D_{LS}}{D_S} \hat{\alpha}$.
Using the weak-field deflection $\hat{\alpha} = \frac{4GM}{bc^2}$ with impact parameter $b \approx D_L \theta$:

$$\alpha(\theta) = \frac{D_{LS}}{D_S} \frac{4 G M}{c^2 D_L \theta} = \frac{\theta_E^2}{\theta}$$

This gives the **point-mass gravitational lens equation**:

$$\beta = \theta - \frac{\theta_E^2}{\theta}$$

#### 5.2. Image Solutions
Multiplying by $\theta$ yields the quadratic equation:

$$\theta^2 - \beta \theta - \theta_E^2 = 0$$

The two real solutions are:

$$\theta_+ = \frac{\beta + \sqrt{\beta^2 + 4 \theta_E^2}}{2}$$
$$\theta_- = \frac{\beta - \sqrt{\beta^2 + 4 \theta_E^2}}{2}$$

#### 5.3. Mathematical & Physical Properties
1. **Opposite Parity & Sides**:
   $$\theta_+ \cdot \theta_- = -\theta_E^2$$
   The product of image coordinates is strictly negative, proving that the two images always appear on opposite sides of the optical axis.
2. **Physical Roles and Parity**:
   * **For $\beta > 0$**:
     - $\theta_+ > +\theta_E$: Outer image on the same side as the source ($|\theta_+| > \theta_E$, positive parity $\mu_+ > 1$).
     - $-\theta_E < \theta_- < 0$: Inner image on the opposite side of the lens ($|\theta_-| < \theta_E$, negative parity $\mu_- < 0$).
   * **For $\beta < 0$**:
     - $\theta_- < -\theta_E$: Outer image on the same side as the source ($|\theta_-| > \theta_E$, positive parity $\mu_- > 1$).
     - $0 < \theta_+ < +\theta_E$: Inner image on the opposite side of the lens ($|\theta_+| < \theta_E$, negative parity $\mu_+ < 0$).
   * In all cases, the outer image has $|\theta_\mathrm{outer}| > \theta_E$ and positive signed magnification, while the inner image has $|\theta_\mathrm{inner}| < \theta_E$ and negative signed magnification.
3. **Image Separation**:
   $$\Delta\theta = \theta_+ - \theta_- = \sqrt{\beta^2 + 4 \theta_E^2} \ge 2 \theta_E$$
   The angular separation between images is always greater than or equal to twice the Einstein radius ($2 \theta_E$).
4. **Numerical Stability**:
   To prevent catastrophic floating-point cancellation when $|\beta| \gg \theta_E$, our engine employs Vieta's relations:
   $$\text{For } \beta \ge 0: \quad \theta_+ = \frac{\beta + \sqrt{\beta^2 + 4\theta_E^2}}{2}, \quad \theta_- = -\frac{\theta_E^2}{\theta_+}$$
   $$\text{For } \beta < 0: \quad \theta_- = \frac{\beta - \sqrt{\beta^2 + 4\theta_E^2}}{2}, \quad \theta_+ = -\frac{\theta_E^2}{\theta_-}$$
   preserving lens residuals down to $10^{-18}\ \text{rad}$.
5. **Signed Magnifications & Parity**:
   The gravitational flux magnification of an image at $\theta$ from the Jacobian determinant is:
   $$\mu(\theta) = \left(\frac{\beta}{\theta} \frac{d\beta}{d\theta}\right)^{-1} = \frac{1}{1 - (\theta_E/\theta)^4}$$
   Using dimensionless source offset $u \equiv \frac{|\beta|}{\theta_E}$:
   $$\mu_\mathrm{outer} = +\left(\frac{u^2 + 2}{2 u \sqrt{u^2 + 4}} + \frac{1}{2}\right) > 1 \quad (\text{positive parity})$$
   $$\mu_\mathrm{inner} = -\left(\frac{u^2 + 2}{2 u \sqrt{u^2 + 4}} - \frac{1}{2}\right) < 0 \quad (\text{negative parity})$$
   $$\mu_\mathrm{total} = |\mu_+| + |\mu_-| = \mu_\mathrm{outer} + |\mu_\mathrm{inner}| = \frac{u^2 + 2}{u \sqrt{u^2 + 4}} > 1$$

---

### 6. Perfect Alignment & The Einstein Ring

When the source lies directly on the line of sight behind the lens ($\beta = 0$):
$$\theta_+ = +\theta_E, \quad \theta_- = -\theta_E$$

By axial symmetry around the optical axis, every radial plane is equivalent. The background point source is stretched into a continuous, complete circle of light in the sky: the **Einstein ring**, with angular radius $\theta = \theta_E$.

On the caustic ($\beta \to 0$, $u \to 0$), the geometric point-mass magnification formally diverges ($\mu \to \infty$). In reality, wave optics (diffraction) and the finite physical size of astrophysical sources prevent infinite magnification.

---

### 7. Fundamental Distinction: Einstein Ring vs Photon Ring

It is vital in relativistic astrophysics not to confuse the **Einstein ring** with the **photon ring** (or photon sphere):

| Property | Einstein Ring ($\theta_E, R_E$) | Black Hole Photon Ring ($r_\mathrm{ph}, b_\mathrm{crit}$) |
| :--- | :--- | :--- |
| **Origin** | Weak-field geometric gravitational lensing | Strong-field General Relativistic null geodesics |
| **Physical Radius** | $R_E = D_L \theta_E \sim 10^8 - 10^{12}\ \text{m}$ (Astronomical Units) | $r_\mathrm{ph} = 1.5\, r_s \sim 10^3 - 10^5\ \text{m}$ (Tens of kilometers) |
| **Impact Parameter** | $b \approx D_L \theta_E \gg r_s$ | $b_\mathrm{critical} = \frac{3\sqrt{3}}{2} r_s \approx 2.598\, r_s$ |
| **Distance Dependence** | **Extrinsic**: Depends directly on $D_L, D_S, D_{LS}$ | **Intrinsic**: Pure metric property, independent of distances |
| **Spacetime Region** | Asymptotic spatial exterior ($r \gg r_s$) | Boundary of the black hole shadow ($r \sim 1.5 - 3\, r_s$) |
| **Light Trajectories** | Slight deflection ($\hat{\alpha} \ll 1\ \text{rad}$) | Severe orbital winding ($n \to \infty$ revolutions) |

For a $10\ M_\odot$ black hole at $1\ \text{kpc}$:
* Its **photon sphere** is $r_\mathrm{ph} = 44.3\ \text{km}$.
* Its **Einstein radius** for a background star at $2\ \text{kpc}$ is $R_E \approx 954\,623\,125\ \text{km} \approx 6.38\ \text{AU}$.
The Einstein ring is more than **21 million times larger** than the photon sphere.

---

### 8. Scientific Comparison Against Day 6 Numerical Geodesics

We validated the analytical formulas against the high-precision Day 6 numerical null-geodesic engine (`simulate_photon_trajectory`, using DOP853 with adaptive step-size and continuous boundary event locators) for the canonical weak-field benchmark:
* **Mass**: $M = 10\ M_\odot = 1.98847 \times 10^{31}\ \text{kg}$
* **Impact Parameter**: $b = 1000\ r_s = 29\,533\,393.821\ \text{m}$
* **Boundary Radius**: $R_0 = 100\, b = 100\,000\ r_s \approx 2.9533 \times 10^9\ \text{m}$

#### Numerical Comparison Table:
| Quantity | Value | Description |
| :--- | :--- | :--- |
| **First-order $\hat{\alpha}_1$** | $0.0020000000\ \text{rad}$ | Einstein's linear formula ($2 r_s / b$) |
| **Second-order $\hat{\alpha}_2$** | $0.0020029452\ \text{rad}$ | Post-post-Newtonian asymptotic series |
| **Day 6 Numerical $\hat{\alpha}_\mathrm{num}$** | $0.0020029506\ \text{rad}$ | DOP853 numerical geodesic integration across $R_0$ |
| **Diff ($\hat{\alpha}_2 - \hat{\alpha}_1$)** | $+2.9452 \times 10^{-6}\ \text{rad}$ | Relativistic 2nd-order curvature term ($+0.147\%$) |
| **Diff ($\hat{\alpha}_\mathrm{num} - \hat{\alpha}_2$)** | $+5.3687 \times 10^{-9}\ \text{rad}$ | Finite-boundary truncation residual ($0.00027\%$) |

#### Why Finite-Boundary Numerical Results Differ from Asymptotic Expansions
The asymptotic formulas assume that photons start at mathematical infinity ($r \to \infty$) and escape to mathematical infinity ($r \to \infty$). In numerical simulation:
1. The photon is released at a finite radius $R_0 = 100\, b$ and terminates upon returning to $R_0$.
2. Across finite $R_0$, the net deflection is defined by subtracting the Euclidean chord angle $\Delta\phi_\mathrm{flat} = \pi - 2\arcsin(b/R_0)$.
3. Neglecting the weak exterior spacetime curvature from $R_0$ to $\infty$ leaves a residual truncation term of order $O(r_s / R_0) \sim 10^{-5} \times (r_s / b) \sim 10^{-8}\ \text{rad}$.
4. The numerical geodesic solver correctly captures higher-order $O((r_s/b)^3) \sim 10^{-9}\ \text{rad}$ terms.
The agreement between $\hat{\alpha}_2$ and $\hat{\alpha}_\mathrm{num}$ to within $5.37 \times 10^{-9}\ \text{rad}$ ($0.00027\%$) confirms both the numerical integrator accuracy and the analytical formulation.

---

### 9. Limitations & Future Extensions

1. **Point-Mass Lens Approximation**: Current formulations assume an isolated, uncharged Schwarzschild point mass. They do not yet account for extended mass distributions (singular isothermal spheres, Navarro-Frenk-White halo profiles) or external shear from host galaxy clusters.
2. **Kerr Metric Frame-Dragging**: The current model assumes zero angular momentum ($a = 0$). Rotating Kerr black holes break equatorial symmetry and induce parity-violating image shifts and frame-dragging astrometric deflections.
3. **Geometric Optics Approximation**: Assumes zero wavelength ($\lambda \to 0$). Near caustics and for micro-lensing of low-frequency radio/gravitational waves, wave optics (diffraction and interference) must be accounted for.
4. **Cosmological Angular Diameter Distances**: For cosmological redshifts ($z_L, z_S > 0.05$), the Euclidean distance relation $D_{LS} \approx D_S - D_L$ must be replaced by Robertson-Walker angular diameter distances $D_A(z)$.


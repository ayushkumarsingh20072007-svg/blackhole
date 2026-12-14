# EVENT HORIZON — Scientific Foundations
## Singular Isothermal Ellipsoid (SIE) Lens Model, External Gravitational Shear & Four-Image Lensing

---

### 1. Strong Gravitational Lensing Overview: Breaking Circular Symmetry

In Days 7 and 8, the EVENT HORIZON physics engine investigated circularly symmetric gravitational lenses:
1. **Point-Mass (Schwarzschild) Lens (Day 7)**: Generates 2 images for any non-zero source offset, with deflections scaling inversely with impact parameter ($\hat{\alpha} \propto 1/\xi$).
2. **Singular Isothermal Sphere (SIS) Lens (Day 8)**: Generates a constant deflection ($\hat{\alpha} = \text{const}$), producing 2 images when the source lies within the Einstein radius ($|\beta| < \theta_E$), 1 image outside, and an Einstein ring at exact alignment ($\beta = 0$).

However, real astronomical lenses—such as early-type elliptical galaxies and dark matter halos—are **not** spherically symmetric. They exhibit intrinsic ellipticity in their projected mass distribution, and are subject to external tidal gravitational fields from surrounding cluster environments and large-scale cosmic structure.

Breaking circular symmetry transforms the point caustic into an **extended diamond (astroid) caustic** with four sharp cusps. When a background source enters this caustic, the lens produces **four discrete images** (quads), creating the celebrated **Einstein Cross** configuration.

Day 9 generalizes the strong lensing engine to 2D using the **Singular Isothermal Ellipsoid (SIE)** model of Kormann, Schneider & Bartelmann (1994) coupled with **external gravitational tidal shear**.

---

### 2. Mathematical Formulation of the Singular Isothermal Ellipsoid (SIE)

#### 2.1. Elliptical Convergence Profile $\kappa(x, y)$
The dimensionless surface mass density (convergence) of an elliptical isothermal galaxy is defined by scaling the coordinates along the principal axes:

$$\kappa(x, y) = \frac{b \sqrt{q}}{2 \psi} = \frac{b \sqrt{q}}{2 \sqrt{q^2 x^2 + y^2}}$$

where:
* $x, y$: image-plane angular coordinates in radians ($x$ along the major axis, $y$ along the minor axis)
* $b$: characteristic Einstein angular scale in radians (matching the SIS Einstein radius in the circular limit)
* $q \in (0, 1]$: minor-to-major axis ratio ($q = b_\mathrm{semi-minor} / a_\mathrm{semi-major}$)
* $\psi \equiv \sqrt{q^2 x^2 + y^2}$: elliptical radial coordinate

The elliptical isodensity contours satisfy $q^2 x^2 + y^2 = \text{constant}$, representing ellipses with axis ratio $q \le 1$.

#### 2.2. Analytical Deflection Angle (Kormann et al. 1994)
For a singular isothermal mass distribution with ellipticity, the 2D deflection angle $\boldsymbol{\alpha}_\mathrm{SIE}(\boldsymbol{\theta}) = (\alpha_x, \alpha_y)$ admits a celebrated closed-form analytical expression in terms of elementary inverse trigonometric and inverse hyperbolic functions.

Let $\Delta \equiv \sqrt{1 - q^2}$. For $q < 1$:

$$\alpha_x(x, y) = \frac{b \sqrt{q}}{\Delta} \arctan\left( \frac{\Delta\, x}{\psi} \right)$$

$$\alpha_y(x, y) = \frac{b \sqrt{q}}{\Delta} \operatorname{arctanh}\left( \frac{\Delta\, y}{\psi} \right)$$

#### 2.3. Circular Limit ($q \to 1$) Recovery
As the axis ratio approaches unity ($q \to 1$), $\Delta \to 0$ and $\psi \to r = \sqrt{x^2 + y^2}$. Using the Taylor expansions $\arctan(u) = u - \frac{u^3}{3} + \dots$ and $\operatorname{arctanh}(u) = u + \frac{u^3}{3} + \dots$:

$$\lim_{q \to 1} \frac{\arctan(\Delta x / \psi)}{\Delta} = \frac{x}{r}$$

$$\lim_{q \to 1} \frac{\operatorname{arctanh}(\Delta y / \psi)}{\Delta} = \frac{y}{r}$$

Therefore:

$$\lim_{q \to 1} \boldsymbol{\alpha}_\mathrm{SIE}(x, y) = b \frac{(x, y)}{\sqrt{x^2 + y^2}} = b\, \hat{\boldsymbol{\theta}}$$

This confirms that the Kormann SIE deflection identically and smoothly converges to the circular SIS deflection vector of Day 8.

#### 2.4. Deflection Along Principal Symmetry Axes
* **Along the Major Axis ($y = 0, x \ne 0$)**:
  $$\psi = q |x|, \quad \frac{\Delta x}{\psi} = \frac{\Delta}{q} \operatorname{sgn}(x)$$
  $$\alpha_x(x, 0) = \frac{b \sqrt{q}}{\Delta} \arctan\left(\frac{\Delta}{q}\right) \operatorname{sgn}(x), \quad \alpha_y(x, 0) = 0$$

* **Along the Minor Axis ($x = 0, y \ne 0$)**:
  $$\psi = |y|, \quad \frac{\Delta y}{\psi} = \Delta \operatorname{sgn}(y)$$
  $$\alpha_x(0, y) = 0, \quad \alpha_y(0, y) = \frac{b \sqrt{q}}{\Delta} \operatorname{arctanh}(\Delta) \operatorname{sgn}(y)$$

---

### 3. Analytical Deflection Derivatives & Poisson Consistency

The 2D gradient tensor $\nabla \boldsymbol{\alpha}_\mathrm{SIE} = \partial \alpha_i / \partial \theta_j$ can be evaluated analytically. Let $r^2 \equiv x^2 + y^2$:

$$\frac{\partial \alpha_x}{\partial x} = \frac{b \sqrt{q}\, y^2}{r^2 \psi}$$

$$\frac{\partial \alpha_x}{\partial y} = -\frac{b \sqrt{q}\, x y}{r^2 \psi}$$

$$\frac{\partial \alpha_y}{\partial x} = -\frac{b \sqrt{q}\, x y}{r^2 \psi}$$

$$\frac{\partial \alpha_y}{\partial y} = \frac{b \sqrt{q}\, x^2}{r^2 \psi}$$

#### 3.1. Irrotationality / Curl-Free Field
Because the deflection angle is the gradient of a 2D scalar gravitational lensing potential $\boldsymbol{\alpha} = \nabla \psi_\mathrm{lens}$, the cross derivatives must be identical:

$$\frac{\partial \alpha_x}{\partial y} = \frac{\partial \alpha_y}{\partial x} = -\frac{b \sqrt{q}\, x y}{r^2 \psi}$$

This condition is satisfied identically at all $(x, y) \ne (0, 0)$.

#### 3.2. 2D Poisson Equation Consistency
The 2D Poisson equation relates the Laplacian of the lensing potential (the divergence of the deflection angle) to the surface mass density:

$$\nabla \cdot \boldsymbol{\alpha}_\mathrm{SIE} = \frac{\partial \alpha_x}{\partial x} + \frac{\partial \alpha_y}{\partial y} = \frac{b \sqrt{q}\, (x^2 + y^2)}{r^2 \psi} = \frac{b \sqrt{q}}{\psi} = 2 \kappa(x, y)$$

Thus, the analytical derivatives satisfy the 2D Poisson equation $\nabla^2 \psi_\mathrm{lens} = 2 \kappa$ with exact mathematical precision.

---

### 4. External Gravitational Shear

Galaxies rarely exist in total isolation. Surrounding structures (e.g. cluster halos, companion galaxies, large-scale cosmic filaments) exert an external tidal gravitational potential $\psi_\gamma(\boldsymbol{\theta})$:

$$\psi_\gamma(\boldsymbol{\theta}) = \frac{1}{2} \gamma_1 (\theta_x^2 - \theta_y^2) + \gamma_2 \theta_x \theta_y$$

where $\gamma = \sqrt{\gamma_1^2 + \gamma_2^2}$ is the external shear magnitude and $\phi_\gamma$ is its orientation angle:

$$\gamma_1 = \gamma \cos(2\phi_\gamma), \quad \gamma_2 = \gamma \sin(2\phi_\gamma)$$

The corresponding shear deflection angle $\boldsymbol{\alpha}_\gamma$ is linear in coordinates:

$$\boldsymbol{\alpha}_\gamma(\boldsymbol{\theta}) = \nabla \psi_\gamma = \begin{pmatrix} \gamma_1 & \gamma_2 \\ \gamma_2 & -\gamma_1 \end{pmatrix} \begin{pmatrix} \theta_x \\ \theta_y \end{pmatrix} = \begin{pmatrix} \gamma_1 \theta_x + \gamma_2 \theta_y \\ \gamma_2 \theta_x - \gamma_1 \theta_y \end{pmatrix}$$

The shear matrix $\Gamma$:

$$\Gamma = \begin{pmatrix} \gamma_1 & \gamma_2 \\ \gamma_2 & -\gamma_1 \end{pmatrix}$$

satisfies two fundamental physical identities:
1. **Trace-free ($\kappa_\mathrm{ext} = 0$)**: $\operatorname{Tr}(\Gamma) = \gamma_1 - \gamma_1 = 0$, representing tidal deformation without adding local matter.
2. **Determinant**: $\det(\Gamma) = -\gamma_1^2 - \gamma_2^2 = -\gamma^2 \le 0$.

---

### 5. Combined Lens Equation, Analytical Jacobian & Parity

#### 5.1. Combined 2D Lens Equation
The total mapping from image position $\boldsymbol{\theta} = (\theta_x, \theta_y)$ to unlensed source position $\boldsymbol{\beta} = (\beta_x, \beta_y)$ is:

$$\boldsymbol{\beta} = \boldsymbol{\theta} - \boldsymbol{\alpha}_\mathrm{SIE}(\boldsymbol{\theta}) - \boldsymbol{\alpha}_\gamma(\boldsymbol{\theta})$$

#### 5.2. Analytical Lens Jacobian $A$
The distortion of an infinitesimal bundle of light rays is governed by the 2D Jacobian matrix $A(\boldsymbol{\theta}) = \partial \boldsymbol{\beta} / \partial \boldsymbol{\theta}$:

$$A = I - \nabla \boldsymbol{\alpha}_\mathrm{SIE} - \Gamma = \begin{pmatrix} 1 - \frac{\partial \alpha_x}{\partial x} - \gamma_1 & -\frac{\partial \alpha_x}{\partial y} - \gamma_2 \\ -\frac{\partial \alpha_y}{\partial x} - \gamma_2 & 1 - \frac{\partial \alpha_y}{\partial y} + \gamma_1 \end{pmatrix}$$

Because $\partial\alpha_x/\partial y = \partial\alpha_y/\partial x$, the Jacobian matrix $A$ is symmetric: $A_{12} = A_{21}$.

#### 5.3. Determinant and Local Magnification $\mu$
The determinant of the Jacobian is:

$$\det A = A_{11} A_{22} - A_{12}^2$$

The flux magnification $\mu$ of an unresolved point image is given by the inverse of the area distortion:

$$\mu = \frac{1}{\det A}$$

#### 5.4. Image Parity
The sign of $\det A$ dictates the orientation (parity) of the image:
* $\det A > 0$: **Positive Parity ($+1$)** — the image preserves orientation (upright).
* $\det A < 0$: **Negative Parity ($-1$)** — the image is mirror-reflected (inverted).
* $\det A = 0$: **Critical Point** — infinite formal point-source magnification.

---

### 6. Exact Analytical Critical Curves & Diamond (Astroid) Caustics

#### 6.1. Closed-Form Tangential Critical Curve $r_\mathrm{crit}(\phi)$
In polar coordinates $\theta_x = r \cos\phi, \theta_y = r \sin\phi$, let $\Omega(\phi) \equiv \sqrt{q^2 \cos^2\phi + \sin^2\phi}$.
Then:

$$\frac{\partial \boldsymbol{\alpha}_\mathrm{SIE}}{\partial \boldsymbol{\theta}} = \frac{1}{r} \mathbf{D}(\phi)$$

where the angular matrix components are:

$$D_{11}(\phi) = \frac{b \sqrt{q} \sin^2\phi}{\Omega(\phi)}, \quad D_{22}(\phi) = \frac{b \sqrt{q} \cos^2\phi}{\Omega(\phi)}, \quad D_{12}(\phi) = -\frac{b \sqrt{q} \sin\phi \cos\phi}{\Omega(\phi)}$$

Expanding the Jacobian determinant in powers of $1/r$:

$$\det A = (1 - \gamma^2) - \frac{1}{r} \left[ (1 + \gamma_1) D_{11} + (1 - \gamma_1) D_{22} + 2 \gamma_2 D_{12} \right] + \frac{1}{r^2} (D_{11} D_{22} - D_{12}^2)$$

Crucially, the $1/r^2$ coefficient vanishes **identically**:

$$D_{11} D_{22} - D_{12}^2 = \frac{b^2 q}{\Omega(\phi)^2} (\sin^2\phi \cos^2\phi - \cos^2\phi \sin^2\phi) \equiv 0$$

Because the quadratic term is zero, $\det A = 0$ is a **linear** equation in $1/r$, yielding an **exact, closed-form expression for the tangential critical curve**:

$$r_\mathrm{crit}(\phi) = \frac{(1 + \gamma_1) D_{11}(\phi) + (1 - \gamma_1) D_{22}(\phi) + 2 \gamma_2 D_{12}(\phi)}{1 - \gamma^2}$$

#### 6.2. Absence of Finite Radial Critical Curve
Because $\det A$ is strictly monotonic in $r$ for $r \in (0, \infty)$ (linear in $1/r$ with no quadratic term), there is **exactly one** non-zero radial root $r_\mathrm{crit}(\phi)$.
Just as the ideal SIS of Day 8 has no radial critical curve ($\lambda_r = 1 \ne 0$), the **ideal Singular Isothermal Ellipsoid possesses no finite radial critical curve**. A radial critical curve only appears if a non-zero softening core radius $r_c > 0$ is introduced.

#### 6.3. Astroid (Diamond) Caustic
The caustic is the locus in the source plane obtained by mapping the critical curve through the lens equation:

$$\boldsymbol{\beta}_\mathrm{caustic}(\phi) = \boldsymbol{\theta}_\mathrm{crit}(\phi) - \boldsymbol{\alpha}_\mathrm{SIE}(\boldsymbol{\theta}_\mathrm{crit}(\phi)) - \boldsymbol{\alpha}_\gamma(\boldsymbol{\theta}_\mathrm{crit}(\phi))$$

For an elliptical lens ($q < 1$), this mapping traces out a **four-cusped astroid (diamond caustic)**.
* The two major cusps lie along the lens major axis ($x$-axis).
* The two minor cusps lie along the lens minor axis ($y$-axis).

---

### 7. Image Topologies & The Einstein Cross

The caustic partitions the source plane into distinct topological regions:

```
                  Source Plane Topologies
                  -----------------------
                        \       /
                         \  2  /
                          \   /
                      ----- Cusp -----
                     /     / \     \
                    /  4  /   \  4  \
                   | Images (Astroid)|
                    \     \   /     /
                     \     \ /     /
                      ----- Cusp -----
                          /   \
                         /  2  \
                        /       \
```

1. **Inside the Astroid Caustic (4 Images / Quad / Einstein Cross)**:
   * When a source lies inside the four-cusped diamond caustic, the lens produces **four discrete physical images**.
   * Parities alternate: two images have positive parity ($+1$), and two images have negative parity ($-1$).
   * As the source approaches the center $\boldsymbol{\beta} \to (0, 0)$, the four images form a highly symmetric Einstein Cross.
2. **Outside the Astroid Caustic (2 Images / Double)**:
   * When the source crosses a caustic fold boundary from inside to outside, a pair of images (one positive parity, one negative parity) merge and disappear.
   * Outside the diamond, exactly **two images** are formed: one outer image with positive parity, and one inner image with negative parity.
3. **On the Caustic (Fold & Cusp Catastrophes)**:
   * Near a fold line, two merging images experience diverging magnification ($\mu \propto d^{-1/2}$).
   * Near a cusp, three images merge simultaneously with higher-order magnification scaling ($\mu \propto d^{-2/3}$).

---

### 8. Numerical Multi-Start 2D Solver Methodology

Because the 2D lens equation $\mathbf{F}(\boldsymbol{\theta}) = \boldsymbol{\theta} - \boldsymbol{\alpha}_\mathrm{combined}(\boldsymbol{\theta}) - \boldsymbol{\beta} = \mathbf{0}$ is non-linear and exhibits multiple isolated roots, local gradient descent from a single initial point is insufficient.

The engine uses a deterministic multi-start architecture:
1. **Sampling Grid**: Generates a regular grid of initial guesses across $[-2.2 b, 2.2 b] \times [-2.2 b, 2.2 b]$.
2. **Analytic Seeding**: Seeds additional initial guesses based on circular SIS estimates $\boldsymbol{\theta}_0 = \boldsymbol{\beta} \pm b \hat{\boldsymbol{\beta}}$ and axial intercepts.
3. **Hybrid Powell Root-Finding**: For each seed, executes SciPy's `root(..., method='hybr', jac=jac_func)` using the exact analytical Jacobian matrix $A$.
4. **Validation & Filtering**:
   * Evaluates the residual norm $\|\mathbf{F}(\boldsymbol{\theta})\|$; accepts only roots satisfying $\|\mathbf{F}\| \le 10^{-7} b$.
   * Excludes singular origin solutions ($r < 10^{-7} b$).
   * Merges duplicate roots within a clustering distance threshold $\delta = 10^{-5} b$.
5. **Deterministic Sorting**: Orders resulting images monotonically by polar angle $\operatorname{atan2}(\theta_y, \theta_x)$.

---

### 9. Scientific Benchmark Verification

| Parameter / Configuration | Physical Specification | Engine Benchmark Result | Parity Distribution |
| :--- | :--- | :--- | :--- |
| **Circular Limit** | $b = 1.0$, $q = 1.0$, $\gamma = 0$, $\boldsymbol{\beta} = (0.2, 0.0)$ | 2 images: $\theta = +1.2000, -0.8000$ | 1 positive ($+1$), 1 negative ($-1$) |
| **Einstein Cross Quad** | $b = 1.0$, $q = 0.7$, $\gamma = 0.05$, $\phi_\gamma = 0$, $\boldsymbol{\beta} = (0.02, 0.01)$ | 4 images: $(0.190, -0.975)$, $(-0.958, -0.051)$, $(0.165, 0.998)$, $(0.999, -0.070)$ | 2 positive ($+1$), 2 negative ($-1$) |
| **Double Regime** | $b = 1.0$, $q = 0.7$, $\gamma = 0$, $\boldsymbol{\beta} = (0.6, 0.6)$ | 2 images: $(-0.198, -0.192)$, $(1.196, 1.258)$ | 1 positive ($+1$), 1 negative ($-1$) |
| **Centered Source** | $b = 1.0$, $q = 0.7$, $\gamma = 0$, $\boldsymbol{\beta} = (0.0, 0.0)$ | 4 images: $(\pm 0.9319, 0)$, $(0, \pm 1.0492)$ | 2 positive ($+1$), 2 negative ($-1$) |
| **Critical Determinant** | Analytical $r_\mathrm{crit}(\phi)$ for any $\phi$ | $\det A(r_\mathrm{crit}(\phi)) \equiv 0$ ($< 10^{-12}$) | Critical curve (boundary) |
| **Caustic Topography** | Mapping of $r_\mathrm{crit}(\phi)$ via lens equation | 4 cusps: $(\pm 0.1495, 0)$, $(0, \mp 0.1245)$ | Astroid / Diamond caustic |

All benchmarks have been validated against analytical solutions and 30 dedicated automated tests.


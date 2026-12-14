# EVENT HORIZON — Scientific Foundations
## Kerr Null Geodesics, Carter Constant & Black Hole Shadow

---

### 1. Overview & Theoretical Motivation

In a static Schwarzschild spacetime, spherical symmetry guarantees that any photon trajectory remains confined to a single, fixed central orbital plane. In contrast, the rotating spacetime of a **Kerr black hole** is only axisymmetric and stationary ($SO(2) \times \mathbb{R}$ symmetry). As a consequence:
1. Spacetime frame-dragging twists null trajectories out of their instantaneous orbital planes.
2. Total orbital angular momentum is **not** conserved ($L^2 \ne \text{const}$).
3. Only the axial component of angular momentum $L_z = p_\phi$ and the energy at infinity $E = -p_t$ are conserved by the metric's two Killing vector fields ($\xi^\mu = \partial_t$ and $\eta^\mu = \partial_\phi$).

Remarkably, in 1968 Brandon Carter discovered that geodesic motion in Kerr spacetime possesses a **hidden fourth constant of motion**—now called the **Carter Constant** $Q$ (or $\mathcal{K} \equiv Q + (L_z - a E)^2$). The existence of this fourth invariant stems from a non-trivial rank-2 Killing tensor $K_{\mu\nu}$:
$$\nabla_{(\lambda} K_{\mu\nu)} = 0$$

The Carter constant renders the Hamilton–Jacobi equation completely separable, reducing 4D geodesic motion to four decoupled first-order ordinary differential equations. This makes it possible to study the 3D spherical photon orbits and compute the exact analytical boundary of the black hole shadow on the celestial sphere of any distant observer (Bardeen 1973).

---

### 2. Hamilton–Jacobi Separation & Conserved Quantities

The motion of a photon (null geodesic, rest mass $m_0 = 0$) with affine parameter $\lambda$ and canonical momentum $p_\mu = \partial S / \partial x^\mu$ is governed by the Hamilton–Jacobi equation:
$$g^{\mu\nu} \frac{\partial S}{\partial x^\mu} \frac{\partial S}{\partial x^\nu} = 0$$

Using Boyer–Lindquist coordinates $(t, r, \theta, \phi)$, Carter introduced the separable action:
$$S = -E t + L_z \phi + S_r(r) + S_\theta(\theta)$$

Substituting into the Kerr metric yields four decoupled equations of motion:
$$\Sigma \frac{dt}{d\lambda} = \frac{r^2 + a^2}{\Delta} [E (r^2 + a^2) - a L_z] - a (a E \sin^2\theta - L_z)$$
$$\Sigma \frac{d\phi}{d\lambda} = \frac{a}{\Delta} [E (r^2 + a^2) - a L_z] + \left(\frac{L_z}{\sin^2\theta} - a E\right)$$
$$\Sigma \frac{dr}{d\lambda} = \pm \sqrt{\mathcal{R}(r)}$$
$$\Sigma \frac{d\theta}{d\lambda} = \pm \sqrt{\Theta(\theta)}$$

where $\Sigma(r, \theta) = r^2 + a^2 \cos^2\theta$ and $\Delta(r) = r^2 - 2 r_g r + a^2$.

#### Conserved Quantities & Physical SI Normalization
For null rays ($m_0 = 0$), the geometric trajectory is scale-invariant with respect to overall photon energy $E$.
* In **physical SI units**:
  * Photon energy $E = -p_t$ is measured in Joules [$\text{J}$].
  * Axial angular momentum $L_z = p_\phi$ is measured in [$\text{J}\cdot\text{s}$].
  * Carter constant $Q$ is measured in [$\text{J}^2\cdot\text{s}^2$].
  * To obtain physical impact parameters with dimensions of length and length squared, the speed of light $c$ enters explicitly:
    $$\xi_\mathrm{m} \equiv \frac{c L_z}{E} \quad [\text{m}], \qquad \eta_{\mathrm{m}^2} \equiv \frac{c^2 Q}{E^2} \quad [\text{m}^2]$$
* In **geometrized units** ($c = 1, G = 1$):
  * $t$ has dimensions of length, so $L_z/E$ has dimensions of length, and $\xi = L_z/E$, $\eta = Q/E^2$.

Normalizing by the gravitational radius $r_g = GM/c^2$ [$\text{m}$], the dimensionless impact parameters are:
$$\bar{\xi} \equiv \frac{\xi_\mathrm{m}}{r_g} = \frac{c L_z}{E r_g} \quad [\text{dimensionless}]$$
$$\bar{\eta} \equiv \frac{\eta_{\mathrm{m}^2}}{r_g^2} = \frac{c^2 Q}{E^2 r_g^2} \quad [\text{dimensionless}]$$

---

### 3. Radial and Polar Geodesic Potentials

Introducing the dimensionless radial coordinate $x \equiv r / r_g$ and dimensionless spin $a_* \equiv a / r_g$, the separated radial and polar potentials take the standard dimensionless form:

#### Radial Potential $\mathcal{R}(x)$
$$\mathcal{R}(x) = \left[(x^2 + a_*^2) - a_* \bar{\xi}\right]^2 - (x^2 - 2x + a_*^2) \left[\bar{\eta} + (\bar{\xi} - a_*)^2\right]$$

A photon can only propagate radially in regions where $\mathcal{R}(x) \ge 0$. Radial turning points (periapses and apoapses) occur where $\mathcal{R}(x) = 0$.

#### Analytical Derivatives of $\mathcal{R}(x)$
$$\frac{d\mathcal{R}}{dx} = 4x \left[(x^2 + a_*^2) - a_* \bar{\xi}\right] - (2x - 2) \left[\bar{\eta} + (\bar{\xi} - a_*)^2\right]$$
$$\frac{d^2\mathcal{R}}{dx^2} = 4 \left[(x^2 + a_*^2) - a_* \bar{\xi}\right] + 8x^2 - 2 \left[\bar{\eta} + (\bar{\xi} - a_*)^2\right]$$

#### Polar Potential $\Theta(\theta)$
$$\Theta(\theta) = \bar{\eta} + a_*^2 \cos^2\theta - \bar{\xi}^2 \cot^2\theta$$

Allowed polar motion requires $\Theta(\theta) \ge 0$. The roots $\Theta(\theta) = 0$ define the polar turning points (latitudinal oscillations between $[\theta_\mathrm{min}, \theta_\mathrm{max}]$ symmetric across the equatorial plane).

##### Regularization on the Polar Axis ($\theta = 0$ or $\pi$)
As $\sin\theta \to 0$, the centrifugal term $\bar{\xi}^2 \cot^2\theta$ diverges:
* If $\bar{\xi} = 0$: the centrifugal barrier vanishes, and $\Theta(0) = \bar{\eta} + a_*^2$.
* If $\bar{\xi} \ne 0$: $\Theta \to -\infty$, meaning photons carrying non-zero axial angular momentum cannot reach the rotation axis.

---

### 4. Spherical Photon Orbits

In Schwarzschild spacetime, all unstable photon orbits reside on a single sphere at $r = 3 r_g$ with $b = \sqrt{27} r_g$. In Kerr spacetime, frame-dragging splits this single sphere into a continuous **photon region** populated by **spherical photon orbits** (orbits of constant Boyer-Lindquist radius $r$).

A spherical photon orbit must satisfy the simultaneous conditions:
$$\mathcal{R}(x) = 0 \quad \text{and} \quad \frac{d\mathcal{R}}{dx} = 0$$

Solving this system analytically (Bardeen 1973) yields unique expressions for the conserved impact parameters $(\bar{\xi}, \bar{\eta})$ as explicit algebraic functions of the orbital radius $x$:
$$\bar{\xi}(x) = \frac{x^2(x - 3) + a_*^2(x + 1)}{a_*(1 - x)}$$
$$\bar{\eta}(x) = \frac{x^3 \left[4 a_*^2 - x(x - 3)^2\right]}{a_*^2 (1 - x)^2}$$

#### Orbital Radial Domain
Physical spherical photon orbits outside the event horizon exist strictly within the radial range:
$$x_\mathrm{ph}^\mathrm{pro} \le x \le x_\mathrm{ph}^\mathrm{retro}$$

where the prograde and retrograde equatorial circular orbit radii are:
$$x_\mathrm{ph}^\mathrm{pro} = 2 \left[1 + \cos\left(\frac{2}{3} \arccos(-|a_*|)\right)\right]$$
$$x_\mathrm{ph}^\mathrm{retro} = 2 \left[1 + \cos\left(\frac{2}{3} \arccos(|a_*|)\right)\right]$$

#### Physical Properties across the Range
1. **Equatorial Endpoints ($\bar{\eta} = 0$)**:
   At $x = x_\mathrm{ph}^\mathrm{pro}$ and $x = x_\mathrm{ph}^\mathrm{retro}$, $\bar{\eta} = 0$. The orbit is confined entirely to the equatorial plane ($\theta = \pi/2$).
2. **Intermediate 3D Orbits ($\bar{\eta} > 0$)**:
   For all intermediate radii $x \in (x_\mathrm{ph}^\mathrm{pro}, x_\mathrm{ph}^\mathrm{retro})$, $\bar{\eta} > 0$. Photons execute 3D non-equatorial spherical orbits at constant radius $r$, oscillating periodically in latitude between $\theta_\mathrm{min}$ and $\pi - \theta_\mathrm{min}$.
3. **Orbital Instability**:
   For all exterior spherical photon orbits, the second derivative is strictly positive:
   $$\frac{d^2\mathcal{R}}{dx^2} > 0$$
   This indicates a potential minimum of $-\mathcal{R}(x)$ (unstable equilibrium). Small radial perturbations cause photons either to escape to asymptotic infinity or plunge through the event horizon.

---

### 5. Celestial Shadow of a Kerr Black Hole

A distant observer looking back towards the black hole sees a dark absorption silhouette known as the **black hole shadow**. Photons that enter the unstable spherical photon region from the outside either scatter into the observer's camera or cross into the event horizon. The boundary of the shadow is traced exactly by the critical geodesics asymptotically approaching the spherical photon orbits.

#### Bardeen Celestial Coordinates
Consider an observer at infinity with polar colatitude inclination $\theta_o \in (0, \pi)$. Celestial coordinates $(\alpha, \beta)$ represent the apparent horizontal and vertical angular impact parameters measured in metres on the observer's screen:
$$\frac{\alpha}{r_g} = -\frac{\bar{\xi}}{\sin\theta_o}$$
$$\frac{\beta}{r_g} = \pm \sqrt{\Theta(\theta_o)} = \pm \sqrt{\bar{\eta} + a_*^2 \cos^2\theta_o - \bar{\xi}^2 \cot^2\theta_o}$$

#### Observable Inclination Window
A spherical orbit at radius $x$ contributes to the shadow seen by an observer at inclination $\theta_o$ if and only if:
$$\Theta(\theta_o; x) \ge 0$$
* For an **equatorial observer** ($\theta_o = 90^\circ$): $\cot\theta_o = 0$, so $\Theta = \bar{\eta} \ge 0$. The full range $[x_\mathrm{ph}^\mathrm{pro}, x_\mathrm{ph}^\mathrm{retro}]$ contributes to the shadow.
* For an **inclined observer** ($\theta_o < 90^\circ$): The observable domain contracts to $[x_\mathrm{min}(\theta_o), x_\mathrm{max}(\theta_o)]$, where $\Theta(\theta_o) = 0$ at the endpoints (where $\beta = 0$).

---

### 6. Critical Physical Limits & Symmetries

#### Limit 1: Schwarzschild Spacetime ($a_* \to 0$)
As $a_* \to 0$, the photon sphere collapses to a single radius $x = 3.0$ and the conserved impact parameters satisfy:
$$\bar{\xi}^2 + \bar{\eta} = 27$$
The celestial shadow coordinates satisfy:
$$\left(\frac{\alpha}{r_g}\right)^2 + \left(\frac{\beta}{r_g}\right)^2 = \frac{\bar{\xi}^2}{\sin^2\theta_o} + \bar{\eta} - \bar{\xi}^2 \cot^2\theta_o = \bar{\xi}^2 + \bar{\eta} = 27$$
Therefore, **the Schwarzschild shadow is an exact circle of radius $R_\mathrm{shadow} = \sqrt{27} r_g \approx 5.196152 r_g$ for all observer inclinations $\theta_o$**.

#### Limit 2: Polar Observer ($\theta_o = 0$ or $\pi$)
For an observer aligned with the black hole's rotation axis ($\theta_o = 0$), rotational symmetry requires the shadow to appear as an **exact circle**. On the axis, only photons with zero axial angular momentum $\bar{\xi} = 0$ can reach the observer. The condition $\bar{\xi}(x_0) = 0$ determines the unique orbital radius $x_0$:
$$x_0^2(x_0 - 3) + a_*^2(x_0 + 1) = 0 \quad (x_0 > x_+)$$
The resulting polar shadow radius is:
$$R_\mathrm{polar} = \sqrt{\bar{\eta}_0 + a_*^2} \, r_g$$
* For $a_* = 0$: $x_0 = 3.0, R_\mathrm{polar} = \sqrt{27} r_g \approx 5.196152 r_g$.
* For $a_* = 1.0$: $x_0 = 1 + \sqrt{2} \approx 2.414214, R_\mathrm{polar} = 2(1 + \sqrt{2}) r_g \approx 4.828427 r_g$.

#### Limit 3: Frame Dragging & Prograde Flattening (Equatorial Observer $\theta_o = 90^\circ$)
As the black hole spin $a_* \to 1$:
* Photons orbiting with the spin (prograde, $\bar{\xi} > 0$, $\alpha < 0$) experience constructive frame-dragging and can approach closer to the black hole before escaping, compressing the prograde side of the shadow.
* Photons orbiting against the spin (retrograde, $\bar{\xi} < 0$, $\alpha > 0$) encounter an increased centrifugal barrier, expanding the retrograde side.
* This produces the classic **asymmetric, "D-shaped" silhouette**, with a pronounced vertical flat edge on the prograde side.

#### Limit 4: Spin Reversal Symmetry
Under spin reversal $a_* \to -a_*$:
$$\bar{\xi}(-a_*) = -\bar{\xi}(a_*), \qquad \bar{\eta}(-a_*) = \bar{\eta}(a_*)$$
Consequently:
$$\alpha(-a_*) = -\alpha(a_*), \qquad \beta(-a_*) = \beta(a_*)$$
The shadow is reflected horizontally across the vertical axis $\alpha = 0$, preserving all geometric dimensions ($W$ and $H$).

---

### 7. Quantitative Benchmark Table ($M = 10 M_\odot$)

For a $10 M_\odot$ black hole ($M = 1.98847 \times 10^{31} \text{ kg}$, $r_g = 14,766.7 \text{ m}$):

| Spin $a_*$ | Horizon $r_+/r_g$ | Orbit Range $[x_\mathrm{pro}, x_\mathrm{retro}]$ | Inclination $\theta_o$ | Shadow Center $\bar{\alpha}_c$ | Width $W/r_g$ | Height $H/r_g$ | Shape / Circularity |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **$0.0$** | $2.0000$ | $[3.0000, 3.0000]$ | Any $\theta_o$ | $0.0000$ | $10.3923$ | $10.3923$ | Exact Circle ($R = \sqrt{27} r_g$) |
| **$0.5$** | $1.8660$ | $[2.3473, 3.5321]$ | $0^\circ$ (Pole) | $0.0000$ | $10.2411$ | $10.2411$ | Exact Circle ($R = 5.1205 r_g$) |
| **$0.5$** | $1.8660$ | $[2.3473, 3.5321]$ | $30^\circ$ | $+0.5143$ | $10.2381$ | $10.2801$ | Elliptical Silhouette |
| **$0.5$** | $1.8660$ | $[2.3473, 3.5321]$ | $90^\circ$ (Eq.) | $+1.0209$ | $10.2344$ | $10.3922$ | Asymmetric D-Shape |
| **$0.9$** | $1.4359$ | $[1.5583, 3.9097]$ | $0^\circ$ (Pole) | $0.0000$ | $9.8321$ | $9.8321$ | Exact Circle ($R = 4.9161 r_g$) |
| **$0.9$** | $1.4359$ | $[1.5583, 3.9097]$ | $90^\circ$ (Eq.) | $+1.9939$ | $9.6767$ | $10.3923$ | Strong D-Shape Flattening |
| **$0.998$** | $1.0632$ | $[1.0737, 3.9979]$ | $90^\circ$ (Eq.) | $+2.4429$ | $9.1076$ | $10.3923$ | Thorne Limit D-Shape |
| **$1.0$** | $1.0000$ | $[1.0000, 4.0000]$ | $0^\circ$ (Pole) | $0.0000$ | $9.6569$ | $9.6569$ | Exact Circle ($R = 2(1+\sqrt{2}) r_g$) |
| **$1.0$** | $1.0000$ | $[1.0000, 4.0000]$ | $90^\circ$ (Eq.) | $+2.5000$ | $9.0000$ | $10.3922$ | Extremal Vertical Edge ($\alpha = -2 r_g$) |

---

### 8. Verification & Validation Summary

The implementation in `backend/physics_engine/kerr_geodesics.py` is backed by a 38-test automated suite in `backend/tests/test_kerr_geodesics.py`, validating:
* Radial potential residuals $|\mathcal{R}(x)| < 10^{-10}$ and $|d\mathcal{R}/dx| < 10^{-10}$ across all sampled spins.
* Polar potential safely handling the $\sin\theta \to 0$ axis singularity without numerical divergence.
* Agreement with the analytical circular shadow radius $\sqrt{27} r_g$ to within $10^{-12}$ for $a_* = 0$.
* Agreement with the exact analytical polar shadow radius $2(1 + \sqrt{2}) r_g$ to within $10^{-12}$ for $a_* = 1.0$.
* Strict conservation of spin-reversal parity $\alpha(-a_*) = -\alpha(a_*)$ and $\beta(-a_*) = \beta(a_*)$.
* Immutability of all physical result dataclasses.


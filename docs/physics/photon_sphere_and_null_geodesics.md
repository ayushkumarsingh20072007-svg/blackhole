# EVENT HORIZON — Scientific Foundations
## Photon Sphere & Null Geodesic Mechanics in Schwarzschild Spacetime

---

### 1. Introduction & Geometric Framework

In General Relativity, light (electromagnetic radiation) travels along **null geodesics**—paths of zero spacetime interval ($ds^2 = 0$). In the exterior geometry of a static, uncharged Schwarzschild black hole of mass $M$, the spacetime metric in standard Schwarzschild coordinates $(t, r, \theta, \phi)$ with signature $(-, +, +, +)$ is:

$$ds^2 = -\left(1 - \frac{r_s}{r}\right) c^2 dt^2 + \left(1 - \frac{r_s}{r}\right)^{-1} dr^2 + r^2 \left(d\theta^2 + \sin^2\theta\, d\phi^2\right)$$

where:
$$r_s = \frac{2 G M}{c^2}$$

By spherical symmetry, any planar photon trajectory can be rotated into the equatorial plane ($\theta = \pi/2$, $d\theta = 0, \sin\theta = 1$). The null condition $ds^2 = 0$ then reduces to:

$$-\left(1 - \frac{r_s}{r}\right) c^2 dt^2 + \left(1 - \frac{r_s}{r}\right)^{-1} dr^2 + r^2 d\phi^2 = 0$$

---

### 2. Conserved Quantities & The Effective Potential

Schwarzschild spacetime possesses two Killing vector fields associated with its symmetries:
1. **Stationary symmetry** ($\partial_t$): Conserves photon energy at infinity $E = \left(1 - \frac{r_s}{r}\right) c^2 \frac{dt}{d\lambda}$.
2. **Axisymmetric symmetry** ($\partial_\phi$): Conserves orbital angular momentum $L = r^2 \frac{d\phi}{d\lambda}$.

Here, $\lambda$ is an affine parameter along the null geodesic.

Substituting $dt/d\lambda = \frac{E}{(1 - r_s/r)c^2}$ and $d\phi/d\lambda = \frac{L}{r^2}$ into the equatorial null metric condition yields:

$$\frac{1}{L^2} \left(\frac{dr}{d\lambda}\right)^2 + \frac{1 - r_s/r}{r^2} = \frac{E^2}{c^2 L^2}$$

#### 2.1. The Impact Parameter $b$
We define the **impact parameter** $b$ as the ratio of angular momentum to energy:
$$b \equiv \frac{c L}{E}$$
Geometrically, $b$ is the perpendicular distance from the black hole center to the incoming photon's asymptote at spatial infinity ($r \to \infty$).

The radial equation of motion becomes:
$$\frac{1}{L^2} \left(\frac{dr}{d\lambda}\right)^2 + U(r) = \frac{1}{b^2}$$

#### 2.2. The Null Geodesic Effective Potential $U(r)$
$$U(r) = \frac{1 - r_s/r}{r^2} = \frac{1}{r^2} - \frac{r_s}{r^3} \quad [\text{units: m}^{-2}]$$

Physical domain: $r > r_s$. (At the horizon $r = r_s$, $U(r_s) = 0$).

---

### 3. The Photon Sphere & Potential Maximum

#### 3.1. Extremizing the Effective Potential
To find circular orbits ($dr/d\lambda = 0$ and $d^2r/d\lambda^2 = 0$), we set the radial derivative of the effective potential to zero:

$$\frac{dU}{dr} = -\frac{2}{r^3} + \frac{3 r_s}{r^4} = \frac{3 r_s - 2 r}{r^4} = 0$$

Solving for $r$ reveals the **photon sphere radius**:
$$r_\mathrm{ph} = \frac{3}{2} r_s = \frac{3 G M}{c^2} = 1.5\, r_s$$

#### 3.2. Instability of Circular Photon Orbits
Evaluating the second derivative of the potential at $r = r_\mathrm{ph} = 1.5\, r_s$:

$$\frac{d^2 U}{dr^2} = \frac{6}{r^4} - \frac{12 r_s}{r^5} = \frac{6 r - 12 r_s}{r^5}$$
$$\left.\frac{d^2 U}{dr^2}\right|_{r = 1.5 r_s} = \frac{9 r_s - 12 r_s}{(1.5 r_s)^5} = -\frac{3 r_s}{(1.5 r_s)^5} < 0$$

Because $\frac{d^2 U}{dr^2} < 0$, the circular orbit at $r_\mathrm{ph}$ sits atop a **potential barrier maximum**, rather than inside a potential well. 
* **Physical consequence**: The circular photon orbit is **inherently unstable**. Any infinitesimal inward radial perturbation causes the photon to plunge across the event horizon. Any infinitesimal outward perturbation causes it to escape to infinity.

#### 3.3. Potential Maximum $U_\mathrm{max}$
Substituting $r_\mathrm{ph} = \frac{3}{2} r_s$ into $U(r)$:

$$U_\mathrm{max} = U\left(\frac{3}{2} r_s\right) = \frac{1 - \frac{r_s}{(3/2) r_s}}{\left(\frac{3}{2} r_s\right)^2} = \frac{1 - 2/3}{\frac{9}{4} r_s^2} = \frac{1/3}{\frac{9}{4} r_s^2} = \frac{4}{27 r_s^2}$$

---

### 4. Critical Impact Parameter & Trajectory Classification

Since $(1/L^2)(dr/d\lambda)^2 \ge 0$, a photon approaching from infinity ($r \to \infty$ where $U \to 0$) requires:
$$\frac{1}{b^2} \ge U(r)$$

The height of the centrifugal barrier $U_\mathrm{max}$ dictates whether an incoming photon can overcome the barrier or must turn around.

#### 4.1. Critical Impact Parameter Formula
The critical threshold occurs when the photon's kinetic term drops to zero precisely at the peak of the potential barrier:
$$\frac{1}{b_\mathrm{critical}^2} = U_\mathrm{max} = \frac{4}{27 r_s^2}$$

Inverting and taking the square root:
$$b_\mathrm{critical} = \sqrt{\frac{27 r_s^2}{4}} = \frac{3\sqrt{3}}{2} r_s = \frac{3\sqrt{3} G M}{c^2} \approx 2.598076\, r_s$$

#### 4.2. Distinction Between Impact Parameter and Photon Sphere Radius
> [!IMPORTANT]
> **$b_\mathrm{critical}$ is NOT equal to $r_\mathrm{ph}$:**
> * Photon sphere coordinate radius: $r_\mathrm{ph} = 1.5\, r_s = \frac{3}{2} r_s$.
> * Critical impact parameter: $b_\mathrm{critical} = \frac{3\sqrt{3}}{2} r_s = \sqrt{3}\, r_\mathrm{ph} \approx 1.73205\, r_\mathrm{ph}$.
>
> $r_\mathrm{ph}$ is the physical radial coordinate of the orbit in curved spacetime, while $b_\mathrm{critical}$ is measured at asymptotic spatial infinity ($r \to \infty$). Gravitational deflection bends photon trajectories inwards, so a photon launched from infinity with $b = b_\mathrm{critical}$ is focused into a closest approach tangent to $r_\mathrm{ph}$.

#### 4.3. Classification of Trajectories from Infinity

| Trajectory Regime | Impact Parameter Condition | Energy vs Barrier | Physical Photon Fate |
| :--- | :--- | :--- | :--- |
| **`CAPTURED`** | $b < b_\mathrm{critical}$ | $\frac{1}{b^2} > U_\mathrm{max}$ | The photon overcomes the potential barrier. It experiences no radial turning point, passes $r_\mathrm{ph}$, crosses the event horizon $r_s$, and is absorbed into the singularity. |
| **`CRITICAL`** | $b \approx b_\mathrm{critical}$ | $\frac{1}{b^2} = U_\mathrm{max}$ | The photon reaches $r_\mathrm{ph}$ with zero radial velocity ($dr/d\lambda = 0$). It asymptotically winds around the unstable circular orbit indefinitely in the idealized limit. |
| **`SCATTERED`** | $b > b_\mathrm{critical}$ | $\frac{1}{b^2} < U_\mathrm{max}$ | The photon encounters a classical turning point $r_\mathrm{turn} > r_\mathrm{ph}$ where $U(r_\mathrm{turn}) = 1/b^2$. It deflects through curved spacetime and escapes back to spatial infinity (gravitational lensing / deflection). |

---

### 5. Numerical Example: $10\ M_\odot$ Stellar Black Hole

* **Mass**: $M = 10\ M_\odot = 1.98847 \times 10^{31}\ \text{kg}$
* **Gravitational Constant**: $G = 6.67430 \times 10^{-11}\ \text{m}^3\cdot\text{kg}^{-1}\cdot\text{s}^{-2}$
* **Speed of Light**: $c = 299\,792\,458\ \text{m/s}$
* **Schwarzschild Radius**:
  $$r_s = \frac{2 G M}{c^2} = \frac{2 \times 6.67430 \times 10^{-11} \times 1.98847 \times 10^{31}}{299792458^2} \approx 29\,533.394\ \text{m} \approx 29.533\ \text{km}$$
* **Photon Sphere Radius**:
  $$r_\mathrm{ph} = 1.5\, r_s \approx 44\,300.091\ \text{m} \approx 44.300\ \text{km}$$
* **Critical Impact Parameter**:
  $$b_\mathrm{critical} = \frac{3\sqrt{3}}{2} r_s \approx 76\,730.008\ \text{m} \approx 76.730\ \text{km}$$
* **Potential Maximum**:
  $$U_\mathrm{max} = \frac{4}{27 r_s^2} \approx 1.698515 \times 10^{-10}\ \text{m}^{-2}$$
* **Exact Identity Verification**:
  $$\frac{1}{b_\mathrm{critical}^2} = \frac{1}{(76\,730.008)^2} \approx 1.698515 \times 10^{-10}\ \text{m}^{-2} \equiv U_\mathrm{max}$$

---

### 6. Scientific & Computational Limitations

1. **Unstable Equilibrium**: Because the photon sphere is a local maximum of $U(r)$, real physical photons cannot maintain permanent circular orbits; any perturbation breaks the orbit.
2. **Asymptotic Definition of $b$**: The impact parameter $b$ is strictly defined at spatial infinity ($r \to \infty$). It is not the distance of closest approach ($r_\mathrm{turn}$).
3. **Idealized Limiting Orbit**: The `CRITICAL` trajectory classification represents an idealized theoretical boundary. In numerical practice, finite floating-point precision means photons with $b \approx b_\mathrm{critical}$ execute a finite number of orbits before either scattering or plunging.
4. **Analytical Classification vs Numerical Integration**: This module classifies the asymptotic fate analytically from energy and angular momentum conservation; it does not numerically integrate ray-tracing differential equations ($\frac{d^2 x^\mu}{d\lambda^2} + \Gamma^\mu_{\alpha\beta} \frac{dx^\alpha}{d\lambda} \frac{dx^\beta}{d\lambda} = 0$).
5. **Static Exterior Exclusively**: Assumes an uncharged ($Q = 0$), non-rotating ($a = 0$) Schwarzschild metric. It does not model framedragging or prograde/retrograde photon spheres characteristic of Kerr black holes.
6. **No Graphical Lensing**: Does not generate pixel-level rendered synthetic images or shadow visualizations.


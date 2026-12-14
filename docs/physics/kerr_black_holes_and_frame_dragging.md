# EVENT HORIZON — Scientific Foundations
## Kerr Black Holes, Rotating Spacetime & Frame Dragging

---

### 1. Schwarzschild versus Kerr Spacetime

In General Relativity, the **Schwarzschild metric** (Days 1–8) describes the unique, spherically symmetric, static vacuum solution outside a non-rotating mass distribution ($J = 0$, by Birkhoff's theorem). 

However, real astrophysical black holes are formed by the gravitational core-collapse of rotating massive stars or grown through accretion of rotating matter. By conservation of angular momentum, **virtually all astrophysical black holes possess non-zero spin** ($J \ne 0$).

In 1963, the New Zealand mathematician Roy Kerr discovered the exact vacuum solution of Einstein's Field Equations describing an isolated, stationary, axisymmetric rotating black hole.

| Physical Attribute | Schwarzschild Spacetime | Kerr Spacetime |
| :--- | :--- | :--- |
| **Symmetry** | Spherically symmetric & static ($O(3) \times \mathbb{R}$) | Axisymmetric & stationary ($SO(2) \times \mathbb{R}$) |
| **Killing Vectors** | 4 ($\partial_t$ timelike, 3 spatial rotations) | 2 ($\xi^\mu = \partial_t$ asymptotic time, $\eta^\mu = \partial_\phi$ axial) |
| **Spacetime Spin** | $J = 0$, $a_* = 0$ | $J \ne 0$, $a_* \in [-1, 1]$ |
| **Event Horizons** | 1 horizon: $r_s = 2 r_g = 2GM/c^2$ | 2 horizons: $r_+$ (outer event horizon), $r_-$ (inner Cauchy horizon) |
| **Static Limit & Ergosphere** | Coincides with horizon ($r_\mathrm{static} = r_s$) | $r_\mathrm{static}(\theta) > r_+$ away from poles; contains an **Ergosphere** |
| **Frame Dragging** | None ($g_{t\phi} = 0$, $\omega = 0$) | Present ($g_{t\phi} \ne 0$, $\omega = -g_{t\phi}/g_{\phi\phi}$) |
| **Physical Singularity** | Point singularity at $r = 0$ ($R_{\mu\nu\rho\sigma}R^{\mu\nu\rho\sigma} \propto r^{-6}$) | Ring singularity at $r = 0, \theta = \pi/2$ (radius $a$ in equatorial plane) |
| **ISCO & Efficiency** | $r_\mathrm{ISCO} = 6 r_g$, $\eta \approx 5.72\%$ | $r_\mathrm{ISCO} \in [1 r_g, 9 r_g]$, $\eta \in [3.77\%, 42.26\%]$ |

---

### 2. Angular Momentum & Dimensionless Spin

The geometry of a Kerr black hole is uniquely characterized by two fundamental parameters:
1. **Gravitating Mass $M$** in kilograms ($\text{kg}$).
2. **Total Angular Momentum $J$** in $\text{kg}\cdot\text{m}^2/\text{s}$.

From these, General Relativity defines three key geometric scales:
* **Gravitational Radius $r_g$**:
  $$r_g \equiv \frac{G M}{c^2} \quad [\text{meters}]$$
  (Note: the Schwarzschild radius is $r_s = 2 r_g$).
* **Specific Angular Momentum $a$** (angular momentum per unit mass):
  $$a \equiv \frac{J}{M c} \quad [\text{meters}]$$
* **Dimensionless Spin Parameter $a_*$**:
  $$a_* \equiv \frac{c J}{G M^2} = \frac{a c^2}{G M} = \frac{a}{r_g} \quad [\text{dimensionless}]$$

#### Physical Boundaries & Extremal Condition
For a physically regular black hole possessing an event horizon:
$$0 \le |a_*| \le 1.0$$
* **$a_* = 0$**: Schwarzschild limit (non-rotating).
* **$0 < |a_*| < 1$**: Subextremal Kerr black hole.
* **$|a_*| = 1$**: Extremal Kerr black hole (maximum theoretical spin).
* **$|a_*| > 1$**: Super-extremal Kerr metric. In this regime, the event horizons vanish ($\Delta > 0$ everywhere), exposing a **naked ring singularity** to the asymptotic universe, in violation of the Weak Cosmic Censorship Conjecture. The engine strictly rejects $|a_*| > 1$ as unphysical for black hole astrophysics.

Astrophysically, Kip Thorne (1974) demonstrated that radiation captured by a thin accretion disk limits the spin of realistic astronomical black holes to $a_* \approx 0.998$ (the Thorne equilibrium limit).

---

### 3. Boyer–Lindquist Coordinates & Event Horizons

The Kerr metric is expressed in **Boyer–Lindquist coordinates** $(t, r, \theta, \phi)$ with metric signature $(-, +, +, +)$, which reduce to standard Schwarzschild coordinates as $a_* \to 0$.

#### Structural Functions $\Delta(r)$ and $\Sigma(r, \theta)$
$$\Delta(r) \equiv r^2 - 2 r_g r + a^2 = r^2 - 2 r_g r + a_*^2 r_g^2$$
$$\Sigma(r, \theta) \equiv r^2 + a^2 \cos^2\theta = r^2 + a_*^2 r_g^2 \cos^2\theta$$

#### Outer and Inner Horizons ($r_\pm$)
The condition $\Delta(r) = 0$ is a quadratic equation whose real roots define the radii of the event horizons:
$$r_\pm = r_g \left( 1 \pm \sqrt{1 - a_*^2} \right)$$
* **Outer Event Horizon $r_+$**:
  $$r_+ = r_g \left( 1 + \sqrt{1 - a_*^2} \right)$$
  The true one-way causal boundary of the black hole. No classical signal or matter from $r < r_+$ can reach an external observer.
* **Inner Cauchy Horizon $r_-$**:
  $$r_- = r_g \left( 1 - \sqrt{1 - a_*^2} \right)$$
  The Cauchy horizon represents the boundary of predictability for the initial-value formulation of General Relativity. **Crucial Scientific Distinction**: The inner horizon is not an ordinary second event horizon; in classical and quantum GR, it is subject to the **mass inflation instability** (Poisson & Israel 1990), where perturbing gravitational waves blueshift into a curvature singularity.

#### Key Horizon Limits:
* **Schwarzschild ($a_* = 0$)**: $r_+ = 2 r_g = r_s$, while $r_- = 0$.
* **Extremal Kerr ($|a_*| = 1$)**: The two horizons coalesce: $r_+ = r_- = r_g$.

---

### 4. The Ergosphere & Static Limit Surface

In a rotating spacetime, the boundary where stationary observers can no longer exist is **not** the event horizon, but the **static limit surface** (or ergosphere boundary).

#### 4.1. Outer Static Limit Radius $r_\mathrm{static}(\theta)$
The static limit occurs where the time-time metric component vanishes ($g_{tt} = 0$):
$$g_{tt} = -\left( 1 - \frac{2 r_g r}{\Sigma} \right) c^2 = 0 \implies \Sigma - 2 r_g r = 0$$
$$r^2 - 2 r_g r + a^2 \cos^2\theta = 0$$
Solving for the positive outer root yields the **static limit radius**:
$$r_\mathrm{static}(\theta) = r_g \left( 1 + \sqrt{1 - a_*^2 \cos^2\theta} \right)$$

#### 4.2. Ergosphere Geometry & Thickness
The **ergosphere** is the spatial domain situated between the outer event horizon and the static limit:
$$r_+ < r < r_\mathrm{static}(\theta)$$

* **At the Poles ($\theta = 0$ or $\pi$)**: $\cos^2\theta = 1$, so:
  $$r_\mathrm{static}(0) = r_g \left( 1 + \sqrt{1 - a_*^2} \right) = r_+$$
  The static limit surface touches the outer event horizon at the rotational poles. Ergosphere thickness $\Delta r_\mathrm{ergo} = 0$.
* **At the Equator ($\theta = \pi/2$)**: $\cos(\pi/2) = 0$, so:
  $$r_\mathrm{static}(\pi/2) = 2 r_g = r_s$$
  The equatorial static limit radius is strictly $2 r_g$, regardless of the spin value.
* **Ergosphere Thickness**:
  $$\Delta r_\mathrm{ergo}(\theta) = r_\mathrm{static}(\theta) - r_+ = r_g \left( \sqrt{1 - a_*^2 \cos^2\theta} - \sqrt{1 - a_*^2} \right)$$
  For any non-zero spin ($a_* \ne 0$), $\Delta r_\mathrm{ergo} > 0$ for all $\theta \in (0, \pi)$, reaching its maximum thickness at the equator.

#### 4.3. Physical Impossibility of Stationary Observers
Why can no physical observer remain stationary inside the ergosphere relative to infinity?
For an observer holding fixed spatial coordinates ($dr = d\theta = d\phi = 0$):
$$ds^2 = g_{tt} dt^2$$
Outside the ergosphere ($r > r_\mathrm{static}$), $g_{tt} < 0$, so $ds^2 < 0$ (timelike), allowing physical observers to remain stationary.
Inside the ergosphere ($r < r_\mathrm{static}$), $g_{tt} > 0$. Therefore:
$$ds^2 = g_{tt} dt^2 > 0 \quad (\text{spacelike!})$$
A stationary observer would have a spacelike worldline, requiring a superluminal four-velocity ($u^\mu u_\mu > 0$), which violates relativistic causality. **All physical observers and light rays inside the ergosphere are forcibly dragged in the direction of the black hole's rotation** ($d\phi/dt > 0$).

Because the ergosphere lies outside the event horizon ($r > r_+$), particles can enter the ergosphere, extract rotational energy from the black hole via negative-energy orbits, and escape to infinity—the celebrated **Penrose Process** (1969) and the **Blandford–Znajek Mechanism** (1977) powering relativistic quasar jets.

---

### 5. Kerr Metric Tensor & Coordinate Conventions

#### 5.1. Coordinate System Convention Analysis
In relativistic astrophysics and numerical relativity, two conventions exist for the time coordinate in Boyer–Lindquist coordinates:

* **Convention A (Implemented in EVENT HORIZON)**:
  Coordinate order: $(x^0, x^1, x^2, x^3) = (t, r, \theta, \phi)$.
  Here, the first coordinate $x^0 = t$ is measured directly in **seconds (s)**.
  The line element is expressed with explicit factors of $c$:
  $$ds^2 = g_{tt} dt^2 + 2 g_{t\phi} dt\, d\phi + g_{rr} dr^2 + g_{\theta\theta} d\theta^2 + g_{\phi\phi} d\phi^2$$
  *Physical units of metric components*:
  $$g_{tt} = -\left( 1 - \frac{2 r_g r}{\Sigma} \right) c^2 \quad [\text{m}^2/\text{s}^2]$$
  $$g_{t\phi} = g_{\phi t} = -\left( \frac{2 r_g a r \sin^2\theta}{\Sigma} \right) c \quad [\text{m}^2/(\text{s}\cdot\text{rad})]$$
  $$g_{rr} = \frac{\Sigma}{\Delta} \quad [\text{dimensionless}]$$
  $$g_{\theta\theta} = \Sigma \quad [\text{m}^2/\text{rad}^2]$$
  $$g_{\phi\phi} = \left( r^2 + a^2 + \frac{2 r_g a^2 r \sin^2\theta}{\Sigma} \right) \sin^2\theta \quad [\text{m}^2/\text{rad}^2]$$
  All terms in $ds^2$ have uniform physical units of **meters squared ($\text{m}^2$)**:
  $g_{tt} dt^2 \to \text{m}^2$, $2 g_{t\phi} dt\, d\phi \to \text{m}^2$, $g_{rr} dr^2 \to \text{m}^2$, $g_{\theta\theta} d\theta^2 \to \text{m}^2$, $g_{\phi\phi} d\phi^2 \to \text{m}^2$.

* **Convention B (Alternative Geometrized Convention)**:
  Coordinate order: $(x^0, x^1, x^2, x^3) = (x^0_\mathrm{geom}, r, \theta, \phi) = (c t, r, \theta, \phi)$.
  Here, the zeroth coordinate $x^0$ is measured in **meters (m)**.
  The metric components under Convention B are:
  $$g_{00}^\mathrm{(B)} = -\left( 1 - \frac{2 r_g r}{\Sigma} \right) \quad [\text{dimensionless}]$$
  $$g_{0\phi}^\mathrm{(B)} = -\left( \frac{2 r_g a r \sin^2\theta}{\Sigma} \right) \quad [\text{m}/\text{rad}]$$
  Note that $g_{tt}^\mathrm{(A)} = c^2 g_{00}^\mathrm{(B)}$ and $g_{t\phi}^\mathrm{(A)} = c\, g_{0\phi}^\mathrm{(B)}$.

Our implementation consistently and exclusively adopts **Convention A**, seamlessly extending the Day 4 Schwarzschild metric implementation (`schwarzschild_metric.py`) where $g_{tt} = -(1 - r_s/r) c^2$.

#### 5.2. Covariant Metric Tensor Representation
$$\mathbf{g} = \begin{pmatrix} g_{tt} & 0 & 0 & g_{t\phi} \\ 0 & g_{rr} & 0 & 0 \\ 0 & 0 & g_{\theta\theta} & 0 \\ g_{\phi t} & 0 & 0 & g_{\phi\phi} \end{pmatrix}$$
where $g_{\phi t} = g_{t\phi}$ by metric tensor symmetry.

---

### 6. Frame Dragging, Metric Ratios & Zero Angular Momentum Observers (ZAMOs)

#### 6.1. Relativistic Frame Dragging (Lense–Thirring Effect)
In Newtonian gravity, a rotating body generates the exact same spherical gravitational field as a static body of equal mass. In General Relativity, the off-diagonal metric component $g_{t\phi}$ encodes the **gravitomagnetic field** produced by the circulation of mass-energy. Rotating spacetime itself drags local inertial frames, an effect known as **frame dragging**.

#### 6.2. ZAMO Angular Velocity: Metric Ratio Derivation
A Zero Angular Momentum Observer (ZAMO) is a physical observer whose angular momentum relative to the symmetry axis vanishes:
$$p_\phi = u_\phi = g_{\phi\mu} u^\mu = g_{\phi t} u^t + g_{\phi\phi} u^\phi = 0$$

Dividing by $u^t = dt/d\tau$, the coordinate angular velocity is:
$$\omega \equiv \frac{u^\phi}{u^t} = \frac{d\phi/d\tau}{dt/d\tau} = \frac{d\phi}{dt}$$
$$g_{\phi t} + g_{\phi\phi} \omega = 0 \implies \omega = -\frac{g_{t\phi}}{g_{\phi\phi}} \quad [\text{rad/s}]$$

* **Under Convention A ($t$ in seconds)**:
  $$\omega = -\frac{g_{t\phi}}{g_{\phi\phi}} \quad \left[\frac{\text{m}^2/(\text{s}\cdot\text{rad})}{\text{m}^2/\text{rad}^2} = \frac{\text{rad}}{\text{s}}\right]$$
  No extra factor of $c$ appears in the ratio because $t$ is measured in seconds and $g_{t\phi}$ already contains $c$.
* **Under Convention B ($x^0 = ct$ in meters)**:
  $$\frac{u^\phi}{u^0} = \frac{d\phi}{d(ct)} = \frac{1}{c}\frac{d\phi}{dt} = \frac{\omega}{c} = -\frac{g_{0\phi}^\mathrm{(B)}}{g_{\phi\phi}}$$
  $$\implies \omega = -c \frac{g_{0\phi}^\mathrm{(B)}}{g_{\phi\phi}} \quad [\text{rad/s}]$$
  The extra factor of $c$ in Convention B is required strictly to convert from angular velocity per meter of light-travel time ($d\phi/dx^0$ in $\text{rad/m}$) to physical angular velocity per second ($d\phi/dt$ in $\text{rad/s}$).

#### 6.3. Closed-Form Equivalence
Substituting the explicit components into the metric ratio:
$$g_{t\phi} = -\frac{2 r_g a r \sin^2\theta}{\Sigma} c$$
$$g_{\phi\phi} = \frac{(r^2 + a^2)^2 - a^2 \Delta \sin^2\theta}{\Sigma} \sin^2\theta$$
The factor of $\sin^2\theta / \Sigma$ cancels identically:
$$\omega(r, \theta) = -\frac{g_{t\phi}}{g_{\phi\phi}} = \frac{2 r_g a r c}{(r^2 + a^2)^2 - a^2 \Delta \sin^2\theta} \quad [\text{rad/s}]$$

#### 6.4. Handling of the Polar Rotation Axis ($\theta = 0, \pi$)
Along the rotation axis ($\sin\theta = 0$), the metric components $g_{t\phi}$ and $g_{\phi\phi}$ both vanish, rendering the coordinate ratio $-g_{t\phi}/g_{\phi\phi} = 0/0$ indeterminate.
However, because $\sin^2\theta$ cancels analytically before evaluation, the closed-form physical expression yields the exact regularized angular velocity along the axis:
$$\omega(r, 0) = \frac{2 r_g a r c}{(r^2 + a^2)^2} \quad [\text{rad/s}]$$
This represents the physical frame-dragging rate experienced by gyroscopes oriented along the polar axis of the black hole.

* **Rotation Frequency**: $f = \frac{|\omega|}{2\pi}\ [\text{Hz}]$.
* **Rotation Period**: $T = \frac{2\pi}{|\omega|}\ [\text{s}]$.
* **Far-Field Decay**: As $r \to \infty$, $\omega(r) \approx \frac{2 r_g a c}{r^3} = \frac{2 G J}{c^2 r^3} \to 0$ (cubic falloff).
* **Sign Invariance**: $\omega(-a_*) = -\omega(a_*)$. Reversing the spin direction reverses the direction of frame dragging.
* **Rigid Rotation of the Event Horizon**:
  At the outer event horizon $r = r_+$, $\Delta(r_+) = 0$. The denominator simplifies to $(r_+^2 + a^2)^2$, and the $\theta$-dependence drops out completely:
  $$\Omega_H \equiv \omega(r_+) = \frac{2 r_g a r_+ c}{(r_+^2 + a^2)^2} = \frac{a c}{r_+^2 + a^2} = \frac{a_* c}{2 r_g \left( 1 + \sqrt{1 - a_*^2} \right)} \quad [\text{rad/s}]$$
  The event horizon rotates as a **rigid sphere** with constant angular velocity $\Omega_H$.

---

### 7. Innermost Stable Circular Orbit (ISCO) for Equatorial Particles

In accretion astrophysics, matter spiraling inward along circular equatorial orbits reaches a point of dynamic instability where the effective potential no longer possesses a local minimum. Inside this radius, matter rapidly plunges into the event horizon. This boundary is the **Innermost Stable Circular Orbit (ISCO)**.

#### Bardeen, Press & Teukolsky (1972) ISCO Formulations
For equatorial circular timelike geodesics ($\theta = \pi/2$):
$$Z_1 \equiv 1 + \left(1 - a_*^2\right)^{1/3} \left[ \left(1 + |a_*|\right)^{1/3} + \left(1 - |a_*|\right)^{1/3} \right]$$
$$Z_2 \equiv \sqrt{3 a_*^2 + Z_1^2}$$
$$r_\mathrm{ISCO} = r_g \left[ 3 + Z_2 \mp \sqrt{(3 - Z_1)(3 + Z_1 + 2 Z_2)} \right]$$
where the minus sign ($-$) corresponds to **prograde orbits** (co-rotating with black hole spin), and the plus sign ($+$) corresponds to **retrograde orbits** (counter-rotating against black hole spin).

#### Key ISCO Radius Benchmarks:
* **Schwarzschild ($a_* = 0$)**: $Z_1 = 3, Z_2 = 3 \implies r_\mathrm{ISCO} = 6 r_g = 3 r_s$ for both branches.
* **Extremal Prograde ($a_* = +1$)**: $Z_1 = 1, Z_2 = 2 \implies r_\mathrm{ISCO} = 1 r_g = r_+$. The prograde ISCO moves all the way down to the event horizon!
* **Extremal Retrograde ($a_* = -1$)**: $r_\mathrm{ISCO} = 9 r_g = 4.5 r_s$.

#### Keplerian Orbital Frequency at ISCO
The orbital angular velocity for an equatorial circular orbit is:
$$\Omega = \frac{\pm c}{r_g \left[ (r/r_g)^{3/2} \pm |a_*| \right]} \quad [\text{rad/s}]$$

#### Accretion Radiative Efficiency $\eta$
The binding energy per unit rest mass at the ISCO determines the maximum theoretical fraction of rest-mass energy that can be converted into radiation by a thin accretion disk:
$$\eta = 1 - \frac{E_\mathrm{ISCO}}{m c^2}$$
* **Schwarzschild ($a_* = 0$)**: $\frac{E}{mc^2} = \frac{2\sqrt{2}}{3} \approx 0.9428 \implies \eta \approx 5.72\%$.
* **Thorne Equilibrium ($a_* = 0.998$)**: $\eta \approx 32.10\%$.
* **Extremal Prograde ($a_* = 1$)**: $\frac{E}{mc^2} = \frac{1}{\sqrt{3}} \approx 0.5774 \implies \eta \approx 42.26\%$.
*(By comparison, stellar thermonuclear fusion converts only $0.7\%$ of rest mass into energy).*

---

### 8. Equatorial Circular Photon Orbits & Shadow Asymmetry

Equatorial circular null geodesics ($\theta = \pi/2, ds^2 = 0$) define the photon orbit radii (Bardeen 1973):
$$r_\mathrm{ph}^\mathrm{pro} = 2 r_g \left[ 1 + \cos\left( \frac{2}{3} \arccos(-|a_*|) \right) \right]$$
$$r_\mathrm{ph}^\mathrm{retro} = 2 r_g \left[ 1 + \cos\left( \frac{2}{3} \arccos(|a_*|) \right) \right]$$

#### Critical Impact Parameter $b_\mathrm{ph} = -L_z / E$:
$$b_\mathrm{ph} = - \frac{r_\mathrm{ph}^3 - 3 r_g r_\mathrm{ph}^2 + a^2 r_\mathrm{ph} + a^2 r_g}{a (r_\mathrm{ph} - r_g)}$$

#### Benchmarks:
* **Schwarzschild ($a_* = 0$)**: $r_\mathrm{ph} = 3 r_g = 1.5 r_s$, $b_\mathrm{ph} = \pm 3\sqrt{3} r_g \approx \pm 5.196 r_g$.
* **Extremal Prograde ($a_* = +1$)**: $r_\mathrm{ph} = 1 r_g = r_+$, $b_\mathrm{ph} = +2 r_g$.
* **Extremal Retrograde ($a_* = -1$)**: $r_\mathrm{ph} = 4 r_g = 2 r_s$, $b_\mathrm{ph} = -7 r_g$.

Because $|b_\mathrm{pro}| \ne |b_\mathrm{retro}|$, the black hole shadow on the celestial sphere is **asymmetrically distorted**: it is flattened and shifted toward the prograde side, exactly as observed by the Event Horizon Telescope for M87* and Sgr A*.

---

### 9. Coordinate Singularities vs Physical Curvature Singularities

1. **Horizon Singularity ($\Delta = 0$)**:
   In Boyer–Lindquist coordinates, $g_{rr} = \Sigma / \Delta \to \infty$ at $r = r_+$ and $r = r_-$.
   This is a **pure coordinate singularity**, analogous to the latitude/longitude singularity at the Earth's poles. The Kretschmann curvature invariant $K = R_{\mu\nu\rho\sigma}R^{\mu\nu\rho\sigma}$ remains strictly finite at both horizons. Ingoing Kerr–Schild or Painlevé coordinates remove this singularity completely.
2. **Ring Singularity ($\Sigma = 0$)**:
   $$\Sigma = r^2 + a^2 \cos^2\theta = 0 \iff r = 0 \quad \text{AND} \quad \theta = \frac{\pi}{2}$$
   In Boyer–Lindquist coordinates, $r = 0$ is a two-dimensional disk bounded by a circle of physical radius $a$ in the equatorial plane ($\theta = \pi/2$). The Kretschmann invariant diverges:
   $$K \propto \frac{r_g^2 (r^2 - a^2 \cos^2\theta)[(r^2 + a^2 \cos^2\theta)^2 - 16 a^2 r^2 \cos^2\theta]}{\Sigma^6} \to \infty$$
   This is a **true physical curvature singularity**. Unlike the point singularity of Schwarzschild, a rotating black hole contains a **one-dimensional ring singularity**.

---

### 10. Worked Canonical Benchmarks: 10-Solar-Mass Black Hole ($M = 10\, M_\odot$)

Physical constants: $M = 1.98847 \times 10^{31}\ \text{kg}$, $r_g = 14766.70\ \text{m}$, $r_s = 29533.39\ \text{m}$.

| Physical Metric | $a_* = 0.0$ (Static) | $a_* = 0.5$ (Moderate) | $a_* = 0.9$ (Fast) | $a_* = 0.998$ (Thorne Limit) | $a_* = 1.0$ (Extremal) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Angular Momentum $J$ [$\text{kg}\cdot\text{m}^2/\text{s}$]** | $0.0$ | $4.4014 \times 10^{43}$ | $7.9226 \times 10^{43}$ | $8.7852 \times 10^{43}$ | $8.8028 \times 10^{43}$ |
| **Specific Angular Momentum $a$ [m]** | $0.0$ | $7383.35$ | $13290.03$ | $14737.16$ | $14766.70$ |
| **Outer Horizon $r_+$ [m]** | $29533.39\ (2.000 r_g)$ | $27555.03\ (1.866 r_g)$ | $21203.35\ (1.436 r_g)$ | $15700.16\ (1.063 r_g)$ | $14766.70\ (1.000 r_g)$ |
| **Inner Horizon $r_-$ [m]** | $0.00\ (0.000 r_g)$ | $1978.36\ (0.134 r_g)$ | $8330.04\ (0.564 r_g)$ | $13833.24\ (0.937 r_g)$ | $14766.70\ (1.000 r_g)$ |
| **Equatorial Static Limit $r_\mathrm{static}$ [m]** | $29533.39\ (2.000 r_g)$ | $29533.39\ (2.000 r_g)$ | $29533.39\ (2.000 r_g)$ | $29533.39\ (2.000 r_g)$ | $29533.39\ (2.000 r_g)$ |
| **Equatorial Ergo Thickness [m]** | $0.00\ (0.000 r_g)$ | $1978.36\ (0.134 r_g)$ | $8330.04\ (0.564 r_g)$ | $13833.24\ (0.937 r_g)$ | $14766.70\ (1.000 r_g)$ |
| **Prograde ISCO $r_\mathrm{ISCO}$ [m]** | $88600.18\ (6.000 r_g)$ | $62507.47\ (4.233 r_g)$ | $34271.78\ (2.321 r_g)$ | $18265.97\ (1.237 r_g)$ | $14766.70\ (1.000 r_g)$ |
| **Prograde ISCO Frequency $f_\mathrm{ISCO}$ [Hz]** | $219.85$ | $350.87$ | $728.44$ | $1361.20$ | $1615.58$ |
| **Radiative Efficiency $\eta$** | $5.72\%$ | $8.21\%$ | $15.58\%$ | $32.10\%$ | $42.26\%$ |
| **Retrograde ISCO $r_\mathrm{ISCO}$ [m]** | $88600.18\ (6.000 r_g)$ | $111556.26\ (7.555 r_g)$ | $128726.50\ (8.717 r_g)$ | $132817.20\ (8.994 r_g)$ | $132900.27\ (9.000 r_g)$ |
| **Retrograde ISCO Frequency $f$ [Hz]** | $219.85$ | $159.45$ | $130.09$ | $124.39$ | $124.28$ |
| **Prograde Photon Orbit $r_\mathrm{ph}$ [m]** | $44300.09\ (3.000 r_g)$ | $34661.81\ (2.347 r_g)$ | $23004.37\ (1.558 r_g)$ | $15858.09\ (1.074 r_g)$ | $14766.70\ (1.000 r_g)$ |
| **Prograde Impact Parameter $b_\mathrm{ph}$ [m]** | $+76730.01\ (+5.196 r_g)$ | $+60488.33\ (+4.096 r_g)$ | $+42002.71\ (+2.844 r_g)$ | $+31170.84\ (+2.111 r_g)$ | $+29533.39\ (+2.000 r_g)$ |
| **Retrograde Photon Orbit $r_\mathrm{ph}$ [m]** | $44300.09\ (3.000 r_g)$ | $52157.29\ (3.532 r_g)$ | $57741.74\ (3.910 r_g)$ | $59040.53\ (3.998 r_g)$ | $59066.79\ (4.000 r_g)$ |
| **Retrograde Impact Parameter $b_\mathrm{ph}$ [m]** | $-76730.01\ (-5.196 r_g)$ | $-90640.29\ (-6.138 r_g)$ | $-100890.79\ (-6.832 r_g)$ | $-103317.65\ (-6.997 r_g)$ | $-103366.88\ (-7.000 r_g)$ |
| **Frame Dragging at $3 r_g$ ($\omega$ [rad/s])** | $0.00$ | $718.65$ | $1176.92$ | $1267.12$ | $1268.87$ |
| **Frame Dragging at $3 r_g$ ($f$ [Hz])** | $0.00$ | $114.38$ | $187.31$ | $201.67$ | $201.95$ |
| **Horizon Angular Velocity $\Omega_H$ [rad/s]** | $0.00$ | $2719.94$ | $6362.51$ | $9528.34$ | $10150.97$ |


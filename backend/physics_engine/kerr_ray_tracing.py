"""Numerical Kerr Null Geodesic Ray-Tracing Engine in Rotating Spacetime.

Phase 1, Week 2, Day 12: Second-Order Mino-Time Equations of Motion,
Conserved Quantities (E, L_z, Q), Dimensionless Impact Parameters (xi_bar, eta_bar),
Observer Celestial Screen Coordinates (alpha, beta), Smooth Turning-Point Traversal,
Adaptive Event Detection (Captured, Escaped, Near-Critical), and Constraint Verification.

Theoretical Foundation:
-----------------------
In Boyer-Lindquist coordinates (t, r, theta, phi) with signature (-, +, +, +),
Carter's separated equations of motion for null geodesics (m_0 = 0) with Mino time
reparameterization dlambda = Sigma * dgamma decouple into:
    (dx / dgamma)^2 = R(x)
    (dtheta / dgamma)^2 = Theta(theta)
    dphi / dgamma = Phi_r(x) + Phi_theta(theta)
    d(ct/r_g) / dgamma = T_r(x) + T_theta(theta)

where x = r / r_g is the dimensionless radial coordinate, r_g = G * M / c^2,
a_* = a / r_g is the dimensionless spin parameter in [-1.0, 1.0], and:
    R(x) = [(x^2 + a_*^2) - a_* * xi_bar]^2 - (x^2 - 2*x + a_*^2) * [eta_bar + (xi_bar - a_*)^2]
    Theta(theta) = eta_bar + a_*^2 * cos^2(theta) - xi_bar^2 * cot^2(theta)
    Phi_r(x) = (a_* / Delta(x)) * [(x^2 + a_*^2) - a_* * xi_bar]
    Phi_theta(theta) = xi_bar / sin^2(theta) - a_*
    T_r(x) = ((x^2 + a_*^2) / Delta(x)) * [(x^2 + a_*^2) - a_* * xi_bar]
    T_theta(theta) = a_* * xi_bar - a_*^2 * sin^2(theta)
    Delta(x) = x^2 - 2*x + a_*^2

To smoothly traverse radial turning points (periapses) and polar turning points
without branch-switching ambiguities, we integrate the second-order Mino-time ODEs:
    d^2x / dgamma^2 = (1 / 2) * dR/dx
    d^2theta / dgamma^2 = (1 / 2) * dTheta/dtheta

Observer Screen Coordinates (Bardeen 1973):
-------------------------------------------
For a distant observer at polar inclination theta_o and screen impact parameters (alpha, beta):
    xi_bar = -alpha * sin(theta_o)
    eta_bar = beta^2 + (alpha^2 - a_*^2) * cos^2(theta_o)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Any, Final, Mapping, Sequence, Tuple

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq, root_scalar

from backend.physics_engine.constants import (
    GRAVITATIONAL_CONSTANT,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.kerr import (
    calculate_kerr_gravitational_radius,
    calculate_kerr_outer_horizon_radius,
    validate_kerr_parameters,
    validate_kerr_spin,
)
from backend.physics_engine.kerr_geodesics import (
    calculate_kerr_polar_potential,
    calculate_kerr_radial_potential,
    calculate_kerr_radial_potential_derivative,
    calculate_kerr_spherical_photon_orbit_range,
)
from backend.physics_engine.units import (
    validate_finite_positive,
    validate_mass,
    validate_radius,
    validate_theta,
)

# Default numerical integration parameters
DEFAULT_KERR_METHOD: Final[str] = "DOP853"
DEFAULT_KERR_RTOL: Final[float] = 1e-10
DEFAULT_KERR_ATOL: Final[float] = 1e-12
DEFAULT_HORIZON_BUFFER: Final[float] = 0.005  # Buffer fraction above outer event horizon x_+
DEFAULT_STARTING_RADIUS_RG: Final[float] = 50.0
MIN_SUPPORTED_STARTING_RADIUS_RG: Final[float] = 25.0
MAX_SUPPORTED_STARTING_RADIUS_RG: Final[float] = 100.0
DEFAULT_MAX_GAMMA: Final[float] = 150.0
DEFAULT_MAX_PHI_RAD: Final[float] = 32.0 * math.pi  # 16 full revolutions max winding threshold


class KerrTrajectoryStatus(str, Enum):
    """Physical classification of the Kerr null geodesic trajectory.

    Attributes:
        CAPTURED: The photon crosses the outer event horizon stopping boundary
            into the black hole.
        ESCAPED: The photon encounters a radial periapsis turning point and escapes
            back out to the asymptotic outer boundary.
        NEAR_CRITICAL: The photon approaches the unstable spherical photon orbit region
            and winds around multiple times near the critical shadow threshold.
        UNRESOLVED: Numerical integration reached its maximum affine/step budget
            without definitively establishing capture or escape.
        SOLVER_ERROR: The ODE integrator encountered a mathematical singularity or runtime error.
    """

    CAPTURED = "CAPTURED"
    ESCAPED = "ESCAPED"
    NEAR_CRITICAL = "NEAR_CRITICAL"
    UNRESOLVED = "UNRESOLVED"
    SOLVER_ERROR = "SOLVER_ERROR"


class KerrRayTerminationReason(str, Enum):
    """Specific event that terminated the numerical trajectory integration.

    Attributes:
        HORIZON_PENETRATION: Trajectory crossed inward past x_+ * (1 + buffer).
        ESCAPE_BOUNDARY_REACHED: Trajectory moved outward past the escape radius x_escape.
        MAX_MINO_TIME_EXCEEDED: Integration reached the maximum allowed Mino parameter gamma.
        MAX_ANGLE_EXCEEDED: Integration exceeded the maximum allowed azimuth winding angle.
        SOLVER_ABORTED: The underlying SciPy ODE solver reported failure or non-finite values.
    """

    HORIZON_PENETRATION = "HORIZON_PENETRATION"
    ESCAPE_BOUNDARY_REACHED = "ESCAPE_BOUNDARY_REACHED"
    MAX_MINO_TIME_EXCEEDED = "MAX_MINO_TIME_EXCEEDED"
    MAX_ANGLE_EXCEEDED = "MAX_ANGLE_EXCEEDED"
    SOLVER_ABORTED = "SOLVER_ABORTED"


@dataclass(frozen=True)
class KerrRayInitialConditions:
    """Immutable record of the initial state and constants of motion for a Kerr null geodesic.

    Attributes:
        mass_kg: Black hole mass M in kilograms (kg).
        a_star: Dimensionless spin parameter a_* in [-1.0, 1.0].
        xi_bar: Dimensionless axial impact parameter xi_bar = c * L_z / (E * r_g).
        eta_bar: Dimensionless Carter impact parameter eta_bar = c^2 * Q / (E^2 * r_g^2).
        initial_r_m: Initial radial coordinate in meters (m).
        initial_r_rg: Initial dimensionless radius x_0 = r_0 / r_g.
        initial_theta_rad: Initial polar colatitude theta_0 in radians.
        initial_phi_rad: Initial azimuth phi_0 in radians.
        initial_vx: Initial radial Mino velocity dx/dgamma.
        initial_vtheta: Initial polar Mino velocity dtheta/dgamma.
        alpha_rg: Optional celestial screen coordinate alpha / r_g (if observer ray).
        beta_rg: Optional celestial screen coordinate beta / r_g (if observer ray).
        observer_inclination_rad: Optional observer inclination theta_o in radians.
    """

    mass_kg: float
    a_star: float
    xi_bar: float
    eta_bar: float
    initial_r_m: float
    initial_r_rg: float
    initial_theta_rad: float
    initial_phi_rad: float
    initial_vx: float
    initial_vtheta: float
    alpha_rg: float | None = None
    beta_rg: float | None = None
    observer_inclination_rad: float | None = None


@dataclass(frozen=True)
class KerrRayTrajectoryResult:
    """Complete, immutable result of a numerical Kerr null geodesic integration.

    Attributes:
        status: Physical trajectory classification (CAPTURED, ESCAPED, NEAR_CRITICAL, etc.).
        termination_reason: Specific reason the numerical integration stopped.
        initial_conditions: KerrRayInitialConditions record.
        mass_kg: Black hole mass M in kilograms (kg).
        a_star: Dimensionless spin parameter a_*.
        gravitational_radius_m: Gravitational radius r_g = G * M / c^2 in meters.
        outer_horizon_radius_m: Outer event horizon radius r_+ in meters.
        outer_horizon_radius_rg: Dimensionless outer horizon radius x_+.
        xi_bar: Dimensionless axial impact parameter xi_bar.
        eta_bar: Dimensionless Carter impact parameter eta_bar.
        gamma_samples: Tuple of sampled dimensionless Mino time parameters gamma.
        radius_rg_samples: Tuple of dimensionless radial coordinates x = r / r_g.
        radius_m_samples: Tuple of physical radial coordinates r in meters.
        theta_rad_samples: Tuple of polar colatitudes theta in radians.
        phi_rad_samples: Tuple of azimuthal angles phi in radians.
        coord_time_rg_samples: Tuple of dimensionless coordinate times c * t / r_g.
        coord_time_s_samples: Tuple of physical coordinate times t in seconds.
        closest_approach_rg: Distance of closest approach (periapsis) in units of r_g, or None if captured without turning.
        closest_approach_m: Distance of closest approach (periapsis) in meters, or None.
        min_theta_rad: Minimum polar colatitude reached along the trajectory in radians.
        max_theta_rad: Maximum polar colatitude reached along the trajectory in radians.
        total_phi_change_rad: Net azimuthal coordinate rotation Delta phi = phi_final - phi_initial in radians.
        max_radial_constraint_violation: Maximum absolute relative violation |v_x^2 - R(x)| / max(1, R(x)).
        max_polar_constraint_violation: Maximum absolute violation |v_theta^2 - Theta(theta)|.
        integration_success: Boolean indicating solver completed cleanly without unhandled exceptions.
        solver_statistics: Mapping of numerical solver counters (nfev, nsteps, method).
    """

    status: KerrTrajectoryStatus
    termination_reason: KerrRayTerminationReason
    initial_conditions: KerrRayInitialConditions
    mass_kg: float
    a_star: float
    gravitational_radius_m: float
    outer_horizon_radius_m: float
    outer_horizon_radius_rg: float
    xi_bar: float
    eta_bar: float
    gamma_samples: tuple[float, ...]
    radius_rg_samples: tuple[float, ...]
    radius_m_samples: tuple[float, ...]
    theta_rad_samples: tuple[float, ...]
    phi_rad_samples: tuple[float, ...]
    coord_time_rg_samples: tuple[float, ...]
    coord_time_s_samples: tuple[float, ...]
    closest_approach_rg: float | None
    closest_approach_m: float | None
    min_theta_rad: float
    max_theta_rad: float
    total_phi_change_rad: float
    max_radial_constraint_violation: float
    max_polar_constraint_violation: float
    integration_success: bool
    solver_statistics: Mapping[str, Any]


# ==============================================================================
# 1. SCREEN COORDINATE CONVERSIONS & INITIAL CONDITIONS
# ==============================================================================

def calculate_kerr_constants_from_screen_coords(
    alpha_rg: float,
    beta_rg: float,
    a_star: float,
    theta_o_rad: float,
) -> tuple[float, float]:
    """Convert observer celestial screen coordinates (alpha, beta) into Kerr impact parameters.

    Equations (Bardeen 1973):
        xi_bar = -alpha * sin(theta_o)
        eta_bar = beta^2 + (alpha^2 - a_*^2) * cos^2(theta_o)

    Units:
        alpha_rg: Dimensionless horizontal coordinate alpha / r_g.
        beta_rg: Dimensionless vertical coordinate beta / r_g.
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        theta_o_rad: Observer polar inclination theta_o in radians [0, pi].

    Returns:
        Tuple (xi_bar, eta_bar) as dimensionless floats.

    Raises:
        ValueError: If theta_o is out of bounds or inputs are non-finite.
        TypeError: If inputs are non-numeric.
    """
    if (
        not isinstance(alpha_rg, (int, float))
        or not isinstance(beta_rg, (int, float))
        or not isinstance(a_star, (int, float))
        or not isinstance(theta_o_rad, (int, float))
    ):
        raise TypeError("All coordinates and parameters must be numeric.")

    alpha = float(alpha_rg)
    beta = float(beta_rg)
    spin = validate_kerr_spin(a_star)
    th_o = validate_theta(theta_o_rad)

    if math.isnan(alpha) or math.isinf(alpha):
        raise ValueError(f"Screen coordinate alpha must be finite, got {alpha}.")
    if math.isnan(beta) or math.isinf(beta):
        raise ValueError(f"Screen coordinate beta must be finite, got {beta}.")

    sin_th = math.sin(th_o)
    cos_th = math.cos(th_o)

    xi_bar = -alpha * sin_th
    eta_bar = (beta**2) + ((alpha**2) - (spin**2)) * (cos_th**2)

    return xi_bar, eta_bar


# ==============================================================================
# 2. SECOND-ORDER MINO-TIME EQUATIONS OF MOTION
# ==============================================================================

def calculate_kerr_geodesic_derivatives(
    gamma: float,
    state: Sequence[float],
    a_star: float,
    xi_bar: float,
    eta_bar: float,
) -> list[float]:
    """Compute the state derivatives for the second-order Kerr null-geodesic ODE system.

    State Vector y:
        y[0] = x        (dimensionless radius r / r_g)
        y[1] = v_x      (radial velocity dx / dgamma)
        y[2] = theta    (polar colatitude in radians)
        y[3] = v_theta  (polar velocity dtheta / dgamma)
        y[4] = phi      (azimuth in radians)
        y[5] = t_tilde  (dimensionless coordinate time c * t / r_g)

    Equations of Motion:
        dx / dgamma = v_x
        dv_x / dgamma = (1 / 2) * dR/dx
        dtheta / dgamma = v_theta
        dv_theta / dgamma = (1 / 2) * dTheta/dtheta
        dphi / dgamma = Phi_r(x) + Phi_theta(theta)
        dt_tilde / dgamma = T_r(x) + T_theta(theta)

    Smooth Turning Points:
        dv_x/dgamma and dv_theta/dgamma are non-singular continuous derivatives of the
        respective potentials R(x) and Theta(theta), enabling smooth integration through
        radial and polar turning points without manual sign branching.

    Args:
        gamma: Independent Mino time parameter.
        state: State vector [x, v_x, theta, v_theta, phi, t_tilde].
        a_star: Dimensionless spin parameter.
        xi_bar: Dimensionless axial impact parameter.
        eta_bar: Dimensionless Carter impact parameter.

    Returns:
        List of 6 derivative values [dx, dv_x, dtheta, dv_theta, dphi, dt_tilde].
    """
    x, vx, th, vth, phi, t_tilde = state

    # Ensure strictly positive radial coordinate
    x_val = max(1e-4, x)
    spin = a_star
    fxi = xi_bar
    feta = eta_bar

    # 1. Radial Acceleration: dv_x / dgamma = 0.5 * dR/dx
    p_term = (x_val**2) + (spin**2) - spin * fxi
    q_term = feta + ((fxi - spin) ** 2)
    # Analytical dR/dx from Day 11:
    dr_dx = (4.0 * x_val * p_term) - ((2.0 * x_val - 2.0) * q_term)
    dvx = 0.5 * dr_dx

    # 2. Polar Acceleration: dv_theta / dgamma = 0.5 * dTheta/dtheta
    # dTheta/dtheta = -2 * a_*^2 * sin(theta) * cos(theta) + 2 * xi_bar^2 * cos(theta) / sin^3(theta)
    sin_th = math.sin(th)
    cos_th = math.cos(th)

    if abs(fxi) < 1e-12:
        # If xi == 0, centrifugal barrier is identically zero (e.g. polar orbit or on-axis ray)
        dvth = -0.5 * (spin**2) * math.sin(2.0 * th)
    else:
        # Centrifugal repulsion away from the poles: + xi_bar^2 * cos(theta) / sin^3(theta)
        sin_sq = max(1e-14, sin_th**2)
        sin_cube = sin_sq * math.sqrt(sin_sq)
        centrifugal_accel = (fxi**2) * cos_th / sin_cube
        dvth = -0.5 * (spin**2) * math.sin(2.0 * th) + centrifugal_accel

    # 3. Delta(x) = x^2 - 2*x + a_*^2
    delta = (x_val**2) - (2.0 * x_val) + (spin**2)
    # Safe delta lower bound to avoid division by zero right at or inside horizon
    delta_safe = max(1e-12, delta)

    # 4. Azimuthal Evolution: dphi / dgamma = Phi_r(x) + Phi_theta(theta)
    sin_sq_safe = max(1e-12, sin_th**2)
    phi_r = (spin / delta_safe) * p_term
    phi_th = (fxi / sin_sq_safe) - spin
    dphi = phi_r + phi_th

    # 5. Coordinate Time Evolution: dt_tilde / dgamma = T_r(x) + T_theta(theta)
    t_r = (((x_val**2) + (spin**2)) / delta_safe) * p_term
    t_th = (spin * fxi) - ((spin**2) * sin_sq_safe)
    dt_tilde = t_r + t_th

    return [vx, dvx, vth, dvth, dphi, dt_tilde]


# ==============================================================================
# 3. NUMERICAL GEODESIC INTEGRATOR
# ==============================================================================

def simulate_kerr_null_geodesic(
    mass_kg: float,
    a_star: float,
    xi_bar: float,
    eta_bar: float,
    initial_r_rg: float,
    initial_theta_rad: float,
    initial_phi_rad: float = 0.0,
    initial_vx_sign: int = -1,
    initial_vtheta_sign: int = -1,
    horizon_buffer: float = DEFAULT_HORIZON_BUFFER,
    escape_radius_rg: float | None = None,
    max_gamma: float = DEFAULT_MAX_GAMMA,
    max_phi_rad: float = DEFAULT_MAX_PHI_RAD,
    rtol: float = DEFAULT_KERR_RTOL,
    atol: float = DEFAULT_KERR_ATOL,
    integrator_method: str = DEFAULT_KERR_METHOD,
    alpha_rg: float | None = None,
    beta_rg: float | None = None,
    observer_inclination_rad: float | None = None,
) -> KerrRayTrajectoryResult:
    """Numerically integrate a Kerr null geodesic in dimensionless Mino-time.

    Args:
        mass_kg: Black hole mass M in kilograms (must be strictly positive).
        a_star: Dimensionless spin parameter a_* in [-1.0, 1.0].
        xi_bar: Dimensionless axial impact parameter.
        eta_bar: Dimensionless Carter impact parameter.
        initial_r_rg: Initial dimensionless radius x_0 = r_0 / r_g.
        initial_theta_rad: Initial polar colatitude theta_0 in radians [0, pi].
        initial_phi_rad: Initial azimuth phi_0 in radians.
        initial_vx_sign: Initial radial direction (-1 for incoming, +1 for outgoing).
        initial_vtheta_sign: Initial polar direction (-1 for decreasing theta, +1 for increasing).
        horizon_buffer: Fractional distance above outer event horizon x_+ to terminate as CAPTURED.
        escape_radius_rg: Radius in r_g to terminate as ESCAPED (defaults to initial_r_rg).
        max_gamma: Maximum dimensionless Mino time parameter before termination.
        max_phi_rad: Maximum total angle change before terminating as NEAR_CRITICAL.
        rtol: Relative ODE solver tolerance.
        atol: Absolute ODE solver tolerance.
        integrator_method: SciPy integration algorithm (default "DOP853").
        alpha_rg: Optional screen coordinate alpha / r_g for record keeping.
        beta_rg: Optional screen coordinate beta / r_g for record keeping.
        observer_inclination_rad: Optional observer inclination for record keeping.

    Returns:
        Immutable KerrRayTrajectoryResult containing complete sampled trajectory and diagnostics.

    Raises:
        ValueError: If mass, spin, or coordinates are physically invalid.
        TypeError: If inputs are non-numeric.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    x0 = validate_radius(initial_r_rg * calculate_kerr_gravitational_radius(m)) / calculate_kerr_gravitational_radius(m)
    th0 = validate_theta(initial_theta_rad)
    fxi = float(xi_bar)
    feta = float(eta_bar)

    if initial_vx_sign not in (-1, 1):
        raise ValueError(f"initial_vx_sign must be -1 or +1, got {initial_vx_sign}.")
    if initial_vtheta_sign not in (-1, 1):
        raise ValueError(f"initial_vtheta_sign must be -1 or +1, got {initial_vtheta_sign}.")
    if horizon_buffer <= 0.0 or horizon_buffer >= 1.0:
        raise ValueError(f"horizon_buffer must be in (0, 1), got {horizon_buffer}.")

    rg = calculate_kerr_gravitational_radius(m)
    r_outer_m = calculate_kerr_outer_horizon_radius(m, spin)
    x_plus = r_outer_m / rg

    if x0 <= x_plus:
        raise ValueError(
            f"Initial radius x_0 = {x0:.4f} must be strictly outside the event horizon x_+ = {x_plus:.4f}."
        )

    x_escape = float(escape_radius_rg) if escape_radius_rg is not None else x0
    if x_escape <= x_plus:
        raise ValueError(f"Escape radius {x_escape} must be strictly outside the event horizon {x_plus}.")

    # Stopping radius just outside outer horizon.
    # Adaptive buffer accounts for the coincidence of horizons as |a_*| -> 1
    # preventing x_stop from landing in the infinite winding coordinate zone where Delta -> 0
    horizon_gap = math.sqrt(max(0.0, 1.0 - (spin**2)))
    effective_buffer = max(horizon_buffer, 0.02 - 0.012 * horizon_gap)
    x_stop = x_plus * (1.0 + effective_buffer)

    # Initial velocities from exact potentials: v_x^2 = R(x_0), v_theta^2 = Theta(theta_0)
    r_pot_0 = calculate_kerr_radial_potential(x0, spin, fxi, feta)
    if r_pot_0 < -1e-10:
        raise ValueError(
            f"Initial conditions are forbidden by the radial potential: R({x0:.2f}) = {r_pot_0:.4e} < 0."
        )
    vx0 = initial_vx_sign * math.sqrt(max(0.0, r_pot_0))

    # Polar potential at theta_0:
    # If starting near the pole (sin(th0) approx 0), regularize slightly to prevent coordinate singularity
    th0_safe = th0
    if th0_safe < 1e-6:
        th0_safe = 1e-6
    elif th0_safe > math.pi - 1e-6:
        th0_safe = math.pi - 1e-6

    th_pot_0 = calculate_kerr_polar_potential(th0_safe, spin, fxi, feta)
    if th_pot_0 < -1e-10:
        raise ValueError(
            f"Initial conditions are forbidden by polar potential: Theta({th0:.2f}) = {th_pot_0:.4e} < 0."
        )
    vth0 = initial_vtheta_sign * math.sqrt(max(0.0, th_pot_0))

    initial_conditions = KerrRayInitialConditions(
        mass_kg=m,
        a_star=spin,
        xi_bar=fxi,
        eta_bar=feta,
        initial_r_m=x0 * rg,
        initial_r_rg=x0,
        initial_theta_rad=th0,
        initial_phi_rad=float(initial_phi_rad),
        initial_vx=vx0,
        initial_vtheta=vth0,
        alpha_rg=alpha_rg,
        beta_rg=beta_rg,
        observer_inclination_rad=observer_inclination_rad,
    )

    # Define ODE system wrapper
    def ode_system(g: float, y: Sequence[float]) -> list[float]:
        return calculate_kerr_geodesic_derivatives(g, y, spin, fxi, feta)

    # Terminal Event 1: Horizon Capture (x crosses x_stop inward)
    def event_horizon(g: float, y: Sequence[float]) -> float:
        return y[0] - x_stop

    event_horizon.terminal = True
    event_horizon.direction = -1

    # Terminal Event 2: Escape to Boundary (x crosses x_escape outward with vx > 0)
    def event_escape(g: float, y: Sequence[float]) -> float:
        # Only terminate if photon is moving outward (y[1] > 0)
        return (y[0] - x_escape) if y[1] > 0.0 else -1.0

    event_escape.terminal = True
    event_escape.direction = 1

    # Terminal Event 3: Maximum Azimuthal Winding
    def event_winding(g: float, y: Sequence[float]) -> float:
        return max_phi_rad - abs(y[4] - initial_phi_rad)

    event_winding.terminal = True
    event_winding.direction = -1

    # Initial state vector: [x, vx, theta, vtheta, phi, t_tilde]
    y0 = [x0, vx0, th0_safe, vth0, float(initial_phi_rad), 0.0]

    # Integrate with SciPy solve_ivp
    try:
        sol = solve_ivp(
            fun=ode_system,
            t_span=(0.0, max_gamma),
            y0=y0,
            events=[event_horizon, event_escape, event_winding],
            method=integrator_method,
            rtol=rtol,
            atol=atol,
            dense_output=True,
        )
    except Exception as exc:
        return KerrRayTrajectoryResult(
            status=KerrTrajectoryStatus.SOLVER_ERROR,
            termination_reason=KerrRayTerminationReason.SOLVER_ABORTED,
            initial_conditions=initial_conditions,
            mass_kg=m,
            a_star=spin,
            gravitational_radius_m=rg,
            outer_horizon_radius_m=r_outer_m,
            outer_horizon_radius_rg=x_plus,
            xi_bar=fxi,
            eta_bar=feta,
            gamma_samples=(0.0,),
            radius_rg_samples=(x0,),
            radius_m_samples=(x0 * rg,),
            theta_rad_samples=(th0,),
            phi_rad_samples=(float(initial_phi_rad),),
            coord_time_rg_samples=(0.0,),
            coord_time_s_samples=(0.0,),
            closest_approach_rg=None,
            closest_approach_m=None,
            min_theta_rad=th0,
            max_theta_rad=th0,
            total_phi_change_rad=0.0,
            max_radial_constraint_violation=float("inf"),
            max_polar_constraint_violation=float("inf"),
            integration_success=False,
            solver_statistics={"error": str(exc)},
        )

    # Extract trajectory components
    gammas = tuple(float(g) for g in sol.t)
    xs = tuple(float(val) for val in sol.y[0])
    vxs = tuple(float(val) for val in sol.y[1])
    thetas = tuple(float(val) for val in sol.y[2])
    vthetas = tuple(float(val) for val in sol.y[3])
    phis = tuple(float(val) for val in sol.y[4])
    t_tildes = tuple(float(val) for val in sol.y[5])

    r_meters = tuple(x * rg for x in xs)
    t_seconds = tuple(t * (rg / SPEED_OF_LIGHT) for t in t_tildes)

    # Classify outcome based on events
    ev_horizon_triggered = len(sol.t_events[0]) > 0
    ev_escape_triggered = len(sol.t_events[1]) > 0
    ev_winding_triggered = len(sol.t_events[2]) > 0

    x_final = xs[-1]
    vx_final = vxs[-1]
    x_pro, x_retro = calculate_kerr_spherical_photon_orbit_range(spin)

    if ev_horizon_triggered or x_final <= x_stop:
        status = KerrTrajectoryStatus.CAPTURED
        term_reason = KerrRayTerminationReason.HORIZON_PENETRATION
    elif ev_escape_triggered or (x_final >= x_escape - 1e-5 and vx_final > 0.0):
        status = KerrTrajectoryStatus.ESCAPED
        term_reason = KerrRayTerminationReason.ESCAPE_BOUNDARY_REACHED
    elif ev_winding_triggered:
        # Check if the ray is strictly infalling inside the innermost photon orbit
        # with R(x) strictly positive down to the horizon (no radial turning points possible)
        if vx_final < 0.0 and x_final <= (x_pro + 0.15):
            r_at_h = calculate_kerr_radial_potential(x_plus, spin, fxi, feta)
            if r_at_h > 0.0:
                status = KerrTrajectoryStatus.CAPTURED
                term_reason = KerrRayTerminationReason.HORIZON_PENETRATION
            else:
                status = KerrTrajectoryStatus.NEAR_CRITICAL
                term_reason = KerrRayTerminationReason.MAX_ANGLE_EXCEEDED
        else:
            status = KerrTrajectoryStatus.NEAR_CRITICAL
            term_reason = KerrRayTerminationReason.MAX_ANGLE_EXCEEDED
    elif sol.status == 0:
        # Reached max_gamma without event trigger
        if x_plus < x_final < (x_retro + 2.0):
            # Lingering within or near the photon orbit shell
            status = KerrTrajectoryStatus.NEAR_CRITICAL
            term_reason = KerrRayTerminationReason.MAX_MINO_TIME_EXCEEDED
        else:
            status = KerrTrajectoryStatus.UNRESOLVED
            term_reason = KerrRayTerminationReason.MAX_MINO_TIME_EXCEEDED
    else:
        status = KerrTrajectoryStatus.SOLVER_ERROR
        term_reason = KerrRayTerminationReason.SOLVER_ABORTED

    # Determine closest approach (periapsis):
    # Only meaningful if photon had a radial turning point (vx changed from negative to positive)
    closest_approach_rg: float | None = None
    if status == KerrTrajectoryStatus.ESCAPED or any(v > 0.0 for v in vxs[1:]):
        # Look for sign change in vx to bracket turning point
        turning_indices = [i for i in range(len(vxs) - 1) if vxs[i] <= 0.0 and vxs[i + 1] > 0.0]
        if turning_indices and sol.sol is not None:
            idx = turning_indices[0]
            g1, g2 = gammas[idx], gammas[idx + 1]
            try:
                # Find root where vx(gamma) == 0
                res = root_scalar(lambda g: sol.sol(g)[1], bracket=[g1, g2], method="brentq")
                closest_approach_rg = float(sol.sol(res.root)[0])
            except Exception:
                closest_approach_rg = min(xs)
        else:
            closest_approach_rg = min(xs)

    closest_approach_m = closest_approach_rg * rg if closest_approach_rg is not None else None

    # Calculate constraint violations along trajectory
    # C_r = |vx^2 - R(x)| / max(1, R(x))
    # C_theta = |vtheta^2 - Theta(theta)|
    radial_violations = []
    polar_violations = []
    for cur_x, cur_vx, cur_th, cur_vth in zip(xs, vxs, thetas, vthetas):
        r_pot = calculate_kerr_radial_potential(cur_x, spin, fxi, feta)
        # Regularize colatitude coordinate near rotation poles [0, pi]
        cur_th_safe = max(1e-8, min(math.pi - 1e-8, abs(cur_th)))
        th_pot = calculate_kerr_polar_potential(cur_th_safe, spin, fxi, feta)

        r_err = abs((cur_vx**2) - r_pot) / max(1.0, abs(r_pot))
        radial_violations.append(r_err)

        if math.isfinite(th_pot):
            th_err = abs((cur_vth**2) - th_pot)
            polar_violations.append(th_err)

    max_r_violation = max(radial_violations) if radial_violations else 0.0
    max_th_violation = max(polar_violations) if polar_violations else 0.0

    solver_stats = {
        "nfev": getattr(sol, "nfev", 0),
        "nsteps": len(sol.t),
        "method": integrator_method,
        "solver_message": getattr(sol, "message", "Simulation completed."),
    }

    return KerrRayTrajectoryResult(
        status=status,
        termination_reason=term_reason,
        initial_conditions=initial_conditions,
        mass_kg=m,
        a_star=spin,
        gravitational_radius_m=rg,
        outer_horizon_radius_m=r_outer_m,
        outer_horizon_radius_rg=x_plus,
        xi_bar=fxi,
        eta_bar=feta,
        gamma_samples=gammas,
        radius_rg_samples=xs,
        radius_m_samples=r_meters,
        theta_rad_samples=thetas,
        phi_rad_samples=phis,
        coord_time_rg_samples=t_tildes,
        coord_time_s_samples=t_seconds,
        closest_approach_rg=closest_approach_rg,
        closest_approach_m=closest_approach_m,
        min_theta_rad=min(thetas),
        max_theta_rad=max(thetas),
        total_phi_change_rad=phis[-1] - phis[0],
        max_radial_constraint_violation=max_r_violation,
        max_polar_constraint_violation=max_th_violation,
        integration_success=sol.success,
        solver_statistics=solver_stats,
    )


# ==============================================================================
# 4. OBSERVER SCREEN BACKWARD RAY-TRACING
# ==============================================================================

def ray_trace_kerr_screen_photon(
    mass_kg: float,
    a_star: float,
    alpha_rg: float,
    beta_rg: float,
    observer_inclination_rad: float,
    starting_radius_rg: float = DEFAULT_STARTING_RADIUS_RG,
    horizon_buffer: float = DEFAULT_HORIZON_BUFFER,
    max_gamma: float = DEFAULT_MAX_GAMMA,
    rtol: float = DEFAULT_KERR_RTOL,
    atol: float = DEFAULT_KERR_ATOL,
    integrator_method: str = DEFAULT_KERR_METHOD,
) -> KerrRayTrajectoryResult:
    """Trace a null geodesic backward in time from an observer's screen into Kerr spacetime.

    Coordinate & Sign Conventions:
        - The observer is situated at a large radial coordinate r_0 = starting_radius_rg * r_g
          and polar inclination theta_o.
        - alpha_rg is the horizontal screen impact parameter (perpendicular to spin axis).
        - beta_rg is the vertical screen impact parameter (parallel to projected spin axis).
        - Backward ray-tracing propagates photons backward along their paths from the camera:
          initial radial velocity is strictly inward (dx/dgamma < 0).
        - For the vertical coordinate: beta > 0 corresponds to a ray aimed towards decreasing
          polar colatitude (northward, dtheta/dgamma < 0), so initial v_theta = -beta.

    Args:
        mass_kg: Black hole mass in kg (> 0).
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        alpha_rg: Dimensionless horizontal celestial coordinate alpha / r_g.
        beta_rg: Dimensionless vertical celestial coordinate beta / r_g.
        observer_inclination_rad: Observer polar inclination theta_o in radians.
        starting_radius_rg: Distance of the observer in gravitational radii r_g.
        horizon_buffer: Buffer fraction above event horizon to declare CAPTURED.
        max_gamma: Maximum Mino time budget.
        rtol: Relative ODE tolerance.
        atol: Absolute ODE tolerance.
        integrator_method: Numerical ODE solver method (default "DOP853").

    Returns:
        KerrRayTrajectoryResult containing the complete backward trajectory.
    """
    sr = float(starting_radius_rg)
    if (
        not math.isfinite(sr)
        or sr < MIN_SUPPORTED_STARTING_RADIUS_RG
        or sr > MAX_SUPPORTED_STARTING_RADIUS_RG
    ):
        raise ValueError(
            f"Unsupported observer starting_radius_rg={starting_radius_rg}: "
            f"supported range is [{MIN_SUPPORTED_STARTING_RADIUS_RG}, "
            f"{MAX_SUPPORTED_STARTING_RADIUS_RG}] r_g for second-order Mino-time stability."
        )

    xi_bar, eta_bar = calculate_kerr_constants_from_screen_coords(
        alpha_rg=alpha_rg,
        beta_rg=beta_rg,
        a_star=a_star,
        theta_o_rad=observer_inclination_rad,
    )

    # Momentum signs for backward ray-tracing:
    # 1. Inward radial motion from observer: initial_vx_sign = -1
    # 2. Polar motion: initial v_theta = -beta (so sign is -1 if beta >= 0, +1 if beta < 0)
    initial_vth_sign = -1 if beta_rg >= 0.0 else 1

    return simulate_kerr_null_geodesic(
        mass_kg=mass_kg,
        a_star=a_star,
        xi_bar=xi_bar,
        eta_bar=eta_bar,
        initial_r_rg=starting_radius_rg,
        initial_theta_rad=observer_inclination_rad,
        initial_phi_rad=0.0,
        initial_vx_sign=-1,
        initial_vtheta_sign=initial_vth_sign,
        horizon_buffer=horizon_buffer,
        escape_radius_rg=starting_radius_rg,
        max_gamma=max_gamma,
        rtol=rtol,
        atol=atol,
        integrator_method=integrator_method,
        alpha_rg=alpha_rg,
        beta_rg=beta_rg,
        observer_inclination_rad=observer_inclination_rad,
    )

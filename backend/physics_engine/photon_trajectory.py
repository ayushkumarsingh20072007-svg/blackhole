"""Numerical photon trajectory simulation engine for Schwarzschild spacetime.

This module numerically solves the null-geodesic orbit equation for light moving
in the equatorial plane (theta = pi/2) of a static, uncharged Schwarzschild black hole:
- Non-rotating (angular momentum J = 0, spin a = 0).
- Uncharged (electric charge Q = 0).
- Spherically symmetric and static (Birkhoff's theorem).
- Geometric-optics approximation (test photons).
- Equatorial motion (theta = pi/2, dtheta = 0).

Scientific Foundation:
Let u = 1 / r be the inverse Schwarzschild radial coordinate.
From the exterior Schwarzschild metric ds^2 = 0 with conserved energy E and angular
momentum L, the first-order radial null-geodesic equation is:
    (du / dphi)^2 + u^2 - r_s * u^3 = 1 / b^2
where:
    b = c * L / E  (impact parameter in meters)
    r_s = 2 * G * M / c^2  (Schwarzschild radius in meters)

Differentiating with respect to the azimuthal angle phi yields the second-order
Binet-type orbit equation:
    d^2u / dphi^2 + u = (3 / 2) * r_s * u^2 = (3 * G * M / c^2) * u^2

Initial Conditions:
For an incoming photon starting at a large finite outer radius R_0 with impact parameter b:
    u(0) = 1 / R_0
From the exact energy equation:
    (du / dphi)(0) = + sqrt( 1 / b^2 - u_0^2 + r_s * u_0^3 )
The positive root corresponds to incoming motion (u increasing as phi increases,
meaning radius r = 1/u is decreasing towards the black hole).

Physical Trajectory Regimes:
1. SCATTERED:
   The photon reaches a periapsis turning point (du/dphi = 0) outside the photon sphere,
   curves through periapsis, and escapes back out to r = R_0 (u = 1/R_0) with du/dphi < 0.
2. CAPTURED:
   The photon surmounts the centrifugal barrier and plunges inward towards the event
   horizon. Numerical integration terminates at a safe buffer radius r_stop = (1 + buffer) * r_s
   strictly outside the coordinate singularity at r_s.
3. CRITICAL / NEAR-CRITICAL:
   For b approx b_critical = (3 * sqrt(3) / 2) * r_s, the photon approaches the unstable
   photon sphere r_ph = 1.5 * r_s and winds around multiple times. The solver terminates
   safely when reaching a documented max_phi_rad threshold.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Any, Final, Mapping

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import root_scalar

from backend.physics_engine.constants import (
    GRAVITATIONAL_CONSTANT,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.photon_orbits import (
    LightTrajectoryType,
    calculate_critical_impact_parameter,
)
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius
from backend.physics_engine.units import (
    validate_finite_positive,
    validate_impact_parameter,
    validate_mass,
    validate_stationary_radius,
)

# Default numerical integration parameters
DEFAULT_MAX_PHI_RAD: Final[float] = 8.0 * math.pi  # 4 full revolutions
DEFAULT_HORIZON_BUFFER: Final[float] = 0.01        # Stop at r = 1.01 * r_s
DEFAULT_RTOL: Final[float] = 1e-10
DEFAULT_ATOL: Final[float | None] = None           # Dynamically scaled to boundary scale u0 = 1/R_0
DEFAULT_INTEGRATOR_METHOD: Final[str] = "DOP853"   # 8th-order Runge-Kutta with adaptive step size


class TrajectoryTerminationReason(str, Enum):
    """Detailed reason for numerical trajectory integration termination.

    Attributes:
        ESCAPED_TO_INFINITY: The photon encountered its radial periapsis turning point
            and successfully propagated back out to the starting escape boundary (r >= R_0).
        HORIZON_APPROACH: The photon plunged past the photon sphere and reached the
            safe stopping boundary just outside the event horizon (r <= (1 + buffer) * r_s).
        MAX_ANGLE_EXCEEDED: The integration completed the maximum allowed angular coordinate
            (phi >= max_phi_rad), indicating an asymptotically winding or near-critical trajectory.
        SOLVER_ERROR: The underlying ODE solver aborted or failed to converge.
    """

    ESCAPED_TO_INFINITY = "ESCAPED_TO_INFINITY"
    HORIZON_APPROACH = "HORIZON_APPROACH"
    MAX_ANGLE_EXCEEDED = "MAX_ANGLE_EXCEEDED"
    SOLVER_ERROR = "SOLVER_ERROR"


@dataclass(frozen=True)
class PhotonTrajectoryResult:
    """Structured, immutable numerical result of a Schwarzschild photon trajectory simulation.

    Attributes:
        trajectory_type: Physical classification based on the numerical outcome
            (LightTrajectoryType.SCATTERED, CAPTURED, or CRITICAL), or None if
            unresolved due to premature angle truncation or solver failure.
        mass_kg: Gravitating mass of the black hole in kilograms (kg).
        impact_parameter_m: Perpendicular impact parameter at infinity in meters (m).
        starting_radius_m: Initial radial coordinate R_0 in meters (m).
        phi_rad: Traversed azimuthal angles as an immutable tuple of floats in radians.
        radius_m: Corresponding radial coordinates r(phi) = 1/u(phi) in meters.
        u_per_m: Reciprocal radial coordinates u(phi) in inverse meters (m^-1).
        du_dphi_per_m_rad: First derivatives du/dphi in m^-1 rad^-1.
        integration_success: Boolean flag indicating whether the numerical ODE solver
            completed without runtime error.
        termination_reason: TrajectoryTerminationReason identifying why integration stopped.
        closest_approach_radius_m: Distance of closest approach (periapsis) in meters,
            or None if the photon plunged into the horizon buffer without turning.
        total_deflection_rad: Net gravitational deflection angle in radians for scattered
            trajectories, defined relative to the asymptotic flat-space chord:
            delta_phi = phi_escape - (pi - 2 * arcsin(b / R_0)). None for captured/critical rays.
        solver_statistics: Mapping of numerical performance counters (nfev, nsteps, method).
    """

    trajectory_type: LightTrajectoryType | None
    mass_kg: float
    impact_parameter_m: float
    starting_radius_m: float
    phi_rad: tuple[float, ...]
    radius_m: tuple[float, ...]
    u_per_m: tuple[float, ...]
    du_dphi_per_m_rad: tuple[float, ...]
    integration_success: bool
    termination_reason: TrajectoryTerminationReason
    closest_approach_radius_m: float | None
    total_deflection_rad: float | None
    solver_statistics: Mapping[str, Any]


def validate_trajectory_parameters(
    mass_kg: float,
    impact_parameter_m: float,
    starting_radius_m: float,
    max_phi_rad: float,
    horizon_buffer: float,
    rtol: float,
    atol: float | None,
) -> tuple[float, float, float, float, float, float, float, float | None]:
    """Validate all physical and numerical parameters for a photon trajectory simulation.

    Args:
        mass_kg: Black hole mass in kg (> 0).
        impact_parameter_m: Impact parameter in meters (> 0).
        starting_radius_m: Starting radius in meters (> r_s and > b).
        max_phi_rad: Maximum integration angle in radians (> 0).
        horizon_buffer: Fractional distance above r_s (> 0 and < 1).
        rtol: Relative ODE tolerance (> 0).
        atol: Absolute ODE tolerance (> 0), or None for automatic boundary scaling.

    Returns:
        Tuple of validated parameters (m, b, R0, rs, max_phi, buffer, rtol, atol).

    Raises:
        TypeError: If any parameter is non-numeric.
        ValueError: If any parameter is non-positive, non-finite, or violates geometry.
    """
    m = validate_mass(mass_kg)
    b = validate_impact_parameter(impact_parameter_m)
    rs = calculate_schwarzschild_radius(m)
    r0 = validate_stationary_radius(starting_radius_m, rs)

    # In geometric optics, an incoming ray from spatial infinity with impact parameter b
    # starting at radius R_0 must have R_0 > b so that sin(phi_0) = b / R_0 <= 1.
    if r0 <= b:
        raise ValueError(
            f"Invalid starting radius R_0={r0} m: must be strictly greater than "
            f"impact parameter b={b} m to represent an incoming asymptotic ray (R_0 > b)."
        )

    max_phi = validate_finite_positive(max_phi_rad, "max_phi_rad", "radians")
    buf = validate_finite_positive(horizon_buffer, "horizon_buffer", "fraction")
    if buf >= 1.0:
        raise ValueError(
            f"Invalid horizon_buffer={buf}: must be a small positive fraction (< 1.0)."
        )

    val_rtol = validate_finite_positive(rtol, "rtol", "dimensionless")
    val_atol = (
        validate_finite_positive(atol, "atol", "dimensionless")
        if atol is not None
        else None
    )

    return m, b, r0, rs, max_phi, buf, val_rtol, val_atol


def simulate_photon_trajectory(
    mass_kg: float,
    impact_parameter_m: float,
    starting_radius_m: float,
    max_phi_rad: float = DEFAULT_MAX_PHI_RAD,
    horizon_buffer: float = DEFAULT_HORIZON_BUFFER,
    rtol: float = DEFAULT_RTOL,
    atol: float | None = DEFAULT_ATOL,
    method: str = DEFAULT_INTEGRATOR_METHOD,
    max_step: float | None = None,
) -> PhotonTrajectoryResult:
    """Numerically integrate the equatorial null geodesic orbit equation in Schwarzschild spacetime.

    Solves the system:
        du / dphi = v
        dv / dphi = -u + (3/2) * r_s * u^2

    Initial conditions at phi = 0:
        u(0) = 1 / starting_radius_m
        v(0) = + sqrt( 1 / b^2 - u(0)^2 + r_s * u(0)^3 )

    Events tracked during integration:
    1. Escape event: u(phi) crosses u(0) from above (v < 0), meaning the photon reached periapsis
       and returned to r >= starting_radius_m. Terminal event.
    2. Horizon approach event: u(phi) reaches 1 / ((1 + horizon_buffer) * r_s), indicating the
       photon plunged inward past the photon sphere towards the horizon. Terminal event.
    3. Maximum angle: phi reaches max_phi_rad without escape or plunge. Natural integration bound.

    Args:
        mass_kg: Gravitating mass of the Schwarzschild black hole in kg.
        impact_parameter_m: Perpendicular impact parameter at infinity in meters (m).
        starting_radius_m: Outer release radius R_0 in meters (m). Must exceed both r_s and b.
        max_phi_rad: Maximum integration angle in radians. Defaults to 8*pi (4 revolutions).
        horizon_buffer: Fractional distance above horizon for capture cutoff. Defaults to 0.01 (1%).
        rtol: Relative tolerance for adaptive ODE integrator. Defaults to 1e-10.
        atol: Absolute tolerance for adaptive ODE integrator. Defaults to 1e-12.
        method: ODE solver method supported by scipy.integrate.solve_ivp. Defaults to "DOP853".
        max_step: Maximum step size in radians (optional).

    Returns:
        PhotonTrajectoryResult dataclass containing numerical trajectories and classification.

    Raises:
        TypeError: If inputs are of invalid types.
        ValueError: If inputs violate physical constraints or boundaries.
    """
    m, b, r0, rs, max_phi, buf, val_rtol, val_atol = validate_trajectory_parameters(
        mass_kg=mass_kg,
        impact_parameter_m=impact_parameter_m,
        starting_radius_m=starting_radius_m,
        max_phi_rad=max_phi_rad,
        horizon_buffer=horizon_buffer,
        rtol=rtol,
        atol=atol,
    )

    # Initial conditions
    u0 = 1.0 / r0
    energy_term = (1.0 / (b**2)) - (u0**2) + (rs * (u0**3))
    if energy_term < 0.0:
        # Numerically degenerate case: photon cannot propagate inward at starting radius
        raise ValueError(
            f"Non-propagating initial state: kinetic term 1/b^2 - U(R_0) = {energy_term} < 0. "
            f"Starting radius R_0={r0} m is in a classically forbidden region for b={b} m."
        )
    v0 = math.sqrt(energy_term)

    # Cutoff radius for event horizon approach
    r_stop = (1.0 + buf) * rs
    u_stop = 1.0 / r_stop

    # Define ODE system
    def orbit_ode(phi: float, y: np.ndarray) -> list[float]:
        u, v = y[0], y[1]
        du_dphi = v
        dv_dphi = -u + 1.5 * rs * (u**2)
        return [du_dphi, dv_dphi]

    # Event 1: Outgoing escape back to starting radius R_0
    def escape_event(phi: float, y: np.ndarray) -> float:
        # Trigger when u decreases back down to u0 (i.e. r increases back to R0)
        return y[0] - u0

    escape_event.terminal = True
    escape_event.direction = -1.0  # u decreasing through u0 (v < 0)

    # Event 2: Plunge into horizon buffer
    def horizon_event(phi: float, y: np.ndarray) -> float:
        # Trigger when u increases up to u_stop (i.e. r decreases to r_stop)
        return y[0] - u_stop

    horizon_event.terminal = True
    horizon_event.direction = 1.0  # u increasing through u_stop (v > 0)

    events = [escape_event, horizon_event]

    # Calibrate absolute tolerance to the physical scale of u0 = 1/R0 to prevent
    # uncalibrated absolute tolerances from swamping relative step error.
    if val_atol is None:
        effective_atol = val_rtol * u0 * 1e-3
    else:
        effective_atol = (
            min(val_atol, val_rtol * u0 * 1e-2)
            if val_atol > u0 * 1e-2
            else val_atol
        )

    solver_kwargs: dict[str, Any] = {
        "method": method,
        "events": events,
        "rtol": val_rtol,
        "atol": effective_atol,
        "dense_output": True,
    }
    if max_step is not None:
        solver_kwargs["max_step"] = float(max_step)

    sol = solve_ivp(
        orbit_ode,
        t_span=(0.0, max_phi),
        y0=[u0, v0],
        **solver_kwargs,
    )

    # Analyze solver results and determine termination reason
    phi_arr = sol.t
    u_arr = sol.y[0]
    v_arr = sol.y[1]

    # Check for numerical instability or solver failure
    if not sol.success and len(sol.t_events[0]) == 0 and len(sol.t_events[1]) == 0:
        return PhotonTrajectoryResult(
            trajectory_type=None,
            mass_kg=m,
            impact_parameter_m=b,
            starting_radius_m=r0,
            phi_rad=tuple(float(x) for x in phi_arr),
            radius_m=tuple(float(1.0 / x) if x > 0 else float("inf") for x in u_arr),
            u_per_m=tuple(float(x) for x in u_arr),
            du_dphi_per_m_rad=tuple(float(x) for x in v_arr),
            integration_success=False,
            termination_reason=TrajectoryTerminationReason.SOLVER_ERROR,
            closest_approach_radius_m=None,
            total_deflection_rad=None,
            solver_statistics={
                "message": sol.message,
                "nfev": sol.nfev,
                "status": sol.status,
                "method": method,
            },
        )

    phi_list = list(float(x) for x in phi_arr)
    u_list = list(float(x) for x in u_arr)
    v_list = list(float(x) for x in v_arr)

    # Locate turning point (periapsis where du/dphi = 0) using dense output root finding
    v_np = np.array(v_list)
    crossings = np.where((v_np[:-1] > 0) & (v_np[1:] <= 0))[0]

    phi_turn: float | None = None
    u_turn: float | None = None

    if len(crossings) > 0 and hasattr(sol, "sol") and sol.sol is not None:
        idx = int(crossings[0])
        p_left = phi_list[idx]
        p_right = phi_list[idx + 1]
        try:
            res_turn = root_scalar(
                lambda p: float(sol.sol(p)[1]),
                bracket=[p_left, p_right],
                method="brentq",
                xtol=1e-12,
                rtol=1e-12,
            )
            if res_turn.converged:
                phi_turn = float(res_turn.root)
                y_turn = sol.sol(phi_turn)
                u_turn = float(y_turn[0])
                # Insert exact turning point to ensure returned trajectory data
                # and closest_approach_radius_m are strictly consistent
                insert_idx = int(np.searchsorted(phi_list, phi_turn))
                if insert_idx == len(phi_list) or abs(phi_list[insert_idx] - phi_turn) > 1e-10:
                    phi_list.insert(insert_idx, phi_turn)
                    u_list.insert(insert_idx, u_turn)
                    v_list.insert(insert_idx, 0.0)
        except Exception:
            phi_turn = None
            u_turn = None

    has_escaped = len(sol.t_events[0]) > 0
    has_plunged = len(sol.t_events[1]) > 0

    closest_approach_m: float | None = None
    total_deflection: float | None = None
    trajectory_type: LightTrajectoryType | None = None

    if has_escaped:
        termination_reason = TrajectoryTerminationReason.ESCAPED_TO_INFINITY
        trajectory_type = LightTrajectoryType.SCATTERED

        # Closest approach corresponds to exact turning point maximum u
        if u_turn is not None and u_turn > 0:
            closest_approach_m = 1.0 / u_turn
        else:
            u_max = float(np.max(u_list))
            closest_approach_m = 1.0 / u_max if u_max > 0 else None

        # Net deflection calculation:
        # In flat space, chord angle between R_0 entry and R_0 exit is pi - 2 * arcsin(b / R_0).
        # Total traversed phi_escape exceeds this flat-space chord by exactly delta_phi.
        phi_escape = float(sol.t_events[0][0])
        phi_flat_chord = math.pi - 2.0 * math.asin(b / r0)
        total_deflection = phi_escape - phi_flat_chord

    elif has_plunged:
        termination_reason = TrajectoryTerminationReason.HORIZON_APPROACH
        trajectory_type = LightTrajectoryType.CAPTURED
        # For a captured ray, the minimum radius is the stopping radius r_stop
        closest_approach_m = r_stop

    else:
        # Reached max_phi_rad without escaping or plunging (asymptotic orbit / near-critical)
        termination_reason = TrajectoryTerminationReason.MAX_ANGLE_EXCEEDED
        if u_turn is not None and u_turn > 0:
            closest_approach_m = 1.0 / u_turn
        else:
            u_max = float(np.max(u_list))
            closest_approach_m = 1.0 / u_max if u_max > 0 else None
        phi_final = float(phi_list[-1])

        # Physical evidence verification for genuine critical winding:
        # 1. Does impact parameter closely match b_critical?
        # 2. Did the photon approach the unstable photon sphere (r_ph = 1.5 * rs)?
        # 3. Has it executed substantial angular progress (>= 2*pi radians)?
        b_crit = calculate_critical_impact_parameter(m)
        r_ph = 1.5 * rs
        is_near_b_crit = abs(b - b_crit) / b_crit < 0.05
        is_near_r_ph = (
            closest_approach_m is not None
            and abs(closest_approach_m - r_ph) / r_ph < 0.10
        )
        has_substantial_orbit = phi_final >= 2.0 * math.pi

        if is_near_b_crit and is_near_r_ph and has_substantial_orbit:
            trajectory_type = LightTrajectoryType.CRITICAL
        else:
            # Trajectory was terminated prematurely without establishing critical behavior
            trajectory_type = None

    # Compute radius tuple safely
    radius_tuple = tuple(float(1.0 / u) if u > 0 else float("inf") for u in u_list)

    return PhotonTrajectoryResult(
        trajectory_type=trajectory_type,
        mass_kg=m,
        impact_parameter_m=b,
        starting_radius_m=r0,
        phi_rad=tuple(float(x) for x in phi_list),
        radius_m=radius_tuple,
        u_per_m=tuple(float(x) for x in u_list),
        du_dphi_per_m_rad=tuple(float(x) for x in v_list),
        integration_success=True,
        termination_reason=termination_reason,
        closest_approach_radius_m=closest_approach_m,
        total_deflection_rad=total_deflection,
        solver_statistics={
            "nfev": sol.nfev,
            "njev": getattr(sol, "njev", 0),
            "nlu": getattr(sol, "nlu", 0),
            "status": sol.status,
            "message": sol.message,
            "method": method,
        },
    )


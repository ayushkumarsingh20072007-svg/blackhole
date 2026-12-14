"""Curved-Spacetime Cold Isotropic Plasma Hamiltonian Ray Tracer (Schwarzschild).

Phase 1, Week 4, Day 19 (Part 3): Symplectic/Adaptive Hamiltonian Ray Tracing
Through a Dispersive Cold Isotropic Plasma in Schwarzschild Spacetime & Day 18
Composition Interface Specification.

Mathematical Derivation & Unit Conventions:
-----------------------------------------
In Schwarzschild exterior coordinates x^mu = (c*t/r_g, r/r_g, theta, phi) with r_g = G M / c^2
(x = r / r_g, x_s = r_s / r_g = 2, metric signature (-, +, +, +)), a cold isotropic unmagnetized
electron plasma with local angular plasma frequency omega_p(x) obeys the dispersion invariant:
    g^{mu nu} K_mu K_nu + omega_p^2 / c^2 = 0
Dividing by squared conserved asymptotic wavenumber k_inf^2 = (omega_inf / c)^2 gives dimensionless
canonical momenta p_mu = K_mu / k_inf (with conserved p_0 = -1, equatorial p_theta = 0, and
conserved angular momentum p_phi = l = b / r_g) and the exact dimensionless dispersion Hamiltonian:
    H(x, p_x, p_phi) = (1/2) * [ -1/f(x) + f(x) * p_x^2 + p_phi^2 / x^2 + Omega_p^2(x) ] = 0
where f(x) = 1 - 2/x and Omega_p^2(x) = (omega_p(x) / omega_inf)^2.

Notice the strict distinction between conserved asymptotic frequency omega_inf and static local
inertial-frame frequency omega_local(x) = omega_inf / sqrt(1 - 2/x), so local cutoff is:
    X_local(x) = (omega_p(x) / omega_local(x))^2 = f(x) * Omega_p^2(x) < 1.

Hamilton's equations with respect to dimensionless affine ray parameter sigma:
    dx / dsigma     = f(x) * p_x
    dp_x / dsigma   = -1 / (x^2 * f(x)^2) - p_x^2 / x^2 + p_phi^2 / x^3 - 0.5 * d(Omega_p^2)/dx
    dphi / dsigma   = p_phi / x^2
    d(ct_rg)/dsigma = 1 / f(x)

When Omega_p = 0 (vacuum limit), these equations reproduce Day 6 Schwarzschild null geodesics
(d^2u/dphi^2 + u = (3/2) r_s u^2) identically. This module stays strictly separate from Day 6
`photon_trajectory.py` and Day 18 `magnetized_plasma.py`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Any, Final

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq, root_scalar

from backend.physics_engine.constants import SPEED_OF_LIGHT
from backend.physics_engine.kerr import calculate_kerr_gravitational_radius
from backend.physics_engine.photon_orbits import LightTrajectoryType
from backend.physics_engine.plasma_dispersion import (
    ColdPlasmaDensityProfile,
    ColdPlasmaProfileType,
    evaluate_omega_p_sq_ratio_and_deriv,
)
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius
from backend.physics_engine.units import (
    validate_finite_positive,
    validate_impact_parameter,
    validate_mass,
    validate_stationary_radius,
)

DEFAULT_PLASMA_RAY_MAX_SIGMA: Final[float] = 200.0
DEFAULT_PLASMA_RAY_HORIZON_BUFFER: Final[float] = 0.01
DEFAULT_PLASMA_RAY_RTOL: Final[float] = 1e-11
DEFAULT_PLASMA_RAY_ATOL: Final[float] = 1e-13


class PlasmaRayTerminationReason(str, Enum):
    """Termination condition for curved-spacetime plasma Hamiltonian integration."""

    ESCAPED_TO_BOUNDARY = "ESCAPED_TO_BOUNDARY"
    HORIZON_APPROACH = "HORIZON_APPROACH"
    PLASMA_REFLECTION_ESCAPE = "PLASMA_REFLECTION_ESCAPE"
    MAX_PARAM_EXCEEDED = "MAX_PARAM_EXCEEDED"
    SOLVER_ERROR = "SOLVER_ERROR"


@dataclass(frozen=True)
class SchwarzschildPlasmaCriticalResult:
    """Analytical/semi-analytical plasma-modified Schwarzschild photon sphere & shadow edge."""

    asymptotic_freq_hz: float
    photon_sphere_rg: float | None
    photon_sphere_rs: float | None
    critical_impact_parameter_rg: float | None
    critical_impact_parameter_rs: float | None
    vacuum_photon_sphere_rg: float
    vacuum_critical_impact_rg: float


@dataclass(frozen=True)
class PlasmaRayTrajectoryResult:
    """Result of Schwarzschild isotropic cold-plasma Hamiltonian ray tracing."""

    trajectory_type: LightTrajectoryType | None
    termination_reason: PlasmaRayTerminationReason
    integration_success: bool
    mass_kg: float
    schwarzschild_radius_m: float
    gravitational_radius_m: float
    impact_parameter_m: float
    impact_parameter_rg: float
    starting_radius_m: float
    starting_radius_rg: float
    asymptotic_freq_hz: float
    phi_rad: tuple[float, ...]
    radius_m: tuple[float, ...]
    radius_rg: tuple[float, ...]
    local_freq_hz: tuple[float, ...]
    local_plasma_freq_hz: tuple[float, ...]
    phase_refractive_index: tuple[float, ...]
    group_velocity_c: tuple[float, ...]
    closest_approach_radius_m: float | None
    closest_approach_rg: float | None
    total_deflection_rad: float | None
    refraction_turn_count: int
    max_hamiltonian_residual: float
    max_local_x_ratio: float
    solver_statistics: dict[str, Any]


def calculate_schwarzschild_plasma_critical_parameters(
    asymptotic_freq_hz: float,
    profile: ColdPlasmaDensityProfile,
) -> SchwarzschildPlasmaCriticalResult:
    """Solve exact plasma-modified photon sphere d/dx [x^2 (1/(1-2/x) - Omega_p^2(x))] = 0.

    Matches Perlick, Tsupko & Bisnovatyi-Kogan (2015, PRD 92, 104031, Eq. 17 & 26):
    - Vacuum (Omega_p = 0): x_ph = 3.0 r_g (1.5 r_s), b_crit = 3 sqrt(3) r_g (2.598 r_s).
    - Homogeneous plasma below cutoff (0 < Omega_p^2 < 1): x_ph shifts outward from 3 r_g
      toward 4 r_g and b_crit shrinks toward 4 r_g as Omega_p^2 -> 1^-.
    """
    freq_inf = float(asymptotic_freq_hz)
    if not math.isfinite(freq_inf) or freq_inf <= 0.0:
        raise ValueError(f"asymptotic_freq_hz must be finite and > 0, got {asymptotic_freq_hz}.")

    vac_x_ph = 3.0
    vac_b_crit = 3.0 * math.sqrt(3.0)

    if profile.profile_type == ColdPlasmaProfileType.VACUUM or profile.electron_density_cm3 <= 0.0:
        return SchwarzschildPlasmaCriticalResult(
            asymptotic_freq_hz=freq_inf,
            photon_sphere_rg=vac_x_ph,
            photon_sphere_rs=vac_x_ph * 0.5,
            critical_impact_parameter_rg=vac_b_crit,
            critical_impact_parameter_rs=vac_b_crit * 0.5,
            vacuum_photon_sphere_rg=vac_x_ph,
            vacuum_critical_impact_rg=vac_b_crit,
        )

    def dh2_dx(x: float) -> float:
        om2, dom2_dx = evaluate_omega_p_sq_ratio_and_deriv(x, freq_inf, profile)
        # h^2(x) = x^3 / (x - 2) - x^2 * Omega_p^2(x)
        # d/dx [x^3/(x-2)] = 2 x^2 (x - 3) / (x - 2)^2
        grav_term = (2.0 * (x ** 2) * (x - 3.0)) / ((x - 2.0) ** 2)
        pla_term = 2.0 * x * om2 + (x ** 2) * dom2_dx
        return grav_term - pla_term

    # Scan exterior domain for root where dh^2/dx transitions negative -> positive (minimum of h^2 -> photon sphere!)
    xs = np.linspace(2.02, 40.0, 800)
    vals = [dh2_dx(float(x)) for x in xs]
    root_x: float | None = None
    for i in range(len(xs) - 1):
        if vals[i] <= 0.0 and vals[i + 1] > 0.0:
            root_x = float(brentq(dh2_dx, float(xs[i]), float(xs[i + 1]), xtol=1e-12, rtol=1e-12))
            break

    if root_x is None:
        return SchwarzschildPlasmaCriticalResult(
            asymptotic_freq_hz=freq_inf,
            photon_sphere_rg=None,
            photon_sphere_rs=None,
            critical_impact_parameter_rg=None,
            critical_impact_parameter_rs=None,
            vacuum_photon_sphere_rg=vac_x_ph,
            vacuum_critical_impact_rg=vac_b_crit,
        )

    om2_ph, _ = evaluate_omega_p_sq_ratio_and_deriv(root_x, freq_inf, profile)
    h2_ph = (root_x ** 2) * ((root_x / (root_x - 2.0)) - om2_ph)
    if h2_ph <= 0.0:
        return SchwarzschildPlasmaCriticalResult(
            asymptotic_freq_hz=freq_inf,
            photon_sphere_rg=root_x,
            photon_sphere_rs=root_x * 0.5,
            critical_impact_parameter_rg=None,
            critical_impact_parameter_rs=None,
            vacuum_photon_sphere_rg=vac_x_ph,
            vacuum_critical_impact_rg=vac_b_crit,
        )

    b_crit_rg = math.sqrt(h2_ph)
    return SchwarzschildPlasmaCriticalResult(
        asymptotic_freq_hz=freq_inf,
        photon_sphere_rg=root_x,
        photon_sphere_rs=root_x * 0.5,
        critical_impact_parameter_rg=b_crit_rg,
        critical_impact_parameter_rs=b_crit_rg * 0.5,
        vacuum_photon_sphere_rg=vac_x_ph,
        vacuum_critical_impact_rg=vac_b_crit,
    )


def simulate_schwarzschild_plasma_ray(
    mass_kg: float,
    impact_parameter_m: float,
    starting_radius_m: float,
    asymptotic_freq_hz: float,
    profile: ColdPlasmaDensityProfile | None = None,
    max_phi_rad: float = 8.0 * math.pi,
    horizon_buffer: float = DEFAULT_PLASMA_RAY_HORIZON_BUFFER,
    max_sigma: float | None = None,
    rtol: float = DEFAULT_PLASMA_RAY_RTOL,
    atol: float = DEFAULT_PLASMA_RAY_ATOL,
    method: str = "DOP853",
) -> PlasmaRayTrajectoryResult:
    """Integrate equatorial Schwarzschild cold isotropic plasma ray via Hamilton's equations."""
    m = validate_mass(mass_kg)
    b = validate_impact_parameter(impact_parameter_m)
    rs = calculate_schwarzschild_radius(m)
    rg = calculate_kerr_gravitational_radius(m)
    r0 = validate_stationary_radius(starting_radius_m, rs)
    freq_inf = validate_finite_positive(asymptotic_freq_hz, "asymptotic_freq_hz", "Hz")
    max_phi = validate_finite_positive(max_phi_rad, "max_phi_rad", "rad")
    buf = validate_finite_positive(horizon_buffer, "horizon_buffer", "fraction")
    if buf >= 1.0:
        raise ValueError(f"horizon_buffer must be < 1.0, got {buf}.")

    prof = profile if profile is not None else ColdPlasmaDensityProfile()

    x0 = r0 / rg
    sigma_budget = (
        validate_finite_positive(max_sigma, "max_sigma", "dimensionless")
        if max_sigma is not None
        else max(DEFAULT_PLASMA_RAY_MAX_SIGMA, 4.0 * x0 + 50.0)
    )
    ell = b / rg
    f0 = 1.0 - (2.0 / x0)
    om2_0, _ = evaluate_omega_p_sq_ratio_and_deriv(x0, freq_inf, prof)
    x_local_0 = f0 * om2_0

    if x_local_0 >= 1.0:
        raise ValueError(
            f"Below local plasma cutoff at starting radius R_0={x0:.2f} r_g: "
            f"X_local(R_0) = {x_local_0:.4f} >= 1.0 (nu_local <= nu_p)."
        )

    px2_needed = ((1.0 / f0) - ((ell ** 2) / (x0 ** 2)) - om2_0) / f0
    if px2_needed < 0.0:
        raise ValueError(
            f"Classically forbidden launch at R_0={x0:.2f} r_g for b={ell:.2f} r_g in active plasma "
            f"(radial momentum squared {px2_needed:.4e} < 0; lower impact parameter b or increase frequency)."
        )

    px0 = -math.sqrt(px2_needed)
    y0 = [x0, px0, 0.0]  # State vector: [x = r/r_g, p_x, phi]
    x_stop = 2.0 * (1.0 + buf)

    def ham_ode(_sigma: float, s: np.ndarray) -> list[float]:
        x_val, px_val, _ = float(s[0]), float(s[1]), float(s[2])
        x_safe = max(2.0 + 1e-9, x_val)
        f = 1.0 - (2.0 / x_safe)
        _, dom2_dx = evaluate_omega_p_sq_ratio_and_deriv(x_safe, freq_inf, prof)

        dx_ds = f * px_val
        dpx_ds = (
            -(1.0 / ((x_safe ** 2) * (f ** 2)))
            - ((px_val ** 2) / (x_safe ** 2))
            + ((ell ** 2) / (x_safe ** 3))
            - 0.5 * dom2_dx
        )
        dphi_ds = ell / (x_safe ** 2)
        return [dx_ds, dpx_ds, dphi_ds]

    def ev_escape(_sigma: float, s: np.ndarray) -> float:
        return (s[0] - x0) if s[1] > 0.0 else -1.0

    ev_escape.terminal = True
    ev_escape.direction = 1

    def ev_horizon(_sigma: float, s: np.ndarray) -> float:
        return s[0] - x_stop

    ev_horizon.terminal = True
    ev_horizon.direction = -1

    def ev_max_phi(_sigma: float, s: np.ndarray) -> float:
        return s[2] - max_phi

    ev_max_phi.terminal = True
    ev_max_phi.direction = 1

    sol = solve_ivp(
        ham_ode,
        t_span=(0.0, sigma_budget),
        y0=y0,
        method=method,
        events=[ev_escape, ev_horizon, ev_max_phi],
        dense_output=True,
        rtol=rtol,
        atol=atol,
    )

    if not sol.success and len(sol.t_events[0]) == 0 and len(sol.t_events[1]) == 0 and len(sol.t_events[2]) == 0:
        return PlasmaRayTrajectoryResult(
            trajectory_type=None,
            termination_reason=PlasmaRayTerminationReason.SOLVER_ERROR,
            integration_success=False,
            mass_kg=m,
            schwarzschild_radius_m=rs,
            gravitational_radius_m=rg,
            impact_parameter_m=b,
            impact_parameter_rg=ell,
            starting_radius_m=r0,
            starting_radius_rg=x0,
            asymptotic_freq_hz=freq_inf,
            phi_rad=tuple(float(v) for v in sol.y[2]),
            radius_m=tuple(float(v * rg) for v in sol.y[0]),
            radius_rg=tuple(float(v) for v in sol.y[0]),
            local_freq_hz=(),
            local_plasma_freq_hz=(),
            phase_refractive_index=(),
            group_velocity_c=(),
            closest_approach_radius_m=None,
            closest_approach_rg=None,
            total_deflection_rad=None,
            refraction_turn_count=0,
            max_hamiltonian_residual=float("nan"),
            max_local_x_ratio=float("nan"),
            solver_statistics={"message": sol.message, "nfev": sol.nfev, "method": method},
        )

    # Locate exact radial turning point p_x = 0 (periapsis) if present
    px_arr = sol.y[1]
    cross_idx = np.where((px_arr[:-1] < 0.0) & (px_arr[1:] >= 0.0))[0]
    turn_x: float | None = None
    turn_count = len(cross_idx)
    if turn_count > 0 and sol.sol is not None:
        idx0 = int(cross_idx[0])
        try:
            res_t = root_scalar(
                lambda s_v: float(sol.sol(s_v)[1]),
                bracket=[float(sol.t[idx0]), float(sol.t[idx0 + 1])],
                method="brentq",
                xtol=1e-12,
                rtol=1e-12,
            )
            if res_t.converged:
                turn_x = float(sol.sol(res_t.root)[0])
        except Exception:
            turn_x = None

    x_list = [float(v) for v in sol.y[0]]
    px_list = [float(v) for v in sol.y[1]]
    phi_list = [float(v) for v in sol.y[2]]

    # Evaluate Hamiltonian constraint invariant |2 H|, local frequency, and plasma refraction profiles
    max_ham_err = 0.0
    max_x_loc = 0.0
    loc_freqs: list[float] = []
    loc_nu_ps: list[float] = []
    n_phases: list[float] = []
    v_groups: list[float] = []

    for x_v, px_v in zip(x_list, px_list):
        x_safe = max(2.0 + 1e-12, x_v)
        f_v = 1.0 - (2.0 / x_safe)
        om2_v, _ = evaluate_omega_p_sq_ratio_and_deriv(x_safe, freq_inf, prof)
        two_h = abs(-(1.0 / f_v) + f_v * (px_v ** 2) + ((ell ** 2) / (x_safe ** 2)) + om2_v)
        max_ham_err = max(max_ham_err, two_h)

        f_loc = freq_inf / math.sqrt(f_v)
        x_loc = f_v * om2_v
        max_x_loc = max(max_x_loc, x_loc)
        nu_p_loc = f_loc * math.sqrt(max(0.0, x_loc))
        n_ph = math.sqrt(max(0.0, 1.0 - x_loc))
        loc_freqs.append(f_loc)
        loc_nu_ps.append(nu_p_loc)
        n_phases.append(n_ph)
        v_groups.append(n_ph)

    has_escaped = len(sol.t_events[0]) > 0
    has_plunged = len(sol.t_events[1]) > 0
    closest_rg: float | None = None
    deflection_rad: float | None = None

    if has_escaped:
        # Distinguish plasma density reflection above photon sphere cleanly from pure gravitational scattering
        crit_info = calculate_schwarzschild_plasma_critical_parameters(freq_inf, prof)
        closest_rg = turn_x if turn_x is not None else min(x_list)
        if ell == 0.0 and prof.electron_density_cm3 > 0.0:
            term_reason = PlasmaRayTerminationReason.PLASMA_REFLECTION_ESCAPE
        else:
            term_reason = PlasmaRayTerminationReason.ESCAPED_TO_BOUNDARY
        traj_type = LightTrajectoryType.SCATTERED

        phi_esc = float(sol.t_events[0][0]) if len(sol.t_events[0]) > 0 else phi_list[-1]
        # Event returned y_events[0][0] containing [x, px, phi]
        phi_esc_val = float(sol.y_events[0][0][2]) if len(sol.y_events[0]) > 0 else phi_esc
        chord_arg = min(1.0, b / r0)
        deflection_rad = phi_esc_val - (math.pi - 2.0 * math.asin(chord_arg))
    elif has_plunged:
        term_reason = PlasmaRayTerminationReason.HORIZON_APPROACH
        traj_type = LightTrajectoryType.CAPTURED
        closest_rg = x_stop
    else:
        term_reason = PlasmaRayTerminationReason.MAX_PARAM_EXCEEDED
        closest_rg = turn_x if turn_x is not None else min(x_list)
        crit_info = calculate_schwarzschild_plasma_critical_parameters(freq_inf, prof)
        b_crit_rg = crit_info.critical_impact_parameter_rg
        phi_final = phi_list[-1]
        if b_crit_rg is not None and abs(ell - b_crit_rg) / max(1e-9, b_crit_rg) < 0.1 and phi_final >= 2.0 * math.pi:
            traj_type = LightTrajectoryType.CRITICAL
        else:
            traj_type = None

    return PlasmaRayTrajectoryResult(
        trajectory_type=traj_type,
        termination_reason=term_reason,
        integration_success=True,
        mass_kg=m,
        schwarzschild_radius_m=rs,
        gravitational_radius_m=rg,
        impact_parameter_m=b,
        impact_parameter_rg=ell,
        starting_radius_m=r0,
        starting_radius_rg=x0,
        asymptotic_freq_hz=freq_inf,
        phi_rad=tuple(phi_list),
        radius_m=tuple(x_v * rg for x_v in x_list),
        radius_rg=tuple(x_list),
        local_freq_hz=tuple(loc_freqs),
        local_plasma_freq_hz=tuple(loc_nu_ps),
        phase_refractive_index=tuple(n_phases),
        group_velocity_c=tuple(v_groups),
        closest_approach_radius_m=(closest_rg * rg) if closest_rg is not None else None,
        closest_approach_rg=closest_rg,
        total_deflection_rad=deflection_rad,
        refraction_turn_count=turn_count,
        max_hamiltonian_residual=max_ham_err,
        max_local_x_ratio=max_x_loc,
        solver_statistics={"nfev": sol.nfev, "method": method, "status": sol.status},
    )


# ==============================================================================
# SECTION 5: DOCUMENTED INTERFACE FOR FUTURE DAY 18 + DAY 19 COMPOSITION
# ==============================================================================

@dataclass(frozen=True)
class RefractedRayTransferNode:
    """Typed node interface linking curved plasma rays (Day 19) to Stokes transport (Day 18).

    Not coupled live in Day 19: records exact rest-frame quantities a future combined
    anisotropic refractive + Faraday solver must consume at each step along the ray:
        - Boyer-Lindquist spacetime coordinates (r_rg, theta_rad, phi_rad)
        - Refracted tangent & canonical 4-covector p_mu = K_mu / k_inf
        - Local plasma-frame wave frequency nu_local_hz = (-K_mu u_plasma^mu) / (2*pi)
        - Parallel-transported orthonormal screen basis (e_alpha^mu, e_beta^mu)
        - Local magnetic field components (b_parallel_tesla, b_perp_tesla, psi_b_rad)
    """

    r_rg: float
    theta_rad: float
    phi_rad: float
    local_freq_hz: float
    ds_plasma_m: float
    b_parallel_tesla: float
    b_perp_tesla: float
    psi_b_rad: float
    refraction_polarization_coupled: bool = False


@dataclass(frozen=True)
class PlasmaPolarizationCompositionSpec:
    """Explicit architectural contract for composing Day 18 Stokes transfer over refracted rays."""

    isotropic_trajectory_mode: str = "schwarzschild_cold_plasma_hamiltonian"
    polarization_transport_status: str = "deferred_to_future_stage_day18_uses_vacuum_geodesics"
    anisotropic_kerr_hamiltonian_implemented: bool = False
    requires_christoffel_transport_along_timelike_refracted_ray: bool = True

"""Full Anisotropic Cold Magnetoionic Ray Tracing in Schwarzschild Spacetime.

Phase 1, Week 4, Day 20: Mode-Dependent (O/X) Anisotropic Plasma Ray Tracing
via a Coordinate-Consistent Static-Tetrad Appleton-Hartree Hamiltonian.

Mathematical Formulation (Metric signature (-, +, +, +), x = r / r_g, f(x) = 1 - 2/x):
------------------------------------------------------------------------------------
At any exterior point q = (x, theta, phi) with conserved dimensionless frequency p_0 = -1
(conserved asymptotic Killing frequency omega_inf), a static Schwarzschild observer's
local orthonormal tetrad measures:
    omega_local(x) = omega_inf / sqrt(f(x))
    k_hat = (k_r, k_theta, k_phi) = (sqrt(f(x)) * p_x, p_theta / x, p_phi / (x sin theta))
with squared magnitude k_hat^2 = f p_x^2 + p_theta^2 / x^2 + p_phi^2 / (x^2 sin^2 theta).

The dimensionless local Appleton-Hartree dispersion invariant for branch s in {O (+1), X (-1)}
gives the Schwarzschild ray Hamiltonian:
    H_s(q, p) = (1/2) * [ k_hat^2(q, p) - n_s^2(X(x), Y(q), mu(q, p)) / f(x) ] = 0
where:
    X(x)    = (omega_p(x) / omega_local(x))^2 = f(x) * Omega_p^2(x)
    Y(q)    = omega_B(q) / omega_local(x)     = sqrt(f(x)) * Omega_B(q)
    mu(q,p) = cos(theta_B) = (k_hat . b_hat(q)) / |k_hat|

Because n_s^2 depends on mu(q, p) whenever B != 0, H_s = 0 naturally produces anisotropic
group-velocity walkoff between wavevector k_hat and ray direction v_g = grad_k(omega):
    tan(alpha_walkoff) = -(1 / n_s) * dn_s / dtheta_B

Important Scope Boundary:
-------------------------
- Schwarzschild spacetime ONLY (non-spinning a* = 0; full Kerr magnetoionic ray tracing
  is NOT claimed here).
- Cold, collisionless electron plasma (heavy immobile ions, zero absorption/damping).
- Rays halt cleanly at mode cutoffs (n_s^2 -> 0^+), resonances (D_s -> 0), or horizons,
  never propagating through evanescent regions.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Any, Final

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

from backend.physics_engine.constants import ELEMENTARY_CHARGE, SPEED_OF_LIGHT
from backend.physics_engine.kerr import calculate_kerr_gravitational_radius
from backend.physics_engine.magnetized_plasma import (
    BOLTZMANN_CONSTANT,
    ELECTRON_MASS_KG,
    GAUSS_TO_TESLA,
)
from backend.physics_engine.photon_orbits import LightTrajectoryType
from backend.physics_engine.plasma_dispersion import (
    ColdPlasmaDensityProfile,
    ColdPlasmaProfileType,
    calculate_plasma_frequency_hz,
    evaluate_omega_p_sq_ratio_and_deriv,
)
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius
from backend.physics_engine.units import (
    validate_finite_positive,
    validate_impact_parameter,
    validate_mass,
    validate_stationary_radius,
)

DEFAULT_MAGNETOIONIC_RTOL: Final[float] = 1e-11
DEFAULT_MAGNETOIONIC_ATOL: Final[float] = 1e-13
DEFAULT_MAGNETOIONIC_HORIZON_BUFFER: Final[float] = 0.01
COLD_PLASMA_THETA_E_LIMIT: Final[float] = 0.05


class MagnetoionicRayMode(str, Enum):
    """Selected characteristic cold-plasma magnetoionic branch."""

    O_MODE = "O"
    X_MODE = "X"


class SchwarzschildMagneticFieldType(str, Enum):
    """Physically documented static Schwarzschild magnetic-field prescriptions."""

    MONOPOLE_SPIRAL = "monopole_spiral"
    VERTICAL_DIPOLE = "vertical_dipole"
    CONSTANT_LOCAL = "constant_local"


class MagnetoionicTerminationReason(str, Enum):
    """Termination condition for anisotropic Schwarzschild ray tracing."""

    ESCAPED_TO_BOUNDARY = "ESCAPED_TO_BOUNDARY"
    HORIZON_APPROACH = "HORIZON_APPROACH"
    MODE_CUTOFF_REACHED = "MODE_CUTOFF_REACHED"
    MODE_RESONANCE_HIT = "MODE_RESONANCE_HIT"
    MAX_PHI_EXCEEDED = "MAX_PHI_EXCEEDED"
    MAX_PARAM_EXCEEDED = "MAX_PARAM_EXCEEDED"
    SOLVER_ERROR = "SOLVER_ERROR"


@dataclass(frozen=True)
class SchwarzschildMagneticFieldModel:
    """Curved-spacetime static magnetic field evaluated in the static orthonormal frame.

    Models & Maxwell Divergence Classification:
        - MONOPOLE_SPIRAL (polar_tilt_deg == 0, default power_index == 2, azimuthal_mod_amp == 0):
          Exact radial split-monopole + axisymmetric toroidal spiral scaling as (r_ref / r)^2 in the
          static orthonormal frame: div B = 0 identically in curved Schwarzschild spacetime away
          from the origin/equatorial current sheet (note B_phi != 0 has an axial vortex along theta=0,pi).
        - MONOPOLE_SPIRAL (polar_tilt_deg != 0 or azimuthal_mod_amp != 0):
          Phenomenological test prescription: div B = (cot(theta)/x) B_theta + ... != 0 off the
          equatorial plane / when non-axisymmetric, used to test 3D and symmetry-breaking propagation.
        - VERTICAL_DIPOLE: Equatorial-plane restriction of a dipole B_theta = B_0 (r_ref / r)^3
          (div B = 0 strictly on the equatorial plane theta = pi/2; non-divergence-free off equator).
        - CONSTANT_LOCAL: Intentionally non-divergence-free uniform-|B| toy diagnostic field.
    """

    field_type: SchwarzschildMagneticFieldType = SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL
    b0_gauss: float = 50.0
    reference_radius_rg: float = 4.0
    azimuthal_pitch_deg: float = 35.0
    polar_tilt_deg: float = 0.0
    power_index: float | None = None
    azimuthal_mod_amp: float = 0.0

    def __post_init__(self) -> None:
        b0 = float(self.b0_gauss)
        rref = float(self.reference_radius_rg)
        psi = float(self.azimuthal_pitch_deg)
        chi = float(self.polar_tilt_deg)
        asym = float(self.azimuthal_mod_amp)
        if not math.isfinite(b0):
            raise ValueError(f"b0_gauss must be finite, got {self.b0_gauss}.")
        if not math.isfinite(rref) or rref <= 2.0:
            raise ValueError(f"reference_radius_rg must be finite and > 2.0, got {self.reference_radius_rg}.")
        if not math.isfinite(psi):
            raise ValueError(f"azimuthal_pitch_deg must be finite, got {self.azimuthal_pitch_deg}.")
        if not math.isfinite(chi) or chi < -90.0 or chi > 90.0:
            raise ValueError(f"polar_tilt_deg must be in [-90, 90], got {self.polar_tilt_deg}.")
        if not math.isfinite(asym) or abs(asym) >= 1.0:
            raise ValueError(f"azimuthal_mod_amp must satisfy |amp| < 1.0, got {self.azimuthal_mod_amp}.")
        if self.power_index is not None:
            p = float(self.power_index)
            if not math.isfinite(p) or p < 0.0:
                raise ValueError(f"power_index must be finite and >= 0, got {self.power_index}.")


@dataclass(frozen=True)
class LocalMagnetoionicBranchState:
    """Analytical local Appleton-Hartree observables and exact partial derivatives."""

    mode: MagnetoionicRayMode
    branch_label: str
    polarization_sense: str
    propagating: bool
    cutoff_reached: bool
    resonance_hit: bool
    x_ratio: float
    y_ratio: float
    mu_cos_theta_b: float
    theta_b_deg: float
    n_squared: float | None
    refractive_index: float | None
    group_index: float | None
    phase_velocity_c: float | None
    group_speed_c: float | None
    group_speed_parallel_c: float | None
    walkoff_angle_rad: float | None
    dn2_dX: float
    dn2_dY: float
    dn2_dmu: float
    denom_value: float = 1.0


@dataclass(frozen=True)
class MagnetoionicRayTrajectoryResult:
    """Result of mode-dependent anisotropic Schwarzschild magnetoionic ray tracing."""

    mode: MagnetoionicRayMode
    trajectory_type: LightTrajectoryType | None
    termination_reason: MagnetoionicTerminationReason
    integration_success: bool
    mass_kg: float
    schwarzschild_radius_m: float
    gravitational_radius_m: float
    impact_parameter_m: float
    impact_parameter_rg: float
    starting_radius_m: float
    starting_radius_rg: float
    asymptotic_freq_hz: float
    x_rg: tuple[float, ...]
    y_rg: tuple[float, ...]
    z_rg: tuple[float, ...]
    radius_rg: tuple[float, ...]
    theta_rad: tuple[float, ...]
    phi_rad: tuple[float, ...]
    local_freq_hz: tuple[float, ...]
    local_plasma_freq_hz: tuple[float, ...]
    local_cyclotron_freq_hz: tuple[float, ...]
    local_b_gauss: tuple[float, ...]
    theta_b_deg: tuple[float, ...]
    phase_refractive_index: tuple[float, ...]
    group_speed_c: tuple[float, ...]
    walkoff_angle_rad: tuple[float, ...]
    polarization_sense_samples: tuple[str, ...]
    closest_approach_rg: float | None
    total_in_plane_deflection_rad: float | None
    max_out_of_plane_rad: float
    max_walkoff_rad: float
    max_hamiltonian_residual: float
    max_x_ratio: float
    max_y_ratio: float
    cold_plasma_valid: bool | None
    electron_theta_e: float | None
    solver_statistics: dict[str, Any]
    max_angular_momentum_drift: float = 0.0
    initial_dx_dlambda: float = 0.0


def _evaluate_magnetic_field_6d(
    x_rg: float,
    theta_rad: float,
    phi_rad: float,
    model: SchwarzschildMagneticFieldModel,
) -> tuple[float, float, float, float, float, tuple[float, float, float]]:
    """Evaluate local orthonormal |B|, sign, spatial derivatives (dB/dx, dB/dth, dB/dphi), and b_hat."""
    b0 = float(model.b0_gauss)
    if abs(b0) == 0.0:
        return 0.0, 1.0, 0.0, 0.0, 0.0, (1.0, 0.0, 0.0)

    b_sign = -1.0 if b0 < 0.0 else 1.0
    b0_abs = abs(b0)
    x_safe = max(2.0 + 1e-9, float(x_rg))

    if model.field_type == SchwarzschildMagneticFieldType.VERTICAL_DIPOLE:
        p = float(model.power_index) if model.power_index is not None else 3.0
        b_base = b0_abs * ((model.reference_radius_rg / x_safe) ** p)
        db_base_dx = -p * b_base / x_safe
        b_vec = (0.0, b_sign, 0.0)
    else:
        if model.field_type == SchwarzschildMagneticFieldType.CONSTANT_LOCAL:
            b_base = b0_abs
            db_base_dx = 0.0
        else:
            p = float(model.power_index) if model.power_index is not None else 2.0
            b_base = b0_abs * ((model.reference_radius_rg / x_safe) ** p)
            db_base_dx = -p * b_base / x_safe

        psi = math.radians(model.azimuthal_pitch_deg)
        chi = math.radians(model.polar_tilt_deg)
        cos_chi = math.cos(chi)
        b_r = b_sign * cos_chi * math.cos(psi)
        b_phi = b_sign * cos_chi * math.sin(psi)
        b_theta = b_sign * math.sin(chi)
        norm = math.sqrt((b_r ** 2) + (b_theta ** 2) + (b_phi ** 2))
        if norm > 0.0:
            b_r, b_theta, b_phi = b_r / norm, b_theta / norm, b_phi / norm
        b_vec = (b_r, b_theta, b_phi)

    asym = float(model.azimuthal_mod_amp)
    if asym != 0.0:
        mod = 1.0 + asym * math.cos(float(phi_rad))
        dmod_dphi = -asym * math.sin(float(phi_rad))
        return b_base * mod, b_sign, db_base_dx * mod, 0.0, b_base * dmod_dphi, b_vec
    return b_base, b_sign, db_base_dx, 0.0, 0.0, b_vec


def evaluate_magnetic_field_local(
    x_rg: float,
    theta_rad: float,
    model: SchwarzschildMagneticFieldModel,
) -> tuple[float, float, float, float, tuple[float, float, float]]:
    """Evaluate local orthonormal B magnitude (signed magnitude scale + unit vector) and spatial dB/dx.

    Returns:
        (b_abs_gauss, b_sign, d_b_abs_dx, d_b_abs_dtheta, (b_r, b_theta, b_phi))
    in the static Schwarzschild orthonormal basis (e_r, e_theta, e_phi).
    """
    b_abs, b_sign, db_dx, db_dth, _, b_vec = _evaluate_magnetic_field_6d(x_rg, theta_rad, 0.0, model)
    return b_abs, b_sign, db_dx, db_dth, b_vec


def _branch_label_and_sense(
    mode: MagnetoionicRayMode,
    x_ratio: float,
    y_ratio: float,
    mu: float,
    b_sign: float,
    branch_sign: int,
) -> tuple[str, str]:
    sin_sq = max(0.0, 1.0 - (mu ** 2))
    if x_ratio == 0.0:
        return (f"Degenerate Vacuum ({mode.value})", "Degenerate (Transverse Vacuum)")
    if y_ratio == 0.0:
        return (f"Degenerate Isotropic ({mode.value})", "Degenerate (Unmagnetized Isotropic)")

    # Physical k.B sign combines geometry mu with unit vector already containing b_sign
    # Here mu = (k_hat . b_hat)/|k_hat|, where b_hat ALREADY flips under b0 < 0!
    if sin_sq <= 1e-12:
        is_l_mode = (branch_sign > 0) if x_ratio <= 1.0 else (branch_sign < 0)
        lbl = "L-mode (Circular)" if is_l_mode else "R-mode (Circular)"
        if is_l_mode:
            sense = "LCP rel. +k (L-mode)" if mu >= 0.0 else "RCP rel. +k (L-mode anti-parallel B)"
        else:
            sense = "RCP rel. +k (R-mode)" if mu >= 0.0 else "LCP rel. +k (R-mode anti-parallel B)"
        return lbl, sense

    if abs(mu) <= 1e-6:
        if mode == MagnetoionicRayMode.O_MODE:
            return ("O-mode (Perpendicular)", "Linear (E || B)")
        return ("X-mode (Perpendicular)", "Elliptical / Hybrid (E perp B)")

    lbl = f"{mode.value}-mode" if x_ratio <= 1.0 else f"{mode.value}-mode (Overdense X>1)"
    if mode == MagnetoionicRayMode.O_MODE:
        sense = "Elliptical O-mode (LCP rel. +k)" if mu >= 0.0 else "Elliptical O-mode (RCP rel. +k)"
    else:
        sense = "Elliptical X-mode (RCP rel. +k)" if mu >= 0.0 else "Elliptical X-mode (LCP rel. +k)"
    return lbl, sense


def evaluate_magnetoionic_mode_and_derivs(
    mode: MagnetoionicRayMode,
    x_ratio: float,
    y_ratio: float,
    mu_cos_theta_b: float,
    b_sign: float = 1.0,
) -> LocalMagnetoionicBranchState:
    """Evaluate exact local Appleton-Hartree refractive index, group index, walkoff, and partial derivatives."""
    mu = max(-1.0, min(1.0, float(mu_cos_theta_b)))
    theta_deg = math.degrees(math.acos(mu))
    mu2 = mu * mu
    sin2 = max(0.0, 1.0 - mu2)

    base_sign = +1 if mode == MagnetoionicRayMode.O_MODE else -1
    # Maintain continuous L/R branch identity across X = 1 at exact parallel propagation
    eff_sign = -base_sign if (x_ratio > 1.0 and sin2 <= 1e-14) else base_sign

    lbl, sense = _branch_label_and_sense(mode, x_ratio, y_ratio, mu, b_sign, base_sign)

    # Vacuum limit X == 0
    if x_ratio <= 0.0:
        return LocalMagnetoionicBranchState(
            mode=mode,
            branch_label=lbl,
            polarization_sense=sense,
            propagating=True,
            cutoff_reached=False,
            resonance_hit=False,
            x_ratio=0.0,
            y_ratio=y_ratio,
            mu_cos_theta_b=mu,
            theta_b_deg=theta_deg,
            n_squared=1.0,
            refractive_index=1.0,
            group_index=1.0,
            phase_velocity_c=1.0,
            group_speed_c=1.0,
            group_speed_parallel_c=1.0,
            walkoff_angle_rad=0.0,
            dn2_dX=-1.0 if y_ratio == 0.0 else -(1.0 / (1.0 - 0.5 * (y_ratio ** 2) * sin2 + eff_sign * math.sqrt(max(0.0, 0.25 * (y_ratio ** 4) * (sin2 ** 2) + (y_ratio ** 2) * mu2)))) if y_ratio > 0.0 else -1.0,
            dn2_dY=0.0,
            dn2_dmu=0.0,
        )

    # Unmagnetized limit Y == 0 -> exact Day 19 isotropic cold plasma
    if y_ratio <= 0.0:
        n2 = 1.0 - x_ratio
        if n2 <= 0.0:
            return LocalMagnetoionicBranchState(
                mode=mode,
                branch_label=lbl,
                polarization_sense=sense,
                propagating=False,
                cutoff_reached=True,
                resonance_hit=False,
                x_ratio=x_ratio,
                y_ratio=0.0,
                mu_cos_theta_b=mu,
                theta_b_deg=theta_deg,
                n_squared=n2,
                refractive_index=0.0 if abs(n2) <= 1e-12 else None,
                group_index=None,
                phase_velocity_c=None,
                group_speed_c=0.0,
                group_speed_parallel_c=0.0,
                walkoff_angle_rad=None,
                dn2_dX=-1.0,
                dn2_dY=0.0,
                dn2_dmu=0.0,
            )
        n = math.sqrt(n2)
        return LocalMagnetoionicBranchState(
            mode=mode,
            branch_label=lbl,
            polarization_sense=sense,
            propagating=True,
            cutoff_reached=False,
            resonance_hit=False,
            x_ratio=x_ratio,
            y_ratio=0.0,
            mu_cos_theta_b=mu,
            theta_b_deg=theta_deg,
            n_squared=n2,
            refractive_index=n,
            group_index=1.0 / n,
            phase_velocity_c=1.0 / n,
            group_speed_c=n,
            group_speed_parallel_c=n,
            walkoff_angle_rad=0.0,
            dn2_dX=-1.0,
            dn2_dY=0.0,
            dn2_dmu=0.0,
        )

    # Exact X = 1 branch limits
    if abs(x_ratio - 1.0) <= 1e-12:
        if sin2 > 1e-14:
            if eff_sign > 0:
                # O-mode cutoff n_O^2 = 0 at X = 1
                return LocalMagnetoionicBranchState(
                    mode=mode,
                    branch_label=lbl,
                    polarization_sense=sense,
                    propagating=False,
                    cutoff_reached=True,
                    resonance_hit=False,
                    x_ratio=x_ratio,
                    y_ratio=y_ratio,
                    mu_cos_theta_b=mu,
                    theta_b_deg=theta_deg,
                    n_squared=0.0,
                    refractive_index=0.0,
                    group_index=None,
                    phase_velocity_c=None,
                    group_speed_c=0.0,
                    group_speed_parallel_c=0.0,
                    walkoff_angle_rad=None,
                    dn2_dX=-(1.0 / ((y_ratio ** 2) * sin2)) if False else -1.0,
                    dn2_dY=0.0,
                    dn2_dmu=0.0,
                )
            # X-mode oblique X -> 1 gives n_X^2 = 1.0, dn2/dmu = 0
            dn2_dx_x1 = 1.0 / (-(y_ratio ** 2) * sin2)
            ng_x1 = 1.0 - x_ratio * dn2_dx_x1
            return LocalMagnetoionicBranchState(
                mode=mode,
                branch_label=lbl,
                polarization_sense=sense,
                propagating=True,
                cutoff_reached=False,
                resonance_hit=False,
                x_ratio=x_ratio,
                y_ratio=y_ratio,
                mu_cos_theta_b=mu,
                theta_b_deg=theta_deg,
                n_squared=1.0,
                refractive_index=1.0,
                group_index=ng_x1,
                phase_velocity_c=1.0,
                group_speed_c=1.0 / abs(ng_x1) if abs(ng_x1) > 1e-12 else 0.0,
                group_speed_parallel_c=1.0 / ng_x1 if abs(ng_x1) > 1e-12 else 0.0,
                walkoff_angle_rad=0.0,
                dn2_dX=dn2_dx_x1,
                dn2_dY=0.0,
                dn2_dmu=0.0,
            )

    u = 1.0 - x_ratio
    y2 = y_ratio * y_ratio
    yt2 = y2 * sin2
    yl2 = y2 * mu2

    radicand = 0.25 * (yt2 * yt2) + (u * u) * yl2
    disc = math.sqrt(max(0.0, radicand))
    denom = u - 0.5 * yt2 + (eff_sign * disc)

    if abs(denom) <= 1e-12:
        return LocalMagnetoionicBranchState(
            mode=mode,
            branch_label=lbl,
            polarization_sense=sense,
            propagating=False,
            cutoff_reached=False,
            resonance_hit=True,
            x_ratio=x_ratio,
            y_ratio=y_ratio,
            mu_cos_theta_b=mu,
            theta_b_deg=theta_deg,
            n_squared=None,
            refractive_index=None,
            group_index=None,
            phase_velocity_c=None,
            group_speed_c=None,
            group_speed_parallel_c=None,
            walkoff_angle_rad=None,
            dn2_dX=0.0,
            dn2_dY=0.0,
            dn2_dmu=0.0,
            denom_value=float(denom),
        )

    num = x_ratio * u
    n2 = 1.0 - (num / denom)

    # Exact partial derivatives dn2/dX, dn2/dY, dn2/dmu
    dnum_dx = 1.0 - 2.0 * x_ratio
    if disc > 1e-15:
        ddisc_dx = -(u * yl2) / disc
        ddisc_dy = ((y_ratio ** 3) * (sin2 ** 2) + 2.0 * (u ** 2) * y_ratio * mu2) / (2.0 * disc)
        ddisc_dmu = (y2 * mu * ((u ** 2) - 0.5 * yt2)) / disc
    else:
        ddisc_dx = 0.0
        ddisc_dy = 0.0
        ddisc_dmu = 0.0

    dden_dx = -1.0 + (eff_sign * ddisc_dx)
    dden_dy = -y_ratio * sin2 + (eff_sign * ddisc_dy)
    dden_dmu = y2 * mu + (eff_sign * ddisc_dmu)

    dn2_dx = -((dnum_dx * denom) - (num * dden_dx)) / (denom * denom)
    dn2_dy = (num * dden_dy) / (denom * denom)
    dn2_dmu = (num * dden_dmu) / (denom * denom)

    if n2 <= 0.0:
        return LocalMagnetoionicBranchState(
            mode=mode,
            branch_label=lbl,
            polarization_sense=sense,
            propagating=False,
            cutoff_reached=True,
            resonance_hit=False,
            x_ratio=x_ratio,
            y_ratio=y_ratio,
            mu_cos_theta_b=mu,
            theta_b_deg=theta_deg,
            n_squared=n2,
            refractive_index=0.0 if abs(n2) <= 1e-12 else None,
            group_index=None,
            phase_velocity_c=None,
            group_speed_c=0.0,
            group_speed_parallel_c=0.0,
            walkoff_angle_rad=None,
            dn2_dX=float(dn2_dx),
            dn2_dY=float(dn2_dy),
            dn2_dmu=float(dn2_dmu),
            denom_value=float(denom),
        )

    n = math.sqrt(n2)
    # n_g = n + omega * dn/domega = (n^2 - X dn^2/dX - 0.5 Y dn^2/dY) / n
    n_g = (n2 - (x_ratio * dn2_dx) - (0.5 * y_ratio * dn2_dy)) / n
    sin_tb = math.sqrt(sin2)
    # dn^2/dtheta_B = -sin(theta_B) * dn^2/dmu
    dn2_dtheta = -sin_tb * dn2_dmu
    tan_alpha = -dn2_dtheta / (2.0 * n2)
    walkoff = math.atan(tan_alpha)

    vg_par = (1.0 / n_g) if abs(n_g) > 1e-14 else 0.0
    vg_mag = abs(vg_par) * math.sqrt(1.0 + (tan_alpha * tan_alpha))

    return LocalMagnetoionicBranchState(
        mode=mode,
        branch_label=lbl,
        polarization_sense=sense,
        propagating=True,
        cutoff_reached=False,
        resonance_hit=False,
        x_ratio=x_ratio,
        y_ratio=y_ratio,
        mu_cos_theta_b=mu,
        theta_b_deg=theta_deg,
        n_squared=float(n2),
        refractive_index=float(n),
        group_index=float(n_g),
        phase_velocity_c=float(1.0 / n),
        group_speed_c=float(vg_mag),
        group_speed_parallel_c=float(vg_par),
        walkoff_angle_rad=float(walkoff),
        dn2_dX=float(dn2_dx),
        dn2_dY=float(dn2_dy),
        dn2_dmu=float(dn2_dmu),
        denom_value=float(denom),
    )


def evaluate_schwarzschild_local_magnetoionic_point(
    mass_kg: float,
    radius_m: float,
    asymptotic_freq_hz: float,
    mode: MagnetoionicRayMode,
    plasma_profile: ColdPlasmaDensityProfile,
    magnetic_model: SchwarzschildMagneticFieldModel,
    propagation_angle_deg: float,
    theta_rad: float = 0.5 * math.pi,
    electron_temperature_k: float | None = None,
) -> tuple[LocalMagnetoionicBranchState, float, float, float, float, bool | None, float | None]:
    """Evaluate local frequency, plasma/cyclotron frequencies, and Appleton-Hartree mode state at radius r."""
    m = validate_mass(mass_kg)
    rs = calculate_schwarzschild_radius(m)
    rg = calculate_kerr_gravitational_radius(m)
    r = validate_stationary_radius(radius_m, rs)
    freq_inf = validate_finite_positive(asymptotic_freq_hz, "asymptotic_freq_hz", "Hz")
    ang = float(propagation_angle_deg)
    if not math.isfinite(ang) or ang < 0.0 or ang > 180.0:
        raise ValueError(f"propagation_angle_deg must be in [0, 180], got {propagation_angle_deg}.")

    theta_e: float | None = None
    cold_valid: bool | None = None
    if electron_temperature_k is not None:
        te = float(electron_temperature_k)
        if not math.isfinite(te) or te < 0.0:
            raise ValueError(f"electron_temperature_k must be finite and >= 0, got {electron_temperature_k}.")
        theta_e = (BOLTZMANN_CONSTANT * te) / (ELECTRON_MASS_KG * (SPEED_OF_LIGHT ** 2))
        cold_valid = theta_e < COLD_PLASMA_THETA_E_LIMIT

    x_rg = r / rg
    f_val = 1.0 - (2.0 / x_rg)
    freq_loc = freq_inf / math.sqrt(f_val)

    om2, _ = evaluate_omega_p_sq_ratio_and_deriv(x_rg, freq_inf, plasma_profile)
    x_ratio = f_val * om2
    nu_p = freq_loc * math.sqrt(max(0.0, x_ratio))

    b_abs, b_sign, _, _, _ = evaluate_magnetic_field_local(x_rg, theta_rad, magnetic_model)
    b_tesla = b_abs * GAUSS_TO_TESLA
    nu_b = ELEMENTARY_CHARGE * b_tesla / (2.0 * math.pi * ELECTRON_MASS_KG)
    y_ratio = nu_b / freq_loc

    mu = math.cos(math.radians(ang))
    state = evaluate_magnetoionic_mode_and_derivs(mode, x_ratio, y_ratio, mu, b_sign=b_sign)
    return state, freq_loc, nu_p, nu_b, b_abs * b_sign, cold_valid, theta_e


def _evaluate_hamiltonian_and_rhs(
    state_vec: np.ndarray,
    asymptotic_freq_hz: float,
    mode: MagnetoionicRayMode,
    plasma_profile: ColdPlasmaDensityProfile,
    magnetic_model: SchwarzschildMagneticFieldModel,
) -> tuple[list[float], float, LocalMagnetoionicBranchState, float, float, float, float]:
    """Compute Hamilton's 6D ODE RHS [dx, dtheta, dphi, dpx, dptheta, dpphi], 2H residual, and local state."""
    x_raw, th_raw, phi_raw, px, pth, pphi = [float(v) for v in state_vec]
    x = max(2.0 + 1e-8, x_raw)
    th = max(1e-6, min(math.pi - 1e-6, th_raw))
    sin_th = math.sin(th)
    cos_th = math.cos(th)
    f = 1.0 - (2.0 / x)
    sqrt_f = math.sqrt(f)

    # Local orthonormal wavevector k_hat = (k_r, k_th, k_ph) and magnitude
    k_r = sqrt_f * px
    k_th = pth / x
    k_ph = pphi / (x * sin_th)
    k2 = (k_r * k_r) + (k_th * k_th) + (k_ph * k_ph)
    k_mag = math.sqrt(max(1e-30, k2))
    khat_r, khat_th, khat_ph = k_r / k_mag, k_th / k_mag, k_ph / k_mag

    # Plasma parameter X(x) = f(x) * Omega_p^2(x)
    om2, dom2_dx = evaluate_omega_p_sq_ratio_and_deriv(x, asymptotic_freq_hz, plasma_profile)
    x_ratio = f * om2
    dX_dx = (2.0 / (x * x)) * om2 + f * dom2_dx

    # Magnetic field B(q) and cyclotron parameter Y(q) = sqrt(f(x)) * nu_B / nu_inf
    b_abs, b_sign, db_dx, db_dth, db_dph, (b_r, b_th, b_ph) = _evaluate_magnetic_field_6d(
        x, th, phi_raw, magnetic_model
    )
    omega_inf = 2.0 * math.pi * asymptotic_freq_hz
    scale_y = (ELEMENTARY_CHARGE * GAUSS_TO_TESLA) / (ELECTRON_MASS_KG * omega_inf)
    omega_B_over_inf = b_abs * scale_y
    y_ratio = sqrt_f * omega_B_over_inf
    dY_dx = (omega_B_over_inf / ((x * x) * sqrt_f)) + sqrt_f * (db_dx * scale_y)
    dY_dth = sqrt_f * (db_dth * scale_y)
    dY_dphi = sqrt_f * (db_dph * scale_y)

    # Alignment cosine mu = (k_hat . b_hat) / |k_hat|
    mu = max(-1.0, min(1.0, khat_r * b_r + khat_th * b_th + khat_ph * b_ph))
    br_state = evaluate_magnetoionic_mode_and_derivs(mode, x_ratio, y_ratio, mu, b_sign=b_sign)

    n2_eff = br_state.n_squared if br_state.n_squared is not None else 1e4
    two_h = k2 - (n2_eff / f)

    # Momentum derivatives of mu: dmu/dp_i = (dmu / dk_a) * (dk_a / dp_i)
    proj_r = (b_r - mu * khat_r) / k_mag
    proj_th = (b_th - mu * khat_th) / k_mag
    proj_ph = (b_ph - mu * khat_ph) / k_mag

    dmu_dpx = proj_r * sqrt_f
    dmu_dpth = proj_th / x
    dmu_dpphi = proj_ph / (x * sin_th)

    coeff_mu = 0.5 * (br_state.dn2_dmu / f)
    dx_dl = (f * px) - (coeff_mu * dmu_dpx)
    dth_dl = (pth / (x * x)) - (coeff_mu * dmu_dpth)
    dphi_dl = (pphi / (x * x * sin_th * sin_th)) - (coeff_mu * dmu_dpphi)

    # Spatial derivatives of k_hat at fixed p
    dkr_dx = px / (x * x * sqrt_f)
    dkth_dx = -pth / (x * x)
    dkph_dx = -pphi / (x * x * sin_th)
    dmu_dx = proj_r * dkr_dx + proj_th * dkth_dx + proj_ph * dkph_dx

    dkph_dth = -(pphi * cos_th) / (x * sin_th * sin_th)
    dmu_dth = proj_ph * dkph_dth

    # Spatial derivatives of H = 0.5 * (k^2 - n^2 / f)
    dk2_dx = (2.0 / (x * x)) * (px * px) - (2.0 * pth * pth) / (x ** 3) - (2.0 * pphi * pphi) / ((x ** 3) * sin_th * sin_th)
    dk2_dth = -(2.0 * pphi * pphi * cos_th) / ((x * x) * (sin_th ** 3))

    dn2_dx_total = (br_state.dn2_dX * dX_dx) + (br_state.dn2_dY * dY_dx) + (br_state.dn2_dmu * dmu_dx)
    dn2_dth_total = (br_state.dn2_dY * dY_dth) + (br_state.dn2_dmu * dmu_dth)
    dn2_dphi_total = br_state.dn2_dY * dY_dphi

    dpx_dl = -0.5 * (dk2_dx + ((2.0 * n2_eff) / ((x * x) * (f * f))) - (dn2_dx_total / f))
    dpth_dl = -0.5 * (dk2_dth - (dn2_dth_total / f))
    dpphi_dl = 0.5 * (dn2_dphi_total / f)  # Zero identically when azimuthal_mod_amp == 0

    freq_loc = asymptotic_freq_hz / sqrt_f
    nu_p_loc = freq_loc * math.sqrt(max(0.0, x_ratio))
    nu_b_loc = freq_loc * y_ratio
    return (
        [dx_dl, dth_dl, dphi_dl, dpx_dl, dpth_dl, dpphi_dl],
        float(two_h),
        br_state,
        freq_loc,
        nu_p_loc,
        nu_b_loc,
        b_abs * b_sign,
    )


def _solve_initial_radial_momentum(
    x0: float,
    ell: float,
    asymptotic_freq_hz: float,
    mode: MagnetoionicRayMode,
    plasma_profile: ColdPlasmaDensityProfile,
    magnetic_model: SchwarzschildMagneticFieldModel,
    inward: bool = True,
) -> tuple[float, float]:
    """Solve H_s(x0, pi/2, 0, px0, 0, ell) = 0 for inward or outward physical group-velocity launch.

    Root-selection rule when multiple anisotropic dispersion sheets exist:
        1. Collect all propagating roots (H_s == 0 within 1e-12, n_s^2 > 0, off resonance).
        2. Evaluate the full Hamiltonian ray velocity dx/dlambda = dH_s/dp_x (which includes
           anisotropic walkoff) and filter strictly to roots whose group-velocity radial direction
           matches `inward` (dx/dlambda < 0 for inward; dx/dlambda > 0 for outward).
        3. Select the canonical regular sheet with minimal |p_x| (smoothly connected to B -> 0).
    """
    f0 = 1.0 - (2.0 / x0)
    sqrt_f0 = math.sqrt(f0)
    th0 = 0.5 * math.pi

    om2_0, _ = evaluate_omega_p_sq_ratio_and_deriv(x0, asymptotic_freq_hz, plasma_profile)
    x_ratio_0 = f0 * om2_0
    b_abs_0, b_sign_0, _, _, _, (b_r, _, b_ph) = _evaluate_magnetic_field_6d(x0, th0, 0.0, magnetic_model)
    freq_loc_0 = asymptotic_freq_hz / sqrt_f0
    nu_b_0 = ELEMENTARY_CHARGE * (b_abs_0 * GAUSS_TO_TESLA) / (2.0 * math.pi * ELECTRON_MASS_KG)
    y_ratio_0 = nu_b_0 / freq_loc_0

    def res_px(px: float) -> float:
        kr = sqrt_f0 * px
        kph = ell / x0
        k2 = kr * kr + kph * kph
        k_mag = math.sqrt(max(1e-30, k2))
        mu = (kr * b_r + kph * b_ph) / k_mag
        br = evaluate_magnetoionic_mode_and_derivs(mode, x_ratio_0, y_ratio_0, mu, b_sign=b_sign_0)
        if not br.propagating or br.n_squared is None:
            return float("nan")
        return k2 - (br.n_squared / f0)

    # Pre-check nominal local mode before grid bracketing
    mu_test = b_ph if ell > 0 else (-b_r if inward else b_r)
    br_test = evaluate_magnetoionic_mode_and_derivs(mode, x_ratio_0, y_ratio_0, mu_test, b_sign=b_sign_0)
    n2_est = abs(br_test.n_squared) if (br_test.n_squared is not None and math.isfinite(br_test.n_squared)) else 16.0
    max_px = max(8.0, 2.0 * math.sqrt(max(1.0, n2_est) / f0))
    px_end = -max_px if inward else max_px
    grid = np.linspace(0.0, px_end, 600)

    candidate_roots: list[float] = []
    prev_px: float | None = None
    prev_val: float | None = None

    for px_try_raw in grid:
        px_try = float(px_try_raw)
        val = res_px(px_try)
        if not math.isfinite(val):
            prev_px, prev_val = None, None
            continue
        if abs(val) <= 1e-13 and abs(px_try) > 1e-12:
            candidate_roots.append(px_try)
        elif prev_val is not None and prev_px is not None:
            if (prev_val < 0.0 and val > 0.0) or (prev_val > 0.0 and val < 0.0):
                a_lo, b_hi = (px_try, prev_px) if px_try < prev_px else (prev_px, px_try)
                try:
                    root = float(brentq(res_px, a_lo, b_hi, xtol=1e-13, rtol=1e-13))
                    if abs(res_px(root)) <= 1e-10:
                        candidate_roots.append(root)
                except Exception:
                    pass
        prev_px = px_try
        prev_val = val

    # Filter roots by requested Hamiltonian group radial velocity sign (never confuse k vs v_g!)
    valid_directed: list[tuple[float, float]] = []
    for px_cand in candidate_roots:
        rhs_cand, two_h_cand, br_cand, _, _, _, _ = _evaluate_hamiltonian_and_rhs(
            np.array([x0, th0, 0.0, px_cand, 0.0, ell], dtype=float),
            asymptotic_freq_hz,
            mode,
            plasma_profile,
            magnetic_model,
        )
        if not br_cand.propagating or abs(two_h_cand) > 1e-9:
            continue
        dx_dl = float(rhs_cand[0])
        if inward and dx_dl < -1e-13:
            valid_directed.append((px_cand, dx_dl))
        elif (not inward) and dx_dl > 1e-13:
            valid_directed.append((px_cand, dx_dl))

    if valid_directed:
        # Canonical selection: minimal |p_x| forward-group-directed root (regular isotropic-connected sheet)
        valid_directed.sort(key=lambda item: abs(item[0]))
        return valid_directed[0]

    # Distinguish resonance vs cutoff vs classically forbidden impact parameter
    if br_test.resonance_hit:
        raise ValueError(
            f"Launch radius R_0={x0:.2f} r_g is at magnetoionic {mode.value}-mode resonance "
            f"(X={x_ratio_0:.4f}, Y={y_ratio_0:.4f})."
        )
    if not br_test.propagating:
        raise ValueError(
            f"Below {mode.value}-mode plasma cutoff at starting radius R_0={x0:.2f} r_g: "
            f"X={x_ratio_0:.4f}, Y={y_ratio_0:.4f}, n^2={br_test.n_squared}."
        )
    direction_lbl = "inward" if inward else "outward"
    raise ValueError(
        f"Classically forbidden {direction_lbl} {mode.value}-mode launch at R_0={x0:.2f} r_g for b={ell:.2f} r_g "
        f"(no propagating H_s=0 root with matching group velocity exists)."
    )


def simulate_schwarzschild_magnetoionic_ray(
    mass_kg: float,
    impact_parameter_m: float,
    starting_radius_m: float,
    asymptotic_freq_hz: float,
    mode: MagnetoionicRayMode = MagnetoionicRayMode.O_MODE,
    plasma_profile: ColdPlasmaDensityProfile | None = None,
    magnetic_model: SchwarzschildMagneticFieldModel | None = None,
    electron_temperature_k: float | None = None,
    max_phi_rad: float = 8.0 * math.pi,
    horizon_buffer: float = DEFAULT_MAGNETOIONIC_HORIZON_BUFFER,
    max_lambda: float | None = None,
    rtol: float = DEFAULT_MAGNETOIONIC_RTOL,
    atol: float = DEFAULT_MAGNETOIONIC_ATOL,
    method: str = "DOP853",
    inward: bool = True,
    escape_radius_m: float | None = None,
) -> MagnetoionicRayTrajectoryResult:
    """Integrate an anisotropic cold magnetoionic (O or X) ray in Schwarzschild spacetime."""
    m = validate_mass(mass_kg)
    b = float(impact_parameter_m)
    if not math.isfinite(b) or b < 0.0:
        raise ValueError(f"impact_parameter_m must be finite and >= 0, got {impact_parameter_m}.")
    rs = calculate_schwarzschild_radius(m)
    rg = calculate_kerr_gravitational_radius(m)
    r0 = validate_stationary_radius(starting_radius_m, rs)
    freq_inf = validate_finite_positive(asymptotic_freq_hz, "asymptotic_freq_hz", "Hz")
    max_phi = validate_finite_positive(max_phi_rad, "max_phi_rad", "rad")
    buf = validate_finite_positive(horizon_buffer, "horizon_buffer", "fraction")
    if buf >= 1.0:
        raise ValueError(f"horizon_buffer must be < 1.0, got {buf}.")

    theta_e: float | None = None
    cold_valid: bool | None = None
    if electron_temperature_k is not None:
        te = float(electron_temperature_k)
        if not math.isfinite(te) or te < 0.0:
            raise ValueError(f"electron_temperature_k must be finite and >= 0, got {electron_temperature_k}.")
        theta_e = (BOLTZMANN_CONSTANT * te) / (ELECTRON_MASS_KG * (SPEED_OF_LIGHT ** 2))
        cold_valid = theta_e < COLD_PLASMA_THETA_E_LIMIT

    prof = plasma_profile if plasma_profile is not None else ColdPlasmaDensityProfile()
    b_mod = magnetic_model if magnetic_model is not None else SchwarzschildMagneticFieldModel()

    x0 = r0 / rg
    if escape_radius_m is not None:
        r_esc = validate_stationary_radius(escape_radius_m, rs)
        x_esc = r_esc / rg
    else:
        x_esc = x0 if inward else max(2.0 * x0, 60.0)
    ell = b / rg
    lam_budget = (
        validate_finite_positive(max_lambda, "max_lambda", "dimensionless")
        if max_lambda is not None
        else max(250.0, 4.5 * max(x0, x_esc) + 60.0)
    )

    px0, initial_dx_dl = _solve_initial_radial_momentum(x0, ell, freq_inf, mode, prof, b_mod, inward=inward)
    y0 = [x0, 0.5 * math.pi, 0.0, px0, 0.0, ell]
    x_stop = 2.0 * (1.0 + buf)

    # Track initial sign of Appleton-Hartree denominator D_s for monotonic pole detection
    _, _, br_init, _, _, _, _ = _evaluate_hamiltonian_and_rhs(
        np.array(y0, dtype=float), freq_inf, mode, prof, b_mod
    )
    denom_sign_init = -1.0 if br_init.denom_value < 0.0 else 1.0

    def ode_rhs(_lam: float, s: np.ndarray) -> list[float]:
        rhs, _, _, _, _, _, _ = _evaluate_hamiltonian_and_rhs(s, freq_inf, mode, prof, b_mod)
        return rhs

    def ev_escape(_lam: float, s: np.ndarray) -> float:
        rhs, _, _, _, _, _, _ = _evaluate_hamiltonian_and_rhs(s, freq_inf, mode, prof, b_mod)
        return (float(s[0]) - x_esc) if rhs[0] > 0.0 else -1.0

    ev_escape.terminal = True
    ev_escape.direction = 1

    def ev_horizon(_lam: float, s: np.ndarray) -> float:
        return float(s[0]) - x_stop

    ev_horizon.terminal = True
    ev_horizon.direction = -1

    def ev_cutoff(_lam: float, s: np.ndarray) -> float:
        _, _, br, _, _, _, _ = _evaluate_hamiltonian_and_rhs(s, freq_inf, mode, prof, b_mod)
        # Distinguish X=1 O-mode 0/0 cutoff from true resonance poles where |X-1| > 1e-3 and |D_s| -> 0
        if br.n_squared is None or (abs(br.denom_value) <= 1e-3 and abs(br.x_ratio - 1.0) > 1e-3):
            return 1.0
        return float(br.n_squared) - 1e-6

    ev_cutoff.terminal = True
    ev_cutoff.direction = -1

    def ev_resonance(_lam: float, s: np.ndarray) -> float:
        _, _, br, _, _, _, _ = _evaluate_hamiltonian_and_rhs(s, freq_inf, mode, prof, b_mod)
        if br.resonance_hit or br.n_squared is None:
            return -1e-4
        # Only track signed D_s pole crossings away from X=1 cutoff and when index grows large (|n^2| > 2)
        if abs(br.x_ratio - 1.0) <= 1e-3 or (0.0 <= br.n_squared <= 2.0):
            return 1.0
        return (denom_sign_init * br.denom_value) - 1e-4

    ev_resonance.terminal = True
    ev_resonance.direction = -1

    def ev_max_phi(_lam: float, s: np.ndarray) -> float:
        return abs(float(s[2])) - max_phi

    ev_max_phi.terminal = True
    ev_max_phi.direction = 1

    sol = solve_ivp(
        ode_rhs,
        t_span=(0.0, lam_budget),
        y0=y0,
        method=method,
        events=[ev_escape, ev_horizon, ev_cutoff, ev_resonance, ev_max_phi],
        dense_output=True,
        rtol=rtol,
        atol=atol,
    )

    any_event = any(len(ev) > 0 for ev in sol.t_events)
    if not sol.success and not any_event:
        return MagnetoionicRayTrajectoryResult(
            mode=mode,
            trajectory_type=None,
            termination_reason=MagnetoionicTerminationReason.SOLVER_ERROR,
            integration_success=False,
            mass_kg=m,
            schwarzschild_radius_m=rs,
            gravitational_radius_m=rg,
            impact_parameter_m=b,
            impact_parameter_rg=ell,
            starting_radius_m=r0,
            starting_radius_rg=x0,
            asymptotic_freq_hz=freq_inf,
            x_rg=(),
            y_rg=(),
            z_rg=(),
            radius_rg=(),
            theta_rad=(),
            phi_rad=(),
            local_freq_hz=(),
            local_plasma_freq_hz=(),
            local_cyclotron_freq_hz=(),
            local_b_gauss=(),
            theta_b_deg=(),
            phase_refractive_index=(),
            group_speed_c=(),
            walkoff_angle_rad=(),
            polarization_sense_samples=(),
            closest_approach_rg=None,
            total_in_plane_deflection_rad=None,
            max_out_of_plane_rad=0.0,
            max_walkoff_rad=0.0,
            max_hamiltonian_residual=float("nan"),
            max_x_ratio=float("nan"),
            max_y_ratio=float("nan"),
            cold_plasma_valid=cold_valid,
            electron_theta_e=theta_e,
            solver_statistics={"message": sol.message, "nfev": sol.nfev, "method": method},
        )

    x_cart: list[float] = []
    y_cart: list[float] = []
    z_cart: list[float] = []
    r_list: list[float] = []
    th_list: list[float] = []
    ph_list: list[float] = []
    loc_freqs: list[float] = []
    loc_nu_ps: list[float] = []
    loc_nu_bs: list[float] = []
    loc_b_vals: list[float] = []
    tb_list: list[float] = []
    n_list: list[float] = []
    vg_list: list[float] = []
    walk_list: list[float] = []
    pol_list: list[str] = []

    max_ham_err = 0.0
    max_x_r = 0.0
    max_y_r = 0.0
    max_walk = 0.0
    max_pphi_drift = 0.0

    for j in range(sol.y.shape[1]):
        s_j = sol.y[:, j]
        _, two_h, br_j, f_loc_j, nup_j, nub_j, b_signed_j = _evaluate_hamiltonian_and_rhs(
            s_j, freq_inf, mode, prof, b_mod
        )
        # Never record non-propagating states past terminal cutoff/resonance event
        if (not br_j.propagating or br_j.refractive_index is None or br_j.group_speed_c is None) and j > 0:
            break

        max_pphi_drift = max(max_pphi_drift, abs(float(s_j[5]) - ell))

        xj, thj, phj = float(s_j[0]), float(s_j[1]), float(s_j[2])
        sin_thj = math.sin(thj)
        x_cart.append(xj * sin_thj * math.cos(phj))
        y_cart.append(xj * sin_thj * math.sin(phj))
        z_cart.append(xj * math.cos(thj))
        r_list.append(xj)
        th_list.append(thj)
        ph_list.append(phj)
        loc_freqs.append(f_loc_j)
        loc_nu_ps.append(nup_j)
        loc_nu_bs.append(nub_j)
        loc_b_vals.append(b_signed_j)
        tb_list.append(br_j.theta_b_deg)
        n_list.append(br_j.refractive_index if br_j.refractive_index is not None else 0.0)
        vg_list.append(br_j.group_speed_c if br_j.group_speed_c is not None else 0.0)
        w_val = br_j.walkoff_angle_rad if br_j.walkoff_angle_rad is not None else 0.0
        walk_list.append(w_val)
        pol_list.append(br_j.polarization_sense)

        max_ham_err = max(max_ham_err, abs(two_h))
        max_x_r = max(max_x_r, br_j.x_ratio)
        max_y_r = max(max_y_r, br_j.y_ratio)
        max_walk = max(max_walk, abs(w_val))

    has_escaped = len(sol.t_events[0]) > 0
    has_plunged = len(sol.t_events[1]) > 0
    has_cutoff = len(sol.t_events[2]) > 0
    has_res = len(sol.t_events[3]) > 0
    has_max_phi = len(sol.t_events[4]) > 0

    # Locate exact radial turning point dx/dlambda = 0 via dense output when turning occurs
    closest_rg: float | None = min(r_list) if r_list else None
    if sol.sol is not None and len(sol.t) >= 2:
        dx_samples = [
            _evaluate_hamiltonian_and_rhs(sol.y[:, k], freq_inf, mode, prof, b_mod)[0][0]
            for k in range(sol.y.shape[1])
        ]
        for k in range(len(dx_samples) - 1):
            if dx_samples[k] < 0.0 and dx_samples[k + 1] >= 0.0:
                try:
                    res_turn = brentq(
                        lambda lam_v: _evaluate_hamiltonian_and_rhs(
                            sol.sol(lam_v), freq_inf, mode, prof, b_mod
                        )[0][0],
                        float(sol.t[k]),
                        float(sol.t[k + 1]),
                        xtol=1e-12,
                        rtol=1e-12,
                    )
                    x_turn = float(sol.sol(res_turn)[0])
                    if closest_rg is None or x_turn < closest_rg:
                        closest_rg = x_turn
                except Exception:
                    pass
                break

    deflection_rad: float | None = None

    if has_escaped:
        term_reason = MagnetoionicTerminationReason.ESCAPED_TO_BOUNDARY
        traj_type: LightTrajectoryType | None = LightTrajectoryType.SCATTERED
        if inward:
            phi_esc = float(sol.y_events[0][0][2])
            chord_arg = min(1.0, b / r0)
            deflection_rad = phi_esc - (math.pi - 2.0 * math.asin(chord_arg))
        else:
            deflection_rad = None
    elif has_plunged:
        term_reason = MagnetoionicTerminationReason.HORIZON_APPROACH
        traj_type = LightTrajectoryType.CAPTURED
        closest_rg = x_stop
    elif has_cutoff:
        term_reason = MagnetoionicTerminationReason.MODE_CUTOFF_REACHED
        traj_type = None
    elif has_res:
        term_reason = MagnetoionicTerminationReason.MODE_RESONANCE_HIT
        traj_type = None
    elif has_max_phi:
        term_reason = MagnetoionicTerminationReason.MAX_PHI_EXCEEDED
        traj_type = LightTrajectoryType.NEAR_CRITICAL
    else:
        term_reason = MagnetoionicTerminationReason.MAX_PARAM_EXCEEDED
        traj_type = None

    max_out_plane = max((abs(t - 0.5 * math.pi) for t in th_list), default=0.0)

    return MagnetoionicRayTrajectoryResult(
        mode=mode,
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
        x_rg=tuple(x_cart),
        y_rg=tuple(y_cart),
        z_rg=tuple(z_cart),
        radius_rg=tuple(r_list),
        theta_rad=tuple(th_list),
        phi_rad=tuple(ph_list),
        local_freq_hz=tuple(loc_freqs),
        local_plasma_freq_hz=tuple(loc_nu_ps),
        local_cyclotron_freq_hz=tuple(loc_nu_bs),
        local_b_gauss=tuple(loc_b_vals),
        theta_b_deg=tuple(tb_list),
        phase_refractive_index=tuple(n_list),
        group_speed_c=tuple(vg_list),
        walkoff_angle_rad=tuple(walk_list),
        polarization_sense_samples=tuple(pol_list),
        closest_approach_rg=closest_rg,
        total_in_plane_deflection_rad=deflection_rad,
        max_out_of_plane_rad=float(max_out_plane),
        max_walkoff_rad=float(max_walk),
        max_hamiltonian_residual=float(max_ham_err),
        max_x_ratio=float(max_x_r),
        max_y_ratio=float(max_y_r),
        cold_plasma_valid=cold_valid,
        electron_theta_e=theta_e,
        solver_statistics={"nfev": sol.nfev, "method": method, "status": sol.status},
        max_angular_momentum_drift=float(max_pphi_drift),
        initial_dx_dlambda=float(initial_dx_dl),
    )

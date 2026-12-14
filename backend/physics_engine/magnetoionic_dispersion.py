"""Magnetoionic Cold-Plasma Dispersion Foundation (Appleton-Hartree Theory).

Phase 1, Week 4, Day 19 (Part 2): Local-Frame Magnetoionic Dispersion
Diagnostics for Ordinary (O) and Extraordinary (X) Characteristic Modes.

Scientific Foundation (Appleton 1932; Hartree 1931; Stix 1992):
-----------------------------------------------------------------
For an electromagnetic wave of local angular frequency omega_local = 2*pi*nu_local
propagating at angle theta_B relative to an ambient magnetic field B in a cold,
collisionless magnetized electron plasma (heavy immobile ion background):
    X = (nu_p / nu_local)^2,     Y = nu_B / nu_local
    Y_L = Y * cos(theta_B),      Y_T = Y * sin(theta_B)
where nu_p = (1 / 2*pi) * sqrt(n_e e^2 / (eps_0 m_e)) and nu_B = e |B| / (2*pi m_e).

The collisionless Appleton-Hartree phase refractive index squared for O (+) and X (-) modes is:
    n_pm^2 = 1 - [ X (1 - X) ] / [ (1 - X) - 0.5 Y_T^2 +- sqrt(0.25 Y_T^4 + (1 - X)^2 Y_L^2) ]

Exact Physical Special Cases Verified:
1. B = 0 (Y = 0):           n_O^2 = n_X^2 = 1 - X (unmagnetized isotropic plasma)
2. Vacuum (X = 0):          n_O^2 = n_X^2 = 1
3. Parallel (theta_B = 0):  n_L^2 = 1 - X/(1+Y), n_R^2 = 1 - X/(1-Y) (for X < 1, Y != 1)
4. Perpendicular (pi/2):    n_O^2 = 1 - X, n_X^2 = 1 - X(1-X)/(1 - X - Y^2)
5. Cutoffs (n^2 = 0):       X = 1 (O-mode / longitudinal), X = 1 - Y (R-cutoff), X = 1 + Y (L-cutoff)
6. Resonances (n^2 -> inf): Y = 1 (electron cyclotron resonance at theta_B=0),
                            X = 1 - Y^2 (upper hybrid resonance at theta_B=pi/2)

IMPORTANT ARCHITECTURAL BOUNDARY:
---------------------------------
Because n_O(X, Y, theta_B) and n_X(X, Y, theta_B) depend on propagation direction theta_B
whenever B != 0, magnetoionic dispersion is ANISOTROPIC: wavevector k and group-velocity ray
direction differ by walk-off angle alpha_walkoff ~ -(1/n) * dn/dtheta_B. Therefore, this
module provides local-frame diagnostics ONLY; do NOT insert n_O or n_X as an isotropic scalar
into a vacuum/isotropic Hamiltonian without deriving full anisotropic Hamiltonian derivatives.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Final

from backend.physics_engine.constants import ELEMENTARY_CHARGE
from backend.physics_engine.magnetized_plasma import (
    BOLTZMANN_CONSTANT,
    ELECTRON_MASS_KG,
    GAUSS_TO_TESLA,
)
from backend.physics_engine.constants import SPEED_OF_LIGHT
from backend.physics_engine.plasma_dispersion import calculate_plasma_frequency_hz

# Cold plasma applicability screening bound: thermal electron energy k_B T_e << m_e c^2
COLD_PLASMA_THETA_E_LIMIT: Final[float] = 0.05


@dataclass(frozen=True)
class MagnetoionicModeState:
    """Characteristic dispersion diagnostics for a single magnetoionic branch (O or X)."""

    mode_label: str
    n_squared: float | None
    refractive_index: float | None
    phase_velocity_c: float | None
    propagating: bool
    cutoff_reached: bool
    resonance_hit: bool
    polarization_sense: str
    anisotropy_walkoff_rad: float | None


@dataclass(frozen=True)
class AppletonHartreeResult:
    """Complete local-frame collisionless Appleton-Hartree diagnostics."""

    electron_density_cm3: float
    magnetic_field_gauss: float
    local_freq_hz: float
    propagation_angle_deg: float
    propagation_angle_rad: float
    plasma_freq_hz: float
    cyclotron_freq_hz: float
    x_ratio: float
    y_ratio: float
    y_longitudinal: float
    y_transverse: float
    isotropic_n_squared: float
    o_mode: MagnetoionicModeState
    x_mode: MagnetoionicModeState
    cutoff_x_plus_y_reached: bool
    cutoff_x_minus_y_reached: bool
    cutoff_x_unity_reached: bool
    upper_hybrid_resonance_factor: float
    cold_approximation_valid: bool | None
    electron_theta_e: float | None


def _compute_ah_branch_n_sq(
    x_ratio: float,
    y_ratio: float,
    theta_b_rad: float,
    branch_sign: int,
) -> tuple[float | None, bool]:
    """Compute (n_sq, resonance_hit) for O (+1) or X (-1) Appleton-Hartree branch."""
    if x_ratio == 0.0:
        return 1.0, False
    if y_ratio == 0.0:
        return 1.0 - x_ratio, False

    cos_t = math.cos(theta_b_rad)
    sin_t = math.sin(theta_b_rad)
    y_l = y_ratio * cos_t
    y_t = y_ratio * sin_t

    # Exact X = 1 branch limits avoid 0 / 0 analytical indeterminacy cleanly
    if abs(x_ratio - 1.0) <= 1e-12:
        if branch_sign > 0:
            if abs(sin_t) > 1e-9:
                return 0.0, False
            return 1.0 - (1.0 / (1.0 + abs(y_l))), False
        else:
            if abs(sin_t) > 1e-9:
                return 1.0, False
            if abs(1.0 - abs(y_l)) <= 1e-12:
                return None, True
            return 1.0 - (1.0 / (1.0 - abs(y_l))), False

    one_minus_x = 1.0 - x_ratio
    radicand = 0.25 * (y_t ** 4) + (one_minus_x ** 2) * (y_l ** 2)
    disc = math.sqrt(max(0.0, radicand))
    denom = one_minus_x - 0.5 * (y_t ** 2) + (branch_sign * disc)
    if abs(denom) <= 1e-13:
        return None, True
    n_sq = 1.0 - ((x_ratio * one_minus_x) / denom)
    return float(n_sq), False


def _compute_ah_walkoff_rad(
    x_ratio: float,
    y_ratio: float,
    theta_b_rad: float,
    branch_sign: int,
    n_sq: float,
) -> float:
    """Compute exact analytical group-ray walkoff atan(-(1/(2 n^2)) d(n^2)/dtheta_B)."""
    if y_ratio == 0.0 or x_ratio == 0.0 or n_sq <= 0.0:
        return 0.0
    sin_t = math.sin(theta_b_rad)
    cos_t = math.cos(theta_b_rad)
    if abs(sin_t) <= 1e-12 or abs(cos_t) <= 1e-12:
        return 0.0
    if abs(x_ratio - 1.0) <= 1e-12:
        return 0.0

    one_minus_x = 1.0 - x_ratio
    y2 = y_ratio ** 2
    yt2 = y2 * (sin_t ** 2)
    yl2 = y2 * (cos_t ** 2)
    radicand = 0.25 * (yt2 ** 2) + (one_minus_x ** 2) * yl2
    disc = math.sqrt(max(0.0, radicand))
    if disc <= 1e-15:
        return 0.0
    denom = one_minus_x - 0.5 * yt2 + (branch_sign * disc)
    if abs(denom) <= 1e-13:
        return 0.0

    sin_2t = 2.0 * sin_t * cos_t
    y2_sin2t = y2 * sin_2t
    ddisc_dth = (y2_sin2t * (0.5 * yt2 - (one_minus_x ** 2))) / (2.0 * disc)
    ddenom_dth = -0.5 * y2_sin2t + (branch_sign * ddisc_dth)
    dn2_dth = (x_ratio * one_minus_x * ddenom_dth) / (denom ** 2)
    return float(math.atan(-dn2_dth / (2.0 * n_sq)))


def _evaluate_mode_state(
    x_ratio: float,
    y_ratio: float,
    theta_b_rad: float,
    branch_sign: int,
    b_sign: float = 1.0,
) -> MagnetoionicModeState:
    n_sq, resonance_hit = _compute_ah_branch_n_sq(x_ratio, y_ratio, theta_b_rad, branch_sign)

    sin_t = math.sin(theta_b_rad)
    cos_t = math.cos(theta_b_rad)
    abs_sin = abs(sin_t)
    abs_cos = abs(cos_t)
    cos_eff = cos_t * b_sign

    # Honest physical mode labeling avoiding spurious O/X labels at degeneracies & limits
    if x_ratio == 0.0:
        mode_label = "Degenerate Vacuum (+ branch)" if branch_sign > 0 else "Degenerate Vacuum (- branch)"
        pol_sense = "Degenerate (Transverse Vacuum)"
    elif y_ratio == 0.0:
        mode_label = "Degenerate Isotropic (+ branch)" if branch_sign > 0 else "Degenerate Isotropic (- branch)"
        pol_sense = "Degenerate (Unmagnetized Isotropic)"
    elif abs_sin <= 1e-6:
        # Purely parallel/anti-parallel: eigenmodes are circular L/R; algebraic +- swaps at X > 1
        is_l_mode = (branch_sign > 0) if x_ratio <= 1.0 else (branch_sign < 0)
        suffix = " (Circular)" if x_ratio <= 1.0 else " (Circular, X>1 branch)"
        mode_label = ("L-mode" if is_l_mode else "R-mode") + suffix
        if is_l_mode:
            pol_sense = "LCP rel. +k (L-mode)" if cos_eff >= 0 else "RCP rel. +k (L-mode anti-parallel B)"
        else:
            pol_sense = "RCP rel. +k (R-mode)" if cos_eff >= 0 else "LCP rel. +k (R-mode anti-parallel B)"
    elif abs_cos <= 1e-6:
        mode_label = "O-mode (Perpendicular)" if branch_sign > 0 else "X-mode (Perpendicular)"
        pol_sense = "Linear (E || B)" if branch_sign > 0 else "Elliptical / Hybrid (E perp B)"
    else:
        if x_ratio <= 1.0:
            mode_label = "O-mode (+ branch)" if branch_sign > 0 else "X-mode (- branch)"
        else:
            mode_label = (
                "AH + branch (O-like at 90°, R-like at 0°)"
                if branch_sign > 0
                else "AH - branch (X-like at 90°, L-like at 0°)"
            )
        if branch_sign > 0:
            pol_sense = (
                "Elliptical O-mode (LCP rel. +k)" if cos_eff >= 0 else "Elliptical O-mode (RCP rel. +k, k.B < 0)"
            )
        else:
            pol_sense = (
                "Elliptical X-mode (RCP rel. +k)" if cos_eff >= 0 else "Elliptical X-mode (LCP rel. +k, k.B < 0)"
            )

    if resonance_hit or n_sq is None:
        return MagnetoionicModeState(
            mode_label=mode_label,
            n_squared=None,
            refractive_index=None,
            phase_velocity_c=None,
            propagating=False,
            cutoff_reached=False,
            resonance_hit=True,
            polarization_sense=pol_sense,
            anisotropy_walkoff_rad=None,
        )

    if n_sq <= 0.0:
        is_exact_cutoff = abs(n_sq) <= 1e-12
        return MagnetoionicModeState(
            mode_label=mode_label,
            n_squared=float(n_sq),
            refractive_index=0.0 if is_exact_cutoff else None,
            phase_velocity_c=None,
            propagating=False,
            cutoff_reached=True,
            resonance_hit=False,
            polarization_sense=pol_sense,
            anisotropy_walkoff_rad=None,
        )

    n_phase = math.sqrt(n_sq)
    walkoff = _compute_ah_walkoff_rad(x_ratio, y_ratio, theta_b_rad, branch_sign, n_sq)

    return MagnetoionicModeState(
        mode_label=mode_label,
        n_squared=float(n_sq),
        refractive_index=float(n_phase),
        phase_velocity_c=float(1.0 / n_phase),
        propagating=True,
        cutoff_reached=False,
        resonance_hit=False,
        polarization_sense=pol_sense,
        anisotropy_walkoff_rad=walkoff,
    )


def evaluate_appleton_hartree_dispersion(
    electron_density_cm3: float,
    magnetic_field_gauss: float,
    local_freq_hz: float,
    propagation_angle_deg: float,
    electron_temperature_k: float | None = None,
) -> AppletonHartreeResult:
    """Evaluate exact collisionless cold Appleton-Hartree magnetoionic O and X mode diagnostics.

    Parameters:
        electron_density_cm3: Local electron density n_e in cm^-3 (>= 0).
        magnetic_field_gauss: Local magnetic field magnitude |B| in Gauss (>= 0; signed allowed, magnitude used).
        local_freq_hz: Local plasma-frame wave frequency nu_local in Hz (> 0).
        propagation_angle_deg: Angle theta_B between wavevector k and B in degrees [0, 180].
        electron_temperature_k: Optional electron temperature [K] to screen cold-plasma Theta_e << 1 limit.
    """
    ne_cm3 = float(electron_density_cm3)
    b_gauss = float(magnetic_field_gauss)
    freq_loc = float(local_freq_hz)
    ang_deg = float(propagation_angle_deg)

    if not math.isfinite(ne_cm3) or ne_cm3 < 0.0:
        raise ValueError(f"electron_density_cm3 must be finite and >= 0, got {electron_density_cm3}.")
    if not math.isfinite(b_gauss):
        raise ValueError(f"magnetic_field_gauss must be finite, got {magnetic_field_gauss}.")
    if not math.isfinite(freq_loc) or freq_loc <= 0.0:
        raise ValueError(f"local_freq_hz must be finite and > 0, got {local_freq_hz}.")
    if not math.isfinite(ang_deg) or ang_deg < 0.0 or ang_deg > 180.0:
        raise ValueError(f"propagation_angle_deg must be in [0, 180], got {propagation_angle_deg}.")

    theta_e: float | None = None
    cold_valid: bool | None = None
    if electron_temperature_k is not None:
        te = float(electron_temperature_k)
        if not math.isfinite(te) or te < 0.0:
            raise ValueError(f"electron_temperature_k must be finite and >= 0, got {electron_temperature_k}.")
        theta_e = (BOLTZMANN_CONSTANT * te) / (ELECTRON_MASS_KG * (SPEED_OF_LIGHT ** 2))
        cold_valid = theta_e < COLD_PLASMA_THETA_E_LIMIT

    nu_p = calculate_plasma_frequency_hz(ne_cm3)
    b_sign = -1.0 if b_gauss < 0.0 else 1.0
    b_tesla = abs(b_gauss) * GAUSS_TO_TESLA
    nu_b = ELEMENTARY_CHARGE * b_tesla / (2.0 * math.pi * ELECTRON_MASS_KG)

    x_ratio = (nu_p / freq_loc) ** 2
    y_ratio = nu_b / freq_loc
    theta_rad = math.radians(ang_deg)

    o_mode = _evaluate_mode_state(x_ratio, y_ratio, theta_rad, +1, b_sign=b_sign)
    x_mode = _evaluate_mode_state(x_ratio, y_ratio, theta_rad, -1, b_sign=b_sign)

    return AppletonHartreeResult(
        electron_density_cm3=ne_cm3,
        magnetic_field_gauss=b_gauss,
        local_freq_hz=freq_loc,
        propagation_angle_deg=ang_deg,
        propagation_angle_rad=theta_rad,
        plasma_freq_hz=nu_p,
        cyclotron_freq_hz=nu_b,
        x_ratio=float(x_ratio),
        y_ratio=float(y_ratio),
        y_longitudinal=float(y_ratio * math.cos(theta_rad) * b_sign),
        y_transverse=float(y_ratio * math.sin(theta_rad)),
        isotropic_n_squared=float(1.0 - x_ratio),
        o_mode=o_mode,
        x_mode=x_mode,
        cutoff_x_plus_y_reached=x_ratio >= (1.0 + y_ratio) - 1e-12,
        cutoff_x_minus_y_reached=(y_ratio < 1.0) and (x_ratio >= (1.0 - y_ratio) - 1e-12),
        cutoff_x_unity_reached=x_ratio >= 1.0 - 1e-12,
        upper_hybrid_resonance_factor=float(1.0 - x_ratio - (y_ratio ** 2)),
        cold_approximation_valid=cold_valid,
        electron_theta_e=theta_e,
    )

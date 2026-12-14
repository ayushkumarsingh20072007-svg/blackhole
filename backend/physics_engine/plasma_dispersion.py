"""Cold Isotropic Plasma Dispersion Physics & Schwarzschild Density Profiles.

Phase 1, Week 4, Day 19 (Part 1): Local Inertial-Frame Plasma Dispersion
Relation, Phase/Group Velocities, Cutoff Conditions, and Radial Density Models.

Scientific Conventions:
-----------------------
1. Local Inertial Frame Dispersion (unmagnetized cold electron plasma):
       omega_local^2 = c^2 |k|^2 + omega_p^2
   with electron plasma angular frequency:
       omega_p = sqrt(n_e * e^2 / (epsilon_0 * m_e))   [rad/s]
2. Local vs Conserved Frequency in Static Schwarzschild Spacetime:
   A stationary photon state has conserved Killing frequency omega_infinity = -c * K_0.
   Measured by a static local inertial observer at areal radius r > r_s = 2 G M / c^2:
       omega_local(r) = omega_infinity / sqrt(1 - r_s / r)
   Notice gravitational blueshift increases omega_local inward toward r_s.
3. Phase vs Group Velocity (distinguished strictly for X = (omega_p / omega_local)^2 < 1):
       n_phase = sqrt(1 - X)               (in (0, 1])
       v_phase = omega_local / |k| = c / sqrt(1 - X) >= c
       v_group = d(omega_local)/d|k| = c * sqrt(1 - X) = c * n_phase <= c
   satisfying the exact invariant product v_phase * v_group = c^2.
   For X >= 1 (omega_local <= omega_p), the mode is below cutoff (evanescent, non-propagating).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Final

from backend.physics_engine.constants import (
    ELEMENTARY_CHARGE,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.magnetized_plasma import (
    ELECTRON_MASS_KG,
    VACUUM_PERMITTIVITY,
)
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius
from backend.physics_engine.units import validate_mass, validate_stationary_radius

PLASMA_FREQ_COEFF_RAD_S: Final[float] = math.sqrt(
    (ELEMENTARY_CHARGE ** 2) / (VACUUM_PERMITTIVITY * ELECTRON_MASS_KG)
)


class ColdPlasmaProfileType(str, Enum):
    """Spatial electron number density profile in Schwarzschild radial coordinates."""

    VACUUM = "vacuum"
    UNIFORM_MEDIUM = "uniform_medium"
    POWER_LAW_HALO = "power_law_halo"


@dataclass(frozen=True)
class ColdPlasmaDensityProfile:
    """Configurable radial electron density profile around a Schwarzschild black hole.

    Models:
        - VACUUM: n_e(r) = 0 identically.
        - UNIFORM_MEDIUM: n_e(r) = n_e0 inside [r_min_rg, r_max_rg] (idealized homogeneous
          benchmark matching Perlick, Tsupko & Bisnovatyi-Kogan 2015 analytical photon sphere).
        - POWER_LAW_HALO: n_e(r) = n_e0 * (r_ref_rg / r_rg)^power_index with C^1 Hermite taper
          near r_max_rg if max_radius_rg is finite, or smooth power law over exterior spacetime.
    """

    profile_type: ColdPlasmaProfileType = ColdPlasmaProfileType.POWER_LAW_HALO
    electron_density_cm3: float = 1.0e8
    reference_radius_rg: float = 4.0
    power_index: float = 2.0
    outer_taper_rg: float | None = None

    def __post_init__(self) -> None:
        ne = float(self.electron_density_cm3)
        rref = float(self.reference_radius_rg)
        pidx = float(self.power_index)
        if not math.isfinite(ne) or ne < 0.0:
            raise ValueError(f"electron_density_cm3 must be finite and >= 0, got {self.electron_density_cm3}.")
        if not math.isfinite(rref) or rref <= 0.0:
            raise ValueError(f"reference_radius_rg must be finite and > 0, got {self.reference_radius_rg}.")
        if not math.isfinite(pidx) or pidx < 0.0:
            raise ValueError(f"power_index must be finite and >= 0, got {self.power_index}.")
        if self.outer_taper_rg is not None:
            ot = float(self.outer_taper_rg)
            if not math.isfinite(ot) or ot <= rref:
                raise ValueError(f"outer_taper_rg must exceed reference_radius_rg ({rref}), got {ot}.")


@dataclass(frozen=True)
class LocalIsotropicPlasmaState:
    """Exact local inertial-frame dispersion observables for a cold unmagnetized plasma."""

    electron_density_cm3: float
    electron_density_m3: float
    asymptotic_freq_hz: float
    local_freq_hz: float
    plasma_freq_hz: float
    plasma_angular_freq_rad_s: float
    dimensionless_x: float
    omega_p_over_omega_inf_sq: float
    propagating: bool
    cutoff_reached: bool
    phase_refractive_index: float | None
    wavenumber_rad_per_m: float | None
    phase_velocity_m_s: float | None
    group_velocity_m_s: float | None
    phase_velocity_c: float | None
    group_velocity_c: float | None
    redshift_factor_local_over_inf: float


def calculate_plasma_angular_frequency(electron_density_m3: float) -> float:
    """Compute electron plasma angular frequency omega_p = sqrt(n_e e^2 / (eps_0 m_e)) [rad/s]."""
    ne = float(electron_density_m3)
    if not math.isfinite(ne) or ne < 0.0:
        raise ValueError(f"electron_density_m3 must be finite and >= 0, got {electron_density_m3}.")
    if ne == 0.0:
        return 0.0
    return PLASMA_FREQ_COEFF_RAD_S * math.sqrt(ne)


def calculate_plasma_frequency_hz(electron_density_cm3: float) -> float:
    """Compute cyclic plasma frequency nu_p = omega_p / (2*pi) [Hz] from n_e in cm^-3."""
    ne_cm3 = float(electron_density_cm3)
    if not math.isfinite(ne_cm3) or ne_cm3 < 0.0:
        raise ValueError(f"electron_density_cm3 must be finite and >= 0, got {electron_density_cm3}.")
    return calculate_plasma_angular_frequency(ne_cm3 * 1e6) / (2.0 * math.pi)


def evaluate_density_and_derivative_rg(
    r_rg: float,
    profile: ColdPlasmaDensityProfile,
) -> tuple[float, float]:
    """Evaluate (n_e [m^-3], dn_e / dr_rg [m^-3 per r_g]) at dimensionless radius r_rg = r / r_g."""
    if profile.profile_type == ColdPlasmaProfileType.VACUUM or profile.electron_density_cm3 <= 0.0:
        return 0.0, 0.0

    ne0_m3 = float(profile.electron_density_cm3) * 1e6
    if profile.profile_type == ColdPlasmaProfileType.UNIFORM_MEDIUM:
        if profile.outer_taper_rg is not None:
            r_max = profile.outer_taper_rg
            taper_start = 0.85 * r_max
            if r_rg >= r_max:
                return 0.0, 0.0
            if r_rg > taper_start:
                span = max(1e-9, r_max - taper_start)
                u = (r_max - r_rg) / span
                s = u * u * (3.0 - 2.0 * u)
                ds_dr = -(6.0 * u * (1.0 - u)) / span
                return ne0_m3 * s, ne0_m3 * ds_dr
        return ne0_m3, 0.0

    # POWER_LAW_HALO: n_e(x) = n_e0 * (x_ref / x)^p
    r_safe = max(1e-6, float(r_rg))
    p = float(profile.power_index)
    rref = float(profile.reference_radius_rg)
    base_val = ne0_m3 * ((rref / r_safe) ** p)
    dbase_dr = -p * base_val / r_safe

    if profile.outer_taper_rg is not None:
        r_max = profile.outer_taper_rg
        taper_start = 0.85 * r_max
        if r_rg >= r_max:
            return 0.0, 0.0
        if r_rg > taper_start:
            span = max(1e-9, r_max - taper_start)
            u = (r_max - r_rg) / span
            s = u * u * (3.0 - 2.0 * u)
            ds_dr = -(6.0 * u * (1.0 - u)) / span
            return base_val * s, dbase_dr * s + base_val * ds_dr

    return base_val, dbase_dr


def evaluate_omega_p_sq_ratio_and_deriv(
    x_rg: float,
    asymptotic_freq_hz: float,
    profile: ColdPlasmaDensityProfile,
) -> tuple[float, float]:
    """Compute dimensionless Omega_p^2(x) = (omega_p / omega_inf)^2 and d(Omega_p^2)/dx."""
    freq_inf = float(asymptotic_freq_hz)
    if not math.isfinite(freq_inf) or freq_inf <= 0.0:
        raise ValueError(f"asymptotic_freq_hz must be finite and > 0, got {asymptotic_freq_hz}.")
    ne_m3, dne_dx = evaluate_density_and_derivative_rg(x_rg, profile)
    if ne_m3 == 0.0 and dne_dx == 0.0:
        return 0.0, 0.0
    omega_inf = 2.0 * math.pi * freq_inf
    scale = (PLASMA_FREQ_COEFF_RAD_S ** 2) / (omega_inf ** 2)
    return ne_m3 * scale, dne_dx * scale


def evaluate_local_isotropic_dispersion(
    electron_density_cm3: float,
    asymptotic_freq_hz: float,
    mass_kg: float | None = None,
    radius_m: float | None = None,
) -> LocalIsotropicPlasmaState:
    """Evaluate exact cold isotropic plasma dispersion quantities in the local static inertial frame.

    If `mass_kg` and `radius_m` are provided (> r_s), converts conserved asymptotic frequency
    `asymptotic_freq_hz` into exact local static-observer frequency:
        nu_local = nu_inf / sqrt(1 - r_s / r).
    Otherwise assumes flat spacetime (r -> infinity, nu_local == nu_inf).
    """
    ne_cm3 = float(electron_density_cm3)
    if not math.isfinite(ne_cm3) or ne_cm3 < 0.0:
        raise ValueError(f"electron_density_cm3 must be finite and >= 0, got {electron_density_cm3}.")
    freq_inf = float(asymptotic_freq_hz)
    if not math.isfinite(freq_inf) or freq_inf <= 0.0:
        raise ValueError(f"asymptotic_freq_hz must be finite and > 0, got {asymptotic_freq_hz}.")

    if mass_kg is not None and radius_m is not None:
        m = validate_mass(mass_kg)
        rs = calculate_schwarzschild_radius(m)
        r = validate_stationary_radius(radius_m, rs)
        redshift_factor = 1.0 / math.sqrt(1.0 - (rs / r))
    elif mass_kg is None and radius_m is None:
        redshift_factor = 1.0
    else:
        raise ValueError("Specify both mass_kg and radius_m together, or neither for flat spacetime.")

    freq_local = freq_inf * redshift_factor
    ne_m3 = ne_cm3 * 1e6
    omega_p = calculate_plasma_angular_frequency(ne_m3)
    nu_p = omega_p / (2.0 * math.pi)
    omega_loc = 2.0 * math.pi * freq_local
    omega_inf = 2.0 * math.pi * freq_inf

    x_local = (omega_p / omega_loc) ** 2
    omega_p_ratio_inf = (omega_p / omega_inf) ** 2

    if x_local >= 1.0:
        return LocalIsotropicPlasmaState(
            electron_density_cm3=ne_cm3,
            electron_density_m3=ne_m3,
            asymptotic_freq_hz=freq_inf,
            local_freq_hz=freq_local,
            plasma_freq_hz=nu_p,
            plasma_angular_freq_rad_s=omega_p,
            dimensionless_x=x_local,
            omega_p_over_omega_inf_sq=omega_p_ratio_inf,
            propagating=False,
            cutoff_reached=True,
            phase_refractive_index=0.0 if abs(x_local - 1.0) <= 1e-15 else None,
            wavenumber_rad_per_m=0.0 if abs(x_local - 1.0) <= 1e-15 else None,
            phase_velocity_m_s=None,
            group_velocity_m_s=0.0,
            phase_velocity_c=None,
            group_velocity_c=0.0,
            redshift_factor_local_over_inf=redshift_factor,
        )

    n_phase = math.sqrt(1.0 - x_local)
    k_mag = (omega_loc / SPEED_OF_LIGHT) * n_phase
    v_phase = SPEED_OF_LIGHT / n_phase
    v_group = SPEED_OF_LIGHT * n_phase

    return LocalIsotropicPlasmaState(
        electron_density_cm3=ne_cm3,
        electron_density_m3=ne_m3,
        asymptotic_freq_hz=freq_inf,
        local_freq_hz=freq_local,
        plasma_freq_hz=nu_p,
        plasma_angular_freq_rad_s=omega_p,
        dimensionless_x=x_local,
        omega_p_over_omega_inf_sq=omega_p_ratio_inf,
        propagating=True,
        cutoff_reached=False,
        phase_refractive_index=n_phase,
        wavenumber_rad_per_m=k_mag,
        phase_velocity_m_s=v_phase,
        group_velocity_m_s=v_group,
        phase_velocity_c=1.0 / n_phase,
        group_velocity_c=n_phase,
        redshift_factor_local_over_inf=redshift_factor,
    )

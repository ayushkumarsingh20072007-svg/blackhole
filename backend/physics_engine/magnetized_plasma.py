"""Magnetized Plasma Polarized Radiative Transfer, Faraday Rotation & Faraday Conversion Engine.

Phase 1, Week 3, Day 18: Weakly Dispersive Geometric-Optics Stokes Transfer
(I, Q, U, V) along Kerr Null Geodesics in an Idealized Magnetized Plasma.

Scientific Foundation & Conventions:
------------------------------------
1. Weakly Dispersive Geometric-Optics Approximation:
   Photon trajectories follow the validated Day 12-17 vacuum Kerr null geodesics
   (k^mu = dx^mu/dlambda_aff) without refractive trajectory bending. Plasma induces
   frequency-dependent Faraday rotation (rho_V) and Faraday conversion (rho_Q) along
   those trajectories. Two distinct regimes are tracked separately:
   - Geodesic refraction screening (`geodesic_refraction_negligible`): uses an
     approximate cold magnetoionic screening indicator delta_n ~ 0.5 * X / (1 - Y) < 0.01,
     where X = (nu_p/nu_local)^2 and Y = nu_B/nu_local. This is a model-screening diagnostic
     only—not a rigorous angle/mode-independent upper bound, since the full Appleton-Hartree
     refractive index depends on propagation direction theta_B and O/X polarization mode.
   - Heuristic <1% dispersive-error margin (`heuristic_frequency_margin_ok`): strictly enforces
     X < 0.01 and Y < sqrt(1 - 1/1.01) (~0.0995037; equivalently nu_local > sqrt(101)*nu_B ~
     10.05*nu_B) so (1 - Y^2)^-1 - 1 < 0.01 (strictly below 1%). Notice the older Y < 0.1 check
     allowed ~1.0101% dispersive error.
   - Heuristic thermal high-frequency screening (`heuristic_thermal_hf_screening_ok`): uses
     nu_local > 3 * nu_c (nu_c = 1.5 max(1, Theta_e^2) nu_B) as a practical screening threshold
     that does not independently establish uniform asymptotic accuracy.

2. Local ZAMO Plasma Rest Frame & Non-Double-Counting:
   At every spacetime point (r, theta) outside r_+, the local plasma rest frame is anchored
   to Kerr's Locally Non-Rotating Frame (ZAMO tetrad {u_ZAMO, e_r, e_up, e_phi}), which
   remains strictly timelike everywhere outside the outer event horizon (even inside the
   ergosphere). Day 17's covariant backward parallel-transported screen basis (E_alpha^mu,
   E_beta^mu) already captures exact gravitational parallel transport and is gauge-projected
   into the plasma rest frame via:
       E_perp^mu = E^mu - ((E . u_p) / (k . u_p)) * k^mu.
   Local photon frequency transforms without double-counting gravitational redshift:
       nu_local = nu_obs * (-k_mu u_p^mu) / (-k_mu u_obs^mu)
   with local rest-frame proper path element ds_plasma = (-k_mu u_p^mu) * r_g * Sigma * dgamma.

3. Covariant Polarized Stokes Transfer Matrix (IAU / Dexter 2016 / ipole convention):
   In the forward photon direction ds_fwd > 0 toward the observer, in the local screen
   basis where the transverse magnetic field has position angle psi_B = atan2(B_beta, B_alpha):
       d/ds [ Q ]   [  0     -rho_V   +rho_U ] [ Q ]
       ---- [ U ] = [ +rho_V   0      -rho_Q ] [ U ]
       ds   [ V ]   [ -rho_U  +rho_Q   0     ] [ V ]
   where rho_Q_screen = rho_Q * cos(2*psi_B) and rho_U_screen = rho_Q * sin(2*psi_B).
   Integrated via exact Rodrigues SO(3) matrix exponentials M_j = exp(A ds_j) and
   cumulative backward right-multiplication M_total(0 <- gamma_k) = M_cum @ M_j, preserving
   Q^2 + U^2 + V^2 <= I^2 identically to machine precision.
"""

from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from enum import Enum
import math
import time
from typing import Any, Callable, Final, Sequence
import zlib

import numpy as np
from scipy.integrate import solve_ivp
from scipy.special import kv as bessel_kv

from backend.physics_engine.constants import (
    C,
    ELEMENTARY_CHARGE,
)
from backend.physics_engine.kerr import (
    OrbitOrientation,
    calculate_kerr_gravitational_radius,
    calculate_kerr_isco_radius,
    calculate_kerr_outer_horizon_radius,
    validate_kerr_spin,
)
from backend.physics_engine.kerr_geodesics import (
    calculate_kerr_polar_potential,
    calculate_kerr_radial_potential,
)
from backend.physics_engine.kerr_ray_tracing import (
    calculate_kerr_geodesic_derivatives,
)
from backend.physics_engine.polarized_imaging import (
    DEFAULT_POLARIZATION_ATOL,
    DEFAULT_POLARIZATION_RTOL,
    MAX_POLARIZED_RESOLUTION,
    MAX_TRANSPORT_NORM_TOLERANCE,
    MAX_TRANSPORT_ORTHOGONALITY_TOLERANCE,
    MIN_POLARIZED_RESOLUTION,
    PolarizationEmissionModel,
    _encode_rgba_png,
    compute_local_emitted_polarization_vector,
    compute_polarization_fraction_and_evpa,
    construct_observer_screen_polarization_basis,
    kerr_metric_and_derivatives,
    parallel_transport_christoffel_rhs,
    walker_penrose_constant,
)
from backend.physics_engine.relativistic_imaging import (
    DEFAULT_HORIZON_BUFFER,
    AccretionDiskModel,
    CameraModel,
    DiskOpacityMode,
    ImagePixelStatus,
    calculate_camera_photon_momentum,
    calculate_disk_flux_emitted,
    calculate_lambertian_bolometric_radiance,
    calculate_relativistic_frequency_shift,
    validate_supported_observer_distance_rg,
)

# Exact SI constants (CODATA 2018 / 2019 SI)
ELECTRON_MASS_KG: Final[float] = 9.1093837015e-31
VACUUM_PERMITTIVITY: Final[float] = 8.8541878188e-12
BOLTZMANN_CONSTANT: Final[float] = 1.380649e-23
GAUSS_TO_TESLA: Final[float] = 1e-4

# Derived analytical cold-plasma Faraday constants in SI units:
# dchi/ds = 0.5 * rho_V = (e^3 / (8 pi^2 eps0 me^2 c^3)) n_e B_par lambda^2
FARADAY_ROTATION_SI_CONST: Final[float] = (ELEMENTARY_CHARGE ** 3) / (
    4.0 * (math.pi ** 2) * VACUUM_PERMITTIVITY * (ELECTRON_MASS_KG ** 2) * C
)
# rho_Q = (e^4 / (16 pi^3 eps0 me^3 c)) n_e B_perp^2 / nu^3
FARADAY_CONVERSION_SI_CONST: Final[float] = (ELEMENTARY_CHARGE ** 4) / (
    16.0 * (math.pi ** 3) * VACUUM_PERMITTIVITY * (ELECTRON_MASS_KG ** 3) * C
)

DEFAULT_OBSERVING_FREQ_HZ: Final[float] = 230.0e9  # 230 GHz (1.3 mm EHT VLBI band)
DEFAULT_PLASMA_SUBSTEPS: Final[int] = 4
# Strict <1% Faraday dispersive-error criteria: X < 0.01 and (1 - Y^2)^-1 - 1 < 0.01 <=> Y < sqrt(1 - 1/1.01)
MAX_PLASMA_RATIO_X: Final[float] = 0.01
MAX_CYCLOTRON_RATIO_1PCT: Final[float] = math.sqrt(1.0 - 1.0 / 1.01)  # ~0.09950372 (nu_local/nu_B > ~10.04988)


class PlasmaApproximation(str, Enum):
    """Plasma dispersion approximation for Faraday coefficients."""

    COLD_PLASMA = "cold_plasma"
    THERMAL_RELATIVISTIC = "thermal_relativistic"


class PlasmaDistributionProfile(str, Enum):
    """Spatial density/field toy-model distribution around the Kerr black hole."""

    POWER_LAW_TORUS = "power_law_torus"
    UNIFORM_SHELL = "uniform_shell"


class MagneticFieldGeometry(str, Enum):
    """Idealized magnetic-field vector orientation in the local ZAMO plasma rest frame."""

    TOROIDAL = "toroidal"
    RADIAL = "radial"
    VERTICAL = "vertical"
    HELICAL = "helical"
    LINE_OF_SIGHT = "line_of_sight"


@dataclass(frozen=True)
class MagnetizedPlasmaModel:
    """Configurable analytical toy magnetized-plasma model with explicit physical units.

    All parameter ranges are strictly validated; no invalid inputs are silently clamped.
    """

    electron_density_cm3: float = 5.0e5
    electron_temperature_k: float = 4.0e10
    magnetic_field_gauss: float = 25.0
    magnetic_geometry: MagneticFieldGeometry = MagneticFieldGeometry.HELICAL
    helical_pitch_deg: float = 45.0
    distribution: PlasmaDistributionProfile = PlasmaDistributionProfile.POWER_LAW_TORUS
    approximation: PlasmaApproximation = PlasmaApproximation.THERMAL_RELATIVISTIC
    observing_frequency_hz: float = DEFAULT_OBSERVING_FREQ_HZ
    density_power_index: float = 1.5
    bfield_power_index: float = 1.0
    temperature_power_index: float = 0.8
    scale_height_ratio: float = 0.65
    r_min_rg: float = 1.15
    r_max_rg: float = 22.0
    reference_radius_rg: float = 4.0
    enable_faraday_rotation: bool = True
    enable_faraday_conversion: bool = True

    def __post_init__(self) -> None:
        checks = {
            "electron_density_cm3": self.electron_density_cm3,
            "electron_temperature_k": self.electron_temperature_k,
            "magnetic_field_gauss": self.magnetic_field_gauss,
            "helical_pitch_deg": self.helical_pitch_deg,
            "observing_frequency_hz": self.observing_frequency_hz,
            "density_power_index": self.density_power_index,
            "bfield_power_index": self.bfield_power_index,
            "temperature_power_index": self.temperature_power_index,
            "scale_height_ratio": self.scale_height_ratio,
            "r_min_rg": self.r_min_rg,
            "r_max_rg": self.r_max_rg,
            "reference_radius_rg": self.reference_radius_rg,
        }
        for name, val in checks.items():
            fval = float(val)
            if not math.isfinite(fval):
                raise ValueError(f"{name} must be finite, got {val}.")

        if self.electron_density_cm3 < 0.0:
            raise ValueError(f"electron_density_cm3 must be >= 0, got {self.electron_density_cm3}.")
        if self.electron_temperature_k < 0.0:
            raise ValueError(f"electron_temperature_k must be >= 0, got {self.electron_temperature_k}.")
        if self.observing_frequency_hz <= 0.0:
            raise ValueError(f"observing_frequency_hz must be strictly positive, got {self.observing_frequency_hz}.")
        if self.scale_height_ratio <= 0.0:
            raise ValueError(f"scale_height_ratio must be strictly positive, got {self.scale_height_ratio}.")
        if self.r_min_rg < 1.0:
            raise ValueError(f"r_min_rg must be >= 1.0 r_g, got {self.r_min_rg}.")
        if self.r_max_rg <= self.r_min_rg:
            raise ValueError(f"r_max_rg ({self.r_max_rg}) must exceed r_min_rg ({self.r_min_rg}).")
        if self.reference_radius_rg <= 0.0:
            raise ValueError(f"reference_radius_rg must be > 0, got {self.reference_radius_rg}.")


# ==============================================================================
# 1. STOKES (I, Q, U, V) INVARIANTS, FARADAY COEFFICIENTS & MUELLER MATRICES
# ==============================================================================

def compute_full_stokes_metrics(
    stokes_i: float,
    stokes_q: float,
    stokes_u: float,
    stokes_v: float,
) -> tuple[float, float, float, float | None]:
    """Compute (P_L, P_C_signed, P_tot, evpa_rad) enforcing Q^2 + U^2 + V^2 <= I^2."""
    if stokes_i <= 0.0 or not math.isfinite(stokes_i):
        return 0.0, 0.0, 0.0, None
    p_lin_mag = math.hypot(stokes_q, stokes_u)
    p_tot_mag = math.sqrt(stokes_q * stokes_q + stokes_u * stokes_u + stokes_v * stokes_v)
    if p_tot_mag > stokes_i * (1.0 + 1e-8):
        raise ValueError(
            f"Physical Stokes bound Q^2 + U^2 + V^2 <= I^2 violated: sqrt(Q^2+U^2+V^2)={p_tot_mag} > I={stokes_i}."
        )
    p_lin = min(1.0, p_lin_mag / stokes_i)
    p_circ_signed = max(-1.0, min(1.0, stokes_v / stokes_i))
    p_tot = min(1.0, p_tot_mag / stokes_i)
    evpa_rad: float | None = None
    if p_lin > 1e-12:
        evpa_rad = 0.5 * math.atan2(stokes_u, stokes_q)
    return float(p_lin), float(p_circ_signed), float(p_tot), evpa_rad


def wrapped_evpa_difference_rad(
    q_vac: float,
    u_vac: float,
    q_plasma: float,
    u_plasma: float,
) -> float | None:
    """Compute signed Faraday EVPA shift chi_plasma - chi_vac in [-pi/2, +pi/2] modulo pi."""
    mag_vac = math.hypot(q_vac, u_vac)
    mag_pla = math.hypot(q_plasma, u_plasma)
    if mag_vac <= 1e-15 or mag_pla <= 1e-15:
        return None
    sin2d = q_vac * u_plasma - u_vac * q_plasma
    cos2d = q_vac * q_plasma + u_vac * u_plasma
    return 0.5 * math.atan2(sin2d, cos2d)


@dataclass(frozen=True)
class FaradayCoefficients:
    """Evaluated local plasma transfer coefficients and dispersion diagnostics in SI units."""

    rho_v_rad_per_m: float
    rho_q_rad_per_m: float
    nu_p_hz: float
    nu_b_hz: float
    x_plasma_ratio: float
    y_cyclotron_ratio: float
    refractive_index_error: float
    synchrotron_critical_freq_hz: float
    dimensionless_theta_e: float
    geodesic_refraction_negligible: bool
    heuristic_frequency_margin_ok: bool
    heuristic_thermal_hf_screening_ok: bool


def thermal_relativistic_factors(electron_temperature_k: float) -> tuple[float, float, float]:
    """Compute high-frequency asymptotic (Theta_e, f_V, f_Q) for Maxwell-Juttner electrons.

    NOTE: f_V(Theta_e) = K_0(1/Theta_e)/K_2(1/Theta_e) and
    f_Q(Theta_e) = K_1(1/Theta_e)/K_2(1/Theta_e) + 6*Theta_e are high-frequency
    asymptotic prescriptions (valid for nu_local >> nu_c = 1.5 * Theta_e^2 * nu_B;
    Shcherbakov 2008 / Dexter 2016), NOT full finite-frequency kinetic susceptibilities.
    Both reduce smoothly to (1, 1) as Theta_e = k_B T_e / (m_e c^2) -> 0.
    """
    theta_e = (BOLTZMANN_CONSTANT * max(0.0, electron_temperature_k)) / (ELECTRON_MASS_KG * (C ** 2))
    if theta_e <= 1e-4:
        return theta_e, 1.0 - 2.0 * theta_e, 1.0 + 4.5 * theta_e
    inv_th = 1.0 / theta_e
    if inv_th > 500.0:
        return theta_e, 1.0 - 2.0 * theta_e, 1.0 + 4.5 * theta_e
    k0 = float(bessel_kv(0, inv_th))
    k1 = float(bessel_kv(1, inv_th))
    k2 = float(bessel_kv(2, inv_th))
    if k2 <= 0.0 or not math.isfinite(k2):
        return theta_e, 0.0, 6.0 * theta_e
    f_v = max(0.0, k0 / k2)
    f_q = max(0.0, (k1 / k2) + 6.0 * theta_e)
    return theta_e, f_v, f_q


def compute_faraday_coefficients_si(
    electron_density_m3: float,
    b_parallel_tesla: float,
    b_perp_tesla: float,
    electron_temperature_k: float,
    photon_freq_hz: float,
    approximation: PlasmaApproximation = PlasmaApproximation.THERMAL_RELATIVISTIC,
    enable_faraday_rotation: bool = True,
    enable_faraday_conversion: bool = True,
) -> FaradayCoefficients:
    """Compute SI Faraday rotation rho_V and conversion rho_Q coefficients [rad/m] plus screening checks.

    Note: `refractive_index_error` is an approximate cold screening indicator (not a rigorous
    angle-independent bound across all Appleton-Hartree O/X modes). `heuristic_frequency_margin_ok`
    requires strictly X < 0.01 and Y < sqrt(1 - 1/1.01) (~0.0995037) for <1% cold dispersion.
    `heuristic_thermal_hf_screening_ok` applies nu_local > 3*nu_c as a practical screening threshold.
    """
    if photon_freq_hz <= 0.0 or not math.isfinite(photon_freq_hz):
        raise ValueError(f"Local photon frequency must be positive, got {photon_freq_hz}.")
    b_tot = math.hypot(b_parallel_tesla, b_perp_tesla)
    nu_b = ELEMENTARY_CHARGE * b_tot / (2.0 * math.pi * ELECTRON_MASS_KG)
    y_ratio = nu_b / photon_freq_hz

    if electron_density_m3 <= 0.0:
        theta_e = (BOLTZMANN_CONSTANT * max(0.0, electron_temperature_k)) / (ELECTRON_MASS_KG * (C ** 2))
        nu_c = 1.5 * max(1.0, theta_e * theta_e) * nu_b
        return FaradayCoefficients(
            rho_v_rad_per_m=0.0,
            rho_q_rad_per_m=0.0,
            nu_p_hz=0.0,
            nu_b_hz=nu_b,
            x_plasma_ratio=0.0,
            y_cyclotron_ratio=float(y_ratio),
            refractive_index_error=0.0,
            synchrotron_critical_freq_hz=float(nu_c),
            dimensionless_theta_e=float(theta_e),
            geodesic_refraction_negligible=True,
            heuristic_frequency_margin_ok=y_ratio < MAX_CYCLOTRON_RATIO_1PCT,
            heuristic_thermal_hf_screening_ok=True,
        )

    nu_p = (1.0 / (2.0 * math.pi)) * math.sqrt(
        electron_density_m3 * (ELEMENTARY_CHARGE ** 2) / (VACUUM_PERMITTIVITY * ELECTRON_MASS_KG)
    )
    x_ratio = (nu_p / photon_freq_hz) ** 2
    # Approximate cold screening indicator (dependent on direction/mode in full Appleton-Hartree theory)
    if x_ratio >= 1.0 or y_ratio >= 1.0:
        delta_n = 1.0
        geo_negligible = False
    else:
        delta_n = min(1.0, (0.5 * x_ratio) / max(1e-4, 1.0 - y_ratio))
        geo_negligible = delta_n < 1e-2

    heuristic_margin = (
        (x_ratio < MAX_PLASMA_RATIO_X)
        and (photon_freq_hz > 10.0 * nu_p)
        and (y_ratio < MAX_CYCLOTRON_RATIO_1PCT)
    )

    rho_v_cold = FARADAY_ROTATION_SI_CONST * electron_density_m3 * b_parallel_tesla / (photon_freq_hz ** 2)
    rho_q_cold = FARADAY_CONVERSION_SI_CONST * electron_density_m3 * (b_perp_tesla ** 2) / (photon_freq_hz ** 3)

    if approximation == PlasmaApproximation.COLD_PLASMA or electron_temperature_k <= 0.0:
        theta_e = (BOLTZMANN_CONSTANT * max(0.0, electron_temperature_k)) / (ELECTRON_MASS_KG * (C ** 2))
        f_v, f_q = 1.0, 1.0
        nu_c = nu_b
        therm_ok = True
    else:
        theta_e, f_v, f_q = thermal_relativistic_factors(electron_temperature_k)
        nu_c = 1.5 * max(1.0, theta_e * theta_e) * nu_b
        therm_ok = photon_freq_hz > 3.0 * nu_c

    rho_v = (rho_v_cold * f_v) if enable_faraday_rotation else 0.0
    rho_q = (rho_q_cold * f_q) if enable_faraday_conversion else 0.0

    return FaradayCoefficients(
        rho_v_rad_per_m=float(rho_v),
        rho_q_rad_per_m=float(rho_q),
        nu_p_hz=float(nu_p),
        nu_b_hz=float(nu_b),
        x_plasma_ratio=float(x_ratio),
        y_cyclotron_ratio=float(y_ratio),
        refractive_index_error=float(delta_n),
        synchrotron_critical_freq_hz=float(nu_c),
        dimensionless_theta_e=float(theta_e),
        geodesic_refraction_negligible=geo_negligible,
        heuristic_frequency_margin_ok=heuristic_margin,
        heuristic_thermal_hf_screening_ok=therm_ok,
    )


def rodrigues_stokes_mueller_matrix(
    rho_v: float,
    rho_q_screen: float,
    rho_u_screen: float,
    ds_m: float,
) -> np.ndarray:
    """Exact orthogonal SO(3) propagator M = exp(A * ds) for lossless (Q, U, V) transfer.

    Solves forward ODE:
        dQ/ds = -rho_V U + rho_U V
        dU/ds = +rho_V Q - rho_Q V
        dV/ds = -rho_U Q + rho_Q U
    which conserves Q^2 + U^2 + V^2 identically to machine precision.
    """
    a_ds = np.array(
        [
            [0.0, -rho_v * ds_m, rho_u_screen * ds_m],
            [rho_v * ds_m, 0.0, -rho_q_screen * ds_m],
            [-rho_u_screen * ds_m, rho_q_screen * ds_m, 0.0],
        ],
        dtype=np.float64,
    )
    phi = abs(ds_m) * math.sqrt(rho_v * rho_v + rho_q_screen * rho_q_screen + rho_u_screen * rho_u_screen)
    if phi <= 1e-15:
        return np.eye(3, dtype=np.float64) + a_ds + 0.5 * (a_ds @ a_ds)
    c1 = math.sin(phi) / phi
    c2 = (1.0 - math.cos(phi)) / (phi * phi)
    return np.eye(3, dtype=np.float64) + c1 * a_ds + c2 * (a_ds @ a_ds)


def propagate_stokes_uniform_slab(
    stokes_initial: tuple[float, float, float, float],
    path_length_m: float,
    psi_b_rad: float,
    electron_density_cm3: float,
    b_parallel_gauss: float,
    b_perp_gauss: float,
    electron_temperature_k: float,
    photon_freq_hz: float,
    approximation: PlasmaApproximation = PlasmaApproximation.COLD_PLASMA,
    n_steps: int = 16,
    reverse_direction: bool = False,
    enable_faraday_rotation: bool = True,
    enable_faraday_conversion: bool = True,
) -> tuple[tuple[float, float, float, float], FaradayCoefficients]:
    """Propagate (I, Q, U, V) through a uniform magnetized plasma slab (analytical benchmark).

    When `reverse_direction=True`, applies the exact adjoint/inverse transfer matrix
    exp(-A * L) (undoing lossless Faraday propagation identically).
    """
    if path_length_m < 0.0 or n_steps < 1:
        raise ValueError("path_length_m must be >= 0 and n_steps >= 1.")
    coeffs = compute_faraday_coefficients_si(
        electron_density_m3=electron_density_cm3 * 1e6,
        b_parallel_tesla=b_parallel_gauss * GAUSS_TO_TESLA,
        b_perp_tesla=b_perp_gauss * GAUSS_TO_TESLA,
        electron_temperature_k=electron_temperature_k,
        photon_freq_hz=photon_freq_hz,
        approximation=approximation,
        enable_faraday_rotation=enable_faraday_rotation,
        enable_faraday_conversion=enable_faraday_conversion,
    )
    rho_q_scr = coeffs.rho_q_rad_per_m * math.cos(2.0 * psi_b_rad)
    rho_u_scr = coeffs.rho_q_rad_per_m * math.sin(2.0 * psi_b_rad)
    ds = (-path_length_m if reverse_direction else path_length_m) / float(n_steps)
    m_step = rodrigues_stokes_mueller_matrix(coeffs.rho_v_rad_per_m, rho_q_scr, rho_u_scr, ds)
    quv = np.array([stokes_initial[1], stokes_initial[2], stokes_initial[3]], dtype=np.float64)
    for _ in range(n_steps):
        quv = m_step @ quv
    return (float(stokes_initial[0]), float(quv[0]), float(quv[1]), float(quv[2])), coeffs


# ==============================================================================
# 2. KERR ZAMO TETRAD & LOCAL PLASMA DISTRIBUTION EVALUATION
# ==============================================================================

def construct_kerr_zamo_tetrad(
    r_rg: float,
    theta_rad: float,
    a_star: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Construct Kerr ZAMO (Locally Non-Rotating Frame) orthonormal tetrad {u_ZAMO, e_r, e_up, e_phi}.

    Valid everywhere strictly outside outer event horizon r_+ (including inside the ergosphere).
    """
    cos_t = math.cos(theta_rad)
    sin_raw = math.sin(theta_rad)
    sin_abs = max(1e-7, abs(sin_raw))
    sin2 = sin_abs * sin_abs
    r2 = r_rg * r_rg
    a2 = a_star * a_star
    sig = r2 + a2 * cos_t * cos_t
    del_ = max(1e-12, r2 - 2.0 * r_rg + a2)
    big_a = max(1e-12, (r2 + a2) ** 2 - a2 * del_ * sin2)

    omega_fd = 2.0 * a_star * r_rg / big_a
    alpha_lapse = math.sqrt((sig * del_) / big_a)

    u_zamo = np.array([1.0 / alpha_lapse, 0.0, 0.0, omega_fd / alpha_lapse], dtype=np.float64)
    e_r = np.array([0.0, math.sqrt(del_ / sig), 0.0, 0.0], dtype=np.float64)
    sin_sign = 1.0 if sin_raw >= 0.0 else -1.0
    e_up = np.array([0.0, 0.0, -sin_sign / math.sqrt(sig), 0.0], dtype=np.float64)
    e_phi_sign = 1.0 if sin_raw >= 0.0 else -1.0
    e_phi = np.array([0.0, 0.0, 0.0, e_phi_sign * math.sqrt(sig / big_a) / sin_abs], dtype=np.float64)
    return u_zamo, e_r, e_up, e_phi


def evaluate_local_plasma_state(
    r_rg: float,
    theta_rad: float,
    a_star: float,
    plasma: MagnetizedPlasmaModel,
) -> tuple[float, float, float, np.ndarray]:
    """Evaluate local (n_e_m3, T_e_K, B_magnitude_T, B_4vec_ZAMO_T) at (r, theta).

    Returns (0, T_e, 0, zeros) outside [r_min_rg, r_max_rg].
    """
    if r_rg < plasma.r_min_rg or r_rg > plasma.r_max_rg:
        return 0.0, plasma.electron_temperature_k, 0.0, np.zeros(4, dtype=np.float64)

    if plasma.distribution == PlasmaDistributionProfile.UNIFORM_SHELL:
        ne_cm3 = plasma.electron_density_cm3
        te_k = plasma.electron_temperature_k
        b_gauss = plasma.magnetic_field_gauss
    else:
        ratio = max(0.2, r_rg / plasma.reference_radius_rg)
        cos_t = math.cos(theta_rad)
        sin_t = max(1e-4, abs(math.sin(theta_rad)))
        # Vertical Gaussian cutoff parameterized by H/R scale height ratio around equatorial plane
        z_over_r = abs(cos_t) / sin_t
        vert_env = math.exp(-0.5 * (z_over_r / plasma.scale_height_ratio) ** 2)
        if vert_env < 1e-6:
            return 0.0, plasma.electron_temperature_k, 0.0, np.zeros(4, dtype=np.float64)
        ne_cm3 = plasma.electron_density_cm3 * (ratio ** (-plasma.density_power_index)) * vert_env
        te_k = plasma.electron_temperature_k * (ratio ** (-plasma.temperature_power_index))
        b_gauss = plasma.magnetic_field_gauss * (ratio ** (-plasma.bfield_power_index)) * math.sqrt(vert_env)
        # Smooth C^1 outer envelope taper over [0.85 * r_max_rg, r_max_rg] to avoid midpoint quadrature steps
        taper_start = 0.85 * plasma.r_max_rg
        if r_rg > taper_start:
            u_tap = (plasma.r_max_rg - r_rg) / max(1e-6, plasma.r_max_rg - taper_start)
            u_tap = max(0.0, min(1.0, u_tap))
            smooth_tap = u_tap * u_tap * (3.0 - 2.0 * u_tap)
            ne_cm3 *= smooth_tap
            b_gauss *= smooth_tap

    ne_m3 = ne_cm3 * 1e6
    b_tesla = b_gauss * GAUSS_TO_TESLA
    _, e_r, e_up, e_phi = construct_kerr_zamo_tetrad(r_rg, theta_rad, a_star)

    geom = plasma.magnetic_geometry
    if geom == MagneticFieldGeometry.TOROIDAL:
        b_dir = e_phi
    elif geom == MagneticFieldGeometry.RADIAL or geom == MagneticFieldGeometry.LINE_OF_SIGHT:
        b_dir = e_r
    elif geom == MagneticFieldGeometry.VERTICAL:
        b_dir = e_up
    else:  # HELICAL
        pitch = math.radians(plasma.helical_pitch_deg)
        b_dir = math.cos(pitch) * e_phi + math.sin(pitch) * e_up

    b_vec = b_tesla * b_dir
    return float(ne_m3), float(te_k), float(abs(b_tesla)), b_vec


def _evaluate_plasma_step_generator(
    g_param: float,
    state: Sequence[float],
    mass_kg: float,
    rg_m: float,
    spin: float,
    xi_bar: float,
    eta_bar: float,
    e_obs_energy_0: float,
    plasma: MagnetizedPlasmaModel,
) -> tuple[float, float, float, float, float, float, float, float, float, float, bool, bool, bool]:
    """Evaluate midpoint generator and dispersion diagnostics over state."""
    r_cur, th_cur = float(state[0]), float(state[2])
    ne_m3, te_k, _, b_vec = evaluate_local_plasma_state(r_cur, th_cur, spin, plasma)
    if ne_m3 <= 0.0 or float(np.linalg.norm(b_vec)) <= 0.0:
        return 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, True, True, True

    ds_cur = calculate_kerr_geodesic_derivatives(g_param, state[:6], spin, xi_bar, eta_bar)
    kt_cur = np.array([ds_cur[5], ds_cur[0], ds_cur[2], ds_cur[4]], dtype=np.float64)
    sig_cur = (r_cur * r_cur) + (spin * spin) * (math.cos(th_cur) ** 2)
    k_aff = kt_cur / max(1e-12, sig_cur)

    g_m, _, _, _ = kerr_metric_and_derivatives(r_cur, th_cur, spin)
    u_zamo, _, _, _ = construct_kerr_zamo_tetrad(r_cur, th_cur, spin)
    e_k_p = -float(k_aff @ g_m @ u_zamo)
    if e_k_p <= 1e-12:
        return 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, True, True, True

    # Local photon frequency shifted cleanly without double-counting gravitational redshift
    nu_local = plasma.observing_frequency_hz * (e_k_p / max(1e-12, e_obs_energy_0))

    # Gauge-project backward parallel-transported screen basis (Ea, Eb) into ZAMO plasma rest frame
    ea_cur = np.asarray(state[6:10], dtype=np.float64)
    eb_cur = np.asarray(state[10:14], dtype=np.float64)
    ea_p = ea_cur - (float(ea_cur @ g_m @ u_zamo) / (-e_k_p)) * k_aff
    eb_p = eb_cur - (float(eb_cur @ g_m @ u_zamo) / (-e_k_p)) * k_aff

    # Orthonormalize tiny ODE drift cleanly while preserving orientation
    na_sq = float(ea_p @ g_m @ ea_p)
    if na_sq > 1e-14:
        ea_p = ea_p / math.sqrt(na_sq)
    eb_p = eb_p - float(eb_p @ g_m @ ea_p) * ea_p
    nb_sq = float(eb_p @ g_m @ eb_p)
    if nb_sq > 1e-14:
        eb_p = eb_p / math.sqrt(nb_sq)

    # Forward photon spatial direction in ZAMO rest frame (opposite backward ray direction n_back)
    n_back = (k_aff / e_k_p) - u_zamo
    n_back_norm = math.sqrt(max(1e-15, float(n_back @ g_m @ n_back)))
    n_fwd = -(n_back / n_back_norm)

    b_par = float(b_vec @ g_m @ n_fwd)
    b_alpha = float(b_vec @ g_m @ ea_p)
    b_beta = float(b_vec @ g_m @ eb_p)
    b_perp = math.hypot(b_alpha, b_beta)
    psi_b = math.atan2(b_beta, b_alpha) if b_perp > 1e-18 else 0.0

    coeffs = compute_faraday_coefficients_si(
        electron_density_m3=ne_m3,
        b_parallel_tesla=b_par,
        b_perp_tesla=b_perp,
        electron_temperature_k=te_k,
        photon_freq_hz=nu_local,
        approximation=plasma.approximation,
        enable_faraday_rotation=plasma.enable_faraday_rotation,
        enable_faraday_conversion=plasma.enable_faraday_conversion,
    )
    rho_q_scr = coeffs.rho_q_rad_per_m * math.cos(2.0 * psi_b)
    rho_u_scr = coeffs.rho_q_rad_per_m * math.sin(2.0 * psi_b)

    # Physical proper path length conversion factor: ds_m / dgamma = (-k_aff . u_p) * Sigma * r_g
    ds_per_dgamma_m = e_k_p * sig_cur * rg_m

    return (
        coeffs.rho_v_rad_per_m,
        rho_q_scr,
        rho_u_scr,
        coeffs.rho_q_rad_per_m,
        ds_per_dgamma_m,
        coeffs.nu_p_hz,
        coeffs.nu_b_hz,
        coeffs.x_plasma_ratio,
        coeffs.y_cyclotron_ratio,
        coeffs.refractive_index_error,
        coeffs.geodesic_refraction_negligible,
        coeffs.heuristic_frequency_margin_ok,
        coeffs.heuristic_thermal_hf_screening_ok,
    )


# ==============================================================================
# 3. SINGLE RAY & 2D MAGNETIZED PLASMA RAY TRACER
# ==============================================================================

@dataclass(frozen=True)
class MagnetizedPlasmaRayResult:
    """Vacuum vs magnetized-plasma (I, Q, U, V) result along a single Kerr null geodesic."""

    screen_alpha_rg: float
    screen_beta_rg: float
    status: ImagePixelStatus
    disk_radius_rg: float | None
    frequency_shift_g: float | None
    dominant_order: int | None
    crossing_count: int
    stokes_i: float
    stokes_q_vacuum: float
    stokes_u_vacuum: float
    stokes_q_plasma: float
    stokes_u_plasma: float
    stokes_v_plasma: float
    polarization_fraction_vacuum: float
    polarization_fraction_plasma: float
    circular_polarization_fraction: float
    total_polarization_fraction: float
    evpa_vacuum_deg: float | None
    evpa_plasma_deg: float | None
    faraday_rotation_delta_evpa_deg: float | None
    faraday_rotation_depth_rad: float
    faraday_conversion_depth_rad: float
    max_orthogonality_error: float
    max_norm_error: float
    walker_penrose_residual: float | None
    transport_valid: bool
    geodesic_refraction_negligible: bool
    heuristic_frequency_margin_ok: bool
    heuristic_thermal_hf_screening_ok: bool
    max_x_plasma_ratio: float
    max_y_cyclotron_ratio: float
    max_refractive_index_error: float
    max_plasma_freq_hz: float
    max_cyclotron_freq_hz: float
    steps: int


def trace_magnetized_plasma_ray(
    alpha_rg: float,
    beta_rg: float,
    mass_kg: float,
    a_star: float,
    camera: CameraModel,
    disk: AccretionDiskModel,
    emission_pol: PolarizationEmissionModel | None = None,
    plasma: MagnetizedPlasmaModel | None = None,
    plasma_substeps: int = DEFAULT_PLASMA_SUBSTEPS,
    max_loops: int = 12,
    max_gamma: float = 25.0,
    rtol: float = DEFAULT_POLARIZATION_RTOL,
    atol: float = DEFAULT_POLARIZATION_ATOL,
) -> MagnetizedPlasmaRayResult:
    """Trace a null geodesic backward with covariant parallel transport and magnetized Faraday transfer."""
    spin = validate_kerr_spin(a_star)
    validate_supported_observer_distance_rg(camera.distance_rg)
    if plasma_substeps < 1:
        raise ValueError(f"plasma_substeps must be >= 1, got {plasma_substeps}.")
    pol_cfg = emission_pol if emission_pol is not None else PolarizationEmissionModel()
    pla_cfg = plasma if plasma is not None else MagnetizedPlasmaModel()

    rg = calculate_kerr_gravitational_radius(mass_kg)
    x_plus = calculate_kerr_outer_horizon_radius(mass_kg, spin) / rg
    r_in = (
        calculate_kerr_isco_radius(mass_kg, spin, disk.orientation) / rg
        if disk.r_inner_rg is None
        else float(disk.r_inner_rg)
    )
    r_out = float(disk.r_outer_rg)

    safe_alpha = alpha_rg if abs(alpha_rg) >= 1e-6 else 1e-6 * (1.0 if alpha_rg >= 0 else -1.0)
    safe_beta = beta_rg if abs(beta_rg) >= 1e-6 else 1e-6 * (1.0 if beta_rg >= 0 else -1.0)

    xi_bar, eta_bar, _ = calculate_camera_photon_momentum(
        alpha_rg=safe_alpha,
        beta_rg=safe_beta,
        camera=camera,
        a_star=spin,
    )

    x0 = float(camera.distance_rg)
    th0 = float(camera.inclination_rad)
    r_pot_0 = calculate_kerr_radial_potential(x0, spin, xi_bar, eta_bar)
    if r_pot_0 < -1e-10:
        return MagnetizedPlasmaRayResult(
            screen_alpha_rg=alpha_rg,
            screen_beta_rg=beta_rg,
            status=ImagePixelStatus.SOLVER_ERROR,
            disk_radius_rg=None,
            frequency_shift_g=None,
            dominant_order=None,
            crossing_count=0,
            stokes_i=0.0,
            stokes_q_vacuum=0.0,
            stokes_u_vacuum=0.0,
            stokes_q_plasma=0.0,
            stokes_u_plasma=0.0,
            stokes_v_plasma=0.0,
            polarization_fraction_vacuum=0.0,
            polarization_fraction_plasma=0.0,
            circular_polarization_fraction=0.0,
            total_polarization_fraction=0.0,
            evpa_vacuum_deg=None,
            evpa_plasma_deg=None,
            faraday_rotation_delta_evpa_deg=None,
            faraday_rotation_depth_rad=0.0,
            faraday_conversion_depth_rad=0.0,
            max_orthogonality_error=0.0,
            max_norm_error=0.0,
            walker_penrose_residual=None,
            transport_valid=False,
            geodesic_refraction_negligible=True,
            heuristic_frequency_margin_ok=True,
            heuristic_thermal_hf_screening_ok=True,
            max_x_plasma_ratio=0.0,
            max_y_cyclotron_ratio=0.0,
            max_refractive_index_error=0.0,
            max_plasma_freq_hz=0.0,
            max_cyclotron_freq_hz=0.0,
            steps=0,
        )

    vx0 = -math.sqrt(max(0.0, r_pot_0))
    th_pot_0 = calculate_kerr_polar_potential(th0, spin, xi_bar, eta_bar)
    vth_sign = -1.0 if safe_beta >= 0.0 else 1.0
    vth0 = vth_sign * math.sqrt(max(0.0, th_pot_0))

    y0_geo = [x0, vx0, th0, vth0, 0.0, 0.0]
    ds0 = calculate_kerr_geodesic_derivatives(0.0, y0_geo, spin, xi_bar, eta_bar)
    ktilde0 = np.array([ds0[5], ds0[0], ds0[2], ds0[4]], dtype=np.float64)
    sig0 = (x0 ** 2) + (spin ** 2) * (math.cos(th0) ** 2)
    k_aff0 = ktilde0 / max(1e-12, sig0)

    e_obs_u0, ea0, eb0 = construct_observer_screen_polarization_basis(x0, th0, spin, ktilde0)
    g0_m, _, _, _ = kerr_metric_and_derivatives(x0, th0, spin)
    e_obs_energy_0 = -float(k_aff0 @ g0_m @ e_obs_u0)
    wp_ea0 = walker_penrose_constant(x0, th0, spin, k_aff0, ea0)
    wp_eb0 = walker_penrose_constant(x0, th0, spin, k_aff0, eb0)

    horizon_gap = math.sqrt(max(0.0, 1.0 - (spin ** 2)))
    effective_buffer = max(DEFAULT_HORIZON_BUFFER, 0.02 - 0.012 * horizon_gap)
    x_stop = x_plus * (1.0 + effective_buffer)

    def ode_system(g_param: float, s: Sequence[float]) -> list[float]:
        ds = calculate_kerr_geodesic_derivatives(g_param, s[:6], spin, xi_bar, eta_bar)
        ktilde = np.array([ds[5], ds[0], ds[2], ds[4]], dtype=np.float64)
        _, g_inv, dg_dr, dg_dt = kerr_metric_and_derivatives(s[0], s[2], spin)
        fa = np.asarray(s[6:10], dtype=np.float64)
        fb = np.asarray(s[10:14], dtype=np.float64)
        dfa = parallel_transport_christoffel_rhs(ktilde, fa, g_inv, dg_dr, dg_dt)
        dfb = parallel_transport_christoffel_rhs(ktilde, fb, g_inv, dg_dr, dg_dt)
        return ds + dfa.tolist() + dfb.tolist()

    def ev_escape(g_param: float, s: Sequence[float]) -> float:
        return (s[0] - x0) if s[1] > 0.0 else -1.0

    ev_escape.terminal = True
    ev_escape.direction = 1

    def ev_horizon(g_param: float, s: Sequence[float]) -> float:
        return s[0] - x_stop

    ev_horizon.terminal = True
    ev_horizon.direction = -1

    def ev_equator(g_param: float, s: Sequence[float]) -> float:
        return math.cos(s[2])

    ev_equator.terminal = True

    y = y0_geo + ea0.tolist() + eb0.tolist()
    g_cur = 0.0
    total_steps = 0
    total_eq_crossings = 0

    m_cum = np.eye(3, dtype=np.float64)
    tau_v_accum = 0.0
    tau_q_accum = 0.0
    em_tau_v = 0.0
    em_tau_q = 0.0
    geo_refraction_ok = True
    heuristic_margin_ok = True
    thermal_hf_ok = True
    max_x_ratio = 0.0
    max_y_ratio = 0.0
    max_delta_n = 0.0
    max_nu_p = 0.0
    max_nu_b = 0.0

    max_ortho_err = 0.0
    max_norm_err = 0.0
    emission_max_ortho_err = 0.0
    emission_max_norm_err = 0.0
    last_wp_err: float | None = None
    final_status = ImagePixelStatus.UNRESOLVED

    sum_i = 0.0
    sum_qv = 0.0
    sum_uv = 0.0
    sum_qp = 0.0
    sum_up = 0.0
    sum_vp = 0.0
    primary_order: int | None = None
    primary_radius: float | None = None
    primary_g: float | None = None
    valid_crossing_count = 0

    has_plasma = (pla_cfg.electron_density_cm3 > 0.0) and (abs(pla_cfg.magnetic_field_gauss) > 0.0)

    def _record_transport_diagnostics(g_param: float, state: Sequence[float]) -> tuple[np.ndarray, float | None]:
        nonlocal max_ortho_err, max_norm_err, last_wp_err
        r_cur, th_cur = float(state[0]), float(state[2])
        ds_cur = calculate_kerr_geodesic_derivatives(g_param, state[:6], spin, xi_bar, eta_bar)
        kt_cur = np.array([ds_cur[5], ds_cur[0], ds_cur[2], ds_cur[4]], dtype=np.float64)
        sig_cur = (r_cur ** 2) + (spin ** 2) * (math.cos(th_cur) ** 2)
        k_aff = kt_cur / max(1e-12, sig_cur)
        ea_cur = np.asarray(state[6:10], dtype=np.float64)
        eb_cur = np.asarray(state[10:14], dtype=np.float64)
        g_cur_m, _, _, _ = kerr_metric_and_derivatives(r_cur, th_cur, spin)

        o1 = abs(float(k_aff @ g_cur_m @ ea_cur))
        o2 = abs(float(k_aff @ g_cur_m @ eb_cur))
        n1 = abs(float(ea_cur @ g_cur_m @ ea_cur) - 1.0)
        n2 = abs(float(eb_cur @ g_cur_m @ eb_cur) - 1.0)
        n12 = abs(float(ea_cur @ g_cur_m @ eb_cur))
        max_ortho_err = max(max_ortho_err, o1, o2)
        max_norm_err = max(max_norm_err, n1, n2, n12)

        wp_res_local: float | None = None
        if abs(wp_ea0) > 1e-8 or abs(wp_eb0) > 1e-8:
            errs = []
            if abs(wp_ea0) > 1e-8:
                wp_a = walker_penrose_constant(r_cur, th_cur, spin, k_aff, ea_cur)
                errs.append(abs(wp_a - wp_ea0) / abs(wp_ea0))
            if abs(wp_eb0) > 1e-8:
                wp_b = walker_penrose_constant(r_cur, th_cur, spin, k_aff, eb_cur)
                errs.append(abs(wp_b - wp_eb0) / abs(wp_eb0))
            wp_res_local = max(errs)
            last_wp_err = wp_res_local
        return k_aff, wp_res_local

    def _march_plasma_over_segment(sol_obj: Any, g_a: float, g_b: float) -> None:
        nonlocal m_cum, tau_v_accum, tau_q_accum
        nonlocal geo_refraction_ok, heuristic_margin_ok, thermal_hf_ok
        nonlocal max_x_ratio, max_y_ratio, max_delta_n, max_nu_p, max_nu_b
        if not has_plasma or g_b <= g_a + 1e-12:
            return
        knots = [float(t_val) for t_val in sol_obj.t if (g_a < t_val < g_b)]
        pts = [g_a] + knots + [g_b]
        for idx_k in range(len(pts) - 1):
            p0, p1 = pts[idx_k], pts[idx_k + 1]
            # Coarse phase probe to trigger extra substeps if plasma Faraday phase per interval is high
            g_probe = 0.5 * (p0 + p1)
            s_probe = sol_obj.sol(g_probe)
            rv_p, rq_s, ru_s, rq_mag, ds_dg, nu_p, nu_b, xr_p, yr_p, dn_p, g_ok, m_ok, t_ok = _evaluate_plasma_step_generator(
                g_probe, s_probe, mass_kg, rg, spin, xi_bar, eta_bar, e_obs_energy_0, pla_cfg
            )
            max_nu_p = max(max_nu_p, nu_p)
            max_nu_b = max(max_nu_b, nu_b)
            max_x_ratio = max(max_x_ratio, xr_p)
            max_y_ratio = max(max_y_ratio, yr_p)
            max_delta_n = max(max_delta_n, dn_p)
            if not g_ok:
                geo_refraction_ok = False
            if not m_ok:
                heuristic_margin_ok = False
            if not t_ok:
                thermal_hf_ok = False
            if rv_p == 0.0 and rq_mag == 0.0:
                continue

            dg_tot = p1 - p0
            phase_est = math.hypot(rv_p, rq_mag) * ds_dg * dg_tot
            n_sub = max(plasma_substeps, min(64, int(math.ceil(phase_est / 0.15))))
            h_sub = dg_tot / float(n_sub)
            for s_idx in range(n_sub):
                gm = p0 + (s_idx + 0.5) * h_sub
                sm = sol_obj.sol(gm)
                rv_m, rqs_m, rus_m, rqmag_m, dsdg_m, nup_m, nub_m, xrm, yrm, dnm, gok_m, mok_m, tok_m = _evaluate_plasma_step_generator(
                    gm, sm, mass_kg, rg, spin, xi_bar, eta_bar, e_obs_energy_0, pla_cfg
                )
                max_nu_p = max(max_nu_p, nup_m)
                max_nu_b = max(max_nu_b, nub_m)
                max_x_ratio = max(max_x_ratio, xrm)
                max_y_ratio = max(max_y_ratio, yrm)
                max_delta_n = max(max_delta_n, dnm)
                if not gok_m:
                    geo_refraction_ok = False
                if not mok_m:
                    heuristic_margin_ok = False
                if not tok_m:
                    thermal_hf_ok = False
                if rv_m == 0.0 and rqmag_m == 0.0:
                    continue
                ds_m = dsdg_m * h_sub
                m_step = rodrigues_stokes_mueller_matrix(rv_m, rqs_m, rus_m, ds_m)
                # Right-multiply so m_cum equals Dyson time-ordered forward operator 0 <- gamma
                m_cum = m_cum @ m_step
                tau_v_accum += rv_m * ds_m
                tau_q_accum += rqmag_m * ds_m

    for _ in range(max_loops):
        try:
            sol = solve_ivp(
                fun=ode_system,
                t_span=(g_cur, max_gamma),
                y0=y,
                method="DOP853",
                events=[ev_escape, ev_horizon, ev_equator],
                dense_output=True,
                rtol=rtol,
                atol=atol,
            )
        except Exception:
            final_status = ImagePixelStatus.SOLVER_ERROR
            break

        total_steps += len(sol.t)
        if len(sol.t) > 0:
            _record_transport_diagnostics(float(sol.t[-1]), sol.y[:, -1])

        if len(sol.t_events[2]) > 0 and sol.sol is not None:
            t_ev = float(sol.t_events[2][0])
            if t_ev <= (g_cur + 1e-4):
                g_next = t_ev + 1e-3
                _march_plasma_over_segment(sol, g_cur, g_next)
                g_cur = g_next
                y = list(sol.sol(g_cur))
                continue

            _march_plasma_over_segment(sol, g_cur, t_ev)
            y_cross = sol.sol(t_ev)
            r_cross = float(y_cross[0])
            th_cross = float(y_cross[2])
            vth_cross = float(y_cross[3])

            total_eq_crossings += 1
            order_n = total_eq_crossings - 1
            is_transverse = abs(vth_cross) > 1e-7

            if is_transverse and (r_in <= r_cross <= r_out):
                k_aff, _ = _record_transport_diagnostics(t_ev, y_cross)
                emission_max_ortho_err = max(emission_max_ortho_err, max_ortho_err)
                emission_max_norm_err = max(emission_max_norm_err, max_norm_err)
                g_val, _, _ = calculate_relativistic_frequency_shift(
                    radius_rg=r_cross,
                    xi_bar=xi_bar,
                    a_star=spin,
                    orientation=disk.orientation,
                    observer_distance_rg=camera.distance_rg,
                    observer_inclination_rad=camera.inclination_rad,
                    is_distant_observer=camera.is_distant_observer,
                )
                f_emit_flux = calculate_disk_flux_emitted(
                    radius_rg=r_cross,
                    r_in_rg=r_in,
                    r_out_rg=r_out,
                    a_star=spin,
                    model=disk.emission_model,
                    power_law_index=disk.power_law_index,
                    base_flux=disk.base_flux,
                    orientation=disk.orientation,
                )
                i_emit_rad = calculate_lambertian_bolometric_radiance(f_emit_flux)
                i_cross_unweighted = (g_val ** 4) * i_emit_rad

                if disk.opacity_mode == DiskOpacityMode.OPAQUE:
                    w = 1.0 if valid_crossing_count == 0 else 0.0
                elif disk.opacity_mode == DiskOpacityMode.OPTICALLY_THIN:
                    w = 1.0
                else:
                    tau = max(0.0, disk.optical_depth)
                    w = math.exp(-valid_crossing_count * tau)

                i_obs_k = w * i_cross_unweighted

                f_vec, is_deg = compute_local_emitted_polarization_vector(
                    radius_rg=r_cross,
                    theta_rad=th_cross,
                    a_star=spin,
                    orientation=disk.orientation,
                    k_affine=k_aff,
                    emission_pol=pol_cfg,
                )

                if f_vec is None or is_deg or pol_cfg.polarization_fraction <= 0.0 or i_obs_k <= 0.0:
                    qv_k, uv_k = 0.0, 0.0
                    qp_k, up_k, vp_k = 0.0, 0.0, 0.0
                else:
                    g_cross, _, _, _ = kerr_metric_and_derivatives(r_cross, th_cross, spin)
                    ea_cross = np.asarray(y_cross[6:10], dtype=np.float64)
                    eb_cross = np.asarray(y_cross[10:14], dtype=np.float64)
                    fa_raw = float(f_vec @ g_cross @ ea_cross)
                    fb_raw = float(f_vec @ g_cross @ eb_cross)
                    norm_2d = math.hypot(fa_raw, fb_raw)
                    if norm_2d > 1e-12:
                        fa_s = fa_raw / norm_2d
                        fb_s = fb_raw / norm_2d
                    else:
                        fa_s, fb_s = 0.0, 0.0

                    p_lin_emit = pol_cfg.polarization_fraction
                    qv_k = p_lin_emit * i_obs_k * ((fa_s * fa_s) - (fb_s * fb_s))
                    uv_k = p_lin_emit * i_obs_k * (2.0 * fa_s * fb_s)

                    quv_obs = m_cum @ np.array([qv_k, uv_k, 0.0], dtype=np.float64)
                    qp_k, up_k, vp_k = float(quv_obs[0]), float(quv_obs[1]), float(quv_obs[2])

                if valid_crossing_count == 0:
                    primary_order = order_n
                    primary_radius = r_cross
                    primary_g = g_val
                    em_tau_v = tau_v_accum
                    em_tau_q = tau_q_accum

                valid_crossing_count += 1
                sum_i += i_obs_k
                sum_qv += qv_k
                sum_uv += uv_k
                sum_qp += qp_k
                sum_up += up_k
                sum_vp += vp_k

                if disk.opacity_mode == DiskOpacityMode.OPAQUE:
                    final_status = (
                        ImagePixelStatus.DISK_PRIMARY if order_n == 0
                        else ImagePixelStatus.DISK_SECONDARY if order_n == 1
                        else ImagePixelStatus.DISK_TERTIARY if order_n == 2
                        else ImagePixelStatus.DISK_HIGHER_ORDER
                    )
                    break

            g_cur = t_ev + 1e-4
            y = list(sol.sol(g_cur))
            continue

        elif len(sol.t_events[1]) > 0 or sol.y[0][-1] <= (x_stop + 1e-4):
            final_status = ImagePixelStatus.SHADOW
            break
        elif len(sol.t_events[0]) > 0 or (sol.y[0][-1] >= (x0 - 0.1) and sol.y[1][-1] > 0.0):
            final_status = ImagePixelStatus.ESCAPED
            break
        else:
            final_status = ImagePixelStatus.SHADOW if sol.y[0][-1] < (x_plus + 1.0) else ImagePixelStatus.ESCAPED
            break

    if valid_crossing_count > 0:
        if final_status in (ImagePixelStatus.UNRESOLVED, ImagePixelStatus.ESCAPED, ImagePixelStatus.SHADOW):
            ord0 = primary_order if primary_order is not None else 0
            final_status = (
                ImagePixelStatus.DISK_PRIMARY if ord0 == 0
                else ImagePixelStatus.DISK_SECONDARY if ord0 == 1
                else ImagePixelStatus.DISK_TERTIARY if ord0 == 2
                else ImagePixelStatus.DISK_HIGHER_ORDER
            )

        disk_transport_valid = (
            final_status != ImagePixelStatus.SOLVER_ERROR
            and emission_max_ortho_err <= MAX_TRANSPORT_ORTHOGONALITY_TOLERANCE
            and emission_max_norm_err <= MAX_TRANSPORT_NORM_TOLERANCE
        )
        if disk_transport_valid:
            p_vac, evpa_vac_rad = compute_polarization_fraction_and_evpa(sum_i, sum_qv, sum_uv)
            p_pla, p_circ, p_tot, evpa_pla_rad = compute_full_stokes_metrics(sum_i, sum_qp, sum_up, sum_vp)
            evpa_vac_deg = math.degrees(evpa_vac_rad) if evpa_vac_rad is not None else None
            evpa_pla_deg = math.degrees(evpa_pla_rad) if evpa_pla_rad is not None else None
            d_evpa_rad = wrapped_evpa_difference_rad(sum_qv, sum_uv, sum_qp, sum_up)
            d_evpa_deg = math.degrees(d_evpa_rad) if d_evpa_rad is not None else None
        else:
            sum_qv = sum_uv = sum_qp = sum_up = sum_vp = 0.0
            p_vac = p_pla = p_circ = p_tot = 0.0
            evpa_vac_deg = evpa_pla_deg = d_evpa_deg = None

        return MagnetizedPlasmaRayResult(
            screen_alpha_rg=alpha_rg,
            screen_beta_rg=beta_rg,
            status=final_status,
            disk_radius_rg=primary_radius,
            frequency_shift_g=primary_g,
            dominant_order=primary_order,
            crossing_count=total_eq_crossings,
            stokes_i=sum_i,
            stokes_q_vacuum=sum_qv,
            stokes_u_vacuum=sum_uv,
            stokes_q_plasma=sum_qp,
            stokes_u_plasma=sum_up,
            stokes_v_plasma=sum_vp,
            polarization_fraction_vacuum=p_vac,
            polarization_fraction_plasma=p_pla,
            circular_polarization_fraction=p_circ,
            total_polarization_fraction=p_tot,
            evpa_vacuum_deg=evpa_vac_deg,
            evpa_plasma_deg=evpa_pla_deg,
            faraday_rotation_delta_evpa_deg=d_evpa_deg,
            faraday_rotation_depth_rad=em_tau_v,
            faraday_conversion_depth_rad=em_tau_q,
            max_orthogonality_error=max_ortho_err,
            max_norm_error=max_norm_err,
            walker_penrose_residual=last_wp_err,
            transport_valid=disk_transport_valid,
            geodesic_refraction_negligible=geo_refraction_ok,
            heuristic_frequency_margin_ok=heuristic_margin_ok,
            heuristic_thermal_hf_screening_ok=thermal_hf_ok,
            max_x_plasma_ratio=max_x_ratio,
            max_y_cyclotron_ratio=max_y_ratio,
            max_refractive_index_error=max_delta_n,
            max_plasma_freq_hz=max_nu_p,
            max_cyclotron_freq_hz=max_nu_b,
            steps=total_steps,
        )

    ray_transport_valid = (
        final_status != ImagePixelStatus.SOLVER_ERROR
        and max_ortho_err <= MAX_TRANSPORT_ORTHOGONALITY_TOLERANCE
        and max_norm_err <= MAX_TRANSPORT_NORM_TOLERANCE
    )
    return MagnetizedPlasmaRayResult(
        screen_alpha_rg=alpha_rg,
        screen_beta_rg=beta_rg,
        status=final_status,
        disk_radius_rg=None,
        frequency_shift_g=None,
        dominant_order=None,
        crossing_count=total_eq_crossings,
        stokes_i=0.0,
        stokes_q_vacuum=0.0,
        stokes_u_vacuum=0.0,
        stokes_q_plasma=0.0,
        stokes_u_plasma=0.0,
        stokes_v_plasma=0.0,
        polarization_fraction_vacuum=0.0,
        polarization_fraction_plasma=0.0,
        circular_polarization_fraction=0.0,
        total_polarization_fraction=0.0,
        evpa_vacuum_deg=None,
        evpa_plasma_deg=None,
        faraday_rotation_delta_evpa_deg=None,
        faraday_rotation_depth_rad=0.0,
        faraday_conversion_depth_rad=0.0,
        max_orthogonality_error=max_ortho_err,
        max_norm_error=max_norm_err,
        walker_penrose_residual=last_wp_err,
        transport_valid=ray_transport_valid,
        geodesic_refraction_negligible=geo_refraction_ok,
        heuristic_frequency_margin_ok=heuristic_margin_ok,
        heuristic_thermal_hf_screening_ok=thermal_hf_ok,
        max_x_plasma_ratio=max_x_ratio,
        max_y_cyclotron_ratio=max_y_ratio,
        max_refractive_index_error=max_delta_n,
        max_plasma_freq_hz=max_nu_p,
        max_cyclotron_freq_hz=max_nu_b,
        steps=total_steps,
    )


def _synthesize_plasma_pngs(
    nx: int,
    ny: int,
    i_mat: list[list[float]],
    p_pla_mat: list[list[float]],
    v_over_i_mat: list[list[float]],
    d_evpa_mat: list[list[float | None]],
    status_mat: list[list[str]],
) -> tuple[str | None, str | None, str | None, str | None]:
    max_i = max(1e-30, max(max(row) for row in i_mat))
    max_vc = max(1e-4, max(max(abs(v) for v in row) for row in v_over_i_mat))
    rgba_i = bytearray(nx * ny * 4)
    rgba_p = bytearray(nx * ny * 4)
    rgba_fr = bytearray(nx * ny * 4)
    rgba_v = bytearray(nx * ny * 4)
    idx = 0
    for r in range(ny):
        for c in range(nx):
            st = status_mat[r][c]
            iv = i_mat[r][c]
            pv = p_pla_mat[r][c]
            vo = v_over_i_mat[r][c]
            dchi = d_evpa_mat[r][c]
            if st == ImagePixelStatus.SHADOW.value:
                ri = gi = bi = 0
                rp = gp = bp = 0
                rf = gf = bf = 0
                rv = gv = bv = 0
            elif iv <= 0.0:
                ri, gi, bi = 6, 9, 18
                rp, gp, bp = 6, 9, 18
                rf, gf, bf = 6, 9, 18
                rv, gv, bv = 6, 9, 18
            else:
                t = math.pow(min(1.0, iv / max_i), 0.42)
                ri = int(min(255, 255 * math.pow(t, 0.55)))
                gi = int(min(255, 210 * math.pow(t, 1.15)))
                bi = int(min(255, 165 * math.pow(t, 2.2)))

                pt = min(1.0, max(0.0, pv))
                rp = int(20 + 225 * (pt ** 1.4))
                gp = int(40 + 210 * pt)
                bp = int(110 + 145 * (1.0 - 0.35 * pt))

                # Faraday delta EVPA diverging cyan (-) -> dark neutral (0) -> orange (+)
                s_fr = 0.0 if dchi is None else max(-1.0, min(1.0, dchi / 90.0))
                m_fr = math.pow(abs(s_fr), 0.65)
                if s_fr >= 0.0:
                    rf = int(16 + 239 * m_fr)
                    gf = int(22 + 125 * m_fr)
                    bf = int(38 + 18 * m_fr)
                else:
                    rf = int(16 + 25 * m_fr)
                    gf = int(22 + 195 * m_fr)
                    bf = int(38 + 217 * m_fr)

                # Stokes V/I circular conversion diverging magenta (+) vs teal (-)
                s_v = max(-1.0, min(1.0, vo / max_vc))
                m_v = math.pow(abs(s_v), 0.6)
                if s_v >= 0.0:
                    rv = int(18 + 230 * m_v)
                    gv = int(20 + 55 * m_v)
                    bv = int(38 + 195 * m_v)
                else:
                    rv = int(18 + 30 * m_v)
                    gv = int(20 + 215 * m_v)
                    bv = int(38 + 165 * m_v)

            rgba_i[idx : idx + 4] = bytes((ri, gi, bi, 255))
            rgba_p[idx : idx + 4] = bytes((rp, gp, bp, 255))
            rgba_fr[idx : idx + 4] = bytes((rf, gf, bf, 255))
            rgba_v[idx : idx + 4] = bytes((rv, gv, bv, 255))
            idx += 4

    return (
        _encode_rgba_png(nx, ny, rgba_i),
        _encode_rgba_png(nx, ny, rgba_p),
        _encode_rgba_png(nx, ny, rgba_fr),
        _encode_rgba_png(nx, ny, rgba_v),
    )


@dataclass(frozen=True)
class MagnetizedPlasmaImageResult:
    """Complete 2D vacuum vs magnetized-plasma Stokes (I, Q, U, V) imaging result."""

    mass_kg: float
    a_star: float
    inclination_deg: float
    distance_rg: float
    nx: int
    ny: int
    alphas: tuple[float, ...]
    betas: tuple[float, ...]
    stokes_i_matrix: list[list[float]]
    stokes_q_vacuum_matrix: list[list[float]]
    stokes_u_vacuum_matrix: list[list[float]]
    stokes_q_plasma_matrix: list[list[float]]
    stokes_u_plasma_matrix: list[list[float]]
    stokes_v_plasma_matrix: list[list[float]]
    polarization_fraction_vacuum_matrix: list[list[float]]
    polarization_fraction_plasma_matrix: list[list[float]]
    circular_polarization_fraction_matrix: list[list[float]]
    evpa_vacuum_deg_matrix: list[list[float | None]]
    evpa_plasma_deg_matrix: list[list[float | None]]
    faraday_rotation_delta_evpa_deg_matrix: list[list[float | None]]
    faraday_rotation_depth_matrix: list[list[float]]
    faraday_conversion_depth_matrix: list[list[float]]
    redshift_matrix: list[list[float | None]]
    disk_radius_matrix: list[list[float | None]]
    status_matrix: list[list[str]]
    integrated_stokes_i: float
    integrated_stokes_q_vacuum: float
    integrated_stokes_u_vacuum: float
    integrated_stokes_q_plasma: float
    integrated_stokes_u_plasma: float
    integrated_stokes_v_plasma: float
    net_polarization_fraction_vacuum: float
    net_polarization_fraction_plasma: float
    net_circular_polarization_fraction: float
    net_evpa_vacuum_deg: float | None
    net_evpa_plasma_deg: float | None
    shadow_pixel_fraction: float
    disk_pixel_fraction: float
    max_transport_orthogonality_error: float
    max_transport_norm_error: float
    invalid_disk_transport_count: int
    geodesic_refraction_negligible: bool
    heuristic_frequency_margin_ok: bool
    heuristic_thermal_hf_screening_ok: bool
    max_x_plasma_ratio: float
    max_y_cyclotron_ratio: float
    max_refractive_index_error: float
    max_plasma_freq_hz: float
    max_cyclotron_freq_hz: float
    render_time_seconds: float
    intensity_png_base64: str | None
    pol_fraction_png_base64: str | None
    faraday_rotation_png_base64: str | None
    stokes_v_png_base64: str | None
    emission_pol: PolarizationEmissionModel
    plasma: MagnetizedPlasmaModel


def render_magnetized_plasma_image(
    mass_kg: float = 4.15e6 * 1.98847e30,
    a_star: float = 0.9,
    camera: CameraModel | None = None,
    disk: AccretionDiskModel | None = None,
    emission_pol: PolarizationEmissionModel | None = None,
    plasma: MagnetizedPlasmaModel | None = None,
    nx: int = 24,
    ny: int = 24,
    plasma_substeps: int = DEFAULT_PLASMA_SUBSTEPS,
    generate_png: bool = True,
    progress_callback: Callable[[float], None] | None = None,
    cancel_token: Any | None = None,
    max_workers: int = 8,
    rtol: float = DEFAULT_POLARIZATION_RTOL,
    atol: float = DEFAULT_POLARIZATION_ATOL,
) -> MagnetizedPlasmaImageResult:
    """Synthesize a 2D vacuum vs magnetized-plasma (I, Q, U, V) image."""
    t0 = time.time()
    spin = validate_kerr_spin(a_star)
    cam = camera if camera is not None else CameraModel()
    validate_supported_observer_distance_rg(cam.distance_rg)
    dsk = disk if disk is not None else AccretionDiskModel()
    pol_cfg = emission_pol if emission_pol is not None else PolarizationEmissionModel()
    pla_cfg = plasma if plasma is not None else MagnetizedPlasmaModel()

    if nx < MIN_POLARIZED_RESOLUTION or ny < MIN_POLARIZED_RESOLUTION or nx > MAX_POLARIZED_RESOLUTION or ny > MAX_POLARIZED_RESOLUTION:
        raise ValueError(
            f"Polarized plasma image dimensions must lie in [{MIN_POLARIZED_RESOLUTION}, {MAX_POLARIZED_RESOLUTION}], got ({nx}, {ny})."
        )

    alphas = np.linspace(cam.alpha_min_rg, cam.alpha_max_rg, nx)
    betas = np.linspace(cam.beta_max_rg, cam.beta_min_rg, ny)
    all_rows: list[list[MagnetizedPlasmaRayResult]] = [[] for _ in range(ny)]

    def trace_row(row_idx: int) -> tuple[int, list[MagnetizedPlasmaRayResult]]:
        if cancel_token is not None and cancel_token.is_set():
            raise InterruptedError("Magnetized plasma rendering cancelled by user.")
        b_val = float(betas[row_idx])
        pix = [
            trace_magnetized_plasma_ray(
                alpha_rg=float(a_val),
                beta_rg=b_val,
                mass_kg=mass_kg,
                a_star=spin,
                camera=cam,
                disk=dsk,
                emission_pol=pol_cfg,
                plasma=pla_cfg,
                plasma_substeps=plasma_substeps,
                rtol=rtol,
                atol=atol,
            )
            for a_val in alphas
        ]
        return row_idx, pix

    worker_count = max(1, min(max_workers, ny))
    with ThreadPoolExecutor(max_workers=worker_count) as pool:
        futures = [pool.submit(trace_row, r) for r in range(ny)]
        done_rows = 0
        for fut in futures:
            if cancel_token is not None and cancel_token.is_set():
                raise InterruptedError("Magnetized plasma rendering cancelled by user.")
            r_idx, row_pix = fut.result()
            all_rows[r_idx] = row_pix
            done_rows += 1
            if progress_callback is not None:
                progress_callback(done_rows / ny)

    i_mat: list[list[float]] = []
    qv_mat: list[list[float]] = []
    uv_mat: list[list[float]] = []
    qp_mat: list[list[float]] = []
    up_mat: list[list[float]] = []
    vp_mat: list[list[float]] = []
    pv_mat: list[list[float]] = []
    pp_mat: list[list[float]] = []
    pc_mat: list[list[float]] = []
    chiv_mat: list[list[float | None]] = []
    chip_mat: list[list[float | None]] = []
    dchi_mat: list[list[float | None]] = []
    tv_mat: list[list[float]] = []
    tq_mat: list[list[float]] = []
    z_mat: list[list[float | None]] = []
    r_mat: list[list[float | None]] = []
    st_mat: list[list[str]] = []

    shadow_cnt = 0
    disk_cnt = 0
    invalid_disk_cnt = 0
    sum_i = sum_qv = sum_uv = sum_qp = sum_up = sum_vp = 0.0
    max_ortho = max_norm = 0.0
    all_geo_ok = True
    all_margin_ok = True
    all_therm_ok = True
    max_x_ratio = max_y_ratio = max_delta_n = 0.0
    max_nup = max_nub = 0.0

    for row in all_rows:
        ri, rqv, ruv, rqp, rup, rvp = [], [], [], [], [], []
        rpv, rpp, rpc = [], [], []
        rchiv, rchip, rdchi = [], [], []
        rtv, rtq, rz, rr, rst = [], [], [], [], []
        for p in row:
            ri.append(p.stokes_i)
            rqv.append(p.stokes_q_vacuum)
            ruv.append(p.stokes_u_vacuum)
            rqp.append(p.stokes_q_plasma)
            rup.append(p.stokes_u_plasma)
            rvp.append(p.stokes_v_plasma)
            rpv.append(p.polarization_fraction_vacuum)
            rpp.append(p.polarization_fraction_plasma)
            rpc.append(p.circular_polarization_fraction)
            rchiv.append(p.evpa_vacuum_deg)
            rchip.append(p.evpa_plasma_deg)
            rdchi.append(p.faraday_rotation_delta_evpa_deg)
            rtv.append(p.faraday_rotation_depth_rad)
            rtq.append(p.faraday_conversion_depth_rad)
            rz.append(p.frequency_shift_g)
            rr.append(p.disk_radius_rg)
            rst.append(p.status.value)

            sum_i += p.stokes_i
            sum_qv += p.stokes_q_vacuum
            sum_uv += p.stokes_u_vacuum
            sum_qp += p.stokes_q_plasma
            sum_up += p.stokes_u_plasma
            sum_vp += p.stokes_v_plasma

            if p.crossing_count > 0 and p.disk_radius_rg is not None:
                max_ortho = max(max_ortho, p.max_orthogonality_error)
                max_norm = max(max_norm, p.max_norm_error)
                if not p.transport_valid:
                    invalid_disk_cnt += 1
            if not p.geodesic_refraction_negligible:
                all_geo_ok = False
            if not p.heuristic_frequency_margin_ok:
                all_margin_ok = False
            if not p.heuristic_thermal_hf_screening_ok:
                all_therm_ok = False
            max_x_ratio = max(max_x_ratio, p.max_x_plasma_ratio)
            max_y_ratio = max(max_y_ratio, p.max_y_cyclotron_ratio)
            max_delta_n = max(max_delta_n, p.max_refractive_index_error)
            max_nup = max(max_nup, p.max_plasma_freq_hz)
            max_nub = max(max_nub, p.max_cyclotron_freq_hz)

            if p.status == ImagePixelStatus.SHADOW:
                shadow_cnt += 1
            elif p.status in (
                ImagePixelStatus.DISK_PRIMARY,
                ImagePixelStatus.DISK_SECONDARY,
                ImagePixelStatus.DISK_TERTIARY,
                ImagePixelStatus.DISK_HIGHER_ORDER,
            ):
                disk_cnt += 1

        i_mat.append(ri)
        qv_mat.append(rqv)
        uv_mat.append(ruv)
        qp_mat.append(rqp)
        up_mat.append(rup)
        vp_mat.append(rvp)
        pv_mat.append(rpv)
        pp_mat.append(rpp)
        pc_mat.append(rpc)
        chiv_mat.append(rchiv)
        chip_mat.append(rchip)
        dchi_mat.append(rdchi)
        tv_mat.append(rtv)
        tq_mat.append(rtq)
        z_mat.append(rz)
        r_mat.append(rr)
        st_mat.append(rst)

    net_pv, net_chiv_rad = compute_polarization_fraction_and_evpa(sum_i, sum_qv, sum_uv)
    net_pp, net_pc, _, net_chip_rad = compute_full_stokes_metrics(sum_i, sum_qp, sum_up, sum_vp)

    png_i = png_p = png_fr = png_v = None
    if generate_png:
        png_i, png_p, png_fr, png_v = _synthesize_plasma_pngs(nx, ny, i_mat, pp_mat, pc_mat, dchi_mat, st_mat)

    return MagnetizedPlasmaImageResult(
        mass_kg=mass_kg,
        a_star=spin,
        inclination_deg=math.degrees(cam.inclination_rad),
        distance_rg=cam.distance_rg,
        nx=nx,
        ny=ny,
        alphas=tuple(float(x) for x in alphas),
        betas=tuple(float(y) for y in betas),
        stokes_i_matrix=i_mat,
        stokes_q_vacuum_matrix=qv_mat,
        stokes_u_vacuum_matrix=uv_mat,
        stokes_q_plasma_matrix=qp_mat,
        stokes_u_plasma_matrix=up_mat,
        stokes_v_plasma_matrix=vp_mat,
        polarization_fraction_vacuum_matrix=pv_mat,
        polarization_fraction_plasma_matrix=pp_mat,
        circular_polarization_fraction_matrix=pc_mat,
        evpa_vacuum_deg_matrix=chiv_mat,
        evpa_plasma_deg_matrix=chip_mat,
        faraday_rotation_delta_evpa_deg_matrix=dchi_mat,
        faraday_rotation_depth_matrix=tv_mat,
        faraday_conversion_depth_matrix=tq_mat,
        redshift_matrix=z_mat,
        disk_radius_matrix=r_mat,
        status_matrix=st_mat,
        integrated_stokes_i=sum_i,
        integrated_stokes_q_vacuum=sum_qv,
        integrated_stokes_u_vacuum=sum_uv,
        integrated_stokes_q_plasma=sum_qp,
        integrated_stokes_u_plasma=sum_up,
        integrated_stokes_v_plasma=sum_vp,
        net_polarization_fraction_vacuum=net_pv,
        net_polarization_fraction_plasma=net_pp,
        net_circular_polarization_fraction=net_pc,
        net_evpa_vacuum_deg=math.degrees(net_chiv_rad) if net_chiv_rad is not None else None,
        net_evpa_plasma_deg=math.degrees(net_chip_rad) if net_chip_rad is not None else None,
        shadow_pixel_fraction=shadow_cnt / (nx * ny),
        disk_pixel_fraction=disk_cnt / (nx * ny),
        max_transport_orthogonality_error=max_ortho,
        max_transport_norm_error=max_norm,
        invalid_disk_transport_count=invalid_disk_cnt,
        geodesic_refraction_negligible=all_geo_ok,
        heuristic_frequency_margin_ok=all_margin_ok,
        heuristic_thermal_hf_screening_ok=all_therm_ok,
        max_x_plasma_ratio=max_x_ratio,
        max_y_cyclotron_ratio=max_y_ratio,
        max_refractive_index_error=max_delta_n,
        max_plasma_freq_hz=max_nup,
        max_cyclotron_freq_hz=max_nub,
        render_time_seconds=round(time.time() - t0, 4),
        intensity_png_base64=png_i,
        pol_fraction_png_base64=png_p,
        faraday_rotation_png_base64=png_fr,
        stokes_v_png_base64=png_v,
        emission_pol=pol_cfg,
        plasma=pla_cfg,
    )

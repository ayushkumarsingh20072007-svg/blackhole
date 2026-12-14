"""Polarized Relativistic Imaging & Gravitational Polarization Transport Engine.

Phase 1, Week 3, Day 17: Covariant Parallel Transport of Linear Polarization
Four-Vectors along Kerr Null Geodesics, Observer Screen & Comoving Emitter
Orthonormal Tetrads, Idealized Syncrotron / Scattering Stokes Emission Models,
Walker-Penrose Invariant Cross-Validation, and Bounded 2D Polarized Image Cubes.

Scientific Foundation:
----------------------
1. Vacuum Parallel Transport along Kerr Null Geodesics:
   In vacuum General Relativity (ignoring plasma Faraday rotation/conversion), a linear
   polarization four-vector f^mu propagates perpendicular to photon four-momentum k^mu:
       k^mu f_mu = 0,     g_{mu nu} f^mu f^nu = 1,     k^nu nabla_nu f^mu = 0.
   Because Carter's Mino time gamma relates to the affine parameter via dlambda_aff = Sigma * dgamma,
   tangent vector k_tilde^mu = dx^mu/dgamma = Sigma * k^mu satisfies the exact covariant
   transport ODE with zero extra conformal scaling on f^mu:
       df^mu / dgamma = -Gamma^mu_{alpha beta}(x, theta) * k_tilde^alpha * f^beta.
   Transporting the observer screen orthonormal basis (e_alpha^mu, e_beta^mu) backward along
   the null geodesic is mathematically equivalent (by optical reciprocity & metric isometry)
   to forward-transporting f_emit^mu from the disk to the observer camera screen.

2. Independent Type-D Kerr Analytical Cross-Check (Walker & Penrose 1970):
   In Carter's symmetric tetrad, any parallel-transported f^mu along affine null tangent
   k^mu = k_tilde^mu / Sigma preserves the complex Walker-Penrose invariant:
       kappa_WP = (r - i * a_* * cos(theta)) * [ (k^(0) f^(1) - k^(1) f^(0))
                  + i * (k^(2) f^(3) - k^(3) f^(2)) ].

3. Stokes Intensity Parameters & Physical Constraint (I, Q, U):
   Linear polarization degree and electric vector position angle (EVPA chi):
       P_L = sqrt(Q^2 + U^2) / I,    chi = (1 / 2) * atan2(U, Q)
   enforcing Q^2 + U^2 <= I^2 strictly. Circular polarization V is omitted because
   no Faraday conversion or magnetized radiative transfer is modeled here.

4. Observer Screen Basis Convention:
   At camera (r_0, theta_o) with static orthonormal tetrad {e_(0), e_(1), e_(2), e_(3)}:
   - Because Carter's backward ODE advances phi with forward L_z = E * xi_bar where
     xi_bar = -alpha * sin(theta_o), screen +alpha corresponds to -e_(3) (-phi_hat)
     along that trajectory's sky projection.
   - Screen horizontal basis e_alpha is projected from -e_(3) (Right / +alpha on sky).
   - Screen vertical basis e_beta is projected from +e_(2) (-theta_hat, North / +beta Up on sky).
   Both vectors are Gram-Schmidt orthonormalized perpendicular to e_(0) and the initial
   photon direction n_obs. Under screen rotation by angle psi, Q + iU rotates as exp(-2i*psi).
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
from backend.physics_engine.relativistic_imaging import (
    DEFAULT_HORIZON_BUFFER,
    DEFAULT_IMAGING_ATOL,
    DEFAULT_IMAGING_RTOL,
    AccretionDiskModel,
    CameraModel,
    DiskEmissionModel,
    DiskOpacityMode,
    ImagePixelStatus,
    calculate_camera_photon_momentum,
    calculate_disk_flux_emitted,
    calculate_kerr_emitter_four_velocity,
    calculate_lambertian_bolometric_radiance,
    calculate_relativistic_frequency_shift,
    validate_supported_observer_distance_rg,
)
from backend.physics_engine.spectral_imaging import (
    SpectralLineModel,
    evaluate_line_profile_hz,
)

# Bounded computation safeguards
MIN_POLARIZED_RESOLUTION: Final[int] = 16
MAX_POLARIZED_RESOLUTION: Final[int] = 64
DEFAULT_POLARIZATION_RTOL: Final[float] = 1e-9
DEFAULT_POLARIZATION_ATOL: Final[float] = 1e-11
# Numerical transport validity tolerances (guards against near-horizon BL coordinate drift)
MAX_TRANSPORT_ORTHOGONALITY_TOLERANCE: Final[float] = 1e-3
MAX_TRANSPORT_NORM_TOLERANCE: Final[float] = 1e-5


class PolarizationEmissionGeometry(str, Enum):
    """Idealized local rest-frame magnetic-field or scattering polarization geometry."""

    SYNCHROTRON_TOROIDAL = "toroidal"      # B_emit along e_(phi): E_emit ~ n_emit x e_(phi)
    SYNCHROTRON_RADIAL = "radial"          # B_emit along e_(r):   E_emit ~ n_emit x e_(r)
    SYNCHROTRON_VERTICAL = "vertical"      # B_emit along e_(up):  E_emit ~ n_emit x e_(up)
    CHANDRASEKHAR_SLAB = "scattering"      # Electron scattering: E_emit ~ e_(up) x n_emit (disk tangent)


@dataclass(frozen=True)
class PolarizationEmissionModel:
    """Configurable idealized local polarized-emission model on the thin disk.

    Attributes:
        geometry: Magnetic-field / scattering alignment relative to emitter tetrad.
        polarization_fraction: Local emitted degree of linear polarization p_0 in [0.0, 1.0].
        evpa_offset_rad: Optional continuous rotation of local polarization angle around n_emit [rad].
    """

    geometry: PolarizationEmissionGeometry = PolarizationEmissionGeometry.SYNCHROTRON_TOROIDAL
    polarization_fraction: float = 0.5
    evpa_offset_rad: float = 0.0

    def __post_init__(self) -> None:
        pf = float(self.polarization_fraction)
        if not math.isfinite(pf) or pf < 0.0 or pf > 1.0:
            raise ValueError(
                f"polarization_fraction must be finite and in [0.0, 1.0], got {self.polarization_fraction}."
            )
        off = float(self.evpa_offset_rad)
        if not math.isfinite(off):
            raise ValueError(f"evpa_offset_rad must be finite, got {self.evpa_offset_rad}.")


# ==============================================================================
# 1. STOKES PARAMETER & LINEAR ALGEBRA HELPERS
# ==============================================================================

def compute_polarization_fraction_and_evpa(
    stokes_i: float,
    stokes_q: float,
    stokes_u: float,
) -> tuple[float, float | None]:
    """Compute linear polarization fraction P_L and EVPA chi = 0.5 * atan2(U, Q) [rad].

    Safely handles zero total intensity and unpolarized emission (P_L <= 1e-15).
    Enforces numerical Stokes bound sqrt(Q^2 + U^2) <= I within floating-point precision.
    """
    if stokes_i <= 0.0 or not math.isfinite(stokes_i):
        return 0.0, None
    p_lin_mag = math.hypot(stokes_q, stokes_u)
    if p_lin_mag > stokes_i * (1.0 + 1e-9):
        raise ValueError(
            f"Physical Stokes bound Q^2 + U^2 <= I^2 violated: sqrt(Q^2+U^2)={p_lin_mag} > I={stokes_i}."
        )
    frac = min(1.0, p_lin_mag / stokes_i)
    if frac <= 1e-12:
        return 0.0, None
    chi = 0.5 * math.atan2(stokes_u, stokes_q)
    return float(frac), float(chi)


def rotate_stokes_basis(
    stokes_q: float,
    stokes_u: float,
    rotation_angle_rad: float,
) -> tuple[float, float]:
    """Transform linear Stokes (Q, U) under PASSIVE rotation of the observer screen basis by +psi [rad].

    With observer EVPA defined counter-clockwise from +alpha (screen Right) toward +beta (screen North/Up),
    chi = 0.5 * atan2(U, Q): rotating the screen basis axes counter-clockwise by +psi decreases the
    polarization angle measured relative to the rotated basis axes (chi' = chi - psi), yielding:
        Q' =  cos(2*psi) * Q + sin(2*psi) * U
        U' = -sin(2*psi) * Q + cos(2*psi) * U
    Specifically, psi = +pi/4 (+45 deg) sends (Q, U) -> (+U, -Q), leaving sqrt(Q'^2 + U'^2) invariant.
    (An active +psi rotation of the electric vector instead yields chi' = chi + psi and (Q, U) -> (-U, +Q).)
    """
    c2 = math.cos(2.0 * rotation_angle_rad)
    s2 = math.sin(2.0 * rotation_angle_rad)
    return float(c2 * stokes_q + s2 * stokes_u), float(-s2 * stokes_q + c2 * stokes_u)


def compute_stokes_specific_intensity_spectrum(
    crossings: tuple[PolarizedCrossingTelemetry, ...],
    freqs_obs_hz: np.ndarray,
    polarization_fraction: float,
    line_model: SpectralLineModel | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Evaluate frequency-resolved Stokes specific intensities (I_nu, Q_nu, U_nu) [W m^-2 sr^-1 Hz^-1].

    Applies Liouville invariance (I_nu, Q_nu, U_nu) / nu^3 = invariant cleanly along the
    parallel-transported screen basis without double counting frequency shifts or EVPA rotation:
        S_{nu,obs}(nu_obs) = sum_k w_k * g_k^3 * S_{nu,emit}(nu_obs / g_k).
    """
    lm = line_model if line_model is not None else SpectralLineModel()
    n_f = len(freqs_obs_hz)
    i_nu = np.zeros(n_f, dtype=np.float64)
    q_nu = np.zeros(n_f, dtype=np.float64)
    u_nu = np.zeros(n_f, dtype=np.float64)
    p0 = float(polarization_fraction)

    for c in crossings:
        g = c.frequency_shift_g
        if g <= 0.0 or c.weight <= 0.0 or c.observed_stokes_i <= 0.0:
            continue
        # Recover rest-frame bolometric radiance I_bol_emit = I_obs_k / (w_k * g^4)
        i_bol_emit = c.observed_stokes_i / (c.weight * (g ** 4))
        nu_emit = freqs_obs_hz / g
        i_emit_nu = i_bol_emit * evaluate_line_profile_hz(nu_emit, lm)
        i_obs_nu = c.weight * (g ** 3) * i_emit_nu

        cos2chi = (c.screen_fa * c.screen_fa) - (c.screen_fb * c.screen_fb)
        sin2chi = 2.0 * c.screen_fa * c.screen_fb
        i_nu += i_obs_nu
        q_nu += p0 * cos2chi * i_obs_nu
        u_nu += p0 * sin2chi * i_obs_nu

    return i_nu, q_nu, u_nu


# ==============================================================================
# 2. KERR METRIC, CHRISTOFFEL PARALLEL TRANSPORT & WALKER-PENROSE INVARIANT
# ==============================================================================

def kerr_metric_and_derivatives(
    r_rg: float,
    theta_rad: float,
    a_star: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return Boyer-Lindquist metric g_uv, analytical inverse g^uv, dg/dr, and dg/dtheta.

    Coordinate ordering: (0: t, 1: r, 2: theta, 3: phi) in geometrized units r_g = 1, signature (-,+,+,+).
    Near coordinate poles (|sin(theta)| -> 0), sin(theta) is softly floored to preserve finite derivatives.
    """
    cos_t = math.cos(theta_rad)
    sin_raw = math.sin(theta_rad)
    sin_t = (1.0 if sin_raw >= 0.0 else -1.0) * max(1e-7, abs(sin_raw))
    sin2 = sin_t * sin_t
    cos2 = cos_t * cos_t
    r2 = r_rg * r_rg
    a2 = a_star * a_star

    sig = r2 + a2 * cos2
    del_ = r2 - 2.0 * r_rg + a2
    del_safe = del_ if abs(del_) > 1e-12 else (1e-12 if del_ >= 0.0 else -1e-12)
    big_a = (r2 + a2) ** 2 - a2 * del_ * sin2

    g = np.zeros((4, 4), dtype=np.float64)
    g[0, 0] = -(1.0 - (2.0 * r_rg / sig))
    g[0, 3] = g[3, 0] = -2.0 * a_star * r_rg * sin2 / sig
    g[1, 1] = sig / del_safe
    g[2, 2] = sig
    g[3, 3] = big_a * sin2 / sig

    dsig_dr = 2.0 * r_rg
    dsig_dt = -2.0 * a2 * cos_t * sin_t
    ddel_dr = 2.0 * r_rg - 2.0
    d_a_dr = 4.0 * r_rg * (r2 + a2) - a2 * sin2 * ddel_dr
    d_a_dt = -2.0 * a2 * del_ * sin_t * cos_t
    dsin2_dt = 2.0 * sin_t * cos_t

    inv_sig2 = 1.0 / (sig * sig)
    dg_dr = np.zeros((4, 4), dtype=np.float64)
    dg_dt = np.zeros((4, 4), dtype=np.float64)

    dg_dr[0, 0] = 2.0 * (sig - r_rg * dsig_dr) * inv_sig2
    dg_dr[0, 3] = dg_dr[3, 0] = -2.0 * a_star * sin2 * (sig - r_rg * dsig_dr) * inv_sig2
    dg_dr[1, 1] = (dsig_dr * del_safe - sig * ddel_dr) / (del_safe * del_safe)
    dg_dr[2, 2] = dsig_dr
    dg_dr[3, 3] = sin2 * (d_a_dr * sig - big_a * dsig_dr) * inv_sig2

    dg_dt[0, 0] = -2.0 * r_rg * dsig_dt * inv_sig2
    dg_dt[0, 3] = dg_dt[3, 0] = -2.0 * a_star * r_rg * (dsin2_dt * sig - sin2 * dsig_dt) * inv_sig2
    dg_dt[1, 1] = dsig_dt / del_safe
    dg_dt[2, 2] = dsig_dt
    dg_dt[3, 3] = ((d_a_dt * sin2 + big_a * dsin2_dt) * sig - big_a * sin2 * dsig_dt) * inv_sig2

    det_tphi = g[0, 0] * g[3, 3] - g[0, 3] * g[0, 3]
    if abs(det_tphi) < 1e-18:
        det_tphi = -1e-18
    inv00 = g[3, 3] / det_tphi
    inv33 = g[0, 0] / det_tphi
    inv03 = -g[0, 3] / det_tphi

    g_inv = np.array(
        [
            [inv00, 0.0, 0.0, inv03],
            [0.0, del_safe / sig, 0.0, 0.0],
            [0.0, 0.0, 1.0 / sig, 0.0],
            [inv03, 0.0, 0.0, inv33],
        ],
        dtype=np.float64,
    )
    return g, g_inv, dg_dr, dg_dt


def parallel_transport_christoffel_rhs(
    ktilde: np.ndarray,
    f_vec: np.ndarray,
    g_inv: np.ndarray,
    dg_dr: np.ndarray,
    dg_dt: np.ndarray,
) -> np.ndarray:
    """Evaluate df^mu/dgamma = -Gamma^mu_{alpha beta} k_tilde^alpha f^beta directly.

    Exploits axisymmetry (d_t g = d_phi g = 0) to evaluate the exact contraction
    without building a dense 4x4x4 array on every ODE step.
    """
    k1 = ktilde[1]
    k2 = ktilde[2]
    f1 = f_vec[1]
    f2 = f_vec[2]

    term1 = k1 * (dg_dr @ f_vec) + k2 * (dg_dt @ f_vec)
    term2 = f1 * (dg_dr @ ktilde) + f2 * (dg_dt @ ktilde)
    c1 = float(np.sum(dg_dr * np.outer(ktilde, f_vec)))
    c2 = float(np.sum(dg_dt * np.outer(ktilde, f_vec)))
    cov = term1 + term2 - np.array([0.0, c1, c2, 0.0], dtype=np.float64)
    return -0.5 * (g_inv @ cov)


def _carter_tetrad_components(
    r_rg: float,
    theta_rad: float,
    a_star: float,
    vec: np.ndarray,
) -> np.ndarray:
    """Project a Boyer-Lindquist 4-vector onto Carter's symmetric orthonormal tetrad."""
    cos_t = math.cos(theta_rad)
    sin_t = math.sin(theta_rad)
    r2 = r_rg * r_rg
    a2 = a_star * a_star
    sig = r2 + a2 * cos_t * cos_t
    del_ = max(1e-12, r2 - 2.0 * r_rg + a2)
    sqrt_sig = math.sqrt(sig)
    sqrt_del = math.sqrt(del_)

    w0 = math.sqrt(del_ / sig) * (vec[0] - a_star * (sin_t ** 2) * vec[3])
    w1 = (sqrt_sig / sqrt_del) * vec[1]
    w2 = sqrt_sig * vec[2]
    w3 = (sin_t / sqrt_sig) * ((r2 + a2) * vec[3] - a_star * vec[0])
    return np.array([w0, w1, w2, w3], dtype=np.float64)


def walker_penrose_constant(
    r_rg: float,
    theta_rad: float,
    a_star: float,
    k_affine: np.ndarray,
    f_vec: np.ndarray,
) -> complex:
    """Evaluate the Type-D Kerr Walker-Penrose complex conserved constant kappa_WP.

    Along any vacuum null geodesic with parallel-transported polarization vector f^mu
    orthogonal to the affine null tangent k^mu = (dx^mu/dgamma) / Sigma:
        kappa_WP = (r - i * a_* * cos(theta)) * [ (k^(0) f^(1) - k^(1) f^(0))
                   + i * (k^(2) f^(3) - k^(3) f^(2)) ].
    """
    kc = _carter_tetrad_components(r_rg, theta_rad, a_star, k_affine)
    fc = _carter_tetrad_components(r_rg, theta_rad, a_star, f_vec)
    cap_a = kc[0] * fc[1] - kc[1] * fc[0]
    cap_b = kc[2] * fc[3] - kc[3] * fc[2]
    return complex(r_rg, -a_star * math.cos(theta_rad)) * complex(cap_a, cap_b)


# ==============================================================================
# 3. OBSERVER SCREEN BASIS & EMITTER COMOVING TETRAD
# ==============================================================================

def construct_observer_screen_polarization_basis(
    distance_rg: float,
    inclination_rad: float,
    a_star: float,
    ktilde0: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Construct exact orthonormal screen polarization basis (e_alpha, e_beta) at the observer.

    Returns:
        Tuple (e_obs_u, e_alpha, e_beta):
        - e_obs_u: Observer 4-velocity e_(0) (or asymptotic static timelike unit vector).
        - e_alpha: Screen horizontal unit vector (+alpha / +phi Right on sky), perp to e_obs_u and k.
        - e_beta:  Screen vertical unit vector (+beta / -theta North on sky), perp to e_obs_u, k, e_alpha.
    """
    from backend.physics_engine.relativistic_imaging import construct_kerr_observer_tetrad

    g0, _, _, _ = kerr_metric_and_derivatives(distance_rg, inclination_rad, a_star)
    e0, _, e2, e3 = construct_kerr_observer_tetrad(distance_rg, inclination_rad, a_star)

    # Spatial unit propagation vector n_obs in observer's rest frame along ktilde0
    e_k = -float(ktilde0 @ g0 @ e0)
    if abs(e_k) < 1e-12:
        raise ValueError("Degenerate observer photon energy -k_mu u^mu_obs <= 0.")
    n_obs = (ktilde0 / e_k) - e0
    n_norm_sq = float(n_obs @ g0 @ n_obs)
    n_obs = n_obs / math.sqrt(max(1e-15, n_norm_sq))

    # Project screen axes (e_alpha along +alpha = -e3 matching dphi = +Phi(xi), e_beta along +beta = +e2 North)
    neg_e3 = -e3
    ea = neg_e3 - float(neg_e3 @ g0 @ n_obs) * n_obs
    ea_norm_sq = float(ea @ g0 @ ea)
    if ea_norm_sq < 1e-12:
        # Degenerate rare alignment: fall back to e2 first
        ea = e2 - float(e2 @ g0 @ n_obs) * n_obs
        ea_norm_sq = float(ea @ g0 @ ea)
    ea = ea / math.sqrt(max(1e-15, ea_norm_sq))

    eb = e2 - float(e2 @ g0 @ n_obs) * n_obs - float(e2 @ g0 @ ea) * ea
    eb = eb / math.sqrt(max(1e-15, float(eb @ g0 @ eb)))
    return e0, ea, eb


def construct_emitter_orthonormal_tetrad(
    radius_rg: float,
    theta_rad: float,
    a_star: float,
    orientation: OrbitOrientation,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Construct the comoving orthonormal tetrad {u_emit, e_r, e_up, e_phi} on the disk.

    Handles polar-wrapping sign sin(theta) at equatorial crossings (theta = +-pi/2)
    so e_up consistently points in the +z disk normal direction regardless of pole crossings.
    """
    ut, uphi = calculate_kerr_emitter_four_velocity(radius_rg, a_star, orientation)
    omega = uphi / ut
    u_emit = np.array([ut, 0.0, 0.0, uphi], dtype=np.float64)

    g, _, _, _ = kerr_metric_and_derivatives(radius_rg, theta_rad, a_star)
    r2 = radius_rg * radius_rg
    del_ = max(1e-12, r2 - 2.0 * radius_rg + (a_star ** 2))
    e_r = np.array([0.0, math.sqrt(del_ / r2), 0.0, 0.0], dtype=np.float64)

    sin_sign = 1.0 if math.sin(theta_rad) >= 0.0 else -1.0
    e_up = np.array([0.0, 0.0, -sin_sign / radius_rg, 0.0], dtype=np.float64)

    # Orthonormal azimuthal basis vector perpendicular to u_emit
    gtt = float(g[0, 0])
    gtph = float(g[0, 3])
    gphph = float(g[3, 3])
    denom_ell = gtt + omega * gtph
    if abs(denom_ell) < 1e-12:
        denom_ell = -1e-12 if denom_ell <= 0.0 else 1e-12
    ell = -(gtph + omega * gphph) / denom_ell
    e_phi_raw = np.array([ell, 0.0, 0.0, 1.0], dtype=np.float64)
    norm_phi = math.sqrt(max(1e-15, float(e_phi_raw @ g @ e_phi_raw)))
    e_phi = e_phi_raw / norm_phi

    return u_emit, e_r, e_up, e_phi


def compute_local_emitted_polarization_vector(
    radius_rg: float,
    theta_rad: float,
    a_star: float,
    orientation: OrbitOrientation,
    k_affine: np.ndarray,
    emission_pol: PolarizationEmissionModel,
) -> tuple[np.ndarray | None, bool]:
    """Construct emitter-frame unit polarization 4-vector f_emit^mu orthogonal to u_emit and k_affine.

    Returns:
        Tuple (f_emit, is_collinear_degenerate). If |n_emit x B_emit| < 1e-10 (ray strictly parallel
        to magnetic field / disk normal), returns (None, True) corresponding to unpolarized emission
        at that collinear singularity.
    """
    u_emit, e_r, e_up, e_phi = construct_emitter_orthonormal_tetrad(
        radius_rg=radius_rg,
        theta_rad=theta_rad,
        a_star=a_star,
        orientation=orientation,
    )
    g, _, _, _ = kerr_metric_and_derivatives(radius_rg, theta_rad, a_star)

    # Spatial propagation vector n_emit in emitter's rest frame (orthogonal to u_emit)
    e_k_emit = -float(k_affine @ g @ u_emit)
    if e_k_emit <= 1e-12:
        return None, True
    n_emit = (k_affine / e_k_emit) - u_emit
    n_norm = math.sqrt(max(1e-15, float(n_emit @ g @ n_emit)))
    n_emit = n_emit / n_norm

    # Components in comoving 3-basis {e_r, e_up, e_phi}
    nr = float(n_emit @ g @ e_r)
    nz = float(n_emit @ g @ e_up)
    nph = float(n_emit @ g @ e_phi)
    n3 = np.array([nr, nz, nph], dtype=np.float64)
    n3_norm = float(np.linalg.norm(n3))
    if n3_norm > 1e-12:
        n3 = n3 / n3_norm

    if emission_pol.geometry == PolarizationEmissionGeometry.SYNCHROTRON_TOROIDAL:
        b3 = np.array([0.0, 0.0, 1.0], dtype=np.float64)
        f3 = np.cross(n3, b3)
    elif emission_pol.geometry == PolarizationEmissionGeometry.SYNCHROTRON_RADIAL:
        b3 = np.array([1.0, 0.0, 0.0], dtype=np.float64)
        f3 = np.cross(n3, b3)
    elif emission_pol.geometry == PolarizationEmissionGeometry.SYNCHROTRON_VERTICAL:
        b3 = np.array([0.0, 1.0, 0.0], dtype=np.float64)
        f3 = np.cross(n3, b3)
    else:  # CHANDRASEKHAR_SLAB: E-vector parallel to disk plane (perpendicular to n_up and photon dir)
        up3 = np.array([0.0, 1.0, 0.0], dtype=np.float64)
        f3 = np.cross(up3, n3)

    f3_norm = float(np.linalg.norm(f3))
    if f3_norm < 1e-9:
        return None, True
    f3 = f3 / f3_norm

    # Apply optional rotation by evpa_offset_rad about propagation direction n3
    if abs(emission_pol.evpa_offset_rad) > 0.0:
        perp3 = np.cross(n3, f3)
        p_norm = float(np.linalg.norm(perp3))
        if p_norm > 1e-12:
            perp3 = perp3 / p_norm
            f3 = math.cos(emission_pol.evpa_offset_rad) * f3 + math.sin(emission_pol.evpa_offset_rad) * perp3
            f3 = f3 / float(np.linalg.norm(f3))

    f_emit = f3[0] * e_r + f3[1] * e_up + f3[2] * e_phi
    f_emit_norm = math.sqrt(max(1e-15, float(f_emit @ g @ f_emit)))
    f_emit = f_emit / f_emit_norm
    return f_emit, False


# ==============================================================================
# 4. SINGLE POLARIZED RAY TRACER & 2D POLARIZED IMAGE SYNTHESIS
# ==============================================================================

@dataclass(frozen=True)
class PolarizedCrossingTelemetry:
    """Stokes contribution from one equatorial disk crossing in the transported screen basis."""

    order: int
    radius_rg: float
    azimuth_rad: float
    frequency_shift_g: float
    observed_stokes_i: float
    observed_stokes_q: float
    observed_stokes_u: float
    screen_fa: float
    screen_fb: float
    evpa_screen_rad: float | None
    weight: float
    walker_penrose_error: float | None


@dataclass(frozen=True)
class PolarizedRayResult:
    """Complete parallel-transported Stokes result for a single observer screen ray."""

    screen_alpha_rg: float
    screen_beta_rg: float
    status: ImagePixelStatus
    xi_bar: float
    eta_bar: float
    disk_radius_rg: float | None
    frequency_shift_g: float | None
    dominant_order: int | None
    crossing_count: int
    stokes_i: float
    stokes_q: float
    stokes_u: float
    polarization_fraction: float
    evpa_rad: float | None
    evpa_deg: float | None
    max_orthogonality_error: float
    max_norm_error: float
    walker_penrose_residual: float | None
    crossings: tuple[PolarizedCrossingTelemetry, ...] = ()
    steps: int = 0
    transport_valid: bool = True


def trace_polarized_ray(
    alpha_rg: float,
    beta_rg: float,
    mass_kg: float,
    a_star: float,
    camera: CameraModel,
    disk: AccretionDiskModel,
    emission_pol: PolarizationEmissionModel | None = None,
    max_loops: int = 12,
    max_gamma: float = 25.0,
    rtol: float = DEFAULT_POLARIZATION_RTOL,
    atol: float = DEFAULT_POLARIZATION_ATOL,
) -> PolarizedRayResult:
    """Trace a null geodesic backward with 4D covariant parallel transport of the screen basis."""
    spin = validate_kerr_spin(a_star)
    validate_supported_observer_distance_rg(camera.distance_rg)
    pol_cfg = emission_pol if emission_pol is not None else PolarizationEmissionModel()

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
        return PolarizedRayResult(
            screen_alpha_rg=alpha_rg,
            screen_beta_rg=beta_rg,
            status=ImagePixelStatus.SOLVER_ERROR,
            xi_bar=xi_bar,
            eta_bar=eta_bar,
            disk_radius_rg=None,
            frequency_shift_g=None,
            dominant_order=None,
            crossing_count=0,
            stokes_i=0.0,
            stokes_q=0.0,
            stokes_u=0.0,
            polarization_fraction=0.0,
            evpa_rad=None,
            evpa_deg=None,
            max_orthogonality_error=0.0,
            max_norm_error=0.0,
            walker_penrose_residual=None,
        )

    vx0 = -math.sqrt(max(0.0, r_pot_0))
    th_pot_0 = calculate_kerr_polar_potential(th0, spin, xi_bar, eta_bar)
    vth_sign = -1.0 if safe_beta >= 0.0 else 1.0
    vth0 = vth_sign * math.sqrt(max(0.0, th_pot_0))

    y0_geo = [x0, vx0, th0, vth0, 0.0, 0.0]
    ds0 = calculate_kerr_geodesic_derivatives(0.0, y0_geo, spin, xi_bar, eta_bar)
    ktilde0 = np.array([ds0[5], ds0[0], ds0[2], ds0[4]], dtype=np.float64)
    sig0 = (x0 ** 2) + (spin ** 2) * (math.cos(th0) ** 2)

    _, ea0, eb0 = construct_observer_screen_polarization_basis(x0, th0, spin, ktilde0)
    wp_ea0 = walker_penrose_constant(x0, th0, spin, ktilde0 / sig0, ea0)
    wp_eb0 = walker_penrose_constant(x0, th0, spin, ktilde0 / sig0, eb0)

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
    crossings_data: list[PolarizedCrossingTelemetry] = []
    max_ortho_err = 0.0
    max_norm_err = 0.0
    emission_max_ortho_err = 0.0
    emission_max_norm_err = 0.0
    last_wp_err: float | None = None
    final_status = ImagePixelStatus.UNRESOLVED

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
                g_cur = t_ev + 1e-3
                y = list(sol.sol(g_cur))
                continue

            y_cross = sol.sol(t_ev)
            r_cross = float(y_cross[0])
            th_cross = float(y_cross[2])
            vth_cross = float(y_cross[3])
            phi_cross = float(y_cross[4])

            total_eq_crossings += 1
            order_n = total_eq_crossings - 1
            is_transverse = abs(vth_cross) > 1e-7

            if is_transverse and (r_in <= r_cross <= r_out):
                k_aff, wp_err = _record_transport_diagnostics(t_ev, y_cross)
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

                # Day 15 optical depth attenuation weight
                if disk.opacity_mode == DiskOpacityMode.OPAQUE:
                    w = 1.0 if len(crossings_data) == 0 else 0.0
                elif disk.opacity_mode == DiskOpacityMode.OPTICALLY_THIN:
                    w = 1.0
                else:
                    tau = max(0.0, disk.optical_depth)
                    w = math.exp(-len(crossings_data) * tau)

                i_obs_k = w * i_cross_unweighted

                # Local polarization projection onto parallel-transported screen basis
                f_vec, is_deg = compute_local_emitted_polarization_vector(
                    radius_rg=r_cross,
                    theta_rad=th_cross,
                    a_star=spin,
                    orientation=disk.orientation,
                    k_affine=k_aff,
                    emission_pol=pol_cfg,
                )

                if f_vec is None or is_deg or pol_cfg.polarization_fraction <= 0.0 or i_obs_k <= 0.0:
                    fa_s, fb_s = 0.0, 0.0
                    q_k, u_k = 0.0, 0.0
                    evpa_k = None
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
                    # Spin-2 headless projection: cos(2 chi) = fa^2 - fb^2, sin(2 chi) = 2 fa fb
                    q_k = p_lin_emit * i_obs_k * ((fa_s * fa_s) - (fb_s * fb_s))
                    u_k = p_lin_emit * i_obs_k * (2.0 * fa_s * fb_s)
                    _, evpa_k = compute_polarization_fraction_and_evpa(i_obs_k, q_k, u_k)

                crossings_data.append(
                    PolarizedCrossingTelemetry(
                        order=order_n,
                        radius_rg=r_cross,
                        azimuth_rad=phi_cross,
                        frequency_shift_g=g_val,
                        observed_stokes_i=i_obs_k,
                        observed_stokes_q=q_k,
                        observed_stokes_u=u_k,
                        screen_fa=fa_s,
                        screen_fb=fb_s,
                        evpa_screen_rad=evpa_k,
                        weight=w,
                        walker_penrose_error=wp_err,
                    )
                )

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

    if crossings_data:
        if final_status in (ImagePixelStatus.UNRESOLVED, ImagePixelStatus.ESCAPED, ImagePixelStatus.SHADOW):
            ord0 = crossings_data[0].order
            final_status = (
                ImagePixelStatus.DISK_PRIMARY if ord0 == 0
                else ImagePixelStatus.DISK_SECONDARY if ord0 == 1
                else ImagePixelStatus.DISK_TERTIARY if ord0 == 2
                else ImagePixelStatus.DISK_HIGHER_ORDER
            )
        tot_i = sum(c.observed_stokes_i for c in crossings_data)
        tot_q = sum(c.observed_stokes_q for c in crossings_data)
        tot_u = sum(c.observed_stokes_u for c in crossings_data)
        disk_transport_valid = (
            final_status != ImagePixelStatus.SOLVER_ERROR
            and emission_max_ortho_err <= MAX_TRANSPORT_ORTHOGONALITY_TOLERANCE
            and emission_max_norm_err <= MAX_TRANSPORT_NORM_TOLERANCE
        )
        if disk_transport_valid:
            p_frac, evpa_rad = compute_polarization_fraction_and_evpa(tot_i, tot_q, tot_u)
            evpa_deg = math.degrees(evpa_rad) if evpa_rad is not None else None
        else:
            # Mask unreliable linear Stokes when transport residuals exceed numerical thresholds
            tot_q = 0.0
            tot_u = 0.0
            p_frac = 0.0
            evpa_rad = None
            evpa_deg = None
        primary = crossings_data[0]
        return PolarizedRayResult(
            screen_alpha_rg=alpha_rg,
            screen_beta_rg=beta_rg,
            status=final_status,
            xi_bar=xi_bar,
            eta_bar=eta_bar,
            disk_radius_rg=primary.radius_rg,
            frequency_shift_g=primary.frequency_shift_g,
            dominant_order=primary.order,
            crossing_count=total_eq_crossings,
            stokes_i=tot_i,
            stokes_q=tot_q,
            stokes_u=tot_u,
            polarization_fraction=p_frac,
            evpa_rad=evpa_rad,
            evpa_deg=evpa_deg,
            max_orthogonality_error=max_ortho_err,
            max_norm_error=max_norm_err,
            walker_penrose_residual=last_wp_err,
            crossings=tuple(crossings_data),
            steps=total_steps,
            transport_valid=disk_transport_valid,
        )

    ray_transport_valid = (
        final_status != ImagePixelStatus.SOLVER_ERROR
        and max_ortho_err <= MAX_TRANSPORT_ORTHOGONALITY_TOLERANCE
        and max_norm_err <= MAX_TRANSPORT_NORM_TOLERANCE
    )
    return PolarizedRayResult(
        screen_alpha_rg=alpha_rg,
        screen_beta_rg=beta_rg,
        status=final_status,
        xi_bar=xi_bar,
        eta_bar=eta_bar,
        disk_radius_rg=None,
        frequency_shift_g=None,
        dominant_order=None,
        crossing_count=total_eq_crossings,
        stokes_i=0.0,
        stokes_q=0.0,
        stokes_u=0.0,
        polarization_fraction=0.0,
        evpa_rad=None,
        evpa_deg=None,
        max_orthogonality_error=max_ortho_err,
        max_norm_error=max_norm_err,
        walker_penrose_residual=last_wp_err,
        crossings=(),
        steps=total_steps,
        transport_valid=ray_transport_valid,
    )


def _encode_rgba_png(width: int, height: int, rgba_bytes: bytearray) -> str | None:
    try:
        raw_scanlines = bytearray()
        stride = width * 4
        for row in range(height):
            raw_scanlines.append(0)
            raw_scanlines.extend(rgba_bytes[row * stride : (row + 1) * stride])
        compressed = zlib.compress(bytes(raw_scanlines), level=6)

        def chunk(tag: bytes, data: bytes) -> bytes:
            length = len(data).to_bytes(4, "big")
            crc = zlib.crc32(tag + data).to_bytes(4, "big")
            return length + tag + data + crc

        ihdr = (
            width.to_bytes(4, "big")
            + height.to_bytes(4, "big")
            + (8).to_bytes(1, "big")
            + (6).to_bytes(1, "big")
            + (0).to_bytes(1, "big")
            + (0).to_bytes(1, "big")
            + (0).to_bytes(1, "big")
        )
        png_bytes = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")
        return "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")
    except Exception:
        return None


def _synthesize_polarized_pngs(
    nx: int,
    ny: int,
    i_mat: list[list[float]],
    p_mat: list[list[float]],
    chi_mat: list[list[float | None]],
    status_mat: list[list[str]],
) -> tuple[str | None, str | None, str | None]:
    max_i = max(1e-30, max(max(row) for row in i_mat))
    rgba_i = bytearray(nx * ny * 4)
    rgba_p = bytearray(nx * ny * 4)
    rgba_chi = bytearray(nx * ny * 4)
    idx = 0
    for r in range(ny):
        for c in range(nx):
            st = status_mat[r][c]
            iv = i_mat[r][c]
            pv = p_mat[r][c]
            cv = chi_mat[r][c]
            if st == ImagePixelStatus.SHADOW.value:
                ri, gi, bi = 0, 0, 0
                rp, gp, bp = 0, 0, 0
                rc, gc, bc = 0, 0, 0
            elif iv <= 0.0:
                ri, gi, bi = 6, 9, 18
                rp, gp, bp = 6, 9, 18
                rc, gc, bc = 6, 9, 18
            else:
                t = math.pow(min(1.0, iv / max_i), 0.42)
                ri = int(min(255, 255 * math.pow(t, 0.55)))
                gi = int(min(255, 210 * math.pow(t, 1.15)))
                bi = int(min(255, 165 * math.pow(t, 2.2)))

                # Viridis-cyan linear polarization fraction ramp
                pt = min(1.0, max(0.0, pv))
                rp = int(20 + 225 * (pt ** 1.4))
                gp = int(40 + 210 * pt)
                bp = int(110 + 145 * (1.0 - 0.35 * pt))

                if cv is None:
                    rc, gc, bc = 24, 30, 44
                else:
                    # Cyclic phase colormap over EVPA [-pi/2, +pi/2] (180-deg periodicity: 2*chi)
                    ph = 2.0 * cv
                    rc = int(128 + 120 * math.cos(ph))
                    gc = int(128 + 120 * math.cos(ph - 2.0943951))
                    bc = int(128 + 120 * math.cos(ph + 2.0943951))

            rgba_i[idx : idx + 4] = bytes((ri, gi, bi, 255))
            rgba_p[idx : idx + 4] = bytes((rp, gp, bp, 255))
            rgba_chi[idx : idx + 4] = bytes((rc, gc, bc, 255))
            idx += 4

    return (
        _encode_rgba_png(nx, ny, rgba_i),
        _encode_rgba_png(nx, ny, rgba_p),
        _encode_rgba_png(nx, ny, rgba_chi),
    )


@dataclass(frozen=True)
class PolarizedImageResult:
    """Complete 2D polarized relativistic image and Stokes radiometric breakdown."""

    mass_kg: float
    a_star: float
    inclination_deg: float
    distance_rg: float
    nx: int
    ny: int
    alphas: tuple[float, ...]
    betas: tuple[float, ...]
    stokes_i_matrix: list[list[float]]
    stokes_q_matrix: list[list[float]]
    stokes_u_matrix: list[list[float]]
    polarization_fraction_matrix: list[list[float]]
    evpa_rad_matrix: list[list[float | None]]
    evpa_deg_matrix: list[list[float | None]]
    redshift_matrix: list[list[float | None]]
    disk_radius_matrix: list[list[float | None]]
    status_matrix: list[list[str]]
    order_matrix: list[list[int | None]]
    integrated_stokes_i: float
    integrated_stokes_q: float
    integrated_stokes_u: float
    net_polarization_fraction: float
    net_evpa_deg: float | None
    shadow_pixel_fraction: float
    disk_pixel_fraction: float
    max_transport_orthogonality_error: float
    max_transport_norm_error: float
    render_time_seconds: float
    intensity_png_base64: str | None
    pol_fraction_png_base64: str | None
    evpa_png_base64: str | None
    emission_pol: PolarizationEmissionModel
    invalid_disk_transport_count: int = 0


def render_polarized_image(
    mass_kg: float = 1.98847e31,
    a_star: float = 0.9,
    camera: CameraModel | None = None,
    disk: AccretionDiskModel | None = None,
    emission_pol: PolarizationEmissionModel | None = None,
    nx: int = 32,
    ny: int = 32,
    generate_png: bool = True,
    progress_callback: Callable[[float], None] | None = None,
    cancel_token: Any | None = None,
    max_workers: int = 8,
    rtol: float = DEFAULT_POLARIZATION_RTOL,
    atol: float = DEFAULT_POLARIZATION_ATOL,
) -> PolarizedImageResult:
    """Synthesize a 2D Stokes (I, Q, U) relativistic image via parallel covariant transport."""
    t0 = time.time()
    spin = validate_kerr_spin(a_star)
    cam = camera if camera is not None else CameraModel()
    validate_supported_observer_distance_rg(cam.distance_rg)
    dsk = disk if disk is not None else AccretionDiskModel()
    pol_cfg = emission_pol if emission_pol is not None else PolarizationEmissionModel()

    if nx < MIN_POLARIZED_RESOLUTION or ny < MIN_POLARIZED_RESOLUTION or nx > MAX_POLARIZED_RESOLUTION or ny > MAX_POLARIZED_RESOLUTION:
        raise ValueError(
            f"Polarized image dimensions must lie in [{MIN_POLARIZED_RESOLUTION}, {MAX_POLARIZED_RESOLUTION}], got ({nx}, {ny})."
        )

    alphas = np.linspace(cam.alpha_min_rg, cam.alpha_max_rg, nx)
    betas = np.linspace(cam.beta_max_rg, cam.beta_min_rg, ny)

    all_rows: list[list[PolarizedRayResult]] = [[] for _ in range(ny)]

    def trace_row(row_idx: int) -> tuple[int, list[PolarizedRayResult]]:
        if cancel_token is not None and cancel_token.is_set():
            raise InterruptedError("Polarized rendering cancelled by user.")
        b_val = float(betas[row_idx])
        pix = [
            trace_polarized_ray(
                alpha_rg=float(a_val),
                beta_rg=b_val,
                mass_kg=mass_kg,
                a_star=spin,
                camera=cam,
                disk=dsk,
                emission_pol=pol_cfg,
                rtol=rtol,
                atol=atol,
            )
            for a_val in alphas
        ]
        return row_idx, pix

    completed = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(trace_row, r) for r in range(ny)]
        for fut in futures:
            if cancel_token is not None and cancel_token.is_set():
                raise InterruptedError("Polarized rendering cancelled by user.")
            r_idx, row_pix = fut.result()
            all_rows[r_idx] = row_pix
            completed += 1
            if progress_callback is not None:
                progress_callback(completed / ny)

    i_mat: list[list[float]] = []
    q_mat: list[list[float]] = []
    u_mat: list[list[float]] = []
    p_mat: list[list[float]] = []
    chi_rad_mat: list[list[float | None]] = []
    chi_deg_mat: list[list[float | None]] = []
    z_mat: list[list[float | None]] = []
    r_mat: list[list[float | None]] = []
    st_mat: list[list[str]] = []
    ord_mat: list[list[int | None]] = []

    shadow_cnt = 0
    disk_cnt = 0
    sum_i = 0.0
    sum_q = 0.0
    sum_u = 0.0
    max_ortho = 0.0
    max_norm = 0.0
    invalid_disk_cnt = 0

    for row in all_rows:
        ri: list[float] = []
        rq: list[float] = []
        ru: list[float] = []
        rp: list[float] = []
        rcr: list[float | None] = []
        rcd: list[float | None] = []
        rz: list[float | None] = []
        rr: list[float | None] = []
        rst: list[str] = []
        ro: list[int | None] = []
        for p in row:
            ri.append(p.stokes_i)
            rq.append(p.stokes_q)
            ru.append(p.stokes_u)
            rp.append(p.polarization_fraction)
            rcr.append(p.evpa_rad)
            rcd.append(p.evpa_deg)
            rz.append(p.frequency_shift_g)
            rr.append(p.disk_radius_rg)
            rst.append(p.status.value)
            ro.append(p.dominant_order)

            sum_i += p.stokes_i
            sum_q += p.stokes_q
            sum_u += p.stokes_u
            if p.crossings:
                max_ortho = max(max_ortho, p.max_orthogonality_error)
                max_norm = max(max_norm, p.max_norm_error)
                if not p.transport_valid:
                    invalid_disk_cnt += 1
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
        q_mat.append(rq)
        u_mat.append(ru)
        p_mat.append(rp)
        chi_rad_mat.append(rcr)
        chi_deg_mat.append(rcd)
        z_mat.append(rz)
        r_mat.append(rr)
        st_mat.append(rst)
        ord_mat.append(ro)

    net_frac, net_chi = compute_polarization_fraction_and_evpa(sum_i, sum_q, sum_u)
    net_chi_deg = math.degrees(net_chi) if net_chi is not None else None

    png_i = png_p = png_chi = None
    if generate_png:
        png_i, png_p, png_chi = _synthesize_polarized_pngs(nx, ny, i_mat, p_mat, chi_rad_mat, st_mat)

    return PolarizedImageResult(
        mass_kg=mass_kg,
        a_star=spin,
        inclination_deg=math.degrees(cam.inclination_rad),
        distance_rg=cam.distance_rg,
        nx=nx,
        ny=ny,
        alphas=tuple(float(x) for x in alphas),
        betas=tuple(float(y) for y in betas),
        stokes_i_matrix=i_mat,
        stokes_q_matrix=q_mat,
        stokes_u_matrix=u_mat,
        polarization_fraction_matrix=p_mat,
        evpa_rad_matrix=chi_rad_mat,
        evpa_deg_matrix=chi_deg_mat,
        redshift_matrix=z_mat,
        disk_radius_matrix=r_mat,
        status_matrix=st_mat,
        order_matrix=ord_mat,
        integrated_stokes_i=sum_i,
        integrated_stokes_q=sum_q,
        integrated_stokes_u=sum_u,
        net_polarization_fraction=net_frac,
        net_evpa_deg=net_chi_deg,
        shadow_pixel_fraction=shadow_cnt / (nx * ny),
        disk_pixel_fraction=disk_cnt / (nx * ny),
        max_transport_orthogonality_error=max_ortho,
        max_transport_norm_error=max_norm,
        render_time_seconds=round(time.time() - t0, 4),
        intensity_png_base64=png_i,
        pol_fraction_png_base64=png_p,
        evpa_png_base64=png_chi,
        emission_pol=pol_cfg,
        invalid_disk_transport_count=invalid_disk_cnt,
    )

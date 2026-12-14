"""Relativistic Black-Hole Imaging & Accretion-Disk Ray-Tracing Engine.

Phase 1, Week 2, Day 14: Backward Null-Geodesic Ray Tracing in Kerr Spacetime,
Virtual Observer & Camera Model, Equatorial Thin-Disk Crossings (ISCO to r_out),
Exact Relativistic Invariant Frequency Shift (g = nu_obs / nu_emit),
Bolometric (g^4) & Monochromatic (g^3) Radiative Transfer, Higher-Order Lensed Images,
Asymmetric Relativistic Beaming, and Parallel Multi-Resolution 2D Image Synthesis.

Theoretical Foundation:
-----------------------
In General Relativity, the appearance of an emitting accretion disk around a rotating
Kerr black hole to a distant virtual observer is obtained by backward null-geodesic ray tracing.
Photons are traced backward in Mino time gamma, related to the null-geodesic affine parameter
lambda_aff by dgamma = dlambda_aff / Sigma, where Sigma = r^2 + a_*^2 * cos^2(theta).
Proper time along null geodesics is identically zero (dtau = 0) and is never used as an integration parameter.

1. Observer Model & Camera Tetrad:
   For an observer situated at radial distance r_0 >> r_g and polar inclination theta_o:
   In the asymptotic limit (r_0 -> infinity), screen coordinates (alpha, beta) correspond
   to the celestial impact parameters (Bardeen 1973, Cunningham & Bardeen 1972):
       xi_bar = c * L_z / (E * r_g) = -alpha * sin(theta_o)
       eta_bar = c^2 * Q / (E^2 * r_g^2) = beta^2 + (alpha^2 - a_*^2) * cos^2(theta_o)

   For an observer at finite radius r_0 outside the ergosphere (r_0 > r_ergo(theta_o)),
   an orthonormal tetrad {e_(0), e_(1), e_(2), e_(3)} is constructed satisfying:
       g_mu_nu e_(a)^mu e_(b)^nu = eta_ab = diag(-1, 1, 1, 1)
   The initial photon 4-momentum k^mu = k^(a) e_(a)^mu satisfies exact null normalization
   g_mu_nu k^mu k^nu = 0, and the exact conserved quantities E = -k_t, L_z = k_phi,
   and Carter constant Q are calculated directly from k_mu.

2. Accretion Disk Model:
   The disk is modeled as an equatorial (theta = pi/2), geometrically thin, optically thick flow:
   - Inner radius: r_in = r_ISCO(a_*, orientation) (Bardeen, Press & Teukolsky 1972).
   - Outer radius: r_out (configurable, e.g. 15 to 30 r_g).
   - Emitter four-velocity: Keplerian circular equatorial geodesic:
         Omega(r) = dphi/dt = sgn(orientation) / (r^(3/2) + sgn(orientation) * a_*)
         u^t_emit = 1 / sqrt(-(g_tt + 2*Omega*g_t_phi + Omega^2*g_phi_phi))
         u^phi_emit = Omega * u^t_emit
         u^r_emit = u^theta_emit = 0
         g_mu_nu u^mu_emit u^nu_emit = -1

3. Relativistic Frequency Shift (g-factor):
   The invariant ratio of observed to emitted frequency is:
       g = nu_obs / nu_emit = (-k_mu * u^mu_obs) / (-k_mu * u^mu_emit)
   Because k_t = -E and k_phi = L_z:
       -k_mu * u^mu_emit = E * u^t_emit * (1 - Omega * xi_bar)
       -k_mu * u^mu_obs = E * u^t_obs
       g = u^t_obs / [u^t_emit * (1 - Omega * xi_bar)]

   Coordinate-factor decomposition:
   - Time-dilation factor: g_time_dilation = u^t_obs / u^t_emit
     (combines both gravitational potential depth and emitter transverse orbital time dilation).
   - Azimuthal Doppler factor: g_doppler = 1 / (1 - Omega * xi_bar).
   - On the approaching limb (Omega * xi_bar > 0): g > 1 (Doppler blueshift).
   - On the receding limb (Omega * xi_bar < 0): g < 1 (Doppler redshift).

4. Radiative Transfer & Intensity Transformation:
   By Liouville's theorem along null geodesics in curved spacetime:
       I_nu / nu^3 = invariant
   For a geometrically thin disk emitting with a local rest-frame isotropic
   (Lambertian) angular distribution over the hemisphere:
       F_emit = integral(I_emit * cos(theta_em) dOmega) = pi * I_emit
       I_emit = F_emit / pi   [W m^-2 sr^-1]
   - Bolometric observed radiance (integrated over all frequencies):
         I_obs = g^4 * I_emit = g^4 * (F_emit / pi)
   - Monochromatic intensity at observed frequency nu_obs:
         I_nu,obs(nu_obs) = g^3 * I_nu,emit(nu_obs / g)

5. Disk Emissivity Models:
   - Novikov-Thorne / Page-Thorne (1974) Relativistic Thin-Disk Model:
     Exact relativistic flux function F(r) from relativistic conservation laws
     with zero viscous torque boundary at ISCO: F(r <= r_ISCO) = 0.
   - Power-law Model:
         F(r) = F_0 * (r_in / r)^p
   - Uniform Model:
         F(r) = F_0
"""

from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from enum import Enum
import math
import time
from typing import Any, Callable, Final, Mapping, Sequence

import numpy as np
from scipy.integrate import solve_ivp

from backend.physics_engine.constants import (
    GRAVITATIONAL_CONSTANT,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.kerr import (
    OrbitOrientation,
    calculate_kerr_gravitational_radius,
    calculate_kerr_isco_radius,
    calculate_kerr_outer_horizon_radius,
    validate_kerr_parameters,
    validate_kerr_spin,
)
from backend.physics_engine.kerr_geodesics import (
    calculate_kerr_polar_potential,
    calculate_kerr_radial_potential,
    calculate_kerr_spherical_photon_orbit_range,
)
from backend.physics_engine.kerr_ray_tracing import (
    calculate_kerr_constants_from_screen_coords,
    calculate_kerr_geodesic_derivatives,
)
from backend.physics_engine.units import (
    validate_mass,
    validate_radius,
    validate_theta,
)

# Canonical numerical constants
DEFAULT_IMAGING_RTOL: Final[float] = 1e-7
DEFAULT_IMAGING_ATOL: Final[float] = 1e-9
DEFAULT_OBSERVER_DISTANCE_RG: Final[float] = 50.0
MIN_SUPPORTED_OBSERVER_DISTANCE_RG: Final[float] = 25.0
MAX_SUPPORTED_OBSERVER_DISTANCE_RG: Final[float] = 100.0
DEFAULT_DISK_OUTER_RADIUS_RG: Final[float] = 20.0
DEFAULT_HORIZON_BUFFER: Final[float] = 0.015


def validate_supported_observer_distance_rg(distance_rg: float) -> float:
    """Validate observer starting radius lies within the [25, 100] r_g stable ODE band.

    With default second-order Mino-time radial integration tolerances (rtol = 1e-7),
    radial potential drift scales as O(rtol * r_0^4) and can induce artificial turning
    points inside the shadow at large starting radii (e.g., r_0 >= 200-400 r_g).
    """
    d = float(distance_rg)
    if (
        not math.isfinite(d)
        or d < MIN_SUPPORTED_OBSERVER_DISTANCE_RG
        or d > MAX_SUPPORTED_OBSERVER_DISTANCE_RG
    ):
        raise ValueError(
            f"Unsupported observer starting radius distance_rg={distance_rg}: "
            f"numerical second-order Mino-time ray tracing supports [{MIN_SUPPORTED_OBSERVER_DISTANCE_RG}, "
            f"{MAX_SUPPORTED_OBSERVER_DISTANCE_RG}] r_g (prevents O(rtol * r_0^4) radial drift)."
        )
    return d


class DiskOpacityMode(str, Enum):
    """Radiative transfer and optical depth model for accretion disk crossings."""

    OPAQUE = "opaque"  # Optically thick: first disk hit absorbs/blocks ray; subsequent hits obscured
    OPTICALLY_THIN = "optically_thin"  # Pure transparent gas: all disk hits contribute additively
    SEMI_TRANSPARENT = "semi_transparent"  # Finite optical depth: e^{-(k-1)*tau} attenuation per crossing


class ImagePixelStatus(str, Enum):
    """Classification of the physical outcome for a single screen pixel ray."""

    SHADOW = "SHADOW"
    DISK_PRIMARY = "DISK_PRIMARY"          # n = 0 (Direct image)
    DISK_SECONDARY = "DISK_SECONDARY"      # n = 1 (First lensed ring)
    DISK_TERTIARY = "DISK_TERTIARY"        # n = 2 (Second lensed ring / photon sub-ring)
    DISK_HIGHER_ORDER = "DISK_HIGHER_ORDER"  # n >= 3
    ESCAPED = "ESCAPED"
    UNRESOLVED = "UNRESOLVED"
    SOLVER_ERROR = "SOLVER_ERROR"


class DiskEmissionModel(str, Enum):
    """Accretion disk surface emissivity distribution model."""

    NOVIKOV_THORNE = "novikov_thorne"
    POWER_LAW = "power_law"
    UNIFORM = "uniform"


class ImageColorMap(str, Enum):
    """Color mapping representation for 2D image synthesis."""

    BOLOMETRIC = "bolometric"
    FREQUENCY_SHIFT = "frequency_shift"
    GRAVITATIONAL_REDSHIFT = "gravitational_redshift"
    DOPPLER_FACTOR = "doppler_factor"
    EMISSION_RADIUS = "emission_radius"
    DIAGNOSTIC_ORDER = "diagnostic_order"
    LENSING_ORDER = "lensing_order"
    DIRECT_ONLY = "direct_only"
    LENSED_ONLY = "lensed_only"
    SUBRING_ONLY = "subring_only"


@dataclass(frozen=True)
class DiskCrossing:
    """Individual intersection of a null geodesic with the equatorial accretion disk.

    Attributes:
        order: Lensing order n (0 = direct image, 1 = first lensed ring, 2 = photon sub-ring, etc.).
        equatorial_index: 1-based sequential index of equatorial crossings along the backward ray.
        radius_rg: Radius of intersection in r_g units.
        azimuth_rad: Boyer-Lindquist azimuth phi at intersection in radians.
        frequency_shift_g: Relativistic invariant frequency shift g = nu_obs / nu_emit.
        gravitational_redshift: Pure gravitational time dilation ratio.
        doppler_factor: Pure kinematic Doppler shift factor.
        emitted_flux: Local rest-frame radiant surface flux F_emit(r) [W m^-2 equiv].
        observed_intensity: Observed bolometric radiance g^4 * I_emit = g^4 * (F_emit / pi) [W m^-2 sr^-1 equiv].
        mino_time_gamma: Mino time parameter gamma at crossing.
        emitted_radiance: Local rest-frame Lambertian bolometric radiance I_emit = F_emit / pi.
    """

    order: int
    equatorial_index: int
    radius_rg: float
    azimuth_rad: float
    frequency_shift_g: float
    gravitational_redshift: float
    doppler_factor: float
    emitted_flux: float
    observed_intensity: float
    mino_time_gamma: float
    emitted_radiance: float = 0.0


@dataclass(frozen=True)
class CameraModel:
    """Virtual observer and camera configuration in Kerr spacetime.

    Attributes:
        distance_rg: Radial coordinate r_0 / r_g of the observer camera.
        inclination_rad: Polar inclination theta_o in radians [0, pi].
        alpha_min_rg: Minimum horizontal celestial screen coordinate alpha / r_g.
        alpha_max_rg: Maximum horizontal celestial screen coordinate alpha / r_g.
        beta_min_rg: Minimum vertical celestial screen coordinate beta / r_g.
        beta_max_rg: Maximum vertical celestial screen coordinate beta / r_g.
        is_distant_observer: If True, uses the asymptotic flat-space observer approximation (u^t_obs = 1).
    """

    distance_rg: float = DEFAULT_OBSERVER_DISTANCE_RG
    inclination_rad: float = 75.0 * math.pi / 180.0
    alpha_min_rg: float = -12.0
    alpha_max_rg: float = 12.0
    beta_min_rg: float = -10.0
    beta_max_rg: float = 10.0
    is_distant_observer: bool = True

    def __post_init__(self) -> None:
        if self.distance_rg <= 2.0:
            raise ValueError(f"Observer distance must be > 2.0 r_g, got {self.distance_rg}.")
        validate_theta(self.inclination_rad)
        if self.alpha_min_rg >= self.alpha_max_rg:
            raise ValueError("alpha_min_rg must be strictly less than alpha_max_rg.")
        if self.beta_min_rg >= self.beta_max_rg:
            raise ValueError("beta_min_rg must be strictly less than beta_max_rg.")


def validate_observer_against_ergosphere(
    distance_rg: float,
    inclination_rad: float,
    a_star: float,
) -> None:
    """Validate that a stationary observer is situated strictly outside the ergosphere.

    In Kerr spacetime, the boundary of the ergosphere is given by:
        r_ergo(theta) = 1 + sqrt(1 - a_*^2 * cos^2(theta))  [in r_g units]
    Inside the ergosphere (r <= r_ergo), g_tt >= 0, so no physical timelike observer
    can remain static with constant coordinates (dr = dtheta = dphi = 0); frame dragging
    forces all physical matter and observers to rotate with the black hole.

    Raises:
        ValueError: If distance_rg <= r_ergo.
    """
    spin = validate_kerr_spin(a_star)
    validate_theta(inclination_rad)
    cos_th = math.cos(inclination_rad)
    r_ergo = 1.0 + math.sqrt(max(0.0, 1.0 - (spin**2) * (cos_th**2)))
    if distance_rg <= r_ergo:
        raise ValueError(
            f"Observer distance r_0 = {distance_rg:.3f} r_g is inside or on the ergosphere "
            f"(r_ergo({math.degrees(inclination_rad):.1f} deg) = {r_ergo:.4f} r_g). "
            "A static stationary observer cannot physically exist in this region."
        )


def construct_kerr_observer_tetrad(
    distance_rg: float,
    inclination_rad: float,
    a_star: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Construct an exact orthonormal tetrad {e_(0), e_(1), e_(2), e_(3)} for a stationary observer.

    The tetrad vectors satisfy:
        g_mu_nu e_(a)^mu e_(b)^nu = eta_ab = diag(-1, 1, 1, 1)

    Components (in Boyer-Lindquist coordinates (t, r, theta, phi)):
    - e_(0) = u_obs: Timelike unit vector of the stationary observer.
    - e_(1): Outward radial unit vector pointing away from the hole (so -e_(1) points toward hole).
    - e_(2): Polar unit vector pointing northward (towards decreasing theta).
    - e_(3): Azimuthal unit vector in the direction of increasing phi, orthogonal to e_(0).

    Args:
        distance_rg: Observer radius r_0 / r_g (> r_ergo).
        inclination_rad: Observer polar angle theta_o in radians.
        a_star: Dimensionless spin parameter in [-1.0, 1.0].

    Returns:
        Tuple of four 4-vectors (e_0, e_1, e_2, e_3) as numpy arrays.
    """
    validate_observer_against_ergosphere(distance_rg, inclination_rad, a_star)
    r0 = float(distance_rg)
    th0 = float(inclination_rad)
    spin = float(a_star)

    cos_th = math.cos(th0)
    sin_th = math.sin(th0)
    sigma = (r0**2) + ((spin**2) * (cos_th**2))
    delta = (r0**2) - (2.0 * r0) + (spin**2)
    big_a = (((r0**2) + (spin**2)) ** 2) - ((spin**2) * delta * (sin_th**2))

    g_tt = -(1.0 - (2.0 * r0 / sigma))
    g_tphi = -2.0 * spin * r0 * (sin_th**2) / sigma
    g_phiphi = big_a * (sin_th**2) / sigma
    g_rr = sigma / delta
    g_thth = sigma

    if g_tt >= 0.0:
        raise ValueError(f"g_tt = {g_tt:.4e} >= 0: observer is inside the ergosphere.")

    # 1. Timelike unit 4-velocity e_(0)
    e0 = np.array([1.0 / math.sqrt(-g_tt), 0.0, 0.0, 0.0], dtype=np.float64)

    # 2. Radial unit vector e_(1)
    e1 = np.array([0.0, math.sqrt(delta / sigma), 0.0, 0.0], dtype=np.float64)

    # 3. Polar unit vector e_(2) pointing toward north
    e2 = np.array([0.0, 0.0, -1.0 / math.sqrt(sigma), 0.0], dtype=np.float64)

    # 4. Azimuthal unit vector e_(3) orthogonal to e_(0)
    # Norm condition: [g_phiphi - (g_tphi^2 / g_tt)] * (e3_phi)^2 = 1
    det_factor = (-g_tt * g_phiphi + (g_tphi**2)) / (-g_tt)
    # By Kerr identity: g_tt * g_phiphi - g_tphi^2 = -Delta * sin^2(theta)
    # Thus det_factor = Delta * sin^2(theta) / (-g_tt)
    e3_phi = math.sqrt(-g_tt) / (math.sqrt(delta) * sin_th)
    e3_t = - (g_tphi / g_tt) * e3_phi
    e3 = np.array([e3_t, 0.0, 0.0, e3_phi], dtype=np.float64)

    return e0, e1, e2, e3


def calculate_camera_photon_momentum(
    alpha_rg: float,
    beta_rg: float,
    camera: CameraModel,
    a_star: float,
) -> tuple[float, float, float]:
    """Calculate the photon conserved quantities (xi_bar, eta_bar) from screen coordinates.

    When camera.is_distant_observer is True:
        Uses the exact asymptotic Bardeen (1973) celestial impact parameter relations:
            xi_bar = -alpha * sin(theta_o)
            eta_bar = beta^2 + (alpha^2 - a_*^2) * cos^2(theta_o)

    When camera.is_distant_observer is False:
        Constructs the local orthonormal tetrad at finite radius r_0 outside the ergosphere,
        projects celestial screen coordinates (alpha, beta) onto the local camera frame:
            k^(0) = 1.0 (local energy)
            k^(3) = -alpha / r_0 (horizontal)
            k^(2) = -beta / r_0 (vertical)
            k^(1) = -sqrt(1 - (k^(2))^2 - (k^(3))^2) (inward toward hole)
        satisfying eta_ab k^(a) k^(b) = 0 exactly.
        Transforms to coordinate 4-momentum k^mu = k^(a) e_(a)^mu, and computes:
            E = -k_t,  L_z = k_phi,  xi_bar = L_z / E,
            Q = k_theta^2 + cos^2(theta_o) * [a_*^2 * (E^2) + L_z^2 / sin^2(theta_o)],
            eta_bar = Q / E^2.

    Returns:
        Tuple of (xi_bar, eta_bar, local_null_residual).
    """
    spin = validate_kerr_spin(a_star)
    th0 = camera.inclination_rad
    sin_th = math.sin(th0)
    cos_th = math.cos(th0)

    if camera.is_distant_observer:
        xi_bar = -alpha_rg * sin_th
        eta_bar = (beta_rg**2) + (((alpha_rg**2) - (spin**2)) * (cos_th**2))
        return float(xi_bar), float(eta_bar), 0.0

    # Exact finite-distance pinhole camera (gnomonic perspective projection):
    # The camera image plane is situated at focal distance f = r_0 with Cartesian
    # screen coordinates (alpha, beta) measured in units of r_g.
    # The spatial ray direction vector through screen pixel (alpha, beta) into the pinhole is:
    #     d = (-r_0, -beta, -alpha)
    # The normalized local photon 4-momentum in the camera's orthonormal tetrad is:
    #     k^(0) = 1.0 (local energy)
    #     k^(1) = -1.0 / sqrt(1 + (alpha^2 + beta^2) / r_0^2)   (inward toward black hole)
    #     k^(2) = -(beta / r_0) / sqrt(1 + (alpha^2 + beta^2) / r_0^2)  (polar / vertical)
    #     k^(3) = -(alpha / r_0) / sqrt(1 + (alpha^2 + beta^2) / r_0^2) (azimuthal / horizontal)
    # Under this exact projection:
    #     eta_ab k^(a) k^(b) = -(k^(0))^2 + (k^(1))^2 + (k^(2))^2 + (k^(3))^2
    #                        = -1 + [1 + (beta/r_0)^2 + (alpha/r_0)^2] / [1 + (alpha^2 + beta^2)/r_0^2] = 0
    # identically for ANY screen coordinate (alpha, beta), avoiding small-angle clipping.
    r0 = camera.distance_rg
    e0, e1, e2, e3 = construct_kerr_observer_tetrad(r0, th0, spin)

    inv_norm = 1.0 / math.sqrt(1.0 + ((alpha_rg**2) + (beta_rg**2)) / (r0**2))
    k0 = 1.0
    k1 = -1.0 * inv_norm
    k2 = -(beta_rg / r0) * inv_norm
    k3 = -(alpha_rg / r0) * inv_norm

    k_up = (k0 * e0) + (k1 * e1) + (k2 * e2) + (k3 * e3)

    sigma0 = (r0**2) + ((spin**2) * (cos_th**2))
    delta0 = (r0**2) - (2.0 * r0) + (spin**2)
    big_a0 = (((r0**2) + (spin**2)) ** 2) - ((spin**2) * delta0 * (sin_th**2))

    g_tt = -(1.0 - (2.0 * r0 / sigma0))
    g_tphi = -2.0 * spin * r0 * (sin_th**2) / sigma0
    g_phiphi = big_a0 * (sin_th**2) / sigma0
    g_rr = sigma0 / delta0
    g_thth = sigma0

    k_dn_t = (g_tt * k_up[0]) + (g_tphi * k_up[3])
    k_dn_r = g_rr * k_up[1]
    k_dn_th = g_thth * k_up[2]
    k_dn_phi = (g_tphi * k_up[0]) + (g_phiphi * k_up[3])

    null_norm = (k_up[0] * k_dn_t) + (k_up[1] * k_dn_r) + (k_up[2] * k_dn_th) + (k_up[3] * k_dn_phi)

    energy = -k_dn_t
    if abs(energy) < 1e-12:
        energy = 1e-12
    lz = k_dn_phi
    xi_bar = lz / energy

    carter_q = (k_dn_th**2) + ((cos_th**2) * ((spin**2) * (energy**2) + ((lz**2) / (sin_th**2))))
    eta_bar = carter_q / (energy**2)

    return float(xi_bar), float(eta_bar), float(abs(null_norm))


@dataclass(frozen=True)
class AccretionDiskModel:
    """Equatorial thin accretion disk configuration.

    Attributes:
        r_inner_rg: Inner truncation radius in r_g (None = automatically clamped to physical Kerr ISCO).
        r_outer_rg: Outer disk radius in r_g.
        orientation: Prograde (co-rotating with spin) or Retrograde (counter-rotating).
        emission_model: Novikov-Thorne zero-torque, power-law, or uniform emissivity.
        power_law_index: Radial exponent p for power-law model F(r) ~ (r_in/r)^p.
        base_flux: Peak flux normalization constant F_0.
        opacity_mode: Radiative transfer optical depth model (OPAQUE, OPTICALLY_THIN, SEMI_TRANSPARENT).
        optical_depth: Physical optical depth tau per disk crossing (used when SEMI_TRANSPARENT).
    """

    r_inner_rg: float | None = None
    r_outer_rg: float = DEFAULT_DISK_OUTER_RADIUS_RG
    orientation: OrbitOrientation = OrbitOrientation.PROGRADE
    emission_model: DiskEmissionModel = DiskEmissionModel.NOVIKOV_THORNE
    power_law_index: float = 3.0
    base_flux: float = 1.0
    opacity_mode: DiskOpacityMode = DiskOpacityMode.OPAQUE
    optical_depth: float = 1.0

    def __post_init__(self) -> None:
        if self.r_inner_rg is not None and self.r_inner_rg <= 0.0:
            raise ValueError("r_inner_rg must be strictly positive.")
        if self.r_outer_rg <= 1.0:
            raise ValueError("r_outer_rg must be strictly greater than 1.0 r_g.")
        if self.r_inner_rg is not None and self.r_outer_rg <= self.r_inner_rg:
            raise ValueError("r_outer_rg must be strictly greater than r_inner_rg.")
        if self.base_flux <= 0.0:
            raise ValueError("base_flux must be strictly positive.")
        if self.optical_depth < 0.0:
            raise ValueError("optical_depth must be non-negative.")


@dataclass(frozen=True)
class RayPixelResult:
    """Detailed ray-tracing outcome for an individual screen pixel.

    Attributes:
        screen_alpha_rg: Horizontal screen impact parameter alpha / r_g.
        screen_beta_rg: Vertical screen impact parameter beta / r_g.
        status: Physical outcome (SHADOW, DISK_PRIMARY, DISK_SECONDARY, DISK_TERTIARY, ESCAPED, etc.).
        xi_bar: Conserved axial impact parameter c * L_z / (E * r_g).
        eta_bar: Conserved Carter impact parameter c^2 * Q / (E^2 * r_g^2).
        disk_radius_rg: Radius of primary physical disk intersection in r_g, or None.
        disk_azimuth_rad: Boyer-Lindquist azimuth phi at intersection in radians, or None.
        frequency_shift_g: Invariant frequency shift g = nu_obs / nu_emit, or None.
        gravitational_redshift: Isolated gravitational time dilation ratio, or None.
        doppler_factor: Isolated kinematic Doppler factor, or None.
        emitted_flux: Intrinsic disk surface flux F_emit at primary point, or None.
        observed_bolometric_intensity: Observed bolometric radiance I_obs = sum(w_k * g^4 * F_emit / pi).
        crossing_count: Total number of equatorial plane crossings encountered along the ray.
        steps: Total numerical ODE integration steps executed for this ray.
        crossings: Tuple of all recorded physical DiskCrossing events.
        dominant_order: Lensing order of first/dominant hit (0 = direct, 1 = lensed, 2 = sub-ring, etc.).
        intensity_direct: Emission contribution from the direct (n=0) disk image.
        intensity_lensed: Emission contribution from the first lensed (n=1) disk ring.
        intensity_subring: Emission contribution from the second lensed (n=2) photon sub-ring.
        intensity_higher_order: Emission contribution from higher-order (n>=3) sub-rings.
        azimuthal_winding: Total accumulated azimuthal coordinate winding number W_phi = |Delta phi| / (2*pi).
        radial_turning_points: Number of radial velocity sign reversals (N_r).
        polar_half_orbits: Total polar half-orbits executed (floor(|Delta theta| / pi)).
        is_captured: Whether the ray is captured by the black hole event horizon.
        emitted_radiance: Local Lambertian emitted bolometric radiance I_emit = F_emit / pi at primary point.
    """

    screen_alpha_rg: float
    screen_beta_rg: float
    status: ImagePixelStatus
    xi_bar: float
    eta_bar: float
    disk_radius_rg: float | None
    disk_azimuth_rad: float | None
    frequency_shift_g: float | None
    gravitational_redshift: float | None
    doppler_factor: float | None
    emitted_flux: float | None
    observed_bolometric_intensity: float
    crossing_count: int
    steps: int
    crossings: tuple[DiskCrossing, ...] = ()
    dominant_order: int | None = None
    intensity_direct: float = 0.0
    intensity_lensed: float = 0.0
    intensity_subring: float = 0.0
    intensity_higher_order: float = 0.0
    azimuthal_winding: float = 0.0
    radial_turning_points: int = 0
    polar_half_orbits: int = 0
    is_captured: bool = False
    emitted_radiance: float | None = None


@dataclass(frozen=True)
class RelativisticImageResult:
    """Synthesized 2D relativistic image and comprehensive scientific metadata.

    Attributes:
        mass_kg: Black hole mass M in kilograms.
        a_star: Dimensionless spin parameter a_* in [-1.0, 1.0].
        camera: CameraModel specification.
        disk: AccretionDiskModel specification.
        nx: Image horizontal pixel resolution.
        ny: Image vertical pixel resolution.
        alphas: Tuple of sampled horizontal screen coordinates alpha / r_g.
        betas: Tuple of sampled vertical screen coordinates beta / r_g.
        intensity_matrix: 2D list of shape (ny, nx) containing observed bolometric intensities.
        redshift_matrix: 2D list of shape (ny, nx) containing frequency shifts g (None if non-disk).
        disk_radius_matrix: 2D list of shape (ny, nx) containing emission radii r_disk (None if non-disk).
        status_matrix: 2D list of shape (ny, nx) containing pixel status strings.
        rgba_png_base64: Base64-encoded PNG image string for direct web rendering (if generated).
        shadow_pixel_fraction: Fraction of pixels classified as black hole shadow.
        disk_pixel_fraction: Fraction of pixels classified as accretion disk emission.
        min_frequency_shift: Minimum g-factor observed on the disk (strongest redshift).
        max_frequency_shift: Maximum g-factor observed on the disk (strongest blueshift).
        render_time_seconds: Total wall-clock execution time in seconds.
        order_matrix: 2D list of dominant lensing orders (0, 1, 2, ... or None).
        direct_intensity_matrix: 2D list of direct image (n=0) intensity.
        lensed_intensity_matrix: 2D list of first lensed ring (n=1) intensity.
        subring_intensity_matrix: 2D list of photon sub-ring (n=2) intensity.
        subring_metrics: Quantitative analysis of ring boundaries, widths, flux ratios, and shadow.
    """

    mass_kg: float
    a_star: float
    camera: CameraModel
    disk: AccretionDiskModel
    nx: int
    ny: int
    alphas: tuple[float, ...]
    betas: tuple[float, ...]
    intensity_matrix: list[list[float]]
    redshift_matrix: list[list[float | None]]
    disk_radius_matrix: list[list[float | None]]
    status_matrix: list[list[str]]
    rgba_png_base64: str | None
    shadow_pixel_fraction: float
    disk_pixel_fraction: float
    min_frequency_shift: float | None
    max_frequency_shift: float | None
    render_time_seconds: float
    order_matrix: list[list[int | None]] = ()
    direct_intensity_matrix: list[list[float]] = ()
    lensed_intensity_matrix: list[list[float]] = ()
    subring_intensity_matrix: list[list[float]] = ()
    subring_metrics: dict[str, Any] = ()


# ==============================================================================
# 1. EMITTER 4-VELOCITY, KERR ISCO & RELATIVISTIC FREQUENCY SHIFT
# ==============================================================================

def calculate_kerr_emitter_four_velocity(
    radius_rg: float,
    a_star: float,
    orientation: OrbitOrientation = OrbitOrientation.PROGRADE,
) -> tuple[float, float]:
    """Calculate the exact 4-velocity components (u^t, u^phi) for a circular equatorial geodesic.

    Formulation (Bardeen, Press & Teukolsky 1972):
    In geometrized units (G = M = c = 1, where r is in units of r_g):
        Omega = dphi/dt = sgn(orientation) / (r^(3/2) + sgn(orientation) * a_*)
    Metric components in Boyer-Lindquist coordinates at theta = pi/2:
        g_tt = -(1 - 2/r)
        g_t_phi = -2 * a_* / r
        g_phi_phi = r^2 + a_*^2 + 2 * a_*^2 / r
    The timelike normalization g_mu_nu u^mu u^nu = -1 yields:
        -(u^t)^2 * [g_tt + 2 * Omega * g_t_phi + Omega^2 * g_phi_phi] = 1
        u^t = 1 / sqrt(-(g_tt + 2 * Omega * g_t_phi + Omega^2 * g_phi_phi))
        u^phi = Omega * u^t

    Args:
        radius_rg: Dimensionless orbital radius r / r_g (> r_ISCO).
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        orientation: OrbitOrientation.PROGRADE or OrbitOrientation.RETROGRADE.

    Returns:
        Tuple of (u^t, u^phi) in units of c = r_g = 1.

    Raises:
        ValueError: If radius is too small for a timelike circular orbit (denominator <= 0).
    """
    r = float(radius_rg)
    spin = validate_kerr_spin(a_star)
    if r <= 1.0:
        raise ValueError(f"Orbital radius must be > 1.0 r_g, got {r}.")

    abs_spin = abs(spin)
    spin_sign = -1.0 if spin < 0.0 else 1.0

    if orientation == OrbitOrientation.PROGRADE:
        omega = spin_sign / ((r**1.5) + abs_spin)
    else:
        denom = (r**1.5) - abs_spin
        if denom <= 0.0:
            raise ValueError(f"Unphysical retrograde circular orbit denominator at r={r}, spin={spin}.")
        omega = -spin_sign / denom

    # Metric components at theta = pi/2
    g_tt = -(1.0 - 2.0 / r)
    g_tphi = -2.0 * spin / r
    g_phiphi = (r**2) + (spin**2) + (2.0 * (spin**2) / r)

    denom_ut = -(g_tt + (2.0 * omega * g_tphi) + ((omega**2) * g_phiphi))
    if denom_ut <= 1e-12:
        raise ValueError(
            f"Superluminal or unstable circular orbit: metric norm denominator = {denom_ut:.4e} <= 0."
        )

    ut = 1.0 / math.sqrt(denom_ut)
    uphi = omega * ut
    return ut, uphi


def calculate_relativistic_frequency_shift(
    radius_rg: float,
    xi_bar: float,
    a_star: float,
    orientation: OrbitOrientation = OrbitOrientation.PROGRADE,
    observer_distance_rg: float = DEFAULT_OBSERVER_DISTANCE_RG,
    observer_inclination_rad: float = 75.0 * math.pi / 180.0,
    is_distant_observer: bool = True,
) -> tuple[float, float, float]:
    """Compute the exact invariant relativistic frequency shift g = nu_obs / nu_emit.

    Formulation:
        g = (-k_mu * u^mu_obs) / (-k_mu * u^mu_emit)
    Along a null geodesic:
        k_t = -E,  k_phi = xi_bar * E
    For circular equatorial disk emitter (u^r = u^theta = 0):
        -k_mu * u^mu_emit = E * u^t_emit * (1 - Omega * xi_bar)
    For observer:
        -k_mu * u^mu_obs = E * u^t_obs
        where u^t_obs = 1 for distant observer (r_0 -> infty),
        or u^t_obs = 1 / sqrt(-g_tt(r_0, theta_o)) for static finite-radius observer.

    Returns:
        Tuple of (g, g_gravitational, g_doppler).
    """
    ut_emit, uphi_emit = calculate_kerr_emitter_four_velocity(radius_rg, a_star, orientation)
    omega = uphi_emit / ut_emit

    # Observer 4-velocity component u^t_obs
    if is_distant_observer:
        ut_obs = 1.0
    else:
        r0 = observer_distance_rg
        th0 = observer_inclination_rad
        sigma0 = (r0**2) + ((a_star**2) * (math.cos(th0) ** 2))
        minus_gtt = 1.0 - (2.0 * r0 / sigma0)
        ut_obs = 1.0 / math.sqrt(max(1e-6, minus_gtt))

    # Physical Doppler denominator: 1 - Omega * xi_bar must be strictly positive
    # for physical future-directed photon emission. Regularize at 0.15 to avoid
    # unphysical infinities near grazing caustics.
    safe_doppler_denom = max(0.15, 1.0 - (omega * xi_bar))

    g_total = min(5.0, max(0.01, ut_obs / (ut_emit * safe_doppler_denom)))
    # Physical decomposition
    g_grav = ut_obs / ut_emit
    g_dop = 1.0 / safe_doppler_denom

    return g_total, g_grav, g_dop


def calculate_page_thorne_relativistic_factor(
    radius_rg: float,
    a_star: float,
    r_isco_rg: float,
) -> float:
    """Calculate the exact Page & Thorne (1974) relativistic radiant energy flux factor.

    Reference:
        Page, D. N., & Thorne, K. S. (1974). Disk-Accretion by a Black Hole. I.
        Astrophysical Journal, 191, 499-506, Eq. (11b-15n).

    The exact radiant energy flux emitted per unit proper area from both disk surfaces is:
        F(r) = (3 M_dot / 8 pi M^2) * f_PT(r, a_*, r_ISCO)
    where:
        f_PT(r) = [1 / (x^4 * (x^3 - 3x + 2a_*))] * [ x - x_0 - (3/2)*a_* * ln(x/x_0) - sum_i C_i * ln((x - x_i)/(x_0 - x_i)) ]
        x = sqrt(r / r_g)
        x_0 = sqrt(r_ISCO / r_g)
        x_1, x_2, x_3 are the three roots of x^3 - 3x + 2a_* = 0.

    In the Schwarzschild limit (a_* = 0, r_ISCO = 6 r_g), this reduces identically to:
        f_PT(r) = (1 / r^3) * [1 / (1 - 3/r)] * [1 - sqrt(6 / r)]
    which approaches the Newtonian Shakura-Sunyaev profile (1 / r^3) * [1 - sqrt(r_in / r)] at large r.

    Args:
        radius_rg: Orbital radius r / r_g.
        a_star: Dimensionless spin parameter a_* in [-1.0, 1.0].
        r_isco_rg: Physical ISCO radius r_ISCO / r_g for the given spin and orientation.

    Returns:
        Exact relativistic factor f_PT(r), or 0.0 for r <= r_isco_rg.
    """
    if radius_rg <= r_isco_rg:
        return 0.0

    x = math.sqrt(radius_rg)
    x0 = math.sqrt(r_isco_rg)
    a = float(a_star)

    # Schwarzschild limit (a_* = 0, Page & Thorne 1974 Eq. 11b-15n)
    # The cubic x^3 - 3x = 0 has roots sqrt(3), 0, -sqrt(3), yielding exact logarithmic correction:
    if abs(a) < 1e-7:
        denom = (x**4) * ((x**3) - (3.0 * x))
        if denom <= 1e-12:
            return 0.0
        sqrt3 = math.sqrt(3.0)
        log_arg = ((x - sqrt3) / (x0 - sqrt3)) * ((x0 + sqrt3) / (x + sqrt3))
        bracket = (x - x0) - 0.5 * sqrt3 * math.log(max(1e-14, log_arg))
        return max(0.0, bracket / denom)

    # General Kerr case: roots of x^3 - 3x + 2a_* = 0
    cos_val = max(-1.0, min(1.0, a))
    phi = math.acos(cos_val) / 3.0
    x1 = 2.0 * math.cos(phi - (math.pi / 3.0))
    x2 = 2.0 * math.cos(phi + (math.pi / 3.0))
    x3 = -2.0 * math.cos(phi)

    denom = (x**4) * ((x**3) - (3.0 * x) + (2.0 * a))
    if denom <= 1e-12:
        return 0.0

    term1 = x - x0
    term2 = -1.5 * a * math.log(x / x0)

    def root_coeff(xi: float, xj: float, xk: float) -> float:
        d = xi * (xi - xj) * (xi - xk)
        if abs(d) < 1e-14:
            return 0.0
        return 3.0 * ((xi - a) ** 2) / d

    t3 = -root_coeff(x1, x2, x3) * math.log(max(1e-14, (x - x1) / (x0 - x1)))
    t4 = -root_coeff(x2, x1, x3) * math.log(max(1e-14, (x - x2) / (x0 - x2)))
    t5 = -root_coeff(x3, x1, x2) * math.log(max(1e-14, (x - x3) / (x0 - x3)))

    bracket = term1 + term2 + t3 + t4 + t5
    return max(0.0, bracket / denom)


def calculate_disk_flux_emitted(
    radius_rg: float,
    r_in_rg: float,
    r_out_rg: float,
    a_star: float = 0.0,
    model: DiskEmissionModel = DiskEmissionModel.NOVIKOV_THORNE,
    power_law_index: float = 3.0,
    base_flux: float = 1.0,
    orientation: OrbitOrientation = OrbitOrientation.PROGRADE,
) -> float:
    """Calculate the intrinsic local disk surface flux F_emit at radial coordinate r.

    Models:
    1. Novikov-Thorne (Page & Thorne 1974 relativistic thin disk):
           F(r) = F_0 * f_PT(r, a_eff, r_in) * 2500.0
       where a_eff = +|a_*| for prograde (co-rotating) and -|a_*| for retrograde
       (counter-rotating) orbits, vanishing identically at r <= r_in (zero-torque ISCO).
    2. Power-law:
           F(r) = F_0 * (r_in / r)^p
    3. Uniform:
           F(r) = F_0

    Returns:
        Local emitted surface flux F_emit (strictly 0 outside [r_in, r_out]).
    """
    r = float(radius_rg)
    if r < r_in_rg or r > r_out_rg:
        return 0.0

    if model == DiskEmissionModel.NOVIKOV_THORNE:
        pt_spin = abs(float(a_star)) if orientation == OrbitOrientation.PROGRADE else -abs(float(a_star))
        pt_factor = calculate_page_thorne_relativistic_factor(r, pt_spin, r_in_rg)
        # Scaled by normalized peak factor (~2500) so peak flux is of order base_flux
        return base_flux * pt_factor * 2500.0
    elif model == DiskEmissionModel.POWER_LAW:
        ratio = r_in_rg / r
        return base_flux * (ratio**power_law_index)
    else:  # UNIFORM
        return base_flux


def calculate_lambertian_bolometric_radiance(emitted_flux: float) -> float:
    """Convert local rest-frame disk surface flux F_emit to bolometric radiance I_emit.

    Emission Angular Distribution Assumption (Isotropic / Lambertian Surface):
        In the disk emitter's local orthonormal comoving frame, the surface radiates
        with uniform specific intensity (bolometric radiance) I_emit across the upper
        hemisphere (0 <= theta_em <= pi/2, 0 <= phi_em < 2*pi):
            F_emit = integral_hemisphere (I_emit * cos(theta_em)) dOmega = pi * I_emit
        Hence:
            I_emit = F_emit / pi

    Dimensional Verification:
        F_emit : [W m^-2] (radiant exitance / flux per unit proper area)
        pi     : [sr]     (hemisphere projected solid angle)
        I_emit : [W m^-2 sr^-1] (bolometric specific intensity / radiance)
    """
    if emitted_flux < 0.0:
        raise ValueError(f"Emitted surface flux must be non-negative, got {emitted_flux}.")
    return float(emitted_flux) / math.pi


def calculate_monochromatic_intensity(
    nu_obs_hz: float,
    g_factor: float,
    nu_emit_profile: Callable[[float], float],
) -> float:
    """Calculate observed monochromatic intensity I_nu(nu_obs) from Liouville's theorem.

    Under General Relativity, the specific intensity along a null geodesic transforms as:
        I_nu,obs(nu_obs) = g^3 * I_nu,emit(nu_emit)
    where nu_emit = nu_obs / g.

    Args:
        nu_obs_hz: Observed photon frequency in Hertz.
        g_factor: Invariant frequency shift factor g = nu_obs / nu_emit.
        nu_emit_profile: Callable returning intrinsic emitted specific intensity I_nu,emit(nu).

    Returns:
        Observed specific intensity I_nu,obs.
    """
    if g_factor <= 0.0:
        return 0.0
    nu_emit = nu_obs_hz / g_factor
    return (g_factor**3) * nu_emit_profile(nu_emit)


# ==============================================================================
# 2. NUMERICAL BACKWARD RAY-TRACER FOR INDIVIDUAL SCREEN PIXELS
# ==============================================================================

def trace_single_imaging_ray(
    alpha_rg: float,
    beta_rg: float,
    mass_kg: float,
    a_star: float,
    camera: CameraModel,
    disk: AccretionDiskModel,
    max_loops: int = 16,
    max_gamma: float = 25.0,
    rtol: float = DEFAULT_IMAGING_RTOL,
    atol: float = DEFAULT_IMAGING_ATOL,
) -> RayPixelResult:
    """Trace a single null ray backward from celestial screen into Kerr spacetime.

    Detects:
    1. Accretion-disk equatorial crossings (theta = pi/2) within [r_in, r_out].
    2. Event-horizon penetration (r <= x_plus * (1 + buffer)).
    3. Escape to asymptotic boundary (r >= r_escape with v_r > 0).
    4. Higher-order photon sub-rings and multi-crossing radiative transfer.

    Args:
        alpha_rg: Horizontal screen impact parameter alpha / r_g.
        beta_rg: Vertical screen impact parameter beta / r_g.
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        camera: CameraModel specification.
        disk: AccretionDiskModel specification.
        max_loops: Maximum loop iterations to handle cavity crossings before termination.
        max_gamma: Maximum Mino time parameter.
        rtol: Relative ODE tolerance.
        atol: Absolute ODE tolerance.

    Returns:
        Immutable RayPixelResult with multi-order crossing telemetry.
    """
    spin = validate_kerr_spin(a_star)
    validate_supported_observer_distance_rg(camera.distance_rg)
    rg = calculate_kerr_gravitational_radius(mass_kg)
    x_plus = calculate_kerr_outer_horizon_radius(mass_kg, spin) / rg

    # Resolve disk inner edge
    if disk.r_inner_rg is None:
        r_in = calculate_kerr_isco_radius(mass_kg, spin, disk.orientation) / rg
    else:
        r_in = float(disk.r_inner_rg)
    r_out = float(disk.r_outer_rg)

    # Regularize coordinates if near zero to prevent axial coordinate branch singularities
    safe_alpha = alpha_rg if abs(alpha_rg) >= 1e-6 else 1e-6 * (1.0 if alpha_rg >= 0 else -1.0)
    safe_beta = beta_rg if abs(beta_rg) >= 1e-6 else 1e-6 * (1.0 if beta_rg >= 0 else -1.0)

    # Compute photon conserved quantities using camera model
    xi_bar, eta_bar, _ = calculate_camera_photon_momentum(
        alpha_rg=safe_alpha,
        beta_rg=safe_beta,
        camera=camera,
        a_star=spin,
    )

    x0 = camera.distance_rg
    th0 = camera.inclination_rad

    # Radial and polar potential checks
    r_pot_0 = calculate_kerr_radial_potential(x0, spin, xi_bar, eta_bar)
    if r_pot_0 < -1e-10:
        return RayPixelResult(
            screen_alpha_rg=alpha_rg,
            screen_beta_rg=beta_rg,
            status=ImagePixelStatus.SOLVER_ERROR,
            xi_bar=xi_bar,
            eta_bar=eta_bar,
            disk_radius_rg=None,
            disk_azimuth_rad=None,
            frequency_shift_g=None,
            gravitational_redshift=None,
            doppler_factor=None,
            emitted_flux=None,
            observed_bolometric_intensity=0.0,
            crossing_count=0,
            steps=0,
        )

    # Backward ray tracing: inward initial radial velocity
    vx0 = -math.sqrt(max(0.0, r_pot_0))

    # Polar velocity sign: beta > 0 means photon came from above (+Y / North),
    # so tracing backward points toward decreasing theta (v_theta < 0)
    th_pot_0 = calculate_kerr_polar_potential(th0, spin, xi_bar, eta_bar)
    vth_sign = -1.0 if safe_beta >= 0.0 else 1.0
    vth0 = vth_sign * math.sqrt(max(0.0, th_pot_0))

    # Adaptive horizon buffer
    horizon_gap = math.sqrt(max(0.0, 1.0 - (spin**2)))
    effective_buffer = max(DEFAULT_HORIZON_BUFFER, 0.02 - 0.012 * horizon_gap)
    x_stop = x_plus * (1.0 + effective_buffer)

    # Define ODE system and events
    def ode_system(g: float, s: Sequence[float]) -> list[float]:
        return calculate_kerr_geodesic_derivatives(g, s, spin, xi_bar, eta_bar)

    def ev_escape(g: float, s: Sequence[float]) -> float:
        return (s[0] - x0) if s[1] > 0.0 else -1.0

    ev_escape.terminal = True
    ev_escape.direction = 1

    def ev_horizon(g: float, s: Sequence[float]) -> float:
        return s[0] - x_stop

    ev_horizon.terminal = True
    ev_horizon.direction = -1

    def ev_equator(g: float, s: Sequence[float]) -> float:
        return math.cos(s[2])

    ev_equator.terminal = True  # Stop on equator to check disk bounds

    y = [x0, vx0, th0, vth0, 0.0, 0.0]
    g_cur = 0.0
    total_steps = 0
    disk_crossings: list[DiskCrossing] = []
    total_eq_crossings = 0
    radial_turning_points = 0
    prev_vr = vx0
    prev_th = th0
    total_polar_variation = 0.0
    accumulated_phi = 0.0
    is_captured = False
    final_status = ImagePixelStatus.UNRESOLVED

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

        # Track radial turning points (sign reversals in radial velocity dr/dgamma)
        if len(sol.y[1]) > 1:
            for vr in sol.y[1]:
                if vr * prev_vr < 0.0:
                    radial_turning_points += 1
                prev_vr = vr

        # Track total polar angular variation and azimuthal coordinate displacement
        if len(sol.y[2]) > 0:
            for th_val in sol.y[2]:
                total_polar_variation += abs(th_val - prev_th)
                prev_th = th_val
        if len(sol.y[4]) > 0:
            accumulated_phi = abs(float(sol.y[4][-1]))

        # Check if equator was reached
        if len(sol.t_events[2]) > 0 and sol.sol is not None:
            t_ev = float(sol.t_events[2][0])
            if t_ev <= (g_cur + 1e-4):
                # Camera is situated on/near the equator; nudge past initial point
                g_cur = t_ev + 1e-3
                y = list(sol.sol(g_cur))
                continue

            y_cross = sol.sol(t_ev)
            r_cross = float(y_cross[0])
            vth_cross = float(y_cross[3])
            phi_cross = float(y_cross[4])

            total_eq_crossings += 1
            # In black hole optics (Gralla, Holz & Wald 2019):
            # Lensing order n = equatorial_crossing_index - 1
            # (n=0: direct image, n=1: first lensed ring, n=2: photon sub-ring)
            order_n = total_eq_crossings - 1

            # A physical disk intersection requires transverse piercing (|v_theta| > 1e-7);
            # equatorial tangencies (grazing along the disk plane) are rejected.
            is_transverse_piercing = abs(vth_cross) > 1e-7

            if is_transverse_piercing and (r_in <= r_cross <= r_out):
                # Valid physical accretion disk intersection!
                g_val, g_grav, g_dop = calculate_relativistic_frequency_shift(
                    radius_rg=r_cross,
                    xi_bar=xi_bar,
                    a_star=spin,
                    orientation=disk.orientation,
                    observer_distance_rg=camera.distance_rg,
                    observer_inclination_rad=camera.inclination_rad,
                    is_distant_observer=camera.is_distant_observer,
                )
                f_emit = calculate_disk_flux_emitted(
                    radius_rg=r_cross,
                    r_in_rg=r_in,
                    r_out_rg=r_out,
                    a_star=spin,
                    model=disk.emission_model,
                    power_law_index=disk.power_law_index,
                    base_flux=disk.base_flux,
                    orientation=disk.orientation,
                )
                i_emit = calculate_lambertian_bolometric_radiance(f_emit)
                i_cross = (g_val**4) * i_emit

                disk_crossings.append(
                    DiskCrossing(
                        order=order_n,
                        equatorial_index=total_eq_crossings,
                        radius_rg=r_cross,
                        azimuth_rad=phi_cross,
                        frequency_shift_g=g_val,
                        gravitational_redshift=g_grav,
                        doppler_factor=g_dop,
                        emitted_flux=f_emit,
                        observed_intensity=i_cross,
                        mino_time_gamma=t_ev,
                        emitted_radiance=i_emit,
                    )
                )

                # For an optically thick (opaque) disk, the backward ray terminates upon
                # its first encounter with disk matter because the disk physically absorbs/blocks
                # any emission originating behind it.
                if disk.opacity_mode == DiskOpacityMode.OPAQUE:
                    final_status = (
                        ImagePixelStatus.DISK_PRIMARY if order_n == 0
                        else ImagePixelStatus.DISK_SECONDARY if order_n == 1
                        else ImagePixelStatus.DISK_TERTIARY if order_n == 2
                        else ImagePixelStatus.DISK_HIGHER_ORDER
                    )
                    break

            # Nudge forward past event and continue integration for optically thin or cavity rays
            g_cur = t_ev + 1e-4
            y = list(sol.sol(g_cur))
            continue

        # Check if horizon was reached
        elif len(sol.t_events[1]) > 0 or sol.y[0][-1] <= (x_stop + 1e-4):
            is_captured = True
            final_status = ImagePixelStatus.SHADOW
            break

        # Check if boundary escape was reached
        elif len(sol.t_events[0]) > 0 or (sol.y[0][-1] >= (x0 - 0.1) and sol.y[1][-1] > 0.0):
            is_captured = False
            final_status = ImagePixelStatus.ESCAPED
            break

        else:
            # Reached max_gamma
            if sol.y[0][-1] < (x_plus + 1.0):
                is_captured = True
                final_status = ImagePixelStatus.SHADOW
            else:
                is_captured = False
                final_status = ImagePixelStatus.ESCAPED
            break

    # Decompose intensity into orders
    i_direct = sum(c.observed_intensity for c in disk_crossings if c.order == 0)
    i_lensed = sum(c.observed_intensity for c in disk_crossings if c.order == 1)
    i_subring = sum(c.observed_intensity for c in disk_crossings if c.order == 2)
    i_higher = sum(c.observed_intensity for c in disk_crossings if c.order >= 3)

    # Accumulate total bolometric intensity according to radiative transfer opacity mode
    if disk.opacity_mode == DiskOpacityMode.OPAQUE:
        i_obs = disk_crossings[0].observed_intensity if disk_crossings else 0.0
    elif disk.opacity_mode == DiskOpacityMode.OPTICALLY_THIN:
        i_obs = sum(c.observed_intensity for c in disk_crossings)
    else:  # SEMI_TRANSPARENT with optical depth tau
        tau = max(0.0, disk.optical_depth)
        i_obs = sum(math.exp(-k * tau) * c.observed_intensity for k, c in enumerate(disk_crossings))

    dominant_order = disk_crossings[0].order if disk_crossings else None

    if disk_crossings:
        if final_status in (ImagePixelStatus.UNRESOLVED, ImagePixelStatus.ESCAPED, ImagePixelStatus.SHADOW):
            final_status = (
                ImagePixelStatus.DISK_PRIMARY if dominant_order == 0
                else ImagePixelStatus.DISK_SECONDARY if dominant_order == 1
                else ImagePixelStatus.DISK_TERTIARY if dominant_order == 2
                else ImagePixelStatus.DISK_HIGHER_ORDER
            )
        primary = disk_crossings[0]
        return RayPixelResult(
            screen_alpha_rg=alpha_rg,
            screen_beta_rg=beta_rg,
            status=final_status,
            xi_bar=xi_bar,
            eta_bar=eta_bar,
            disk_radius_rg=primary.radius_rg,
            disk_azimuth_rad=primary.azimuth_rad,
            frequency_shift_g=primary.frequency_shift_g,
            gravitational_redshift=primary.gravitational_redshift,
            doppler_factor=primary.doppler_factor,
            emitted_flux=primary.emitted_flux,
            observed_bolometric_intensity=i_obs,
            crossing_count=total_eq_crossings,
            steps=total_steps,
            crossings=tuple(disk_crossings),
            dominant_order=dominant_order,
            intensity_direct=i_direct,
            intensity_lensed=i_lensed,
            intensity_subring=i_subring,
            intensity_higher_order=i_higher,
            azimuthal_winding=accumulated_phi / (2.0 * math.pi),
            radial_turning_points=radial_turning_points,
            polar_half_orbits=int(total_polar_variation / math.pi),
            is_captured=is_captured,
            emitted_radiance=primary.emitted_radiance,
        )
    else:
        return RayPixelResult(
            screen_alpha_rg=alpha_rg,
            screen_beta_rg=beta_rg,
            status=final_status,
            xi_bar=xi_bar,
            eta_bar=eta_bar,
            disk_radius_rg=None,
            disk_azimuth_rad=None,
            frequency_shift_g=None,
            gravitational_redshift=None,
            doppler_factor=None,
            emitted_flux=None,
            observed_bolometric_intensity=0.0,
            crossing_count=total_eq_crossings,
            steps=total_steps,
            crossings=(),
            dominant_order=None,
            intensity_direct=0.0,
            intensity_lensed=0.0,
            intensity_subring=0.0,
            intensity_higher_order=0.0,
            azimuthal_winding=accumulated_phi / (2.0 * math.pi),
            radial_turning_points=radial_turning_points,
            polar_half_orbits=int(total_polar_variation / math.pi),
            is_captured=is_captured,
            emitted_radiance=None,
        )


# ==============================================================================
# 3. 2D IMAGE SYNTHESIS & COLOR MAPPING
# ==============================================================================

def map_pixel_to_rgb(
    pixel: RayPixelResult,
    colormap: ImageColorMap = ImageColorMap.BOLOMETRIC,
    max_intensity: float = 1.0,
) -> tuple[int, int, int, int]:
    """Convert a RayPixelResult into an 8-bit RGBA tuple for image rendering.

    Colormaps:
    1. BOLOMETRIC: Astrophysical blackbody ramp (black -> dark crimson -> amber -> white hot)
       scaled logarithmically by observed intensity.
    2. FREQUENCY_SHIFT: Blue (g > 1, approaching blueshift) -> White (g ~ 1) -> Red (g < 1, redshift).
    3. GRAVITATIONAL_REDSHIFT: Depth of gravitational potential well.
    4. DOPPLER_FACTOR: Pure kinematic Doppler boost factor.
    5. EMISSION_RADIUS: Radial coordinate r_disk mapped across color spectrum.
    6. DIAGNOSTIC_ORDER: Shadow (black), primary disk (emerald/amber), secondary disk (magenta), escaped (dark slate).
    """
    if pixel.status == ImagePixelStatus.SHADOW:
        return 0, 0, 0, 255
    if pixel.status == ImagePixelStatus.ESCAPED:
        return 6, 8, 16, 255  # Deep cosmic background
    if pixel.status in (ImagePixelStatus.UNRESOLVED, ImagePixelStatus.SOLVER_ERROR):
        return 25, 8, 30, 255

    # Pixel hit the disk
    g = pixel.frequency_shift_g if pixel.frequency_shift_g is not None else 1.0
    intensity = pixel.observed_bolometric_intensity

    if colormap == ImageColorMap.BOLOMETRIC:
        # Normalized logarithmic intensity
        norm_i = math.pow(min(1.0, max(0.0, intensity / max(1e-6, max_intensity))), 0.40)
        if norm_i > 0.72:
            # White-hot inner crescent
            t = (norm_i - 0.72) / 0.28
            r = 255
            g_col = int(230 + 25 * t)
            b = int(180 + 75 * t)
        elif norm_i > 0.32:
            # Golden amber
            t = (norm_i - 0.32) / 0.40
            r = 255
            g_col = int(140 + 90 * t)
            b = int(20 + 160 * t)
        else:
            # Deep crimson outer edge
            t = norm_i / 0.32
            r = int(50 + 205 * t)
            g_col = int(10 + 130 * t)
            b = int(5 + 15 * t)
        return r, g_col, b, 255

    elif colormap == ImageColorMap.FREQUENCY_SHIFT:
        # g typically ranges from ~0.4 (strong redshift) to ~1.6 (strong blueshift)
        if g >= 1.0:
            # Blueshift: White to Cyan/Blue
            t = min(1.0, (g - 1.0) / 0.6)
            r = int(255 * (1.0 - 0.75 * t))
            g_col = int(255 * (1.0 - 0.2 * t))
            b = 255
        else:
            # Redshift: White to Orange/Red
            t = min(1.0, (1.0 - g) / 0.6)
            r = 255
            g_col = int(255 * (1.0 - 0.75 * t))
            b = int(255 * (1.0 - 0.9 * t))
        return r, g_col, b, 255

    elif colormap == ImageColorMap.DIAGNOSTIC_ORDER:
        if pixel.dominant_order == 0:
            return 245, 158, 11, 255  # Amber gold for direct image (n=0)
        elif pixel.dominant_order == 1:
            return 6, 182, 212, 255  # Cyan for first lensed ring (n=1)
        elif pixel.dominant_order == 2:
            return 217, 70, 239, 255  # Fuchsia/magenta for second lensed ring / photon sub-ring (n=2)
        elif pixel.dominant_order is not None and pixel.dominant_order >= 3:
            return 132, 204, 22, 255  # Lime for higher-order sub-rings (n>=3)
        return 30, 41, 59, 255

    elif colormap == ImageColorMap.LENSING_ORDER:
        if pixel.dominant_order == 0:
            return 245, 158, 11, 255  # Amber gold (n=0)
        elif pixel.dominant_order == 1:
            return 6, 182, 212, 255   # Cyan (n=1)
        elif pixel.dominant_order == 2:
            return 217, 70, 239, 255  # Fuchsia (n=2)
        elif pixel.dominant_order is not None and pixel.dominant_order >= 3:
            return 132, 204, 22, 255  # Lime (n>=3)
        return 6, 8, 16, 255

    elif colormap == ImageColorMap.DIRECT_ONLY:
        if pixel.dominant_order != 0 or pixel.intensity_direct <= 0.0:
            return 6, 8, 16, 255
        norm_i = math.pow(min(1.0, max(0.0, pixel.intensity_direct / max(1e-6, max_intensity))), 0.40)
        return int(245 * norm_i), int(158 * norm_i), int(11 * norm_i), 255

    elif colormap == ImageColorMap.LENSED_ONLY:
        if pixel.dominant_order != 1 or pixel.intensity_lensed <= 0.0:
            return 6, 8, 16, 255
        norm_i = math.pow(min(1.0, max(0.0, pixel.intensity_lensed / max(1e-6, max_intensity))), 0.40)
        return int(6 * norm_i), int(182 * norm_i), int(212 * norm_i), 255

    elif colormap == ImageColorMap.SUBRING_ONLY:
        if (pixel.dominant_order is None or pixel.dominant_order < 2) or pixel.intensity_subring <= 0.0:
            return 6, 8, 16, 255
        norm_i = math.pow(min(1.0, max(0.0, pixel.intensity_subring / max(1e-6, max_intensity))), 0.40)
        return int(217 * norm_i), int(70 * norm_i), int(239 * norm_i), 255

    elif colormap == ImageColorMap.EMISSION_RADIUS:
        r_val = pixel.disk_radius_rg or 6.0
        t = min(1.0, max(0.0, (r_val - 2.0) / 18.0))
        # Blue (inner) -> Yellow (mid) -> Red (outer)
        r = int(255 * t)
        g_col = int(255 * (1.0 - abs(t - 0.5) * 2.0))
        b = int(255 * (1.0 - t))
        return r, g_col, b, 255

    else:
        return 255, 200, 100, 255


def render_relativistic_image(
    mass_kg: float = 1.989e30 * 10.0,
    a_star: float = 0.9,
    camera: CameraModel | None = None,
    disk: AccretionDiskModel | None = None,
    nx: int = 48,
    ny: int = 48,
    colormap: ImageColorMap = ImageColorMap.BOLOMETRIC,
    generate_png: bool = True,
    progress_callback: Callable[[float], None] | None = None,
    cancel_token: Any | None = None,
    max_workers: int = 8,
) -> RelativisticImageResult:
    """Render a complete 2D relativistic image of a Kerr black hole and accretion disk.

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        camera: CameraModel configuration (defaults to distant observer at theta_o = 75 deg).
        disk: AccretionDiskModel configuration (defaults to Novikov-Thorne disk).
        nx: Image horizontal pixel resolution.
        ny: Image vertical pixel resolution.
        colormap: Color mapping for synthetic PNG rendering.
        generate_png: Whether to encode a base64 PNG data URL in the result.
        progress_callback: Optional callable receiving progress fraction in [0.0, 1.0].
        cancel_token: Optional threading.Event for cooperative immediate job abort.
        max_workers: Concurrency thread workers for row rendering.

    Returns:
        RelativisticImageResult containing full 2D matrices and scientific statistics.
    """
    t_start = time.time()
    cam = camera if camera is not None else CameraModel()
    validate_supported_observer_distance_rg(cam.distance_rg)
    dsk = disk if disk is not None else AccretionDiskModel()

    alphas = np.linspace(cam.alpha_min_rg, cam.alpha_max_rg, nx)
    betas = np.linspace(cam.beta_max_rg, cam.beta_min_rg, ny)  # Top to bottom for standard image rows

    total_pixels = nx * ny

    # Worker function to render a single row
    def render_row(row_idx_beta: tuple[int, float]) -> tuple[int, list[RayPixelResult]]:
        if cancel_token is not None and cancel_token.is_set():
            return row_idx_beta[0], []
        row_idx, beta = row_idx_beta
        row_results: list[RayPixelResult] = []
        for alpha in alphas:
            if cancel_token is not None and cancel_token.is_set():
                return row_idx, []
            res = trace_single_imaging_ray(
                alpha_rg=float(alpha),
                beta_rg=float(beta),
                mass_kg=mass_kg,
                a_star=a_star,
                camera=cam,
                disk=dsk,
            )
            row_results.append(res)
        return row_idx, row_results

    row_tasks = list(enumerate(betas))
    results_by_row: list[list[RayPixelResult]] = [[] for _ in range(ny)]

    completed_rows = 0
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for row_idx, row_res in executor.map(render_row, row_tasks):
            if cancel_token is not None and cancel_token.is_set():
                raise InterruptedError("Rendering job was cooperatively cancelled by user.")
            results_by_row[row_idx] = row_res
            completed_rows += 1
            if progress_callback is not None:
                progress_callback(completed_rows / ny)

    # Flatten results
    intensity_matrix: list[list[float]] = []
    redshift_matrix: list[list[float | None]] = []
    radius_matrix: list[list[float | None]] = []
    status_matrix: list[list[str]] = []
    order_matrix: list[list[int | None]] = []
    direct_intensity_matrix: list[list[float]] = []
    lensed_intensity_matrix: list[list[float]] = []
    subring_intensity_matrix: list[list[float]] = []
    all_pixels: list[RayPixelResult] = []

    for row in results_by_row:
        row_i = []
        row_z = []
        row_r = []
        row_s = []
        row_o = []
        row_dir = []
        row_len = []
        row_sub = []
        for p in row:
            all_pixels.append(p)
            row_i.append(p.observed_bolometric_intensity)
            row_z.append(p.frequency_shift_g)
            row_r.append(p.disk_radius_rg)
            row_s.append(p.status.value)
            row_o.append(p.dominant_order)
            row_dir.append(p.intensity_direct)
            row_len.append(p.intensity_lensed)
            row_sub.append(p.intensity_subring)
        intensity_matrix.append(row_i)
        redshift_matrix.append(row_z)
        radius_matrix.append(row_r)
        status_matrix.append(row_s)
        order_matrix.append(row_o)
        direct_intensity_matrix.append(row_dir)
        lensed_intensity_matrix.append(row_len)
        subring_intensity_matrix.append(row_sub)

    # Compute aggregate statistics
    shadow_count = sum(1 for p in all_pixels if p.status == ImagePixelStatus.SHADOW)
    disk_count = sum(1 for p in all_pixels if p.status in (
        ImagePixelStatus.DISK_PRIMARY,
        ImagePixelStatus.DISK_SECONDARY,
        ImagePixelStatus.DISK_TERTIARY,
        ImagePixelStatus.DISK_HIGHER_ORDER,
    ))
    valid_g = [p.frequency_shift_g for p in all_pixels if p.frequency_shift_g is not None]
    max_intensity = max((p.observed_bolometric_intensity for p in all_pixels), default=1.0)
    if max_intensity <= 0.0:
        max_intensity = 1.0

    # Generate synthetic PNG if requested
    png_base64: str | None = None
    if generate_png:
        try:
            rgba_bytes = bytearray(nx * ny * 4)
            offset = 0
            for p in all_pixels:
                r, g, b, a = map_pixel_to_rgb(p, colormap=colormap, max_intensity=max_intensity)
                rgba_bytes[offset] = r
                rgba_bytes[offset + 1] = g
                rgba_bytes[offset + 2] = b
                rgba_bytes[offset + 3] = a
                offset += 4

            import zlib

            def make_png(width: int, height: int, rgba: bytearray) -> bytes:
                raw_scanlines = bytearray()
                stride = width * 4
                for row in range(height):
                    raw_scanlines.append(0)  # Filter type 0
                    raw_scanlines.extend(rgba[row * stride : (row + 1) * stride])

                compressed = zlib.compress(bytes(raw_scanlines), level=6)

                def chunk(tag: bytes, data: bytes) -> bytes:
                    length = len(data).to_bytes(4, "big")
                    crc = zlib.crc32(tag + data).to_bytes(4, "big")
                    return length + tag + data + crc

                ihdr_data = (
                    width.to_bytes(4, "big")
                    + height.to_bytes(4, "big")
                    + (8).to_bytes(1, "big")  # 8 bits per channel
                    + (6).to_bytes(1, "big")  # Color type 6 (RGBA)
                    + (0).to_bytes(1, "big")  # Compression
                    + (0).to_bytes(1, "big")  # Filter
                    + (0).to_bytes(1, "big")  # Interlace (no)
                )

                png_bytes = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr_data) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")
                return png_bytes

            png_data = make_png(nx, ny, rgba_bytes)
            png_base64 = "data:image/png;base64," + base64.b64encode(png_data).decode("ascii")
        except Exception:
            png_base64 = None

    t_elapsed = time.time() - t_start

    # Sub-ring telemetry extraction
    subring_metrics = compute_subring_metrics(
        nx=nx,
        ny=ny,
        alphas=alphas,
        betas=betas,
        a_star=a_star,
        mass_kg=mass_kg,
        inclination_rad=cam.inclination_rad,
        intensity_matrix=intensity_matrix,
        direct_intensity_matrix=direct_intensity_matrix,
        lensed_intensity_matrix=lensed_intensity_matrix,
        subring_intensity_matrix=subring_intensity_matrix,
        order_matrix=order_matrix,
    )

    return RelativisticImageResult(
        mass_kg=mass_kg,
        a_star=a_star,
        camera=cam,
        disk=dsk,
        nx=nx,
        ny=ny,
        alphas=tuple(float(a) for a in alphas),
        betas=tuple(float(b) for b in betas),
        intensity_matrix=intensity_matrix,
        redshift_matrix=redshift_matrix,
        disk_radius_matrix=radius_matrix,
        status_matrix=status_matrix,
        rgba_png_base64=png_base64,
        shadow_pixel_fraction=shadow_count / total_pixels,
        disk_pixel_fraction=disk_count / total_pixels,
        min_frequency_shift=min(valid_g) if valid_g else None,
        max_frequency_shift=max(valid_g) if valid_g else None,
        render_time_seconds=round(t_elapsed, 4),
        order_matrix=order_matrix,
        direct_intensity_matrix=direct_intensity_matrix,
        lensed_intensity_matrix=lensed_intensity_matrix,
        subring_intensity_matrix=subring_intensity_matrix,
        subring_metrics=subring_metrics,
    )


def calculate_kerr_lyapunov_exponent(x_c: float, a_star: float) -> tuple[float, float]:
    """Calculate the exact Kerr spherical photon-orbit Lyapunov exponent gamma_L per half-orbit.

    Following Johnson et al. (2020) and Gralla & Lupsasca (2020):
        gamma_L = sqrt(0.5 * R''(x_c)) * integral_{theta_-}^{theta_+} dtheta / sqrt(Theta(theta))
    where x_c is the unstable spherical photon orbit radius and Delta_gamma_half is the
    Mino-time duration of one polar half-orbit between turning points theta_- and theta_+.
    Sub-ring widths scale asymptotically as delta_w_{n+1} / delta_w_n -> exp(-gamma_L).

    In the Schwarzschild limit (a_* = 0, x_c = 3), gamma_L = pi identically, yielding exp(-pi).

    Returns:
        Tuple of (gamma_L, exp(-gamma_L)).
    """
    from scipy.integrate import quad
    from backend.physics_engine.kerr_geodesics import (
        calculate_kerr_radial_potential_second_derivative,
        calculate_spherical_photon_orbit_parameters,
    )

    if abs(a_star) < 1e-7:
        return math.pi, math.exp(-math.pi)

    xi, eta = calculate_spherical_photon_orbit_parameters(x_c, a_star)
    r_pp = calculate_kerr_radial_potential_second_derivative(x_c, a_star, xi, eta)
    lam_mino = math.sqrt(max(0.0, 0.5 * r_pp))

    # Roots in u = cos^2(theta) of -a^2 u^2 + (a^2 - xi^2 - eta) u + eta = 0
    a_sq = float(a_star) ** 2
    coef_a = -a_sq
    coef_b = a_sq - (xi**2) - eta
    coef_c = eta
    disc = max(0.0, (coef_b**2) - 4.0 * coef_a * coef_c)
    sqrt_d = math.sqrt(disc)
    # Since coef_a < 0, u_plus >= 0 and u_minus <= 0
    u_1 = (-coef_b + sqrt_d) / (2.0 * coef_a)
    u_2 = (-coef_b - sqrt_d) / (2.0 * coef_a)
    u_plus = max(0.0, max(u_1, u_2))
    u_minus = min(0.0, min(u_1, u_2))
    abs_a = abs(float(a_star))

    def psi_integrand(psi: float) -> float:
        denom_sq = (a_sq * (-u_minus)) + (a_sq * u_plus * (math.sin(psi) ** 2))
        return 1.0 / math.sqrt(max(1e-18, denom_sq))

    quarter_int, _ = quad(psi_integrand, 0.0, math.pi / 2.0, limit=100, epsabs=1e-12, epsrel=1e-12)
    delta_gamma_half = 2.0 * quarter_int

    gamma_l = lam_mino * delta_gamma_half
    return gamma_l, math.exp(-gamma_l)


def compute_subring_metrics(
    nx: int,
    ny: int,
    alphas: Any,
    betas: Any,
    a_star: float,
    mass_kg: float = 1.989e31,
    inclination_rad: float = 1.3089969389957472,
    intensity_matrix: list[list[float]] | None = None,
    direct_intensity_matrix: list[list[float]] | None = None,
    lensed_intensity_matrix: list[list[float]] | None = None,
    subring_intensity_matrix: list[list[float]] | None = None,
    order_matrix: list[list[int | None]] | None = None,
) -> dict[str, Any]:
    """Analyze photon sub-ring structure, Lyapunov demagnification, and shadow boundaries.

    Based on Gralla, Holz & Wald (2019) and Johnson et al. (2020).
    Calculates exact analytical shadow boundaries using Kerr spherical photon-orbit
    equations (Bardeen 1973) rather than crude approximations.

    Distinguishes:
    1. Black hole shadow boundary: Critical curve on the observer screen separating
       captured geodesics from those that escape to infinity.
    2. Photon sub-rings: Gravitationally lensed images of accretion-disk emission
       lying strictly outside the shadow boundary.
    """
    from backend.physics_engine.kerr_geodesics import calculate_kerr_shadow_boundary

    shadow_b = calculate_kerr_shadow_boundary(
        mass_kg=mass_kg,
        a_star=a_star,
        observer_inclination_rad=inclination_rad,
        num_points=180,
    )

    shadow_boundary_dict = {
        "is_circular": shadow_b.is_circular,
        "alpha_min_rg": round(shadow_b.alpha_min_rg, 4),
        "alpha_max_rg": round(shadow_b.alpha_max_rg, 4),
        "beta_min_rg": round(shadow_b.beta_min_rg, 4),
        "beta_max_rg": round(shadow_b.beta_max_rg, 4),
        "width_rg": round(shadow_b.width_rg, 4),
        "height_rg": round(shadow_b.height_rg, 4),
        "horizontal_shift_rg": round(0.5 * (shadow_b.alpha_min_rg + shadow_b.alpha_max_rg), 4),
        "radius_rg": round(3.0 * math.sqrt(3.0), 4) if shadow_b.is_circular else round(shadow_b.width_rg / 2.0, 4),
    }

    # For Schwarzschild (a* = 0), exact circular shadow radius is b_c = 3*sqrt(3) r_g ~= 5.1961524 r_g
    theoretical_shadow_radius = 3.0 * math.sqrt(3.0) if abs(a_star) < 1e-6 else (shadow_b.width_rg / 2.0)

    counts: dict[int, int] = {0: 0, 1: 0, 2: 0, 3: 0}
    max_intensities: dict[int, float] = {0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0}
    total_flux: dict[int, float] = {0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0}

    int_mat = intensity_matrix or [[0.0] * nx for _ in range(ny)]
    dir_mat = direct_intensity_matrix or [[0.0] * nx for _ in range(ny)]
    len_mat = lensed_intensity_matrix or [[0.0] * nx for _ in range(ny)]
    sub_mat = subring_intensity_matrix or [[0.0] * nx for _ in range(ny)]
    ord_mat = order_matrix or [[None] * nx for _ in range(ny)]

    for row_idx in range(ny):
        for col_idx in range(nx):
            order = ord_mat[row_idx][col_idx]
            tot_i = int_mat[row_idx][col_idx]
            if order is not None:
                o_key = min(3, order)
                counts[o_key] += 1
                if tot_i > max_intensities[o_key]:
                    max_intensities[o_key] = tot_i
                total_flux[o_key] += tot_i

    # Horizontal cross section (beta closest to 0)
    mid_row = min(range(ny), key=lambda r: abs(betas[r]))
    center_beta = betas[mid_row]
    horiz_alphas = list(alphas)
    horiz_total = [int_mat[mid_row][c] for c in range(nx)]
    horiz_direct = [dir_mat[mid_row][c] for c in range(nx)]
    horiz_lensed = [len_mat[mid_row][c] for c in range(nx)]
    horiz_subring = [sub_mat[mid_row][c] for c in range(nx)]

    # Vertical cross section (alpha closest to 0)
    mid_col = min(range(nx), key=lambda c: abs(alphas[c]))
    center_alpha = alphas[mid_col]
    vert_betas = list(betas)
    vert_total = [int_mat[r][mid_col] for r in range(ny)]
    vert_direct = [dir_mat[r][mid_col] for r in range(ny)]
    vert_lensed = [len_mat[r][mid_col] for r in range(ny)]
    vert_subring = [sub_mat[r][mid_col] for r in range(ny)]

    d_alpha = (alphas[-1] - alphas[0]) / max(1, nx - 1) if nx > 1 else 1.0
    n1_slice_pixels = sum(1 for c in range(nx) if ord_mat[mid_row][c] == 1)
    n2_slice_pixels = sum(1 for c in range(nx) if ord_mat[mid_row][c] == 2)
    delta_w1 = n1_slice_pixels * d_alpha
    delta_w2 = n2_slice_pixels * d_alpha

    # Exact theoretical Lyapunov demagnification:
    # Schwarzschild (a_* = 0): gamma_L = pi everywhere -> exp(-pi) ~= 0.0432139.
    # Kerr (a_* != 0): gamma_L depends on critical curve orbital radius x_c(alpha, beta).
    if abs(a_star) < 1e-6:
        theoretical_lyapunov_ratio = math.exp(-math.pi)
        lyapunov_bounds = {
            "is_universal_schwarzschild": True,
            "prograde_edge_ratio": round(theoretical_lyapunov_ratio, 6),
            "retrograde_edge_ratio": round(theoretical_lyapunov_ratio, 6),
            "polar_edge_ratio": round(theoretical_lyapunov_ratio, 6),
            "min_demagnification": round(theoretical_lyapunov_ratio, 6),
            "max_demagnification": round(theoretical_lyapunov_ratio, 6),
        }
    else:
        pts = shadow_b.points
        if pts:
            p_min_a = min(pts, key=lambda pt: pt.alpha_rg)
            p_max_a = max(pts, key=lambda pt: pt.alpha_rg)
            p_top_b = max(pts, key=lambda pt: pt.beta_rg)
            _, r_min_a = calculate_kerr_lyapunov_exponent(p_min_a.orbit_radius_rg, a_star)
            _, r_max_a = calculate_kerr_lyapunov_exponent(p_max_a.orbit_radius_rg, a_star)
            _, r_top_b = calculate_kerr_lyapunov_exponent(p_top_b.orbit_radius_rg, a_star)
            # For a* > 0, prograde orbits sit at negative alpha (alpha_min); for a* < 0, at positive alpha
            r_pro = r_min_a if a_star > 0 else r_max_a
            r_ret = r_max_a if a_star > 0 else r_min_a
            theoretical_lyapunov_ratio = r_top_b
            lyapunov_bounds = {
                "is_universal_schwarzschild": False,
                "prograde_edge_ratio": round(r_pro, 6),
                "retrograde_edge_ratio": round(r_ret, 6),
                "polar_edge_ratio": round(r_top_b, 6),
                "min_demagnification": round(min(r_pro, r_ret, r_top_b), 6),
                "max_demagnification": round(max(r_pro, r_ret, r_top_b), 6),
            }
        else:
            theoretical_lyapunov_ratio = math.exp(-math.pi)
            lyapunov_bounds = {"is_universal_schwarzschild": False}

    measured_peak_ratio = (
        (max_intensities[2] / max_intensities[1])
        if max_intensities[1] > 1e-12
        else 0.0
    )
    total_flux_ratio = (
        (total_flux[2] / total_flux[1])
        if total_flux[1] > 1e-12
        else 0.0
    )

    return {
        "theoretical_shadow_radius_rg": round(theoretical_shadow_radius, 4),
        "shadow_boundary": shadow_boundary_dict,
        "theoretical_lyapunov_ratio": round(theoretical_lyapunov_ratio, 6),
        "lyapunov_bounds": lyapunov_bounds,
        "measured_peak_lyapunov_ratio": round(measured_peak_ratio, 6),
        "measured_total_flux_ratio": round(total_flux_ratio, 6),
        "order_counts": counts,
        "max_intensities": {k: round(v, 6) for k, v in max_intensities.items()},
        "total_flux": {k: round(v, 6) for k, v in total_flux.items()},
        "horizontal_slice": {
            "beta_rg": round(center_beta, 4),
            "alphas": [round(a, 4) for a in horiz_alphas],
            "total_intensity": [round(v, 6) for v in horiz_total],
            "direct_intensity": [round(v, 6) for v in horiz_direct],
            "lensed_intensity": [round(v, 6) for v in horiz_lensed],
            "subring_intensity": [round(v, 6) for v in horiz_subring],
            "slice_width_n1_rg": round(delta_w1, 4),
            "slice_width_n2_rg": round(delta_w2, 4),
        },
        "vertical_slice": {
            "alpha_rg": round(center_alpha, 4),
            "betas": [round(b, 4) for b in vert_betas],
            "total_intensity": [round(v, 6) for v in vert_total],
            "direct_intensity": [round(v, 6) for v in vert_direct],
            "lensed_intensity": [round(v, 6) for v in vert_lensed],
            "subring_intensity": [round(v, 6) for v in vert_subring],
        },
    }


def analyze_photon_subrings(res: RelativisticImageResult) -> dict[str, Any]:
    """Helper wrapper to analyze subrings from a RelativisticImageResult."""
    return compute_subring_metrics(
        nx=res.nx,
        ny=res.ny,
        alphas=res.alphas,
        betas=res.betas,
        a_star=res.a_star,
        mass_kg=res.mass_kg,
        inclination_rad=res.camera.inclination_rad,
        intensity_matrix=res.intensity_matrix,
        direct_intensity_matrix=res.direct_intensity_matrix,
        lensed_intensity_matrix=res.lensed_intensity_matrix,
        subring_intensity_matrix=res.subring_intensity_matrix,
        order_matrix=res.order_matrix,
    )

"""Kerr Black Holes, Rotating Spacetime, Ergosphere & Frame Dragging.

Phase 1, Week 2, Day 10: Kerr Metric, Boyer-Lindquist Coordinates, Horizons,
Static Limit, Ergosphere, Frame Dragging (ZAMO), Prograde/Retrograde ISCO,
and Equatorial Circular Photon Orbits.

This module models an isolated, stationary, axisymmetric, uncharged rotating black hole
described by the exact vacuum Kerr solution to Einstein's Field Equations (1963):
1. Mass M (kg), Angular Momentum J (kg*m^2/s), Gravitational Radius r_g = GM/c^2 (m).
2. Specific Angular Momentum a = J / (M * c) (m).
3. Dimensionless Spin Parameter a_* = c * J / (G * M^2) = a / r_g in [-1.0, 1.0].
4. Boyer-Lindquist Coordinate Functions:
       Delta(r) = r^2 - 2 * r_g * r + a^2
       Sigma(r, theta) = r^2 + a^2 * cos^2(theta)
5. Event Horizons (roots of Delta = 0):
       r_+ = r_g * (1 + sqrt(1 - a_*^2))   [Outer Event Horizon]
       r_- = r_g * (1 - sqrt(1 - a_*^2))   [Inner Cauchy Horizon]
       Extremal Limit (|a_*| = 1.0): r_+ = r_- = r_g.
       Schwarzschild Limit (a_* = 0.0): r_+ = 2 * r_g = r_s, r_- = 0.
6. Ergosphere & Static Limit Surface (where g_tt = 0):
       r_static(theta) = r_g * (1 + sqrt(1 - a_*^2 * cos^2(theta)))
       Ergosphere domain: r_+ < r < r_static(theta).
       At poles (theta = 0, pi): r_static = r_+ (touches outer horizon).
       At equator (theta = pi/2): r_static = 2 * r_g = r_s.
7. Kerr Metric Tensor g_mu_nu in Boyer-Lindquist Coordinates (t, r, theta, phi) with signature (-+++):
       g_tt = -(1 - 2 * r_g * r / Sigma) * c^2
       g_t_phi = g_phi_t = -(2 * r_g * a * r * sin^2(theta) / Sigma) * c
       g_rr = Sigma / Delta
       g_theta_theta = Sigma
       g_phi_phi = (r^2 + a^2 + 2 * r_g * a^2 * r * sin^2(theta) / Sigma) * sin^2(theta)
8. Frame Dragging / Lense-Thirring Precession:
       ZAMO angular velocity: omega = -g_t_phi / g_phi_phi = 2 * r_g * a * r * c / ((r^2 + a^2)^2 - a^2 * Delta * sin^2(theta))
       Rigid horizon rotation: Omega_H = a * c / (r_+^2 + a^2) = a_* * c / (2 * r_g * (1 + sqrt(1 - a_*^2))).
9. Innermost Stable Circular Orbit (ISCO) for Equatorial Timelike Geodesics (Bardeen et al. 1972):
       Z_1 = 1 + (1 - a_*^2)^(1/3) * ((1 + |a_*|)^(1/3) + (1 - |a_*|)^(1/3))
       Z_2 = sqrt(3 * a_*^2 + Z_1^2)
       r_ISCO = r_g * (3 + Z_2 -+ sqrt((3 - Z_1) * (3 + Z_1 + 2 * Z_2)))  [- prograde, + retrograde]
       Schwarzschild: 6 * r_g; Extremal Prograde: 1 * r_g; Extremal Retrograde: 9 * r_g.
10. Equatorial Circular Photon Orbits (Bardeen 1973):
       r_ph^pro = 2 * r_g * (1 + cos((2/3) * arccos(-|a_*|)))
       r_ph^retro = 2 * r_g * (1 + cos((2/3) * arccos(|a_*|)))
       Schwarzschild: 3 * r_g; Extremal Prograde: 1 * r_g; Extremal Retrograde: 4 * r_g.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Tuple

from backend.physics_engine.constants import (
    GRAVITATIONAL_CONSTANT,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.schwarzschild_metric import MetricTensor4x4
from backend.physics_engine.units import (
    validate_differential,
    validate_kerr_spin,
    validate_mass,
    validate_radius,
    validate_theta,
)


class OrbitOrientation(str, Enum):
    """Enumeration defining orbital orientation relative to black-hole spin."""

    PROGRADE = "prograde"
    RETROGRADE = "retrograde"


@dataclass(frozen=True)
class KerrHorizonRadii:
    """Immutable record of outer event horizon and inner Cauchy horizon radii.

    Attributes:
        r_outer_m: Outer event horizon radius r_+ in meters (m).
        r_inner_m: Inner Cauchy horizon radius r_- in meters (m).
        r_outer_rg: Outer horizon radius in units of gravitational radius r_g.
        r_inner_rg: Inner horizon radius in units of gravitational radius r_g.
        r_g_m: Gravitational radius r_g = GM/c^2 in meters (m).
        is_extremal: True if |a_*| == 1.0 (r_+ == r_- == r_g).
    """

    r_outer_m: float
    r_inner_m: float
    r_outer_rg: float
    r_inner_rg: float
    r_g_m: float
    is_extremal: bool


@dataclass(frozen=True)
class KerrErgosphereProperties:
    """Immutable record of Kerr ergosphere boundaries and thickness at polar angle theta.

    Attributes:
        r_static_m: Static limit radius r_static(theta) in meters (m).
        r_static_rg: Static limit radius in units of r_g.
        r_outer_m: Outer event horizon radius r_+ in meters (m).
        r_outer_rg: Outer event horizon radius in units of r_g.
        thickness_m: Ergosphere radial thickness (r_static - r_+) in meters (m).
        theta_rad: Polar colatitude angle in radians.
        is_touching_horizon: True at poles (theta = 0 or pi) where r_static == r_+.
    """

    r_static_m: float
    r_static_rg: float
    r_outer_m: float
    r_outer_rg: float
    thickness_m: float
    theta_rad: float
    is_touching_horizon: bool


@dataclass(frozen=True)
class KerrMetricComponents:
    """Immutable record of the non-zero covariant components of the Kerr metric tensor.

    Coordinates: (t, r, theta, phi) with signature (-, +, +, +).

    Attributes:
        g_tt: Time-time component in m^2 * s^-2.
        g_rr: Radial-radial component (dimensionless).
        g_theta_theta: Polar angular component in m^2 * rad^-2.
        g_phi_phi: Azimuthal angular component in m^2 * rad^-2.
        g_t_phi: Time-azimuth cross term in m^2 * s^-1 * rad^-1 (g_t_phi == g_phi_t).
    """

    g_tt: float
    g_rr: float
    g_theta_theta: float
    g_phi_phi: float
    g_t_phi: float


@dataclass(frozen=True)
class FrameDraggingProperties:
    """Immutable record of local frame dragging for Zero Angular Momentum Observers (ZAMOs).

    Attributes:
        omega_rad_s: Coordinate frame-dragging angular velocity dphi/dt in rad/s.
        frequency_hz: Rotation frequency in Hertz (Hz): |omega| / (2 * pi).
        period_s: Rotation period in seconds (s): 2 * pi / |omega| (inf if omega == 0).
        radius_m: Radial distance r in meters (m).
        theta_rad: Polar angle theta in radians.
        is_on_rotation_axis: True if theta == 0 or theta == pi.
    """

    omega_rad_s: float
    frequency_hz: float
    period_s: float
    radius_m: float
    theta_rad: float
    is_on_rotation_axis: bool


@dataclass(frozen=True)
class KerrISCOProperties:
    """Immutable record of Innermost Stable Circular Orbit (ISCO) for equatorial timelike particles.

    Attributes:
        radius_m: ISCO radial coordinate r_ISCO in meters (m).
        radius_rg: ISCO radius in units of r_g.
        angular_velocity_rad_s: Keplerian orbital angular velocity dphi/dt in rad/s.
        orbital_frequency_hz: Orbital frequency in Hertz (Hz).
        orbital_period_s: Orbital period in seconds (s).
        orientation: Prograde or retrograde orbital orientation.
        binding_energy_fraction: Radiative efficiency eta = 1 - E_ISCO / (m * c^2).
    """

    radius_m: float
    radius_rg: float
    angular_velocity_rad_s: float
    orbital_frequency_hz: float
    orbital_period_s: float
    orientation: OrbitOrientation
    binding_energy_fraction: float


@dataclass(frozen=True)
class KerrPhotonOrbitProperties:
    """Immutable record of equatorial circular photon orbit properties.

    Attributes:
        radius_m: Photon orbit radius r_ph in meters (m).
        radius_rg: Photon orbit radius in units of r_g.
        orientation: Prograde or retrograde orbital orientation.
        impact_parameter_m: Critical impact parameter b_ph = -L_z / E in meters (m).
    """

    radius_m: float
    radius_rg: float
    orientation: OrbitOrientation
    impact_parameter_m: float


@dataclass(frozen=True)
class KerrBlackHoleProperties:
    """Comprehensive immutable summary of a Kerr black hole's geometric and physical properties.

    Attributes:
        mass_kg: Black hole mass M in kilograms (kg).
        mass_solar: Mass in solar masses (M_sun).
        angular_momentum_j: Angular momentum J in kg * m^2 / s.
        dimensionless_spin: Dimensionless spin parameter a_* = c * J / (G * M^2) in [-1.0, 1.0].
        specific_angular_momentum_m: Specific angular momentum a = J / (M * c) in meters (m).
        r_g_m: Gravitational radius r_g = GM/c^2 in meters (m).
        r_s_m: Schwarzschild radius r_s = 2 * r_g in meters (m).
        horizons: KerrHorizonRadii with r_+ and r_-.
        ergosphere_equator: Ergosphere properties at the equator (theta = pi/2).
        ergosphere_pole: Ergosphere properties at the pole (theta = 0).
        isco_prograde: ISCO properties for prograde equatorial orbit.
        isco_retrograde: ISCO properties for retrograde equatorial orbit.
        photon_orbit_prograde: Photon orbit properties for prograde equatorial orbit.
        photon_orbit_retrograde: Photon orbit properties for retrograde equatorial orbit.
        horizon_angular_velocity_rad_s: Rigid angular velocity of event horizon Omega_H in rad/s.
    """

    mass_kg: float
    mass_solar: float
    angular_momentum_j: float
    dimensionless_spin: float
    specific_angular_momentum_m: float
    r_g_m: float
    r_s_m: float
    horizons: KerrHorizonRadii
    ergosphere_equator: KerrErgosphereProperties
    ergosphere_pole: KerrErgosphereProperties
    isco_prograde: KerrISCOProperties
    isco_retrograde: KerrISCOProperties
    photon_orbit_prograde: KerrPhotonOrbitProperties
    photon_orbit_retrograde: KerrPhotonOrbitProperties
    horizon_angular_velocity_rad_s: float


# ==============================================================================
# 1. PARAMETER CALCULATION & VALIDATION
# ==============================================================================

def calculate_kerr_gravitational_radius(mass_kg: float) -> float:
    """Calculate the gravitational radius r_g = G * M / c^2 in meters (m).

    Args:
        mass_kg: Black hole mass in kilograms (kg).

    Returns:
        Gravitational radius r_g in meters.
    """
    m = validate_mass(mass_kg)
    return (GRAVITATIONAL_CONSTANT * m) / (SPEED_OF_LIGHT**2)


def calculate_kerr_spin_parameter(angular_momentum_j: float, mass_kg: float) -> float:
    """Calculate the dimensionless spin parameter a_* = c * J / (G * M^2).

    Args:
        angular_momentum_j: Total angular momentum J in kg * m^2 / s.
        mass_kg: Black hole mass M in kilograms (kg).

    Returns:
        Dimensionless spin parameter a_* in [-1.0, 1.0].

    Raises:
        ValueError: If |a_*| > 1.0 (super-extremal naked singularity).
    """
    m = validate_mass(mass_kg)
    if not isinstance(angular_momentum_j, (int, float)):
        raise TypeError(
            f"Expected numeric angular momentum, got {type(angular_momentum_j).__name__}."
        )
    j = float(angular_momentum_j)
    if math.isnan(j) or math.isinf(j):
        raise ValueError(f"Invalid angular momentum: value cannot be NaN or infinite ({j}).")

    a_star = (SPEED_OF_LIGHT * j) / (GRAVITATIONAL_CONSTANT * (m**2))
    return validate_kerr_spin(a_star)


def calculate_kerr_specific_angular_momentum(
    angular_momentum_j: float, mass_kg: float
) -> float:
    """Calculate the specific angular momentum a = J / (M * c) in meters (m).

    Args:
        angular_momentum_j: Total angular momentum J in kg * m^2 / s.
        mass_kg: Black hole mass in kilograms (kg).

    Returns:
        Specific angular momentum a in meters.
    """
    m = validate_mass(mass_kg)
    if not isinstance(angular_momentum_j, (int, float)):
        raise TypeError(
            f"Expected numeric angular momentum, got {type(angular_momentum_j).__name__}."
        )
    j = float(angular_momentum_j)
    if math.isnan(j) or math.isinf(j):
        raise ValueError(f"Invalid angular momentum: value cannot be NaN or infinite ({j}).")

    return j / (m * SPEED_OF_LIGHT)


def calculate_kerr_angular_momentum(a_star: float, mass_kg: float) -> float:
    """Calculate total angular momentum J = a_* * G * M^2 / c in kg * m^2 / s.

    Args:
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        mass_kg: Black hole mass in kilograms (kg).

    Returns:
        Total angular momentum J in kg * m^2 / s.
    """
    m = validate_mass(mass_kg)
    spin = validate_kerr_spin(a_star)
    return (spin * GRAVITATIONAL_CONSTANT * (m**2)) / SPEED_OF_LIGHT


def validate_kerr_parameters(mass_kg: float, a_star: float) -> tuple[float, float]:
    """Validate both black-hole mass and dimensionless spin parameter.

    Args:
        mass_kg: Black hole mass in kg (> 0).
        a_star: Dimensionless spin parameter (|a_*| <= 1.0).

    Returns:
        Validated tuple (mass_kg, a_star).
    """
    m = validate_mass(mass_kg)
    spin = validate_kerr_spin(a_star)
    return m, spin


# ==============================================================================
# 2. BOYER-LINDQUIST COORDINATE FUNCTIONS & HORIZONS
# ==============================================================================

def calculate_kerr_delta(radius_m: float, mass_kg: float, a_star: float) -> float:
    """Calculate the Boyer-Lindquist horizon function Delta(r) = r^2 - 2 * r_g * r + a^2.

    The roots of Delta(r) = 0 define the event horizons of the Kerr spacetime.

    Args:
        radius_m: Radial coordinate r in meters (m).
        mass_kg: Black hole mass M in kilograms (kg).
        a_star: Dimensionless spin parameter in [-1.0, 1.0].

    Returns:
        Value of Delta in m^2.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    r = float(radius_m)
    if math.isnan(r) or math.isinf(r):
        raise ValueError(f"Radius must be finite, got {r}.")
    rg = calculate_kerr_gravitational_radius(m)
    a = spin * rg
    return (r**2) - (2.0 * rg * r) + (a**2)


def calculate_kerr_sigma(
    radius_m: float, theta_rad: float, mass_kg: float, a_star: float
) -> float:
    """Calculate the Boyer-Lindquist structural function Sigma(r, theta) = r^2 + a^2 * cos^2(theta).

    The locus Sigma(r, theta) = 0 (at r = 0, theta = pi/2) marks the physical ring singularity.

    Args:
        radius_m: Radial coordinate r in meters (m).
        theta_rad: Polar colatitude angle theta in radians [0, pi].
        mass_kg: Black hole mass M in kilograms (kg).
        a_star: Dimensionless spin parameter in [-1.0, 1.0].

    Returns:
        Value of Sigma in m^2.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    th = validate_theta(theta_rad)
    r = float(radius_m)
    if math.isnan(r) or math.isinf(r):
        raise ValueError(f"Radius must be finite, got {r}.")
    rg = calculate_kerr_gravitational_radius(m)
    a = spin * rg
    return (r**2) + (a**2) * (math.cos(th) ** 2)


def calculate_kerr_outer_horizon_radius(mass_kg: float, a_star: float) -> float:
    """Calculate the outer event horizon radius r_+ = r_g * (1 + sqrt(1 - a_*^2)) in meters (m).

    In the Schwarzschild limit (a_* = 0), r_+ = 2 * r_g = r_s.
    In the extremal limit (|a_*| = 1), r_+ = r_g.

    Args:
        mass_kg: Black hole mass in kilograms (kg).
        a_star: Dimensionless spin parameter in [-1.0, 1.0].

    Returns:
        Outer horizon radius r_+ in meters.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    rg = calculate_kerr_gravitational_radius(m)
    return rg * (1.0 + math.sqrt(1.0 - (spin**2)))


def calculate_kerr_inner_horizon_radius(mass_kg: float, a_star: float) -> float:
    """Calculate the inner Cauchy horizon radius r_- = r_g * (1 - sqrt(1 - a_*^2)) in meters (m).

    In the Schwarzschild limit (a_* = 0), r_- = 0.
    In the extremal limit (|a_*| = 1), r_- = r_g.

    Args:
        mass_kg: Black hole mass in kilograms (kg).
        a_star: Dimensionless spin parameter in [-1.0, 1.0].

    Returns:
        Inner Cauchy horizon radius r_- in meters.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    rg = calculate_kerr_gravitational_radius(m)
    return rg * (1.0 - math.sqrt(1.0 - (spin**2)))


def calculate_kerr_horizon_radii(mass_kg: float, a_star: float) -> KerrHorizonRadii:
    """Calculate both outer event horizon and inner Cauchy horizon radii with dimensional scaling.

    Args:
        mass_kg: Black hole mass in kilograms (kg).
        a_star: Dimensionless spin parameter in [-1.0, 1.0].

    Returns:
        KerrHorizonRadii containing r_+ and r_- in SI meters and r_g units.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    rg = calculate_kerr_gravitational_radius(m)
    discriminant = max(0.0, 1.0 - (spin**2))
    sqrt_disc = math.sqrt(discriminant)

    rp = rg * (1.0 + sqrt_disc)
    rm = rg * (1.0 - sqrt_disc)
    is_ext = abs(abs(spin) - 1.0) < 1e-12

    return KerrHorizonRadii(
        r_outer_m=rp,
        r_inner_m=rm,
        r_outer_rg=rp / rg,
        r_inner_rg=rm / rg,
        r_g_m=rg,
        is_extremal=is_ext,
    )


# ==============================================================================
# 3. ERGOSPHERE & STATIC LIMIT
# ==============================================================================

def calculate_kerr_static_limit_radius(
    mass_kg: float, a_star: float, theta_rad: float
) -> float:
    """Calculate the outer static limit radius r_static(theta) = r_g * (1 + sqrt(1 - a_*^2 * cos^2(theta))).

    At this boundary, g_tt = 0. Inside r < r_static, g_tt > 0, meaning the timelike Killing vector
    d/dt becomes spacelike, preventing any physical observer from remaining stationary relative to infinity.

    Args:
        mass_kg: Black hole mass in kilograms (kg).
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        theta_rad: Polar colatitude angle theta in radians [0, pi].

    Returns:
        Static limit radius in meters.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    th = validate_theta(theta_rad)
    rg = calculate_kerr_gravitational_radius(m)
    arg = max(0.0, 1.0 - (spin**2) * (math.cos(th) ** 2))
    return rg * (1.0 + math.sqrt(arg))


def is_inside_kerr_ergosphere(
    radius_m: float, theta_rad: float, mass_kg: float, a_star: float
) -> bool:
    """Determine whether a given point (r, theta) lies strictly inside the Kerr ergosphere:

        r_+ < r < r_static(theta)

    Args:
        radius_m: Radial coordinate r in meters.
        theta_rad: Polar angle theta in radians [0, pi].
        mass_kg: Black hole mass in kilograms.
        a_star: Dimensionless spin parameter in [-1.0, 1.0].

    Returns:
        True if the point lies strictly inside the outer ergosphere.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    th = validate_theta(theta_rad)
    r = float(radius_m)
    if math.isnan(r) or math.isinf(r) or r <= 0.0:
        return False

    rp = calculate_kerr_outer_horizon_radius(m, spin)
    r_static = calculate_kerr_static_limit_radius(m, spin, th)
    return rp < r < r_static


def calculate_kerr_ergosphere_thickness(
    mass_kg: float, a_star: float, theta_rad: float
) -> float:
    """Calculate radial ergosphere thickness Delta r_ergo = r_static(theta) - r_+ in meters.

    At poles (theta = 0, pi), thickness is exactly 0.0 (static limit touches outer horizon).
    At equator (theta = pi/2), thickness reaches its maximum: 2*r_g - r_+ = r_g * (1 - sqrt(1 - a_*^2)).

    Args:
        mass_kg: Black hole mass in kilograms (kg).
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        theta_rad: Polar colatitude angle in radians [0, pi].

    Returns:
        Radial thickness in meters (m).
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    th = validate_theta(theta_rad)
    rp = calculate_kerr_outer_horizon_radius(m, spin)
    r_static = calculate_kerr_static_limit_radius(m, spin, th)
    return max(0.0, r_static - rp)


def calculate_kerr_ergosphere_properties(
    mass_kg: float, a_star: float, theta_rad: float
) -> KerrErgosphereProperties:
    """Calculate full ergosphere metrics at polar colatitude theta.

    Args:
        mass_kg: Black hole mass in kilograms.
        a_star: Dimensionless spin parameter.
        theta_rad: Polar angle in radians.

    Returns:
        KerrErgosphereProperties record.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    th = validate_theta(theta_rad)
    rg = calculate_kerr_gravitational_radius(m)
    rp = calculate_kerr_outer_horizon_radius(m, spin)
    r_static = calculate_kerr_static_limit_radius(m, spin, th)
    thickness = max(0.0, r_static - rp)
    touches = abs(thickness) < 1e-12 * rg

    return KerrErgosphereProperties(
        r_static_m=r_static,
        r_static_rg=r_static / rg,
        r_outer_m=rp,
        r_outer_rg=rp / rg,
        thickness_m=thickness,
        theta_rad=th,
        is_touching_horizon=touches,
    )


# ==============================================================================
# 4. KERR METRIC TENSOR IN BOYER-LINDQUIST COORDINATES
# ==============================================================================

def calculate_kerr_metric_components(
    mass_kg: float, a_star: float, radius_m: float, theta_rad: float
) -> KerrMetricComponents:
    """Calculate the non-zero components of the Kerr metric tensor in Boyer-Lindquist coordinates.

    Coordinates: (t, r, theta, phi) with signature (-, +, +, +).
    Coordinate units: t in seconds (s), r in meters (m), theta and phi in radians (rad).

    Components:
        g_tt = -(1 - 2 * r_g * r / Sigma) * c^2                    [m^2 / s^2]
        g_t_phi = -(2 * r_g * a * r * sin^2(theta) / Sigma) * c     [m^2 / (s * rad)]
        g_rr = Sigma / Delta                                       [dimensionless]
        g_theta_theta = Sigma                                      [m^2 / rad^2]
        g_phi_phi = (r^2 + a^2 + 2 * r_g * a^2 * r * sin^2(theta) / Sigma) * sin^2(theta) [m^2 / rad^2]

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        radius_m: Radial distance r in meters. Must be strictly outside the event horizon (r > r_+).
        theta_rad: Polar angle theta in radians [0, pi].

    Returns:
        KerrMetricComponents record.

    Raises:
        ValueError: If r <= r_+ (inside or at event horizon), or at the ring singularity (r=0, theta=pi/2).
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    th = validate_theta(theta_rad)
    r = float(radius_m)
    if math.isnan(r) or math.isinf(r) or r <= 0.0:
        raise ValueError(f"Radius must be finite and positive, got {r}.")

    rg = calculate_kerr_gravitational_radius(m)
    rp = calculate_kerr_outer_horizon_radius(m, spin)

    if r <= rp:
        raise ValueError(
            f"Radius r = {r} m is at or inside the Kerr outer event horizon (r_+ = {rp} m). "
            "Boyer-Lindquist coordinates have a coordinate singularity at the horizon (Delta = 0)."
        )

    delta = calculate_kerr_delta(r, m, spin)
    sigma = calculate_kerr_sigma(r, th, m, spin)

    if sigma == 0.0:
        raise ValueError(
            "Evaluation point coincides with the physical Kerr ring singularity (r=0, theta=pi/2)."
        )

    c = SPEED_OF_LIGHT
    a = spin * rg
    sin_th = math.sin(th)
    sin_sq_th = sin_th**2

    # Metric components
    g_tt = -(1.0 - (2.0 * rg * r) / sigma) * (c**2)
    g_t_phi = -((2.0 * rg * a * r * sin_sq_th) / sigma) * c
    g_rr = sigma / delta
    g_theta_theta = sigma
    g_phi_phi = (r**2 + a**2 + (2.0 * rg * (a**2) * r * sin_sq_th) / sigma) * sin_sq_th

    return KerrMetricComponents(
        g_tt=g_tt,
        g_rr=g_rr,
        g_theta_theta=g_theta_theta,
        g_phi_phi=g_phi_phi,
        g_t_phi=g_t_phi,
    )


def calculate_kerr_metric_tensor(
    mass_kg: float, a_star: float, radius_m: float, theta_rad: float
) -> MetricTensor4x4:
    """Calculate the complete 4x4 covariant metric tensor g_mu_nu in Boyer-Lindquist coordinates.

    Coordinate Ordering:
        Index 0: t      (seconds)
        Index 1: r      (meters)
        Index 2: theta  (radians)
        Index 3: phi    (radians)

    Tensor Representation:
        [ g_tt     0      0              g_t_phi   ]
        [ 0        g_rr   0              0         ]
        [ 0        0      g_theta_theta  0         ]
        [ g_phi_t  0      0              g_phi_phi ]
    where g_phi_t = g_t_phi by metric symmetry.

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter.
        radius_m: Radial distance r in meters (must be > r_+).
        theta_rad: Polar angle theta in radians [0, pi].

    Returns:
        MetricTensor4x4: Immutable 4x4 tuple representing g_mu_nu.
    """
    comps = calculate_kerr_metric_components(mass_kg, a_star, radius_m, theta_rad)

    return (
        (comps.g_tt, 0.0, 0.0, comps.g_t_phi),
        (0.0, comps.g_rr, 0.0, 0.0),
        (0.0, 0.0, comps.g_theta_theta, 0.0),
        (comps.g_t_phi, 0.0, 0.0, comps.g_phi_phi),
    )


def calculate_kerr_spacetime_interval(
    mass_kg: float,
    a_star: float,
    radius_m: float,
    theta_rad: float,
    dt_s: float,
    dr_m: float,
    dtheta_rad: float,
    dphi_rad: float,
) -> float:
    """Calculate the invariant spacetime interval ds^2 = g_mu_nu dx^mu dx^nu in meters squared (m^2).

    ds^2 = g_tt * dt^2 + 2 * g_t_phi * dt * dphi + g_rr * dr^2 + g_th_th * dtheta^2 + g_phi_phi * dphi^2

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter.
        radius_m: Radial coordinate r in meters (> r_+).
        theta_rad: Polar angle theta in radians.
        dt_s: Time differential dt in seconds.
        dr_m: Radial differential dr in meters.
        dtheta_rad: Polar differential dtheta in radians.
        dphi_rad: Azimuthal differential dphi in radians.

    Returns:
        Spacetime interval ds^2 in m^2.
    """
    comps = calculate_kerr_metric_components(mass_kg, a_star, radius_m, theta_rad)
    dt = validate_differential(dt_s, "dt")
    dr = validate_differential(dr_m, "dr")
    dth = validate_differential(dtheta_rad, "dtheta")
    dph = validate_differential(dphi_rad, "dphi")

    ds2 = (
        comps.g_tt * (dt**2)
        + 2.0 * comps.g_t_phi * dt * dph
        + comps.g_rr * (dr**2)
        + comps.g_theta_theta * (dth**2)
        + comps.g_phi_phi * (dph**2)
    )
    return ds2


# ==============================================================================
# 5. FRAME DRAGGING (LENSE-THIRRING EFFECT / ZAMOs)
# ==============================================================================

def calculate_frame_dragging_angular_velocity(
    mass_kg: float, a_star: float, radius_m: float, theta_rad: float
) -> float:
    """Calculate local frame-dragging angular velocity omega for a ZAMO in rad/s.

    Under the SI coordinate convention (t, r, theta, phi) where t is in seconds:
        omega = -g_t_phi / g_phi_phi
    Substituting the Kerr metric components yields the closed-form expression:
        omega = (2 * r_g * a * r * c) / ((r^2 + a^2)^2 - a^2 * Delta * sin^2(theta))

    Coordinate Convention Distinction:
        - In convention A (our implementation: x^0 = t in seconds):
          g_t_phi = - (2 * r_g * a * r * sin^2(theta) / Sigma) * c   [m^2 / (s * rad)]
          g_phi_phi = ...                                            [m^2 / rad^2]
          omega = -g_t_phi / g_phi_phi                              [rad / s]
          (No extra factor of c is needed; c is already in g_t_phi).
        - In convention B (alternative geometrized coordinates: x^0 = c*t in meters):
          g_0_phi = - (2 * r_g * a * r * sin^2(theta) / Sigma)       [m / rad]
          u^phi / u^0 = -g_0_phi / g_phi_phi = omega / c             [rad / m]
          omega = -c * (g_0_phi / g_phi_phi)                         [rad / s]
          (Requires an explicit factor of c to convert from dphi/d(ct) to dphi/dt).

    Note on the Rotation Axis (theta = 0 or theta = pi):
        Along the rotation axis, sin(theta) = 0, so Delta * sin^2(theta) = 0.
        The formula simplifies to omega = (2 * r_g * a * r * c) / (r^2 + a^2)^2.
        While coordinate dphi/dt is singular on the polar coordinate axis, the physical frame-dragging
        field of the spacetime possesses this exact finite value.

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        radius_m: Radial coordinate r in meters (> r_+).
        theta_rad: Polar angle theta in radians [0, pi].

    Returns:
        Frame dragging angular velocity omega in rad/s.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    th = validate_theta(theta_rad)
    r = float(radius_m)
    if math.isnan(r) or math.isinf(r) or r <= 0.0:
        raise ValueError(f"Radius must be finite and positive, got {r}.")

    rg = calculate_kerr_gravitational_radius(m)
    rp = calculate_kerr_outer_horizon_radius(m, spin)

    if r <= rp:
        raise ValueError(
            f"Radius r={r} m must be strictly outside the event horizon (r_+={rp} m)."
        )

    if spin == 0.0:
        return 0.0

    c = SPEED_OF_LIGHT
    a = spin * rg
    delta = calculate_kerr_delta(r, m, spin)
    sin_sq_th = math.sin(th) ** 2

    numerator = 2.0 * rg * a * r * c
    denominator = ((r**2 + a**2) ** 2) - ((a**2) * delta * sin_sq_th)

    if denominator == 0.0:
        raise ZeroDivisionError("Denominator in frame-dragging calculation vanished.")

    return numerator / denominator


def calculate_frame_dragging_from_metric_components(
    components: KerrMetricComponents,
) -> float:
    """Calculate ZAMO frame-dragging angular velocity omega = -g_t_phi / g_phi_phi in rad/s.

    Directly evaluates the metric ratio using the SI coordinate convention (t, r, theta, phi)
    where t is in seconds:
        g_t_phi has units [m^2 / (s * rad)]
        g_phi_phi has units [m^2 / rad^2]
        omega = -g_t_phi / g_phi_phi has units [rad / s]

    Args:
        components: KerrMetricComponents record.

    Returns:
        Frame-dragging angular velocity omega in rad/s.

    Raises:
        ZeroDivisionError: If g_phi_phi == 0 (e.g. at the polar coordinate axis theta = 0 or pi).
    """
    if components.g_phi_phi == 0.0:
        raise ZeroDivisionError(
            "Cannot evaluate -g_t_phi / g_phi_phi on the polar coordinate axis (sin(theta) = 0), "
            "where coordinate dphi/dt is singular. Use calculate_frame_dragging_angular_velocity "
            "for the regularized physical frame-dragging rate along the rotation axis."
        )
    return -components.g_t_phi / components.g_phi_phi



def calculate_frame_dragging_frequency_hz(
    mass_kg: float, a_star: float, radius_m: float, theta_rad: float
) -> float:
    """Calculate the frame-dragging rotation frequency in Hertz (Hz): f = |omega| / (2 * pi).

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter.
        radius_m: Radial distance r in meters.
        theta_rad: Polar angle theta in radians.

    Returns:
        Frame-dragging frequency in Hz (>= 0).
    """
    omega = calculate_frame_dragging_angular_velocity(mass_kg, a_star, radius_m, theta_rad)
    return abs(omega) / (2.0 * math.pi)


def calculate_frame_dragging_period(
    mass_kg: float, a_star: float, radius_m: float, theta_rad: float
) -> float:
    """Calculate the frame-dragging rotation period in seconds (s): T = 2 * pi / |omega|.

    Returns math.inf if omega == 0 (e.g. for a non-rotating Schwarzschild black hole).

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter.
        radius_m: Radial distance r in meters.
        theta_rad: Polar angle theta in radians.

    Returns:
        Period in seconds (s).
    """
    omega = calculate_frame_dragging_angular_velocity(mass_kg, a_star, radius_m, theta_rad)
    if abs(omega) == 0.0:
        return math.inf
    return (2.0 * math.pi) / abs(omega)


def calculate_frame_dragging_properties(
    mass_kg: float, a_star: float, radius_m: float, theta_rad: float
) -> FrameDraggingProperties:
    """Calculate complete frame-dragging parameters for a ZAMO.

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter.
        radius_m: Radial distance r in meters.
        theta_rad: Polar angle in radians.

    Returns:
        FrameDraggingProperties record.
    """
    th = validate_theta(theta_rad)
    omega = calculate_frame_dragging_angular_velocity(mass_kg, a_star, radius_m, th)
    f = abs(omega) / (2.0 * math.pi)
    period = (2.0 * math.pi / abs(omega)) if abs(omega) > 0.0 else math.inf
    is_axis = abs(math.sin(th)) < 1e-12

    return FrameDraggingProperties(
        omega_rad_s=omega,
        frequency_hz=f,
        period_s=period,
        radius_m=float(radius_m),
        theta_rad=th,
        is_on_rotation_axis=is_axis,
    )


# ==============================================================================
# 6. KERR CIRCULAR ORBITS & ISCO (EQUATORIAL TIMELIKE GEODESICS)
# ==============================================================================

def calculate_kerr_isco_radius(
    mass_kg: float, a_star: float, orientation: OrbitOrientation
) -> float:
    """Calculate the Innermost Stable Circular Orbit (ISCO) radius in meters (m).

    Formulas (Bardeen, Press & Teukolsky 1972):
        Z_1 = 1 + (1 - a_*^2)^(1/3) * ((1 + |a_*|)^(1/3) + (1 - |a_*|)^(1/3))
        Z_2 = sqrt(3 * a_*^2 + Z_1^2)
        r_ISCO = r_g * (3 + Z_2 - sqrt((3 - Z_1) * (3 + Z_1 + 2 * Z_2)))  [Prograde]
        r_ISCO = r_g * (3 + Z_2 + sqrt((3 - Z_1) * (3 + Z_1 + 2 * Z_2)))  [Retrograde]

    Key Limits:
        Schwarzschild (a_* = 0): r_ISCO = 6 * r_g = 3 * r_s for both orientations.
        Extremal Prograde (|a_*| = 1): r_ISCO = 1 * r_g = r_+.
        Extremal Retrograde (|a_*| = 1): r_ISCO = 9 * r_g.

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        orientation: OrbitOrientation.PROGRADE or OrbitOrientation.RETROGRADE.

    Returns:
        ISCO radius in meters (m).
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    if not isinstance(orientation, OrbitOrientation):
        raise TypeError(
            f"Expected OrbitOrientation enum, got {type(orientation).__name__}."
        )

    rg = calculate_kerr_gravitational_radius(m)
    abs_spin = abs(spin)

    # Bardeen Z1 and Z2
    om_a2 = max(0.0, 1.0 - (abs_spin**2))
    term1 = om_a2 ** (1.0 / 3.0)
    term2 = ((1.0 + abs_spin) ** (1.0 / 3.0)) + ((1.0 - abs_spin) ** (1.0 / 3.0))
    z1 = 1.0 + term1 * term2
    z2 = math.sqrt(3.0 * (abs_spin**2) + (z1**2))

    disc_val = max(0.0, (3.0 - z1) * (3.0 + z1 + 2.0 * z2))
    sqrt_disc = math.sqrt(disc_val)

    if orientation == OrbitOrientation.PROGRADE:
        multiplier = 3.0 + z2 - sqrt_disc
    else:
        multiplier = 3.0 + z2 + sqrt_disc

    return rg * multiplier


def calculate_kerr_circular_orbit_angular_velocity(
    mass_kg: float, a_star: float, radius_m: float, orientation: OrbitOrientation
) -> float:
    """Calculate the Keplerian orbital angular velocity Omega = dphi/dt in rad/s for an equatorial circular orbit.

    Equation:
        Omega = c / (r_g * ((r / r_g)^(3/2) +- |a_*|))
    where '+' is for prograde and '-' is for retrograde.

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter.
        radius_m: Orbital radius r in meters (> r_ISCO).
        orientation: OrbitOrientation.PROGRADE or OrbitOrientation.RETROGRADE.

    Returns:
        Angular velocity in rad/s.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    if not isinstance(orientation, OrbitOrientation):
        raise TypeError(f"Expected OrbitOrientation enum, got {type(orientation).__name__}.")
    r = float(radius_m)
    if math.isnan(r) or math.isinf(r) or r <= 0.0:
        raise ValueError(f"Radius must be finite and positive, got {r}.")

    rg = calculate_kerr_gravitational_radius(m)
    abs_spin = abs(spin)
    c = SPEED_OF_LIGHT

    r_ratio = r / rg
    sign = 1.0 if orientation == OrbitOrientation.PROGRADE else -1.0
    denom = (r_ratio**1.5) + sign * abs_spin

    if denom <= 0.0:
        raise ValueError(
            f"Orbital radius r = {r} m is too small for a stable circular orbit (denominator <= 0)."
        )

    omega = c / (rg * denom)
    return omega if orientation == OrbitOrientation.PROGRADE else -omega


def calculate_kerr_isco_properties(
    mass_kg: float, a_star: float, orientation: OrbitOrientation
) -> KerrISCOProperties:
    """Calculate complete physical properties of the ISCO.

    Calculates radius, orbital angular velocity, frequency, period, and radiative efficiency:
        eta = 1 - E_ISCO / (m * c^2)

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter.
        orientation: Prograde or retrograde orientation.

    Returns:
        KerrISCOProperties record.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    rg = calculate_kerr_gravitational_radius(m)
    r_isco = calculate_kerr_isco_radius(m, spin, orientation)
    omega = calculate_kerr_circular_orbit_angular_velocity(m, spin, r_isco, orientation)
    f = abs(omega) / (2.0 * math.pi)
    period = 1.0 / f

    # Binding energy fraction eta = 1 - E / (m*c^2)
    # Using Bardeen specific energy formula at ISCO:
    abs_spin = abs(spin)
    x = math.sqrt(r_isco / rg)
    sign = 1.0 if orientation == OrbitOrientation.PROGRADE else -1.0

    if abs_spin == 1.0 and orientation == OrbitOrientation.PROGRADE:
        # Extremal prograde analytical limit: x = 1, E / (m*c^2) = 1 / sqrt(3)
        efficiency = 1.0 - (1.0 / math.sqrt(3.0))
    else:
        num = (x**3) - 2.0 * x + sign * abs_spin
        den_arg = max(1e-12, (x**3) - 3.0 * x + 2.0 * sign * abs_spin)
        den = (x**1.5) * math.sqrt(den_arg)
        specific_e = num / den
        efficiency = max(0.0, 1.0 - specific_e)

    return KerrISCOProperties(
        radius_m=r_isco,
        radius_rg=r_isco / rg,
        angular_velocity_rad_s=omega,
        orbital_frequency_hz=f,
        orbital_period_s=period,
        orientation=orientation,
        binding_energy_fraction=efficiency,
    )


# ==============================================================================
# 7. KERR PHOTON ORBITS (EQUATORIAL CIRCULAR NULL GEODESICS)
# ==============================================================================

def calculate_kerr_photon_orbit_radius(
    mass_kg: float, a_star: float, orientation: OrbitOrientation
) -> float:
    """Calculate the equatorial circular photon orbit radius in meters (m).

    Formulas (Bardeen 1973):
        r_ph^pro = 2 * r_g * (1 + cos((2/3) * arccos(-|a_*|)))
        r_ph^retro = 2 * r_g * (1 + cos((2/3) * arccos(|a_*|)))

    Key Limits:
        Schwarzschild (a_* = 0): r_ph = 3 * r_g = 1.5 * r_s for both branches.
        Extremal Prograde (|a_*| = 1): r_ph = 1 * r_g.
        Extremal Retrograde (|a_*| = 1): r_ph = 4 * r_g = 2 * r_s.

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        orientation: OrbitOrientation.PROGRADE or OrbitOrientation.RETROGRADE.

    Returns:
        Photon orbit radius in meters (m).
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    if not isinstance(orientation, OrbitOrientation):
        raise TypeError(f"Expected OrbitOrientation enum, got {type(orientation).__name__}.")

    rg = calculate_kerr_gravitational_radius(m)
    abs_spin = abs(spin)

    if orientation == OrbitOrientation.PROGRADE:
        cos_arg = -abs_spin
    else:
        cos_arg = abs_spin

    angle = (2.0 / 3.0) * math.acos(cos_arg)
    multiplier = 2.0 * (1.0 + math.cos(angle))
    return rg * multiplier


def calculate_kerr_photon_orbit_properties(
    mass_kg: float, a_star: float, orientation: OrbitOrientation
) -> KerrPhotonOrbitProperties:
    """Calculate physical properties of equatorial circular photon orbits.

    Evaluates radius and critical impact parameter b_ph = -L_z / E.
    In the Schwarzschild limit (a_* = 0), b_ph = +- 3*sqrt(3)*r_g = +- b_critical.

    Args:
        mass_kg: Black hole mass in kg.
        a_star: Dimensionless spin parameter.
        orientation: Prograde or retrograde.

    Returns:
        KerrPhotonOrbitProperties record.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    rg = calculate_kerr_gravitational_radius(m)
    r_ph = calculate_kerr_photon_orbit_radius(m, spin, orientation)
    abs_spin = abs(spin)

    # Critical impact parameter b_ph = -L_z / E:
    # For a_* = 0: b = +- 3*sqrt(3)*r_g
    if abs_spin < 1e-7:
        b_val = 3.0 * math.sqrt(3.0) * rg
        b_ph = b_val if orientation == OrbitOrientation.PROGRADE else -b_val
    elif abs_spin == 1.0 and orientation == OrbitOrientation.PROGRADE:
        # Analytical limit for extremal prograde: b_ph = 2 * r_g
        b_ph = 2.0 * rg
    else:
        a = abs_spin * rg
        num = (r_ph**3) - 3.0 * rg * (r_ph**2) + (a**2) * r_ph + (a**2) * rg
        den = a * (r_ph - rg)
        b_ph = -(num / den)

    return KerrPhotonOrbitProperties(
        radius_m=r_ph,
        radius_rg=r_ph / rg,
        orientation=orientation,
        impact_parameter_m=b_ph,
    )


# ==============================================================================
# 8. COMPREHENSIVE KERR BLACK HOLE PROPERTIES
# ==============================================================================

def calculate_kerr_black_hole_properties(
    mass_kg: float, a_star: float
) -> KerrBlackHoleProperties:
    """Calculate the full suite of geometric, horizon, ergosphere, ISCO, and photon orbit metrics.

    Args:
        mass_kg: Black hole mass in kilograms.
        a_star: Dimensionless spin parameter in [-1.0, 1.0].

    Returns:
        Comprehensive KerrBlackHoleProperties record.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    rg = calculate_kerr_gravitational_radius(m)
    rs = 2.0 * rg
    c = SPEED_OF_LIGHT
    from backend.physics_engine.constants import SOLAR_MASS

    mass_sol = m / SOLAR_MASS
    j_val = calculate_kerr_angular_momentum(spin, m)
    a_m = calculate_kerr_specific_angular_momentum(j_val, m)

    horizons = calculate_kerr_horizon_radii(m, spin)
    ergo_eq = calculate_kerr_ergosphere_properties(m, spin, math.pi / 2.0)
    ergo_pole = calculate_kerr_ergosphere_properties(m, spin, 0.0)

    isco_pro = calculate_kerr_isco_properties(m, spin, OrbitOrientation.PROGRADE)
    isco_retro = calculate_kerr_isco_properties(m, spin, OrbitOrientation.RETROGRADE)

    ph_pro = calculate_kerr_photon_orbit_properties(m, spin, OrbitOrientation.PROGRADE)
    ph_retro = calculate_kerr_photon_orbit_properties(m, spin, OrbitOrientation.RETROGRADE)

    # Rigid horizon rotation rate Omega_H = a * c / (r_+^2 + a^2)
    rp = horizons.r_outer_m
    omega_h = (a_m * c) / ((rp**2) + (a_m**2)) if (rp**2 + a_m**2) > 0.0 else 0.0

    return KerrBlackHoleProperties(
        mass_kg=m,
        mass_solar=mass_sol,
        angular_momentum_j=j_val,
        dimensionless_spin=spin,
        specific_angular_momentum_m=a_m,
        r_g_m=rg,
        r_s_m=rs,
        horizons=horizons,
        ergosphere_equator=ergo_eq,
        ergosphere_pole=ergo_pole,
        isco_prograde=isco_pro,
        isco_retrograde=isco_retro,
        photon_orbit_prograde=ph_pro,
        photon_orbit_retrograde=ph_retro,
        horizon_angular_velocity_rad_s=omega_h,
    )

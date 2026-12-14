"""Photon sphere and null geodesic analytical calculations for Schwarzschild spacetime.

This module models photon (massless particle) trajectories in the exterior
geometry of an idealized Schwarzschild black hole:
- Static, spherically symmetric vacuum spacetime (Birkhoff's theorem).
- Non-rotating (angular momentum J = 0, spin a = 0).
- Uncharged (electric charge Q = 0).
- Geometric optics approximation (test photons with zero back-reaction).
- Incoming photons originating from asymptotic infinity (r -> inf).

Key physical concepts implemented:
1. Critical Impact Parameter (b_critical):
   The threshold perpendicular offset from infinity dividing photon capture from scattering.
   b_critical = (3 * sqrt(3) / 2) * r_s = 3 * sqrt(3) * G * M / c^2.
   Note: The impact parameter b at infinity is distinct from the physical coordinate
   radius of the photon sphere (r_ph = 1.5 * r_s).

2. Null Geodesic Effective Potential U(r):
   In the equatorial plane (theta = pi/2), the radial geodesic equation for null
   rays (ds^2 = 0) parameterised by affine parameter lambda and constants of motion
   energy E and angular momentum L is:
       (1 / L^2) * (dr / dlambda)^2 + U(r) = 1 / b^2
   where:
       U(r) = (1 - r_s / r) / r^2 = 1 / r^2 - r_s / r^3  [units: m^-2]
       b = c * L / E  [impact parameter in meters]

3. Potential Maximum (U_max):
   U(r) attains its global maximum precisely at the photon sphere radius r_ph = 1.5 * r_s:
       U_max = U(r_ph) = 4 / (27 * r_s^2) = 1 / b_critical^2

4. Light Trajectory Classification:
   - b < b_critical (1 - tol): CAPTURED (plunges across the event horizon r_s into the singularity)
   - |b - b_critical| <= tol * b_critical: CRITICAL (asymptotically spirals towards unstable r_ph)
   - b > b_critical (1 + tol): SCATTERED (deflected back out to spatial infinity)
"""

from __future__ import annotations

from enum import Enum
import math
from typing import Final

from backend.physics_engine.schwarzschild import (
    METERS_TO_KILOMETERS,
    calculate_schwarzschild_radius,
)
from backend.physics_engine.units import (
    validate_finite_positive,
    validate_impact_parameter,
    validate_mass,
    validate_stationary_radius,
)

# Theoretical ratio of critical impact parameter to Schwarzschild radius:
# b_critical / r_s = (3 * sqrt(3)) / 2 approx 2.598076211353316
CRITICAL_IMPACT_PARAMETER_RATIO: Final[float] = (3.0 * math.sqrt(3.0)) / 2.0

# Default dimensionless relative tolerance for trajectory classification
DEFAULT_TRAJECTORY_TOLERANCE: Final[float] = 1e-5


class LightTrajectoryType(str, Enum):
    """Classification of an incoming null geodesic (light ray) from infinity.

    Attributes:
        CAPTURED: The impact parameter is less than the critical threshold (b < b_critical).
                  The photon surmounts the centrifugal potential barrier and plunges
                  across the event horizon into the central singularity.
        CRITICAL: The impact parameter matches b_critical within numerical tolerance.
                  The photon asymptotically winds around the unstable circular orbit
                  at the photon sphere (r_ph = 1.5 * r_s).
        SCATTERED: The impact parameter exceeds the critical threshold (b > b_critical).
                   The photon encounters a classical turning point (dr/dlambda = 0)
                   at a radius r > r_ph and deflects back to infinity.
    """

    CAPTURED = "CAPTURED"
    CRITICAL = "CRITICAL"
    SCATTERED = "SCATTERED"


def calculate_critical_impact_parameter(mass_kg: float) -> float:
    """Calculate the critical impact parameter in meters for an incoming photon.

    The critical impact parameter b_critical is the minimum perpendicular offset
    from the black hole's line of center at infinity required for a photon to avoid
    gravitational capture:
        b_critical = (3 * sqrt(3) / 2) * r_s = 3 * sqrt(3) * G * M / c^2

    IMPORTANT PHYSICAL DISTINCTION:
    The impact parameter b_critical is NOT the radius of the photon sphere:
    - Photon sphere radius: r_ph = 1.5 * r_s = 3 * G * M / c^2 (coordinate radius).
    - Critical impact parameter: b_critical = (3 * sqrt(3) / 2) * r_s approx 2.598 * r_s
      = sqrt(3) * r_ph approx 1.732 * r_ph.
    b_critical is defined asymptotically at spatial infinity (r -> inf), accounting
    for the cumulative gravitational focusing and spacetime curvature experienced by
    the photon along its trajectory.

    Args:
        mass_kg: Gravitating mass of the black hole in kilograms (kg).
                 Must be strictly positive and finite.

    Returns:
        Critical impact parameter in meters (m).

    Raises:
        TypeError: If mass_kg is not numeric.
        ValueError: If mass_kg is NaN, infinite, zero, or negative.
    """
    rs = calculate_schwarzschild_radius(mass_kg)
    return CRITICAL_IMPACT_PARAMETER_RATIO * rs


def calculate_critical_impact_parameter_km(mass_kg: float) -> float:
    """Calculate the critical impact parameter in kilometers for an incoming photon.

    Args:
        mass_kg: Gravitating mass of the black hole in kilograms (kg).
                 Must be strictly positive and finite.

    Returns:
        Critical impact parameter in kilometers (km).

    Raises:
        TypeError: If mass_kg is not numeric.
        ValueError: If mass_kg is NaN, infinite, zero, or negative.
    """
    return calculate_critical_impact_parameter(mass_kg) * METERS_TO_KILOMETERS


def calculate_null_geodesic_effective_potential(
    mass_kg: float, radius_m: float
) -> float:
    """Calculate the effective potential U(r) for null geodesics in Schwarzschild geometry.

    For null geodesics (ds^2 = 0) in the equatorial plane, the radial equation of motion is:
        (1 / L^2) * (dr / dlambda)^2 + U(r) = 1 / b^2
    where:
        U(r) = (1 - r_s / r) / r^2 = (1 / r^2) - (r_s / r^3)

    Physical characteristics:
    - U(r) has units of inverse square meters (m^-2).
    - At the event horizon (r = r_s): U(r_s) = 0.
    - At the photon sphere (r = 1.5 * r_s): U(r) reaches its global maximum U_max = 4 / (27 * r_s^2).
    - At spatial infinity (r -> inf): U(r) -> 0 asymptotically as 1 / r^2.
    - Because U''(1.5 * r_s) < 0, the maximum represents an unstable equilibrium.

    Args:
        mass_kg: Gravitating mass of the black hole in kilograms (kg).
        radius_m: Radial coordinate in meters (m). Must be strictly outside
                  the event horizon (radius_m > r_s).

    Returns:
        Effective potential U(r) in units of m^-2.

    Raises:
        TypeError: If mass_kg or radius_m is not numeric.
        ValueError: If mass_kg is non-positive or non-finite, or if radius_m <= r_s.
    """
    rs = calculate_schwarzschild_radius(mass_kg)
    r = validate_stationary_radius(radius_m, rs)

    return (1.0 - rs / r) / (r**2)


def calculate_photon_sphere_potential_maximum(mass_kg: float) -> float:
    """Calculate the exact analytical maximum of the null geodesic effective potential.

    Differentiating U(r) = (1 / r^2) - (r_s / r^3) with respect to r gives:
        dU / dr = -2 / r^3 + 3 * r_s / r^4 = (3 * r_s - 2 * r) / r^4
    Setting dU / dr = 0 yields the photon sphere radius:
        r_ph = 1.5 * r_s

    Substituting r_ph into U(r) yields the exact potential peak:
        U_max = U(1.5 * r_s) = (1 - 1 / 1.5) / (1.5 * r_s)^2
              = (1/3) / ( (9/4) * r_s^2 ) = 4 / (27 * r_s^2)

    Note the exact physical correspondence with the critical impact parameter:
        1 / b_critical^2 = 1 / [ (3 * sqrt(3) / 2 * r_s)^2 ] = 1 / ( (27/4) * r_s^2 )
                         = 4 / (27 * r_s^2) = U_max

    Args:
        mass_kg: Gravitating mass of the black hole in kilograms (kg).
                 Must be strictly positive and finite.

    Returns:
        Maximum value of the effective potential in units of m^-2.

    Raises:
        TypeError: If mass_kg is not numeric.
        ValueError: If mass_kg is NaN, infinite, zero, or negative.
    """
    rs = calculate_schwarzschild_radius(mass_kg)
    return 4.0 / (27.0 * (rs**2))


def classify_light_trajectory(
    mass_kg: float,
    impact_parameter_m: float,
    tolerance: float = DEFAULT_TRAJECTORY_TOLERANCE,
) -> LightTrajectoryType:
    """Classify the fate of an incoming photon from infinity by its impact parameter.

    In the Schwarzschild exterior spacetime, an incoming null geodesic from infinity
    with impact parameter b = c * L / E encounters the effective potential barrier U(r).
    Since the radial kinetic term is (1/L^2)(dr/dlambda)^2 = 1/b^2 - U(r) >= 0:
    - If 1/b^2 > U_max  <=>  b < b_critical:
      The photon has energy sufficient to overcome the potential barrier at r_ph.
      There is no turning point; the photon crosses r_s and is CAPTURED.
    - If 1/b^2 = U_max  <=>  b == b_critical (within numerical tolerance):
      The photon approaches the unstable circular orbit at r_ph asymptotically as
      affine parameter lambda -> inf. This is the CRITICAL trajectory.
    - If 1/b^2 < U_max  <=>  b > b_critical:
      The photon encounters a classical radial turning point where 1/b^2 = U(r_turn)
      at r_turn > r_ph, and is SCATTERED back out to infinity.

    Args:
        mass_kg: Gravitating mass of the black hole in kilograms (kg).
        impact_parameter_m: Perpendicular impact parameter at infinity in meters (m).
                            Must be strictly positive and finite.
        tolerance: Relative tolerance threshold |b - b_critical| / b_critical
                   used for identifying the critical boundary. Defaults to 1e-5.

    Returns:
        LightTrajectoryType (CAPTURED, CRITICAL, or SCATTERED).

    Raises:
        TypeError: If any argument is not numeric.
        ValueError: If inputs are non-positive, non-finite, or tolerance is negative/non-finite.
    """
    m = validate_mass(mass_kg)
    b = validate_impact_parameter(impact_parameter_m)
    tol = validate_finite_positive(tolerance, "tolerance", "dimensionless")

    b_crit = calculate_critical_impact_parameter(m)

    # Relative difference test for critical orbit
    if abs(b - b_crit) <= tol * b_crit:
        return LightTrajectoryType.CRITICAL

    if b < b_crit:
        return LightTrajectoryType.CAPTURED

    return LightTrajectoryType.SCATTERED


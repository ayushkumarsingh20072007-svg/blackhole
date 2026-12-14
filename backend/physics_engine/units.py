"""Validation helpers and unit checks for relativistic physics calculations.

Ensures all input quantities are mathematically valid, physical, finite,
and strictly conform to SI unit requirements before performing spacetime evaluations.
"""

from __future__ import annotations

import math


def validate_finite_positive(value: float, name: str, unit: str) -> float:
    """Validate that a numeric value is finite, not NaN, and strictly positive (> 0).

    Args:
        value: Numeric value to validate.
        name: Human-readable parameter name for descriptive error messages.
        unit: SI unit for context in error messages.

    Returns:
        The validated float value.

    Raises:
        TypeError: If value is not a float or integer.
        ValueError: If value is NaN, infinite, or less than or equal to zero.
    """
    if not isinstance(value, (int, float)):
        raise TypeError(
            f"Invalid type for {name}: expected float or int, got {type(value).__name__}."
        )

    val = float(value)

    if math.isnan(val):
        raise ValueError(f"Invalid {name}: value cannot be NaN (not-a-number).")

    if math.isinf(val):
        raise ValueError(
            f"Invalid {name}: value cannot be infinite ({val})."
        )

    if val <= 0.0:
        raise ValueError(
            f"Invalid {name}: must be strictly positive (> 0 {unit}), got {val} {unit}."
        )

    return val


def validate_mass(mass: float) -> float:
    """Validate that a mass parameter is finite and strictly positive.

    In General Relativity and classical astrophysics, mass M represents the
    gravitating matter-energy source in kilograms (kg). It must be strictly positive.

    Args:
        mass: Gravitating mass in kilograms (kg).

    Returns:
        Validated mass as a float in kg.

    Raises:
        TypeError: If mass is not a float or integer.
        ValueError: If mass is NaN, infinite, zero, or negative.
    """
    return validate_finite_positive(mass, "mass", "kg")


def validate_radius(radius: float) -> float:
    """Validate that a radial coordinate is finite and strictly positive.

    In Schwarzschild coordinates, the radial coordinate r represents the areal
    radius in meters (m), where the area of a sphere of constant (t, r) is 4 * pi * r^2.
    It must be strictly positive.

    Args:
        radius: Radial coordinate in meters (m).

    Returns:
        Validated radius as a float in meters.

    Raises:
        TypeError: If radius is not a float or integer.
        ValueError: If radius is NaN, infinite, zero, or negative.
    """
    return validate_finite_positive(radius, "radius", "m")


def validate_stationary_radius(radius: float, rs: float) -> float:
    """Validate that a radial coordinate is strictly outside the Schwarzschild event horizon.

    A stationary (static) observer with 4-velocity parallel to the timelike Killing vector
    d/dt can only exist in the exterior domain where r > r_s. At or inside the event horizon
    (r <= r_s), the Killing vector becomes null or spacelike; no physical observer can
    remain at a fixed radial coordinate.

    Args:
        radius: Radial coordinate of the observer in meters (m).
        rs: Schwarzschild event horizon radius in meters (m).

    Returns:
        Validated radius in meters (m).

    Raises:
        ValueError: If radius is less than or equal to the Schwarzschild radius.
    """
    r_val = validate_radius(radius)
    rs_val = validate_finite_positive(rs, "Schwarzschild radius", "m")

    if r_val <= rs_val:
        raise ValueError(
            f"Radial position r={r_val} m is at or within the Schwarzschild event horizon "
            f"(r_s={rs_val} m). A stationary observer cannot exist at or inside r <= r_s "
            "because the metric Killing vector is not timelike."
        )

    return r_val


def validate_time_interval(time_val: float, name: str = "time interval") -> float:
    """Validate that an elapsed time interval in seconds is finite, non-NaN, and non-negative (>= 0).

    Args:
        time_val: Time interval in seconds (s).
        name: Parameter name for descriptive error reporting.

    Returns:
        Validated time as a float in seconds.

    Raises:
        TypeError: If time_val is not numeric.
        ValueError: If time_val is negative, NaN, or infinite.
    """
    if not isinstance(time_val, (int, float)):
        raise TypeError(
            f"Expected numeric {name}, got {type(time_val).__name__}."
        )
    t = float(time_val)
    if math.isnan(t):
        raise ValueError(f"Invalid {name}: cannot be NaN.")
    if math.isinf(t):
        raise ValueError(f"Invalid {name}: cannot be infinite.")
    if t < 0.0:
        raise ValueError(f"Invalid {name}: cannot be negative, got {t} s.")
    return t


def validate_theta(theta_rad: float) -> float:
    """Validate that polar angle theta is numeric, finite, and in the closed interval [0, pi] radians.

    Args:
        theta_rad: Polar angle coordinate in radians.

    Returns:
        Validated polar angle as a float in radians.

    Raises:
        TypeError: If theta_rad is not numeric.
        ValueError: If theta_rad is NaN, infinite, or outside [0, pi].
    """
    if not isinstance(theta_rad, (int, float)):
        raise TypeError(
            f"Expected numeric theta, got {type(theta_rad).__name__}."
        )
    th = float(theta_rad)
    if math.isnan(th):
        raise ValueError("Invalid theta: value cannot be NaN.")
    if math.isinf(th):
        raise ValueError(f"Invalid theta: value cannot be infinite ({th}).")
    if th < 0.0 or th > math.pi:
        raise ValueError(
            f"Invalid theta: must be within the polar domain [0, pi] radians (0 to ~3.14159), got {th} rad."
        )
    return th


def validate_differential(diff_val: float, name: str) -> float:
    """Validate that a coordinate differential (dt, dr, dtheta, dphi) is numeric and finite.

    Unlike coordinates or intervals, coordinate displacements can be positive, zero, or negative.

    Args:
        diff_val: Differential value.
        name: Human-readable differential name for error context.

    Returns:
        Validated differential as a float.

    Raises:
        TypeError: If diff_val is not numeric.
        ValueError: If diff_val is NaN or infinite.
    """
    if not isinstance(diff_val, (int, float)):
        raise TypeError(
            f"Expected numeric differential {name}, got {type(diff_val).__name__}."
        )
    d = float(diff_val)
    if math.isnan(d):
        raise ValueError(f"Invalid differential {name}: cannot be NaN.")
    if math.isinf(d):
        raise ValueError(f"Invalid differential {name}: cannot be infinite ({d}).")
    return d


def validate_impact_parameter(impact_parameter_m: float) -> float:
    """Validate that an impact parameter is numeric, finite, and strictly positive (> 0).

    In relativistic scattering and null geodesics, the impact parameter b = c * L / E
    represents the perpendicular distance at infinity between the photon trajectory's
    asymptote and the parallel line intersecting the black hole singularity.

    Args:
        impact_parameter_m: Impact parameter in meters (m).

    Returns:
        Validated impact parameter as a float in meters.

    Raises:
        TypeError: If impact_parameter_m is not numeric.
        ValueError: If impact_parameter_m is NaN, infinite, zero, or negative.
    """
    return validate_finite_positive(impact_parameter_m, "impact parameter", "m")


def validate_velocity_dispersion(velocity_dispersion_m_s: float) -> float:
    """Validate that a velocity dispersion sigma_v is numeric, finite, and strictly positive (> 0).

    In galactic astrophysics and the Singular Isothermal Sphere (SIS) model,
    sigma_v represents the one-dimensional line-of-sight velocity dispersion of stars
    or dark matter particles in meters per second (m/s).

    Args:
        velocity_dispersion_m_s: 1D velocity dispersion in meters per second (m/s).

    Returns:
        Validated velocity dispersion as a float in m/s.

    Raises:
        TypeError: If velocity_dispersion_m_s is not numeric.
        ValueError: If velocity_dispersion_m_s is NaN, infinite, zero, or negative.
    """
    return validate_finite_positive(velocity_dispersion_m_s, "velocity dispersion", "m/s")


def validate_kerr_spin(a_star: float) -> float:
    """Validate that dimensionless spin parameter a_star satisfies |a_*| <= 1.0.

    In General Relativity, a regular Kerr black hole requires 0 <= |a_*| <= 1.0.
    Values with |a_*| > 1.0 describe a super-extremal naked singularity without an event horizon.

    Args:
        a_star: Dimensionless spin parameter c * J / (G * M^2).

    Returns:
        Validated spin parameter as a float.

    Raises:
        TypeError: If a_star is not numeric.
        ValueError: If a_star is NaN, infinite, or |a_star| > 1.0.
    """
    if not isinstance(a_star, (int, float)):
        raise TypeError(
            f"Expected numeric spin parameter a_star, got {type(a_star).__name__}."
        )
    val = float(a_star)
    if math.isnan(val):
        raise ValueError("Invalid spin parameter a_star: value cannot be NaN.")
    if math.isinf(val):
        raise ValueError(f"Invalid spin parameter a_star: value cannot be infinite ({val}).")
    if abs(val) > 1.0:
        raise ValueError(
            f"Super-extremal Kerr spin |a_*| = {abs(val)} > 1.0 is unphysical for a black hole "
            "(naked singularity). Spin magnitude must satisfy 0 <= |a_*| <= 1.0."
        )
    return val




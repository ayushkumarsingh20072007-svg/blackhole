"""Gravitational time dilation in Schwarzschild spacetime.

In General Relativity, time runs at different rates depending on the local
gravitational potential. In the static, spherically symmetric Schwarzschild
metric, the invariant spacetime line element is:
    ds^2 = -(1 - r_s / r) * c^2 * dt^2 + (1 - r_s / r)^(-1) * dr^2 + r^2 * dOmega^2

For an observer remaining stationary at a fixed spatial position (dr = dtheta = dphi = 0),
the proper time dtau measured on their own wristwatch relates to the coordinate time dt
(the time measured by a clock infinitely far away where gravity vanishes) by:
    dtau / dt = sqrt(1 - r_s / r)

Physical Interpretation and Domain:
- As r -> infinity, factor -> 1.0 (clocks tick at the rate of flat Minkowski spacetime).
- As r -> r_s from above, factor -> 0.0 (gravitational red shift approaches infinity).
- At r = r_s (the event horizon), g_00 = -(1 - r_s / r) vanishes. The timelike Killing
  vector field d/dt becomes null. It is physically impossible for any observer with mass
  or even light to remain stationary at r = r_s; stationary observers can only exist in the
  exterior domain r > r_s.
- For r < r_s, the radial coordinate r becomes timelike, forcing all matter toward the
  singularity at r = 0.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius
from backend.physics_engine.units import (
    validate_mass,
    validate_stationary_radius,
    validate_time_interval,
)


class ClockRateComparison(NamedTuple):
    """Container for time dilation factors of two stationary observers outside the same black hole.

    Attributes:
        factor_1: Gravitational time dilation factor (dtau_1 / dt) for observer 1.
        factor_2: Gravitational time dilation factor (dtau_2 / dt) for observer 2.
    """

    factor_1: float
    factor_2: float

    @property
    def relative_clock_rate(self) -> float:
        """Relative clock rate of observer 1 compared to observer 2: dtau_1 / dtau_2.

        A value < 1.0 means clock 1 ticks slower than clock 2 (observer 1 is in a stronger field).
        A value > 1.0 means clock 1 ticks faster than clock 2.
        """
        return self.factor_1 / self.factor_2


def gravitational_time_dilation_factor(mass_kg: float, radius_m: float) -> float:
    """Calculate the gravitational time dilation factor dtau / dt for a stationary observer.

    The factor is the ratio between the elapsed proper time dtau measured by a static observer
    at radial distance r and the coordinate time dt measured by a distant observer at spatial infinity:
        factor = sqrt(1 - r_s / r)

    Args:
        mass_kg: Black hole mass in kilograms (kg). Must be strictly positive (> 0).
        radius_m: Radial coordinate r of the stationary observer in meters (m).
                  Must be strictly greater than the Schwarzschild radius (r > r_s).

    Returns:
        The dimensionless time dilation factor dtau / dt in the open interval (0, 1).

    Raises:
        TypeError: If mass_kg or radius_m are not numeric.
        ValueError: If mass_kg or radius_m are invalid (NaN, infinite, <= 0), or if
                    radius_m is at or inside the event horizon (r <= r_s).
    """
    m = validate_mass(mass_kg)
    rs = calculate_schwarzschild_radius(m)
    r = validate_stationary_radius(radius_m, rs)

    term = 1.0 - (rs / r)
    return math.sqrt(term)


def proper_time_interval(coordinate_time_s: float, mass_kg: float, radius_m: float) -> float:
    """Compute the elapsed proper time dtau for a given coordinate time dt.

    Calculates:
        proper_time = coordinate_time * factor = coordinate_time * sqrt(1 - r_s / r)

    Args:
        coordinate_time_s: Elapsed time interval at spatial infinity in seconds (s).
                           Must be finite, non-NaN, and non-negative (>= 0).
        mass_kg: Black hole mass in kilograms (kg). Must be strictly positive.
        radius_m: Radial coordinate of the stationary observer in meters (m).
                  Must be strictly greater than r_s.

    Returns:
        Elapsed proper time measured by the stationary observer in seconds (s).

    Raises:
        TypeError: If coordinate_time_s, mass_kg, or radius_m are not numeric.
        ValueError: If coordinate_time_s is negative, NaN, or infinite, or if
                    mass_kg or radius_m violate physical constraints.
    """
    dt = validate_time_interval(coordinate_time_s, "coordinate time")
    dilation_factor = gravitational_time_dilation_factor(mass_kg, radius_m)
    return dt * dilation_factor


def coordinate_time_interval(proper_time_s: float, mass_kg: float, radius_m: float) -> float:
    """Compute the corresponding Schwarzschild coordinate-time interval dt for a given proper time dtau.

    Calculates:
        coordinate_time = proper_time / factor = proper_time / sqrt(1 - r_s / r)

    This inverts the proper time calculation: given a time interval measured locally on the
    wristwatch of a stationary observer at radius r, it determines how much time elapsed according
    to a distant reference clock at spatial infinity.

    Args:
        proper_time_s: Elapsed proper time on the static observer's clock in seconds (s).
                       Must be finite, non-NaN, and non-negative (>= 0).
        mass_kg: Black hole mass in kilograms (kg). Must be strictly positive.
        radius_m: Radial coordinate of the stationary observer in meters (m).
                  Must be strictly greater than r_s.

    Returns:
        Corresponding elapsed coordinate time at spatial infinity in seconds (s).

    Raises:
        TypeError: If proper_time_s, mass_kg, or radius_m are not numeric.
        ValueError: If proper_time_s is negative, NaN, or infinite, or if
                    mass_kg or radius_m violate physical constraints.
    """
    dtau = validate_time_interval(proper_time_s, "proper time")
    dilation_factor = gravitational_time_dilation_factor(mass_kg, radius_m)
    # dilation_factor is in (0, 1) because r > r_s is strictly enforced
    return dtau / dilation_factor


def compare_clock_rates(mass_kg: float, radius_1_m: float, radius_2_m: float) -> ClockRateComparison:
    """Compare the clock rates of two stationary observers outside the same black hole.

    Calculates the respective time dilation factors for observer 1 at radius_1_m
    and observer 2 at radius_2_m:
        factor_1 = sqrt(1 - r_s / r_1)
        factor_2 = sqrt(1 - r_s / r_2)

    The relative rate of clock 1 to clock 2 is given by:
        dtau_1 / dtau_2 = factor_1 / factor_2 = sqrt((1 - r_s / r_1) / (1 - r_s / r_2))

    Args:
        mass_kg: Black hole mass in kilograms (kg). Must be strictly positive.
        radius_1_m: Radial coordinate of observer 1 in meters (m, r_1 > r_s).
        radius_2_m: Radial coordinate of observer 2 in meters (m, r_2 > r_s).

    Returns:
        ClockRateComparison named tuple containing (factor_1, factor_2).
        Also exposes the `.relative_clock_rate` property.

    Raises:
        TypeError: If any parameter is non-numeric.
        ValueError: If mass or either radius are invalid, or if either observer
                    is at or inside the event horizon.
    """
    f1 = gravitational_time_dilation_factor(mass_kg, radius_1_m)
    f2 = gravitational_time_dilation_factor(mass_kg, radius_2_m)
    return ClockRateComparison(factor_1=f1, factor_2=f2)

"""Schwarzschild metric tensor and spacetime geometry calculations.

This module models the exterior pseudo-Riemannian metric of an idealized,
static, spherically symmetric, uncharged black hole (the Schwarzschild solution):

Line Element in standard Schwarzschild coordinates (t, r, theta, phi):
    ds^2 = -(1 - r_s / r) * c^2 * dt^2
           + (1 - r_s / r)^(-1) * dr^2
           + r^2 * dtheta^2
           + r^2 * sin^2(theta) * dphi^2

Coordinate Order:
    x^0 = t      (coordinate time in seconds, s)
    x^1 = r      (areal radial coordinate in meters, m)
    x^2 = theta  (polar colatitude angle in radians, rad; [0, pi])
    x^3 = phi    (azimuthal longitude angle in radians, rad; [0, 2pi])

Physical Units of Diagonal Metric Components g_mu_nu:
    g_tt:          m^2 * s^-2   (when multiplied by dt^2 [s^2], yields m^2)
    g_rr:          dimensionless (when multiplied by dr^2 [m^2], yields m^2)
    g_theta_theta: m^2 * rad^-2  (when multiplied by dtheta^2 [rad^2], yields m^2)
    g_phi_phi:     m^2 * rad^-2  (when multiplied by dphi^2 [rad^2], yields m^2)

Metric Signature:
    (-, +, +, +)  (mostly-plus convention standard in General Relativity / MTW)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final, Tuple

from backend.physics_engine.constants import SPEED_OF_LIGHT
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius
from backend.physics_engine.units import (
    validate_differential,
    validate_mass,
    validate_stationary_radius,
    validate_theta,
)

# Type alias for an immutable 4x4 metric tensor
MetricTensor4x4 = Tuple[
    Tuple[float, float, float, float],
    Tuple[float, float, float, float],
    Tuple[float, float, float, float],
    Tuple[float, float, float, float],
]


@dataclass(frozen=True)
class SchwarzschildMetricComponents:
    """Immutable record of the non-zero diagonal components of the Schwarzschild metric tensor.

    Attributes:
        g_tt: Time-time component in m^2 * s^-2: -(1 - r_s / r) * c^2
        g_rr: Radial-radial component (dimensionless): 1 / (1 - r_s / r)
        g_theta_theta: Polar angular component in m^2 * rad^-2: r^2
        g_phi_phi: Azimuthal angular component in m^2 * rad^-2: r^2 * sin^2(theta)
    """

    g_tt: float
    g_rr: float
    g_theta_theta: float
    g_phi_phi: float


def calculate_schwarzschild_metric_components(
    mass_kg: float,
    radius_m: float,
    theta_rad: float,
) -> SchwarzschildMetricComponents:
    """Calculate the four non-zero diagonal components of the Schwarzschild metric.

    Equations:
        r_s = 2 * G * M / c^2
        g_tt = -(1 - r_s / r) * c^2
        g_rr = 1 / (1 - r_s / r)
        g_theta_theta = r^2
        g_phi_phi = r^2 * sin^2(theta)

    Args:
        mass_kg: Black hole mass in kilograms (kg). Must be finite and strictly positive (> 0).
        radius_m: Radial coordinate r in meters (m). Must be finite and strictly greater than r_s.
        theta_rad: Polar angle coordinate theta in radians (rad). Must be within [0, pi].

    Returns:
        SchwarzschildMetricComponents: Frozen dataclass with (g_tt, g_rr, g_theta_theta, g_phi_phi).

    Raises:
        TypeError: If any parameter is not numeric.
        ValueError: If mass <= 0, radius <= r_s, theta is outside [0, pi], or inputs are non-finite.
    """
    m = validate_mass(mass_kg)
    rs = calculate_schwarzschild_radius(m)
    r = validate_stationary_radius(radius_m, rs)
    th = validate_theta(theta_rad)

    one_minus_rs_over_r = 1.0 - (rs / r)

    g_tt = -one_minus_rs_over_r * (SPEED_OF_LIGHT**2)
    g_rr = 1.0 / one_minus_rs_over_r
    g_theta_theta = r**2
    g_phi_phi = (r**2) * (math.sin(th) ** 2)

    return SchwarzschildMetricComponents(
        g_tt=g_tt,
        g_rr=g_rr,
        g_theta_theta=g_theta_theta,
        g_phi_phi=g_phi_phi,
    )


def calculate_schwarzschild_metric_tensor(
    mass_kg: float,
    radius_m: float,
    theta_rad: float,
) -> MetricTensor4x4:
    """Calculate the complete 4x4 covariant metric tensor g_mu_nu in Schwarzschild coordinates.

    Coordinate Ordering:
        Index 0: t      (time in seconds)
        Index 1: r      (areal radius in meters)
        Index 2: theta  (colatitude in radians)
        Index 3: phi    (longitude in radians)

    Matrix Representation:
        [ g_tt    0       0              0         ]
        [ 0       g_rr    0              0         ]
        [ 0       0       g_theta_theta  0         ]
        [ 0       0       0              g_phi_phi ]

    All off-diagonal components are strictly 0.0 by spherical symmetry and staticity.

    Args:
        mass_kg: Black hole mass in kilograms (kg). Must be strictly positive.
        radius_m: Radial coordinate in meters (m). Must be strictly greater than r_s.
        theta_rad: Polar angle in radians [0, pi].

    Returns:
        MetricTensor4x4: Immutable 4x4 nested tuple representing g_mu_nu.

    Raises:
        TypeError: If any input is non-numeric.
        ValueError: If mass, radius, or theta violate physical boundaries.
    """
    comps = calculate_schwarzschild_metric_components(mass_kg, radius_m, theta_rad)

    return (
        (comps.g_tt, 0.0, 0.0, 0.0),
        (0.0, comps.g_rr, 0.0, 0.0),
        (0.0, 0.0, comps.g_theta_theta, 0.0),
        (0.0, 0.0, 0.0, comps.g_phi_phi),
    )


def calculate_spacetime_interval(
    mass_kg: float,
    radius_m: float,
    theta_rad: float,
    dt_s: float,
    dr_m: float,
    dtheta_rad: float,
    dphi_rad: float,
) -> float:
    """Calculate the invariant spacetime interval ds^2 for a displacement dx^mu.

    Formula:
        ds^2 = g_mu_nu * dx^mu * dx^nu
             = g_tt * dt^2 + g_rr * dr^2 + g_theta_theta * dtheta^2 + g_phi_phi * dphi^2

    Causal Classification of ds^2 in (-, +, +, +) signature:
        ds^2 < 0: Timelike separation  (physically traversable by massive particles; dtau^2 = -ds^2 / c^2)
        ds^2 = 0: Null separation      (traversed by photons / light rays)
        ds^2 > 0: Spacelike separation (causally disconnected; separated by spacelike distance dsigma^2 = ds^2)

    Args:
        mass_kg: Black hole mass in kilograms (kg). Must be strictly positive.
        radius_m: Radial coordinate in meters (m). Must be strictly greater than r_s.
        theta_rad: Polar angle in radians [0, pi].
        dt_s: Coordinate time differential in seconds (s). Must be finite.
        dr_m: Radial differential in meters (m). Must be finite.
        dtheta_rad: Polar angle differential in radians (rad). Must be finite.
        dphi_rad: Azimuthal angle differential in radians (rad). Must be finite.

    Returns:
        The invariant spacetime interval ds^2 in square meters (m^2).

    Raises:
        TypeError: If any parameter is not numeric.
        ValueError: If mass, radius, theta, or differentials are invalid / non-finite.
    """
    dt = validate_differential(dt_s, "dt")
    dr = validate_differential(dr_m, "dr")
    dth = validate_differential(dtheta_rad, "dtheta")
    dph = validate_differential(dphi_rad, "dphi")

    comps = calculate_schwarzschild_metric_components(mass_kg, radius_m, theta_rad)

    ds2 = (
        comps.g_tt * (dt**2)
        + comps.g_rr * (dr**2)
        + comps.g_theta_theta * (dth**2)
        + comps.g_phi_phi * (dph**2)
    )

    return ds2


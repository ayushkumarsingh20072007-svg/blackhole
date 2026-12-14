"""Schwarzschild metric analytical calculations.

This module models an idealized Schwarzschild spacetime:
- Non-rotating (angular momentum J = 0)
- Uncharged (electric charge Q = 0)
- Spherically symmetric and static (Birkhoff's theorem)

Calculations are computed strictly in standard SI units using validated physical
constants imported from `backend.physics_engine.constants`.
"""

from __future__ import annotations

from typing import Final

from backend.physics_engine.constants import GRAVITATIONAL_CONSTANT, SPEED_OF_LIGHT
from backend.physics_engine.units import validate_mass

# Theoretical exact ratio of the photon sphere radius to the Schwarzschild radius:
# r_ph / r_s = (3 * G * M / c^2) / (2 * G * M / c^2) = 3 / 2 = 1.5
PHOTON_SPHERE_TO_SCHWARZSCHILD_RATIO: Final[float] = 1.5

# Conversion factor: meters to kilometers
METERS_TO_KILOMETERS: Final[float] = 1e-3


def calculate_schwarzschild_radius(mass_kg: float) -> float:
    """Calculate the Schwarzschild radius (event horizon radius) in meters for a given mass.

    The Schwarzschild radius r_s defines the boundary of the event horizon
    of a static, spherically symmetric black hole in General Relativity:
        r_s = 2 * G * M / c^2

    Inside this radius (r < r_s), all timelike and null paths inevitably
    lead to the central curvature singularity at r = 0.

    Args:
        mass_kg: Gravitating mass of the black hole in kilograms (kg).
                 Must be strictly positive (> 0).

    Returns:
        Schwarzschild radius in meters (m).

    Raises:
        TypeError: If mass_kg is not a float or integer.
        ValueError: If mass_kg is NaN, infinite, zero, or negative.
    """
    m = validate_mass(mass_kg)
    return (2.0 * GRAVITATIONAL_CONSTANT * m) / (SPEED_OF_LIGHT**2)


def calculate_schwarzschild_radius_km(mass_kg: float) -> float:
    """Calculate the Schwarzschild radius in kilometers for a given mass.

    Args:
        mass_kg: Gravitating mass of the black hole in kilograms (kg).
                 Must be strictly positive (> 0).

    Returns:
        Schwarzschild radius in kilometers (km).

    Raises:
        TypeError: If mass_kg is not a float or integer.
        ValueError: If mass_kg is NaN, infinite, zero, or negative.
    """
    return calculate_schwarzschild_radius(mass_kg) * METERS_TO_KILOMETERS


def calculate_event_horizon_diameter(mass_kg: float) -> float:
    """Calculate the diameter of the Schwarzschild event horizon in meters.

    The diameter of the event horizon is twice the Schwarzschild radius:
        d_s = 2 * r_s = 4 * G * M / c^2

    Args:
        mass_kg: Gravitating mass of the black hole in kilograms (kg).
                 Must be strictly positive (> 0).

    Returns:
        Event horizon diameter in meters (m).

    Raises:
        TypeError: If mass_kg is not a float or integer.
        ValueError: If mass_kg is NaN, infinite, zero, or negative.
    """
    return 2.0 * calculate_schwarzschild_radius(mass_kg)


def calculate_event_horizon_diameter_km(mass_kg: float) -> float:
    """Calculate the diameter of the Schwarzschild event horizon in kilometers.

    Args:
        mass_kg: Gravitating mass of the black hole in kilograms (kg).
                 Must be strictly positive (> 0).

    Returns:
        Event horizon diameter in kilometers (km).

    Raises:
        TypeError: If mass_kg is not a float or integer.
        ValueError: If mass_kg is NaN, infinite, zero, or negative.
    """
    return calculate_event_horizon_diameter(mass_kg) * METERS_TO_KILOMETERS


def calculate_photon_sphere_radius(mass_kg: float) -> float:
    """Calculate the radius of the photon sphere in meters for a Schwarzschild black hole.

    The photon sphere is the spherical boundary where gravity is strong enough
    that massless particles (photons) can travel in circular orbits:
        r_ph = 3 * G * M / c^2 = 1.5 * r_s

    These orbits are dynamically unstable: any infinitesimal perturbation causes
    a photon either to spiral inwards across the event horizon or escape to infinity.

    Args:
        mass_kg: Gravitating mass of the black hole in kilograms (kg).
                 Must be strictly positive (> 0).

    Returns:
        Photon sphere radius in meters (m).

    Raises:
        TypeError: If mass_kg is not a float or integer.
        ValueError: If mass_kg is NaN, infinite, zero, or negative.
    """
    m = validate_mass(mass_kg)
    return (3.0 * GRAVITATIONAL_CONSTANT * m) / (SPEED_OF_LIGHT**2)


def calculate_photon_sphere_radius_km(mass_kg: float) -> float:
    """Calculate the radius of the photon sphere in kilometers.

    Args:
        mass_kg: Gravitating mass of the black hole in kilograms (kg).
                 Must be strictly positive (> 0).

    Returns:
        Photon sphere radius in kilometers (km).

    Raises:
        TypeError: If mass_kg is not a float or integer.
        ValueError: If mass_kg is NaN, infinite, zero, or negative.
    """
    return calculate_photon_sphere_radius(mass_kg) * METERS_TO_KILOMETERS


def photon_sphere_to_schwarzschild_ratio() -> float:
    """Return the exact mathematical ratio between the photon sphere and Schwarzschild radii.

    In a Schwarzschild spacetime, this ratio is independent of the black hole's mass:
        ratio = r_ph / r_s = (3 * G * M / c^2) / (2 * G * M / c^2) = 3 / 2 = 1.5

    Returns:
        The exact theoretical ratio (1.5).
    """
    return PHOTON_SPHERE_TO_SCHWARZSCHILD_RATIO


# Backward compatibility aliases for Phase 1 Day 1 API
schwarzschild_radius = calculate_schwarzschild_radius
photon_sphere_radius = calculate_photon_sphere_radius

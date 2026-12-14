"""Kerr Spacetime Null Geodesics, Carter Constant, Spherical Photon Orbits & Shadow.

Phase 1, Week 2, Day 11: Separated Null Geodesics, Conserved Constants of Motion (E, L_z, Q),
Dimensionless Impact Parameters (xi_bar, eta_bar), Radial & Polar Geodesic Potentials,
Spherical Photon Orbit Conditions, and Analytical Black Hole Shadow Boundary.

This module models photon trajectories and the optical appearance of rotating Kerr black holes:
1. Conserved Quantities of Kerr Null Geodesics:
       E = -p_t              (Energy at infinity, Joules [J])
       L_z = p_phi           (Axial angular momentum, J * s)
       Q = Carter Constant   (Fourth constant of motion, J^2 * s^2, associated with Killing tensor K_mu_nu)
2. Impact Parameters & SI Normalization:
       In physical SI units:
           xi_m = c * L_z / E       [m]      => xi_bar = xi_m / r_g   [dimensionless]
           eta_m2 = c^2 * Q / E^2   [m^2]    => eta_bar = eta_m2 / r_g^2 [dimensionless]
       where r_g = G * M / c^2 [m].
       (In geometrized units where c = 1, xi = L_z / E and eta = Q / E^2).
3. Separated Geodesic Potentials:
       Radial Potential:
           R(x) = [(x^2 + a_*^2) - a_* * xi_bar]^2 - (x^2 - 2*x + a_*^2) * [eta_bar + (xi_bar - a_*)^2]
           where x = r / r_g.
       Polar Potential:
           Theta(theta) = eta_bar + a_*^2 * cos^2(theta) - xi_bar^2 * cot^2(theta)
4. Spherical Photon Orbits (constant r, R(x) = 0 and dR/dx = 0):
       xi_bar(x) = [x^2 * (x - 3) + a_*^2 * (x + 1)] / [a_* * (1 - x)]
       eta_bar(x) = x^3 * [4 * a_*^2 - x * (x - 3)^2] / [a_*^2 * (1 - x)^2]
       Radial domain: x_ph^pro <= x <= x_ph^retro.
       At endpoints: eta_bar = 0 (equatorial circular orbits).
       For intermediate radii: eta_bar > 0 (non-equatorial 3D spherical orbits oscillating in theta).
5. Celestial Shadow Coordinates for a Distant Observer at Inclination theta_o (Bardeen 1973):
       alpha / r_g = -xi_bar / sin(theta_o)
       beta / r_g = +- sqrt(eta_bar + a_*^2 * cos^2(theta_o) - xi_bar^2 * cot^2(theta_o))
6. Degenerate Schwarzschild Limit (a_* = 0):
       r_ph = 3 * r_g, eta_bar + xi_bar^2 = 27, R_shadow = sqrt(27) * r_g.
       Exact circle of radius sqrt(27) * r_g for all observer inclinations.
7. Polar Observer Limit (theta_o = 0 or pi):
       xi_bar = 0, exact circular shadow of radius R_polar = sqrt(eta_0 + a_*^2) * r_g.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence, Tuple

import numpy as np
from scipy.optimize import brentq

from backend.physics_engine.constants import (
    GRAVITATIONAL_CONSTANT,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.kerr import (
    calculate_kerr_gravitational_radius,
    calculate_kerr_outer_horizon_radius,
    validate_kerr_parameters,
    validate_kerr_spin,
)
from backend.physics_engine.units import (
    validate_mass,
    validate_radius,
    validate_theta,
)


# Schwarzschild shadow radius in gravitational radii: sqrt(27) = 3 * sqrt(3) approx 5.1961524
SCHWARZSCHILD_SHADOW_RADIUS_RG: float = 3.0 * math.sqrt(3.0)


@dataclass(frozen=True)
class KerrPhotonConstants:
    """Conserved quantities and impact parameters for a null geodesic in Kerr spacetime.

    Attributes:
        energy: Conserved photon energy E in Joules (J).
        axial_angular_momentum_j_s: Conserved axial angular momentum L_z in J * s.
        carter_constant_j2_s2: Conserved Carter constant Q in J^2 * s^2.
        xi_m: Physical azimuthal impact parameter xi = c * L_z / E in meters (m).
        eta_m2: Physical Carter impact parameter eta = c^2 * Q / E^2 in square meters (m^2).
        xi_bar: Dimensionless azimuthal impact parameter xi_bar = xi / r_g.
        eta_bar: Dimensionless Carter impact parameter eta_bar = eta / r_g^2.
    """

    energy: float
    axial_angular_momentum_j_s: float
    carter_constant_j2_s2: float
    xi_m: float
    eta_m2: float
    xi_bar: float
    eta_bar: float


def calculate_kerr_photon_constants(
    energy_j: float,
    axial_angular_momentum_j_s: float,
    carter_constant_j2_s2: float,
    mass_kg: float,
) -> KerrPhotonConstants:
    """Calculate physical SI and dimensionless impact parameters for a Kerr null geodesic.

    SI Units & Normalization:
        - Energy E is in Joules [J].
        - Axial angular momentum L_z is in J * s [kg * m^2 / s].
        - Carter constant Q is in J^2 * s^2 [kg^2 * m^4 / s^2].
        - Speed of light c is in m / s (SPEED_OF_LIGHT).
        - Gravitational radius r_g = G * M / c^2 is in meters [m].

    The physical impact parameters with dimensions of length and length squared are:
        xi_m = c * L_z / E         [m]
        eta_m2 = c^2 * Q / E^2     [m^2]

    The dimensionless impact parameters normalized by the gravitational radius are:
        xi_bar = xi_m / r_g = (c * L_z) / (E * r_g)           [dimensionless]
        eta_bar = eta_m2 / (r_g^2) = (c^2 * Q) / (E^2 * r_g^2) [dimensionless]

    Args:
        energy_j: Conserved photon energy E in Joules (must be finite and strictly positive).
        axial_angular_momentum_j_s: Conserved axial angular momentum L_z in J * s.
        carter_constant_j2_s2: Conserved Carter constant Q in J^2 * s^2.
        mass_kg: Black hole mass M in kilograms (must be finite and strictly positive).

    Returns:
        Immutable KerrPhotonConstants record.

    Raises:
        ValueError: If energy <= 0 or mass <= 0 or inputs are NaN/inf.
        TypeError: If inputs are non-numeric.
    """
    m = validate_mass(mass_kg)
    if (
        not isinstance(energy_j, (int, float))
        or not isinstance(axial_angular_momentum_j_s, (int, float))
        or not isinstance(carter_constant_j2_s2, (int, float))
    ):
        raise TypeError("Energy, angular momentum, and Carter constant must be numeric.")

    e_j = float(energy_j)
    lz_js = float(axial_angular_momentum_j_s)
    q_j2s2 = float(carter_constant_j2_s2)

    if math.isnan(e_j) or math.isinf(e_j) or e_j <= 0.0:
        raise ValueError(f"Photon energy E must be finite and strictly positive, got {e_j} J.")
    if math.isnan(lz_js) or math.isinf(lz_js):
        raise ValueError(f"Axial angular momentum L_z must be finite, got {lz_js}.")
    if math.isnan(q_j2s2) or math.isinf(q_j2s2):
        raise ValueError(f"Carter constant Q must be finite, got {q_j2s2}.")

    rg = calculate_kerr_gravitational_radius(m)

    # Physical impact parameters in meters and square meters
    xi_m = (SPEED_OF_LIGHT * lz_js) / e_j
    eta_m2 = ((SPEED_OF_LIGHT**2) * q_j2s2) / (e_j**2)

    # Dimensionless impact parameters
    xi_bar = xi_m / rg
    eta_bar = eta_m2 / (rg**2)

    return KerrPhotonConstants(
        energy=e_j,
        axial_angular_momentum_j_s=lz_js,
        carter_constant_j2_s2=q_j2s2,
        xi_m=xi_m,
        eta_m2=eta_m2,
        xi_bar=xi_bar,
        eta_bar=eta_bar,
    )


def calculate_kerr_photon_constants_from_orbit(
    orbit: KerrSphericalPhotonOrbit,
    energy_j: float = 1.0,
) -> KerrPhotonConstants:
    """Construct KerrPhotonConstants for a given spherical photon orbit at reference energy E.

    Args:
        orbit: KerrSphericalPhotonOrbit instance.
        energy_j: Chosen reference photon energy in Joules (defaults to 1.0 J).

    Returns:
        KerrPhotonConstants record.

    Raises:
        TypeError: If orbit is not a KerrSphericalPhotonOrbit instance.
        ValueError: If energy_j is non-finite or non-positive.
    """
    if not isinstance(orbit, KerrSphericalPhotonOrbit):
        raise TypeError(f"Expected KerrSphericalPhotonOrbit instance, got {type(orbit)}.")

    e_j = float(energy_j)
    if math.isnan(e_j) or math.isinf(e_j) or e_j <= 0.0:
        raise ValueError(f"Reference energy must be finite and strictly positive, got {e_j}.")

    # Invert SI definitions: L_z = E * xi_m / c, Q = E^2 * eta_m2 / c^2
    lz_js = (e_j * orbit.xi_m) / SPEED_OF_LIGHT
    q_j2s2 = ((e_j**2) * orbit.eta_m2) / (SPEED_OF_LIGHT**2)

    return KerrPhotonConstants(
        energy=e_j,
        axial_angular_momentum_j_s=lz_js,
        carter_constant_j2_s2=q_j2s2,
        xi_m=orbit.xi_m,
        eta_m2=orbit.eta_m2,
        xi_bar=orbit.xi_bar,
        eta_bar=orbit.eta_bar,
    )


@dataclass(frozen=True)
class KerrSphericalPhotonOrbit:
    """Properties of an unstable spherical photon orbit (constant r) in Kerr spacetime.

    Attributes:
        mass_kg: Black hole mass M in kilograms (kg).
        a_star: Dimensionless spin parameter a_* in [-1.0, 1.0].
        radius_m: Orbital radius r in meters (m).
        radius_rg: Dimensionless orbital radius x = r / r_g.
        xi_m: Physical azimuthal impact parameter xi in meters (m).
        eta_m2: Physical Carter impact parameter eta in square meters (m^2).
        xi_bar: Dimensionless azimuthal impact parameter xi_bar = xi / r_g.
        eta_bar: Dimensionless Carter impact parameter eta_bar = eta / r_g^2.
        radial_potential_residual: Numerical residual |R(x)| of the radial potential.
        radial_derivative_residual: Numerical residual |dR/dx| of the radial potential derivative.
        is_equatorial: True if orbit is purely equatorial (eta_bar == 0).
        is_stable: False (all exterior spherical photon orbits are dynamically unstable).
    """

    mass_kg: float
    a_star: float
    radius_m: float
    radius_rg: float
    xi_m: float
    eta_m2: float
    xi_bar: float
    eta_bar: float
    radial_potential_residual: float
    radial_derivative_residual: float
    is_equatorial: bool
    is_stable: bool


@dataclass(frozen=True)
class KerrShadowPoint:
    """Individual sampled point on the celestial shadow boundary of a Kerr black hole.

    Attributes:
        alpha_m: Horizontal celestial coordinate alpha in meters (m).
        beta_m: Vertical celestial coordinate beta in meters (m).
        alpha_rg: Dimensionless horizontal celestial coordinate alpha / r_g.
        beta_rg: Dimensionless vertical celestial coordinate beta / r_g.
        orbit_radius_m: Physical radius r of the corresponding spherical photon orbit in meters (m).
        orbit_radius_rg: Dimensionless radius x = r / r_g of corresponding spherical orbit.
        xi_bar: Dimensionless azimuthal impact parameter xi_bar.
        eta_bar: Dimensionless Carter impact parameter eta_bar.
        observer_inclination_rad: Observer inclination angle theta_o in radians.
    """

    alpha_m: float
    beta_m: float
    alpha_rg: float
    beta_rg: float
    orbit_radius_m: float
    orbit_radius_rg: float
    xi_bar: float
    eta_bar: float
    observer_inclination_rad: float


@dataclass(frozen=True)
class KerrShadowBoundary:
    """Complete analytical boundary of the black hole shadow on the observer's celestial sphere.

    Attributes:
        mass_kg: Black hole mass M in kilograms (kg).
        a_star: Dimensionless spin parameter a_* in [-1.0, 1.0].
        observer_inclination_rad: Observer polar inclination theta_o in radians.
        observer_inclination_deg: Observer polar inclination theta_o in degrees.
        points: Ordered tuple of KerrShadowPoint objects forming a closed boundary curve.
        num_points: Total number of points along the boundary curve.
        alpha_min_rg: Minimum horizontal coordinate alpha / r_g.
        alpha_max_rg: Maximum horizontal coordinate alpha / r_g.
        beta_min_rg: Minimum vertical coordinate beta / r_g.
        beta_max_rg: Maximum vertical coordinate beta / r_g.
        width_rg: Total horizontal shadow width (alpha_max - alpha_min) in units of r_g.
        height_rg: Total vertical shadow height (beta_max - beta_min) in units of r_g.
        is_circular: True if shadow is an exact circle (Schwarzschild or polar observer).
        notes: Physical and geometric description of the shadow boundary.
    """

    mass_kg: float
    a_star: float
    observer_inclination_rad: float
    observer_inclination_deg: float
    points: tuple[KerrShadowPoint, ...]
    num_points: int
    alpha_min_rg: float
    alpha_max_rg: float
    beta_min_rg: float
    beta_max_rg: float
    width_rg: float
    height_rg: float
    is_circular: bool
    notes: str


# ==============================================================================
# 1. RADIAL AND POLAR GEODESIC POTENTIALS
# ==============================================================================

def calculate_kerr_radial_potential(
    x: float, a_star: float, xi_bar: float, eta_bar: float
) -> float:
    """Calculate the dimensionless radial geodesic potential R(x) for null rays in Kerr spacetime.

    Equation:
        R(x) = [(x^2 + a_*^2) - a_* * xi_bar]^2 - (x^2 - 2*x + a_*^2) * [eta_bar + (xi_bar - a_*)^2]

    Args:
        x: Dimensionless radial coordinate x = r / r_g (must be positive).
        a_star: Dimensionless spin parameter a_* in [-1.0, 1.0].
        xi_bar: Dimensionless azimuthal impact parameter xi_bar = xi / r_g.
        eta_bar: Dimensionless Carter impact parameter eta_bar = eta / r_g^2.

    Returns:
        Value of R(x) (dimensionless).

    Raises:
        ValueError: If x <= 0 or if any input is non-finite / NaN.
    """
    if not isinstance(x, (int, float)) or not isinstance(a_star, (int, float)):
        raise TypeError("Coordinates and spin must be numeric floats or ints.")
    fx = float(x)
    spin = validate_kerr_spin(a_star)
    fxi = float(xi_bar)
    feta = float(eta_bar)

    if math.isnan(fx) or math.isinf(fx) or fx <= 0.0:
        raise ValueError(f"Dimensionless radius x must be finite and strictly positive, got {fx}.")
    if math.isnan(fxi) or math.isinf(fxi):
        raise ValueError(f"xi_bar must be finite, got {fxi}.")
    if math.isnan(feta) or math.isinf(feta):
        raise ValueError(f"eta_bar must be finite, got {feta}.")

    p_term = (fx**2) + (spin**2) - spin * fxi
    delta_term = (fx**2) - (2.0 * fx) + (spin**2)
    q_term = feta + ((fxi - spin) ** 2)

    return (p_term**2) - delta_term * q_term


def calculate_kerr_radial_potential_derivative(
    x: float, a_star: float, xi_bar: float, eta_bar: float
) -> float:
    """Calculate the first derivative dR/dx of the dimensionless radial potential.

    Equation:
        dR/dx = 4 * x * [(x^2 + a_*^2) - a_* * xi_bar] - (2*x - 2) * [eta_bar + (xi_bar - a_*)^2]

    Args:
        x: Dimensionless radial coordinate x = r / r_g (must be positive).
        a_star: Dimensionless spin parameter a_* in [-1.0, 1.0].
        xi_bar: Dimensionless azimuthal impact parameter xi_bar.
        eta_bar: Dimensionless Carter impact parameter eta_bar.

    Returns:
        Value of dR/dx (dimensionless).
    """
    fx = float(x)
    spin = validate_kerr_spin(a_star)
    fxi = float(xi_bar)
    feta = float(eta_bar)

    if math.isnan(fx) or math.isinf(fx) or fx <= 0.0:
        raise ValueError(f"Dimensionless radius x must be finite and strictly positive, got {fx}.")

    p_term = (fx**2) + (spin**2) - spin * fxi
    q_term = feta + ((fxi - spin) ** 2)

    return (4.0 * fx * p_term) - ((2.0 * fx - 2.0) * q_term)


def calculate_kerr_radial_potential_second_derivative(
    x: float, a_star: float, xi_bar: float, eta_bar: float
) -> float:
    """Calculate the second derivative d^2R/dx^2 of the dimensionless radial potential.

    Equation:
        d^2R/dx^2 = 4 * [(x^2 + a_*^2) - a_* * xi_bar] + 8 * x^2 - 2 * [eta_bar + (xi_bar - a_*)^2]

    For unstable spherical photon orbits, d^2R/dx^2 > 0 (potential minimum of -R(x)).

    Args:
        x: Dimensionless radial coordinate x = r / r_g.
        a_star: Dimensionless spin parameter a_*.
        xi_bar: Dimensionless azimuthal impact parameter xi_bar.
        eta_bar: Dimensionless Carter impact parameter eta_bar.

    Returns:
        Value of d^2R/dx^2 (dimensionless).
    """
    fx = float(x)
    spin = validate_kerr_spin(a_star)
    fxi = float(xi_bar)
    feta = float(eta_bar)

    if math.isnan(fx) or math.isinf(fx) or fx <= 0.0:
        raise ValueError(f"Dimensionless radius x must be finite and strictly positive, got {fx}.")

    p_term = (fx**2) + (spin**2) - spin * fxi
    q_term = feta + ((fxi - spin) ** 2)

    return (4.0 * p_term) + (8.0 * (fx**2)) - (2.0 * q_term)


def calculate_kerr_polar_potential(
    theta_rad: float, a_star: float, xi_bar: float, eta_bar: float
) -> float:
    """Calculate the dimensionless polar geodesic potential Theta(theta).

    Equation:
        Theta(theta) = eta_bar + a_*^2 * cos^2(theta) - xi_bar^2 * cot^2(theta)

    Polar Axis Handling (theta = 0 or pi):
        When sin(theta) -> 0, cot^2(theta) -> inf.
        - If xi_bar == 0, the centrifugal barrier vanishes: Theta = eta_bar + a_*^2.
        - If xi_bar != 0, Theta -> -inf (photons with non-zero axial angular momentum cannot reach the axis).

    Args:
        theta_rad: Polar colatitude angle theta in radians [0, pi].
        a_star: Dimensionless spin parameter a_* in [-1.0, 1.0].
        xi_bar: Dimensionless azimuthal impact parameter xi_bar.
        eta_bar: Dimensionless Carter impact parameter eta_bar.

    Returns:
        Value of Theta(theta) (dimensionless). Physically allowed motion requires Theta >= 0.
    """
    th = validate_theta(theta_rad)
    spin = validate_kerr_spin(a_star)
    fxi = float(xi_bar)
    feta = float(eta_bar)

    sin_th = math.sin(th)
    cos_th = math.cos(th)

    # Safe handling of polar axis (sin(theta) = 0)
    if abs(sin_th) < 1e-15:
        if abs(fxi) < 1e-12:
            return feta + (spin**2) * (cos_th**2)
        return -math.inf

    cot_sq = (cos_th / sin_th) ** 2
    return feta + (spin**2) * (cos_th**2) - (fxi**2) * cot_sq


# ==============================================================================
# 2. SPHERICAL PHOTON ORBIT CONDITIONS & IMPACT PARAMETERS
# ==============================================================================

def calculate_kerr_spherical_photon_orbit_range(a_star: float) -> tuple[float, float]:
    """Calculate the dimensionless radial range [x_pro, x_retro] of spherical photon orbits.

    Equations (Bardeen 1973):
        x_pro = 2 * (1 + cos((2/3) * arccos(-|a_*|)))
        x_retro = 2 * (1 + cos((2/3) * arccos(|a_*|)))

    For Schwarzschild (a_* = 0):
        x_pro = x_retro = 3.0.

    Args:
        a_star: Dimensionless spin parameter in [-1.0, 1.0].

    Returns:
        Tuple (x_pro, x_retro) in units of r_g.
    """
    spin = validate_kerr_spin(a_star)
    abs_spin = abs(spin)

    if abs_spin < 1e-7:
        return 3.0, 3.0

    angle_pro = (2.0 / 3.0) * math.acos(-abs_spin)
    angle_retro = (2.0 / 3.0) * math.acos(abs_spin)

    x_pro = 2.0 * (1.0 + math.cos(angle_pro))
    x_retro = 2.0 * (1.0 + math.cos(angle_retro))

    return x_pro, x_retro


def calculate_spherical_photon_orbit_parameters(
    x: float, a_star: float
) -> tuple[float, float]:
    """Calculate the analytical impact parameters (xi_bar, eta_bar) for a spherical photon orbit.

    Equations:
        xi_bar(x) = [x^2 * (x - 3) + a_*^2 * (x + 1)] / [a_* * (1 - x)]
        eta_bar(x) = x^3 * [4 * a_*^2 - x * (x - 3)^2] / [a_*^2 * (1 - x)^2]

    Special Handling:
        For a_* = 0 (Schwarzschild):
            The spherical photon orbit exists only at x = 3.0.
            The formula exhibits a 0/0 coordinate degeneracy. The Schwarzschild spherical orbits
            satisfy the constraint: xi_bar^2 + eta_bar = 27 (with eta_bar >= 0).
            When evaluated at x = 3.0 and a_* = 0.0, this function returns (0.0, 27.0) by default.

    Args:
        x: Dimensionless radial coordinate x = r / r_g.
        a_star: Dimensionless spin parameter a_* in [-1.0, 1.0].

    Returns:
        Tuple (xi_bar, eta_bar).

    Raises:
        ValueError: If x is not in the exterior photon region or if a_* = 0 and x != 3.0.
    """
    fx = float(x)
    spin = validate_kerr_spin(a_star)

    if fx <= 0.0 or math.isnan(fx) or math.isinf(fx):
        raise ValueError(f"Radius x must be finite and positive, got {fx}.")

    # Schwarzschild limit
    if abs(spin) < 1e-7:
        if abs(fx - 3.0) > 1e-4:
            raise ValueError(
                f"For Schwarzschild (a_* = 0), spherical photon orbits exist strictly at x = 3.0 (r = 3*r_g), got x = {fx}."
            )
        # In Schwarzschild, any (xi_bar, eta_bar) satisfying xi_bar^2 + eta_bar = 27 is valid.
        return 0.0, 27.0

    # For non-zero spin, check that x != 1.0 (to avoid division by zero)
    if abs(fx - 1.0) < 1e-12:
        # At x = 1 (extremal prograde horizon limit)
        if abs(abs(spin) - 1.0) < 1e-7:
            # Analytical limit as x -> 1 for a_* = 1: xi_bar = 2.0, eta_bar = 0.0
            return 2.0 if spin > 0 else -2.0, 0.0
        raise ValueError(f"Radius x = {fx} causes division by zero in (1 - x).")

    # Analytical Bardeen formulas
    xi_num = (fx**2) * (fx - 3.0) + (spin**2) * (fx + 1.0)
    xi_den = spin * (1.0 - fx)
    xi_bar = xi_num / xi_den

    eta_num = (fx**3) * (4.0 * (spin**2) - fx * ((fx - 3.0) ** 2))
    eta_den = (spin**2) * ((1.0 - fx) ** 2)
    eta_bar = eta_num / eta_den

    # Clean tiny numerical noise near endpoints (e.g. -1e-15 -> 0.0)
    if abs(eta_bar) < 1e-12:
        eta_bar = 0.0

    return xi_bar, eta_bar


def validate_spherical_photon_orbit_conditions(
    x: float, a_star: float, tol: float = 1e-8
) -> tuple[bool, float, float]:
    """Numerically verify the spherical photon orbit conditions: R(x) = 0 and dR/dx = 0.

    Args:
        x: Dimensionless radial coordinate x = r / r_g.
        a_star: Dimensionless spin parameter.
        tol: Residual tolerance for R(x) and dR/dx.

    Returns:
        Tuple (is_valid, residual_R, residual_dR).
    """
    fx = float(x)
    spin = validate_kerr_spin(a_star)

    if abs(spin) < 1e-7:
        if abs(fx - 3.0) < 1e-5:
            # Check Schwarzschild R(3) with xi=0, eta=27
            r_val = calculate_kerr_radial_potential(3.0, 0.0, 0.0, 27.0)
            dr_val = calculate_kerr_radial_potential_derivative(3.0, 0.0, 0.0, 27.0)
            return (abs(r_val) <= tol and abs(dr_val) <= tol), abs(r_val), abs(dr_val)
        return False, float("inf"), float("inf")

    xi_bar, eta_bar = calculate_spherical_photon_orbit_parameters(fx, spin)
    r_val = calculate_kerr_radial_potential(fx, spin, xi_bar, eta_bar)
    dr_val = calculate_kerr_radial_potential_derivative(fx, spin, xi_bar, eta_bar)

    is_valid = (abs(r_val) <= tol) and (abs(dr_val) <= tol)
    return is_valid, abs(r_val), abs(dr_val)


def calculate_kerr_spherical_photon_orbit(
    mass_kg: float, a_star: float, radius_rg: float
) -> KerrSphericalPhotonOrbit:
    """Calculate complete physical properties of a spherical photon orbit at dimensionless radius x.

    Args:
        mass_kg: Black hole mass M in kg.
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        radius_rg: Dimensionless radius x = r / r_g.

    Returns:
        KerrSphericalPhotonOrbit record with SI and dimensionless impact parameters and residuals.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    fx = float(radius_rg)
    rg = calculate_kerr_gravitational_radius(m)

    xi_bar, eta_bar = calculate_spherical_photon_orbit_parameters(fx, spin)
    _, res_r, res_dr = validate_spherical_photon_orbit_conditions(fx, spin)

    xi_m = xi_bar * rg
    eta_m2 = eta_bar * (rg**2)
    radius_m = fx * rg
    is_eq = abs(eta_bar) < 1e-9

    return KerrSphericalPhotonOrbit(
        mass_kg=m,
        a_star=spin,
        radius_m=radius_m,
        radius_rg=fx,
        xi_m=xi_m,
        eta_m2=eta_m2,
        xi_bar=xi_bar,
        eta_bar=eta_bar,
        radial_potential_residual=res_r,
        radial_derivative_residual=res_dr,
        is_equatorial=is_eq,
        is_stable=False,
    )


# ==============================================================================
# 3. KERR BLACK HOLE SHADOW ON THE CELESTIAL SPHERE
# ==============================================================================

def calculate_kerr_shadow_coordinates(
    xi_bar: float, eta_bar: float, a_star: float, theta_o_rad: float
) -> tuple[float, float]:
    """Calculate the dimensionless celestial shadow coordinates (alpha / r_g, beta / r_g) for a distant observer.

    Equations (Bardeen 1973):
        alpha / r_g = -xi_bar / sin(theta_o)
        beta / r_g = sqrt(eta_bar + a_*^2 * cos^2(theta_o) - xi_bar^2 * cot^2(theta_o))

    Note on beta:
        Returns the non-negative upper branch beta >= 0. The complete boundary curve includes +-beta.

    Args:
        xi_bar: Dimensionless azimuthal impact parameter xi_bar = xi / r_g.
        eta_bar: Dimensionless Carter impact parameter eta_bar = eta / r_g^2.
        a_star: Dimensionless spin parameter.
        theta_o_rad: Observer polar inclination theta_o in radians [0, pi].

    Returns:
        Tuple (alpha_rg, beta_rg).

    Raises:
        ValueError: If theta_o is on the polar axis (use polar shadow formulation) or if Theta(theta_o) < 0.
    """
    th = validate_theta(theta_o_rad)
    spin = validate_kerr_spin(a_star)
    fxi = float(xi_bar)
    feta = float(eta_bar)

    sin_th = math.sin(th)
    if abs(sin_th) < 1e-6:
        raise ValueError(
            "Celestial coordinates alpha and beta have a coordinate singularity on the polar axis (sin(theta_o) = 0). "
            "Use the dedicated polar shadow calculation for theta_o = 0 or pi."
        )

    cos_th = math.cos(th)
    cot_th = cos_th / sin_th

    alpha_rg = -fxi / sin_th
    beta_sq = feta + (spin**2) * (cos_th**2) - (fxi**2) * (cot_th**2)

    if beta_sq < -1e-12:
        raise ValueError(
            f"Polar potential Theta(theta_o) = {beta_sq} is negative; orbit does not reach observer inclination {th} rad."
        )

    beta_rg = math.sqrt(max(0.0, beta_sq))
    return alpha_rg, beta_rg


def calculate_kerr_polar_shadow_radius(a_star: float) -> float:
    """Calculate the exact circular shadow radius R_polar / r_g for an observer on the polar axis (theta_o = 0 or pi).

    For a polar observer, axisymmetry guarantees an exact circular shadow.
    The photon orbit contributing to the shadow satisfies xi_bar = 0, which corresponds to the root of:
        x^2 * (x - 3) + a_*^2 * (x + 1) = 0  (outside the outer horizon x > x_+)
    The polar shadow radius is:
        R_polar / r_g = sqrt(eta_0 + a_*^2)

    Key Limits:
        Schwarzschild (a_* = 0): R_polar = sqrt(27) approx 5.19615 r_g.
        Extremal Kerr (|a_*| = 1): x_0 = 1 + sqrt(2) approx 2.41421, R_polar = 2 * (1 + sqrt(2)) approx 4.82843 r_g.

    Args:
        a_star: Dimensionless spin parameter.

    Returns:
        Polar shadow radius in units of r_g.
    """
    spin = validate_kerr_spin(a_star)
    abs_spin = abs(spin)

    if abs_spin < 1e-7:
        return SCHWARZSCHILD_SHADOW_RADIUS_RG

    if abs(abs_spin - 1.0) < 1e-7:
        # Analytical root for extremal Kerr: x_0 = 1 + sqrt(2)
        x0 = 1.0 + math.sqrt(2.0)
        eta0 = (x0**3 * (4.0 - x0 * ((x0 - 3.0) ** 2))) / 2.0
        return math.sqrt(eta0 + 1.0)

    # Solve x^2*(x - 3) + a_*^2*(x + 1) = 0 for x > x_+
    def f_pole(x: float) -> float:
        return (x**2) * (x - 3.0) + (abs_spin**2) * (x + 1.0)

    # Root x_0 is between 1.0001 and 3.0
    x0 = brentq(f_pole, 1.0001, 3.0)
    eta0 = (x0**3 * (4.0 * (abs_spin**2) - x0 * ((x0 - 3.0) ** 2))) / ((abs_spin**2) * ((1.0 - x0) ** 2))
    return math.sqrt(eta0 + (abs_spin**2))


def calculate_kerr_shadow_boundary(
    mass_kg: float,
    a_star: float,
    observer_inclination_rad: float,
    num_points: int = 180,
) -> KerrShadowBoundary:
    """Calculate the sampled, closed, ordered black-hole shadow boundary on the observer's screen.

    Methodology:
        1. Validates mass, spin, and observer inclination theta_o in [0, pi].
        2. If a_* == 0 (Schwarzschild):
           Generates an exact circle of radius sqrt(27) * r_g, identical for all inclinations.
        3. If theta_o == 0 or pi (polar observer):
           Generates an exact circle of radius R_polar = sqrt(eta_0 + a_*^2) * r_g.
        4. For general Kerr (0 < theta_o < pi, a_* != 0):
           Determines the radial bounds [x_min, x_max] where the polar potential Theta(theta_o) >= 0.
           Samples x across this range, computes alpha and +beta (top branch), and alpha and -beta (bottom branch).
           Constructs an ordered, continuous closed curve of KerrShadowPoint objects.

    Args:
        mass_kg: Black hole mass M in kilograms (kg).
        a_star: Dimensionless spin parameter in [-1.0, 1.0].
        observer_inclination_rad: Observer polar inclination angle theta_o in radians [0, pi].
        num_points: Total number of sampled boundary points (must be >= 20, default 180).

    Returns:
        KerrShadowBoundary container with ordered boundary points and geometric extrema.
    """
    m, spin = validate_kerr_parameters(mass_kg, a_star)
    th = validate_theta(observer_inclination_rad)
    rg = calculate_kerr_gravitational_radius(m)
    th_deg = math.degrees(th)

    if num_points < 20:
        raise ValueError(f"num_points must be at least 20 for adequate sampling, got {num_points}.")

    # CASE A: Schwarzschild limit (a_* = 0)
    if abs(spin) < 1e-7:
        r_shadow_rg = SCHWARZSCHILD_SHADOW_RADIUS_RG
        r_shadow_m = r_shadow_rg * rg
        orbit_r_m = 3.0 * rg

        angles = np.linspace(0.0, 2.0 * math.pi, num_points, endpoint=False)
        shadow_points: list[KerrShadowPoint] = []

        for ang in angles:
            cos_a = math.cos(ang)
            sin_a = math.sin(ang)
            a_rg = r_shadow_rg * cos_a
            b_rg = r_shadow_rg * sin_a

            shadow_points.append(
                KerrShadowPoint(
                    alpha_m=a_rg * rg,
                    beta_m=b_rg * rg,
                    alpha_rg=a_rg,
                    beta_rg=b_rg,
                    orbit_radius_m=orbit_r_m,
                    orbit_radius_rg=3.0,
                    xi_bar=-a_rg * math.sin(th) if abs(math.sin(th)) > 1e-4 else 0.0,
                    eta_bar=27.0 - (a_rg * math.sin(th)) ** 2 if abs(math.sin(th)) > 1e-4 else 27.0,
                    observer_inclination_rad=th,
                )
            )

        notes = (
            f"Schwarzschild black hole shadow (a_* = 0.0). By spherical symmetry, the shadow boundary "
            f"is an exact circle of radius R_shadow = sqrt(27) * r_g = {r_shadow_rg:.4f} r_g ({r_shadow_m:.1f} m), "
            f"completely independent of observer inclination (theta_o = {th_deg:.1f} deg)."
        )

        return KerrShadowBoundary(
            mass_kg=m,
            a_star=0.0,
            observer_inclination_rad=th,
            observer_inclination_deg=th_deg,
            points=tuple(shadow_points),
            num_points=len(shadow_points),
            alpha_min_rg=-r_shadow_rg,
            alpha_max_rg=r_shadow_rg,
            beta_min_rg=-r_shadow_rg,
            beta_max_rg=r_shadow_rg,
            width_rg=2.0 * r_shadow_rg,
            height_rg=2.0 * r_shadow_rg,
            is_circular=True,
            notes=notes,
        )

    # CASE B: Polar observer limit (theta_o = 0 or pi)
    sin_th = math.sin(th)
    if abs(sin_th) < 1e-4:
        r_polar_rg = calculate_kerr_polar_shadow_radius(spin)
        r_polar_m = r_polar_rg * rg

        angles = np.linspace(0.0, 2.0 * math.pi, num_points, endpoint=False)
        shadow_points = []

        for ang in angles:
            cos_a = math.cos(ang)
            sin_a = math.sin(ang)
            a_rg = r_polar_rg * cos_a
            b_rg = r_polar_rg * sin_a

            shadow_points.append(
                KerrShadowPoint(
                    alpha_m=a_rg * rg,
                    beta_m=b_rg * rg,
                    alpha_rg=a_rg,
                    beta_rg=b_rg,
                    orbit_radius_m=2.5 * rg,  # Representative radius for polar orbit
                    orbit_radius_rg=2.5,
                    xi_bar=0.0,
                    eta_bar=(r_polar_rg**2) - (spin**2),
                    observer_inclination_rad=th,
                )
            )

        notes = (
            f"Kerr black hole shadow viewed from the polar axis (theta_o = {th_deg:.1f} deg, a_* = {spin}). "
            f"By rotational axisymmetry around the spin axis, the shadow boundary is an exact circle "
            f"of radius R_polar = {r_polar_rg:.4f} r_g ({r_polar_m:.1f} m)."
        )

        return KerrShadowBoundary(
            mass_kg=m,
            a_star=spin,
            observer_inclination_rad=th,
            observer_inclination_deg=th_deg,
            points=tuple(shadow_points),
            num_points=len(shadow_points),
            alpha_min_rg=-r_polar_rg,
            alpha_max_rg=r_polar_rg,
            beta_min_rg=-r_polar_rg,
            beta_max_rg=r_polar_rg,
            width_rg=2.0 * r_polar_rg,
            height_rg=2.0 * r_polar_rg,
            is_circular=True,
            notes=notes,
        )

    # CASE C: General Inclined Kerr Black Hole (0 < theta_o < pi, a_* != 0)
    x_pro, x_retro = calculate_kerr_spherical_photon_orbit_range(spin)

    cos_th = math.cos(th)
    cot_sq = (cos_th / sin_th) ** 2
    cos_sq = cos_th**2

    def theta_potential_func(x_val: float) -> float:
        xi, eta = calculate_spherical_photon_orbit_parameters(x_val, spin)
        return eta + (spin**2) * cos_sq - (xi**2) * cot_sq

    # Determine valid x bounds where Theta(x, theta_o) >= 0
    # At equatorial inclination (theta_o = pi/2), cot_sq = 0, so Theta = eta >= 0 everywhere on [x_pro, x_retro].
    val_pro = theta_potential_func(x_pro)
    val_retro = theta_potential_func(x_retro)
    # Solve for polar orbit radius x_0 where xi(x_0) == 0, where Theta(x_0, theta_o) > 0 strictly
    def f_pole_xi(x_val: float) -> float:
        return (x_val**2) * (x_val - 3.0) + (abs(spin)**2) * (x_val + 1.0)

    try:
        x_center = brentq(f_pole_xi, x_pro, x_retro)
    except Exception:
        x_center = 0.5 * (x_pro + x_retro)

    if val_pro >= 0.0:
        x_min = x_pro
    else:
        # Solve for x_min where Theta == 0 in [x_pro, x_center]
        x_min = brentq(theta_potential_func, x_pro, x_center)

    if val_retro >= 0.0:
        x_max = x_retro
    else:
        # Solve for x_max where Theta == 0 in [x_center, x_retro]
        x_max = brentq(theta_potential_func, x_center, x_retro)

    # Sample x along the range
    n_half = num_points // 2
    xs = np.linspace(x_min, x_max, n_half)

    top_branch: list[KerrShadowPoint] = []
    bottom_branch: list[KerrShadowPoint] = []

    for x_cur in xs:
        xi_b, eta_b = calculate_spherical_photon_orbit_parameters(x_cur, spin)
        a_rg = -xi_b / sin_th
        b_sq = eta_b + (spin**2) * cos_sq - (xi_b**2) * cot_sq
        b_rg = math.sqrt(max(0.0, b_sq))

        orb_r_m = x_cur * rg

        top_branch.append(
            KerrShadowPoint(
                alpha_m=a_rg * rg,
                beta_m=b_rg * rg,
                alpha_rg=a_rg,
                beta_rg=b_rg,
                orbit_radius_m=orb_r_m,
                orbit_radius_rg=x_cur,
                xi_bar=xi_b,
                eta_bar=eta_b,
                observer_inclination_rad=th,
            )
        )

        bottom_branch.append(
            KerrShadowPoint(
                alpha_m=a_rg * rg,
                beta_m=-b_rg * rg,
                alpha_rg=a_rg,
                beta_rg=-b_rg,
                orbit_radius_m=orb_r_m,
                orbit_radius_rg=x_cur,
                xi_bar=xi_b,
                eta_bar=eta_b,
                observer_inclination_rad=th,
            )
        )

    # Assemble closed continuous curve: top branch (x_min -> x_max) followed by reversed bottom branch (x_max -> x_min)
    # Exclude duplicate endpoints where beta == 0
    all_points = top_branch + bottom_branch[::-1][1:-1]
    points_tuple = tuple(all_points)

    alphas = [p.alpha_rg for p in points_tuple]
    betas = [p.beta_rg for p in points_tuple]

    a_min = min(alphas)
    a_max = max(alphas)
    b_min = min(betas)
    b_max = max(betas)

    width = a_max - a_min
    height = b_max - b_min

    notes = (
        f"Kerr black hole shadow boundary for M = {m} kg, spin a_* = {spin}, "
        f"viewed by distant observer at inclination theta_o = {th_deg:.1f} deg. "
        f"The shadow is asymmetric and flattened on the prograde side (alpha in [{a_min:.3f}, {a_max:.3f}] r_g) "
        f"due to frame dragging and differential deflection between prograde and retrograde photon orbits."
    )

    return KerrShadowBoundary(
        mass_kg=m,
        a_star=spin,
        observer_inclination_rad=th,
        observer_inclination_deg=th_deg,
        points=points_tuple,
        num_points=len(points_tuple),
        alpha_min_rg=a_min,
        alpha_max_rg=a_max,
        beta_min_rg=b_min,
        beta_max_rg=b_max,
        width_rg=width,
        height_rg=height,
        is_circular=False,
        notes=notes,
    )


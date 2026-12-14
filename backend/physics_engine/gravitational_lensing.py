"""Gravitational Lensing Foundations for Schwarzschild Spacetimes.

Phase 1, Week 1, Day 7: Foundational Gravitational Lensing Mathematics.

This module implements the core analytical formulations of gravitational lensing
produced by a Schwarzschild point-mass lens:
1. First-order weak-field light deflection:
       alpha = 4GM / (b * c^2) = 2 * r_s / b
2. Second-order asymptotic Schwarzschild light deflection:
       alpha = 2 * r_s / b + (15 * pi / 16) * (r_s / b)^2
3. Einstein angular and physical radius in thin-lens geometry:
       theta_E = sqrt[(4GM / c^2) * (D_LS / (D_L * D_S))]
       R_E = D_L * theta_E
4. Point-mass lens equation and dual image solutions:
       beta = theta - theta_E^2 / theta
       theta_+ = (beta + sqrt(beta^2 + 4 * theta_E^2)) / 2
       theta_- = (beta - sqrt(beta^2 + 4 * theta_E^2)) / 2
5. Einstein ring for perfect source-lens-observer alignment (beta = 0).

Crucial Physical Distinctions:
- The Einstein ring (angular scale theta_E) is an extrinsic geometric lensing phenomenon
  spanning astronomical scales (AU to parsecs), depending directly on cosmological/astrophysical
  distances D_L, D_S, and D_LS.
- The photon ring / photon sphere (r_ph = 1.5 r_s, b_crit = 3*sqrt(3)/2 * r_s) is an intrinsic
  strong-gravity metric phenomenon occurring in the immediate vicinity of the event horizon,
  completely independent of source and observer distances.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from backend.physics_engine.constants import (
    GRAVITATIONAL_CONSTANT,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius
from backend.physics_engine.units import (
    validate_finite_positive,
    validate_impact_parameter,
    validate_mass,
)


@dataclass(frozen=True)
class PointMassLensResult:
    """Immutable result structure containing point-mass lens equation solutions.

    Attributes:
        beta_rad: Unlensed source angular position relative to optical axis in radians.
        theta_e_rad: Einstein angular radius in radians.
        theta_plus_rad: Angular position of the primary positive image in radians.
        theta_minus_rad: Angular position of the secondary negative image in radians.
        image_separation_rad: Angular separation between the two images in radians.
        magnification_plus: Signed magnification of the primary image.
        magnification_minus: Signed magnification of the secondary image.
        total_magnification: Total magnification (sum of absolute values of individual magnifications).
        is_einstein_ring: True if source is perfectly aligned (beta = 0), producing an Einstein ring.
        residual_plus_rad: Numerical residual beta - (theta_+ - theta_E^2 / theta_+) in radians.
        residual_minus_rad: Numerical residual beta - (theta_- - theta_E^2 / theta_-) in radians.
    """

    beta_rad: float
    theta_e_rad: float
    theta_plus_rad: float
    theta_minus_rad: float
    image_separation_rad: float
    magnification_plus: float
    magnification_minus: float
    total_magnification: float
    is_einstein_ring: bool
    residual_plus_rad: float
    residual_minus_rad: float


def calculate_weak_field_deflection_angle(
    mass_kg: float,
    impact_parameter_m: float,
) -> float:
    """Calculate the leading-order General Relativistic weak-field light deflection angle.

    In the weak gravitational field regime where the impact parameter b is much larger
    than the Schwarzschild radius (b >> r_s = 2GM/c^2), Einstein's celebrated 1915
    geometric optics formula predicts an asymptotic deflection:

        alpha = 4 * G * M / (b * c^2) = 2 * r_s / b

    This is exactly twice the Newtonian corpuscular deflection predicted by Soldner (1801).

    Applicability and Limitations:
    - Intended solely for weak gravitational fields (b >> r_s).
    - At the solar limb (b = R_sun ~ 2.35e5 r_s), alpha ~ 1.75 arcseconds.
    - This is NOT an exact strong-field solution. For impact parameters approaching
      b ~ b_critical = (3*sqrt(3)/2) * r_s ~ 2.598 r_s, strong gravitational curvature,
      orbital winding, and photon capture occur, which require numerical null-geodesic
      integration rather than this leading-order approximation.

    Args:
        mass_kg: Deflecting lens mass in kilograms (kg). Must be finite and > 0.
        impact_parameter_m: Closest asymptotic approach distance in meters (m).
            Must be finite and > 0.

    Returns:
        Deflection angle alpha in radians (rad).

    Raises:
        TypeError: If mass_kg or impact_parameter_m is not numeric.
        ValueError: If mass_kg or impact_parameter_m is non-positive, NaN, or infinite.
    """
    m = validate_mass(mass_kg)
    b = validate_impact_parameter(impact_parameter_m)

    rs = calculate_schwarzschild_radius(m)
    return (2.0 * rs) / b


def calculate_second_order_deflection_angle(
    mass_kg: float,
    impact_parameter_m: float,
) -> float:
    """Calculate the second-order asymptotic Schwarzschild light deflection angle.

    Perturbative expansion of the Schwarzschild null geodesic equation in powers
    of the dimensionless parameter epsilon = r_s / b yields the post-post-Newtonian
    asymptotic deflection series:

        alpha = 2 * (r_s / b) + (15 * pi / 16) * (r_s / b)^2 + O((r_s / b)^3)

    The second-order term (15 * pi / 16) * (r_s / b)^2 represents the leading nonlinear
    spacetime curvature correction beyond Einstein's linear formula.

    Applicability and Limitations:
    - Valid in the intermediate-to-weak field regime (b > ~10 r_s).
    - For b = 1000 r_s, the second-order term adds ~0.147% to the leading-order deflection.
    - Near the critical threshold b -> b_critical = (3*sqrt(3)/2) * r_s, the perturbation
      series diverges because photons experience logarithmic winding around the photon
      sphere (r_ph = 1.5 r_s). This asymptotic formula CANNOT replace numerical
      geodesic integration in the strong-field regime.

    Args:
        mass_kg: Deflecting lens mass in kilograms (kg). Must be finite and > 0.
        impact_parameter_m: Impact parameter in meters (m). Must be finite and > 0.

    Returns:
        Second-order asymptotic deflection angle in radians (rad).

    Raises:
        TypeError: If mass_kg or impact_parameter_m is not numeric.
        ValueError: If mass_kg or impact_parameter_m is non-positive, NaN, or infinite.
    """
    m = validate_mass(mass_kg)
    b = validate_impact_parameter(impact_parameter_m)

    rs = calculate_schwarzschild_radius(m)
    eps = rs / b
    return (2.0 * eps) + (15.0 * math.pi / 16.0) * (eps**2)


def calculate_einstein_angular_radius(
    mass_kg: float,
    observer_lens_distance_m: float,
    observer_source_distance_m: float,
    lens_source_distance_m: float | None = None,
) -> float:
    """Calculate the Einstein angular radius theta_E in radians.

    In gravitational lens theory under the thin-lens and small-angle approximations,
    the angular scale characterizing the lens is the Einstein radius:

        theta_E = sqrt[ (4 * G * M / c^2) * (D_LS / (D_L * D_S)) ]
                = sqrt[ 2 * r_s * (D_LS / (D_L * D_S)) ]

    where:
        D_L = distance from observer to lens
        D_S = distance from observer to source
        D_LS = distance from lens to source

    Assumptions & Geometry:
    - Thin-lens approximation: The deflection occurs over a path length negligible
      compared to cosmological / astrophysical distances D_L, D_S, D_LS.
    - Small-angle approximation: theta_E << 1 rad (typically arcseconds or milliarcseconds).
    - Euclidean geometric consistency: For flat, non-expanding background coordinates,
      D_S > D_L and D_LS ≈ D_S - D_L. If lens_source_distance_m is provided, it must be
      physically consistent with D_S - D_L.

    Args:
        mass_kg: Deflecting lens mass in kilograms (kg).
        observer_lens_distance_m: Distance from observer to lens (D_L) in meters.
        observer_source_distance_m: Distance from observer to source (D_S) in meters.
        lens_source_distance_m: Distance from lens to source (D_LS) in meters.
            If None, defaults to observer_source_distance_m - observer_lens_distance_m.

    Returns:
        Einstein angular radius theta_E in radians (rad).

    Raises:
        TypeError: If any distance or mass is non-numeric.
        ValueError: If any distance or mass is non-positive, NaN, infinite, or
            violates physical geometric ordering (D_S <= D_L or D_LS inconsistent).
    """
    m = validate_mass(mass_kg)
    d_l = validate_finite_positive(
        observer_lens_distance_m, "observer_lens_distance_m", "m"
    )
    d_s = validate_finite_positive(
        observer_source_distance_m, "observer_source_distance_m", "m"
    )

    if d_s <= d_l:
        raise ValueError(
            f"Physically inconsistent lens geometry: observer-source distance D_S ({d_s} m) "
            f"must be strictly greater than observer-lens distance D_L ({d_l} m)."
        )

    expected_d_ls = d_s - d_l

    if lens_source_distance_m is None:
        d_ls = expected_d_ls
    else:
        d_ls = validate_finite_positive(
            lens_source_distance_m, "lens_source_distance_m", "m"
        )
        if d_ls >= d_s:
            raise ValueError(
                f"Physically inconsistent lens geometry: lens-source distance D_LS ({d_ls} m) "
                f"cannot be greater than or equal to observer-source distance D_S ({d_s} m)."
            )
        # Check Euclidean thin-lens consistency with 0.1% tolerance or 1 meter
        tol = max(1.0, 1e-3 * d_s)
        if abs(d_ls - expected_d_ls) > tol:
            raise ValueError(
                f"Inconsistent lens geometry: lens-source distance D_LS ({d_ls} m) "
                f"violates Euclidean thin-lens geometry; expected D_LS ≈ D_S - D_L ({expected_d_ls} m)."
            )

    rs = calculate_schwarzschild_radius(m)
    # theta_E = sqrt(2 * rs * D_LS / (D_L * D_S))
    angular_radius_sq = (2.0 * rs * d_ls) / (d_l * d_s)
    return math.sqrt(angular_radius_sq)


def calculate_einstein_radius_m(
    mass_kg: float,
    observer_lens_distance_m: float,
    observer_source_distance_m: float,
    lens_source_distance_m: float | None = None,
) -> float:
    """Calculate the physical Einstein radius R_E on the lens plane in meters.

    In the lens plane located at distance D_L from the observer, the physical radius
    corresponding to angular radius theta_E is:

        R_E = D_L * theta_E = sqrt[ (4 * G * M / c^2) * (D_L * D_LS / D_S) ]
                            = sqrt[ 2 * r_s * (D_L * D_LS / D_S) ]

    Args:
        mass_kg: Deflecting lens mass in kilograms (kg).
        observer_lens_distance_m: Distance from observer to lens (D_L) in meters.
        observer_source_distance_m: Distance from observer to source (D_S) in meters.
        lens_source_distance_m: Distance from lens to source (D_LS) in meters.
            If None, defaults to D_S - D_L.

    Returns:
        Physical Einstein radius R_E in meters (m).

    Raises:
        TypeError: If any distance or mass is non-numeric.
        ValueError: If any distance or mass is non-positive, NaN, infinite, or
            violates physical geometric ordering (D_S <= D_L or D_LS inconsistent).
    """
    d_l = validate_finite_positive(
        observer_lens_distance_m, "observer_lens_distance_m", "m"
    )
    theta_e = calculate_einstein_angular_radius(
        mass_kg=mass_kg,
        observer_lens_distance_m=d_l,
        observer_source_distance_m=observer_source_distance_m,
        lens_source_distance_m=lens_source_distance_m,
    )
    return d_l * theta_e


def solve_point_mass_lens_equation(
    beta_rad: float,
    theta_e_rad: float,
) -> PointMassLensResult:
    """Solve the point-mass lens equation for unlensed source position beta and Einstein radius theta_E.

    The scalar gravitational lens equation for a circularly symmetric point-mass lens
    relates true source position beta and image positions theta:

        beta = theta - theta_E^2 / theta

    Multiplying by theta yields the quadratic equation:
        theta^2 - beta * theta - theta_E^2 = 0

    The two roots give the angular positions of the two lensed images:
        theta_+ = (beta + sqrt(beta^2 + 4 * theta_E^2)) / 2  (primary image outside Einstein ring)
        theta_- = (beta - sqrt(beta^2 + 4 * theta_E^2)) / 2  (secondary image inside Einstein ring)

    Properties of the Solutions:
    - Product of roots: theta_+ * theta_- = -theta_E^2 (always on opposite sides of optical axis).
    - Image separation: Delta_theta = theta_+ - theta_- = sqrt(beta^2 + 4 * theta_E^2) >= 2 * theta_E.
    - Physical image roles and parity:
      * For beta > 0:
        theta_+ > +theta_E is the outer image on the same side as the source (positive parity, mu_+ > 1).
        -theta_E < theta_- < 0 is the inner image on the opposite side of the lens (negative parity, mu_- < 0).
      * For beta < 0:
        theta_- < -theta_E is the outer image on the same side as the source (positive parity, mu_- > 1).
        0 < theta_+ < +theta_E is the inner image on the opposite side of the lens (negative parity, mu_+ < 0).
      * For any non-zero beta:
        The outer image has |theta_outer| > theta_E and positive signed magnification (mu_outer > 1).
        The inner image has |theta_inner| < theta_E and negative signed magnification (mu_inner < 0).
    - Perfect alignment (beta = 0):
      theta_+ = +theta_E and theta_- = -theta_E.
      IMPORTANT: When beta = 0, rotational symmetry around the optical axis projects the
      point source into a single continuous circular Einstein ring of angular radius theta_E,
      NOT two separate point images. In ideal geometric optics, the point-source magnification
      formally diverges (caustic singularity: total_magnification = inf). In nature, this
      divergence is regularized by the finite physical size of astronomical sources and
      wave-optical diffraction.
    - Magnifications:
      Using the General Relativity Jacobian determinant:
      mu(theta) = 1 / (1 - (theta_E / theta)^4)
      With dimensionless source offset u = |beta| / theta_E:
      mu_outer = +( (u^2 + 2) / (2 * u * sqrt(u^2 + 4)) + 0.5 ) > 1
      mu_inner = -( (u^2 + 2) / (2 * u * sqrt(u^2 + 4)) - 0.5 ) < 0
      Total magnification mu_tot = |mu_+| + |mu_-| = (u^2 + 2) / (u * sqrt(u^2 + 4)).

    Args:
        beta_rad: Angular offset of unlensed source from optical axis in radians.
            Can be positive, zero, or negative.
        theta_e_rad: Einstein angular radius in radians. Must be finite and > 0.

    Returns:
        PointMassLensResult containing image positions, separation, magnifications,
        Einstein ring status, and lens equation residuals.

    Raises:
        TypeError: If beta_rad or theta_e_rad is non-numeric.
        ValueError: If beta_rad or theta_e_rad is NaN or infinite, or if theta_e_rad <= 0.
    """
    if not isinstance(beta_rad, (int, float)):
        raise TypeError(
            f"Expected numeric beta_rad, got {type(beta_rad).__name__}."
        )
    b_val = float(beta_rad)
    if math.isnan(b_val):
        raise ValueError("Invalid beta_rad: value cannot be NaN.")
    if math.isinf(b_val):
        raise ValueError(f"Invalid beta_rad: value cannot be infinite ({b_val}).")

    te = validate_finite_positive(theta_e_rad, "theta_e_rad", "rad")

    # Compute sqrt(beta^2 + 4 * theta_E^2) stably using hypot
    sqrt_disc = math.hypot(b_val, 2.0 * te)

    # Numerically stable quadratic formula to prevent catastrophic cancellation:
    # When beta >= 0, theta_+ = (beta + sqrt_disc) / 2 is well-conditioned;
    # theta_- is obtained via Vieta's formula: theta_- = -theta_E^2 / theta_+.
    # When beta < 0, theta_- = (beta - sqrt_disc) / 2 is well-conditioned;
    # theta_+ is obtained via Vieta's formula: theta_+ = -theta_E^2 / theta_-.
    if b_val >= 0.0:
        theta_plus = (b_val + sqrt_disc) / 2.0
        theta_minus = -(te**2) / theta_plus
    else:
        theta_minus = (b_val - sqrt_disc) / 2.0
        theta_plus = -(te**2) / theta_minus

    separation = theta_plus - theta_minus

    # Residual verification: beta - (theta - theta_E^2 / theta)
    residual_plus = b_val - (theta_plus - (te**2) / theta_plus)
    residual_minus = b_val - (theta_minus - (te**2) / theta_minus)

    is_ring = b_val == 0.0

    if is_ring:
        # At beta = 0, point-mass lens magnification formally diverges on the caustic,
        # representing infinite geometric-optics magnification of the continuous Einstein ring
        mag_plus = float("inf")
        mag_minus = float("-inf")
        tot_mag = float("inf")
    else:
        u = abs(b_val) / te
        u_sq = u**2
        u_term = (u_sq + 2.0) / (2.0 * u * math.sqrt(u_sq + 4.0))

        # Physical parity and signed magnifications:
        # The outer image (|theta| > theta_E) lies on the same side as the source
        # and has positive parity: mu_outer = u_term + 0.5 > 1.
        # The inner image (|theta| < theta_E) lies on the opposite side of the lens
        # and has negative parity: mu_inner = -(u_term - 0.5) < 0.
        if b_val > 0.0:
            # beta > 0: theta_+ is outer (|theta_+| > theta_E), theta_- is inner (|theta_-| < theta_E)
            mag_plus = u_term + 0.5
            mag_minus = -(u_term - 0.5)
        else:
            # beta < 0: theta_- is outer (|theta_-| > theta_E), theta_+ is inner (|theta_+| < theta_E)
            mag_plus = -(u_term - 0.5)
            mag_minus = u_term + 0.5

        tot_mag = abs(mag_plus) + abs(mag_minus)

    return PointMassLensResult(
        beta_rad=b_val,
        theta_e_rad=te,
        theta_plus_rad=theta_plus,
        theta_minus_rad=theta_minus,
        image_separation_rad=separation,
        magnification_plus=mag_plus,
        magnification_minus=mag_minus,
        total_magnification=tot_mag,
        is_einstein_ring=is_ring,
        residual_plus_rad=residual_plus,
        residual_minus_rad=residual_minus,
    )


def calculate_einstein_ring_angular_radius(
    mass_kg: float,
    observer_lens_distance_m: float,
    observer_source_distance_m: float,
    lens_source_distance_m: float | None = None,
) -> float:
    """Calculate the Einstein ring angular radius for perfect source-lens-observer alignment.

    When the source lies precisely along the optical axis joining observer and lens
    (source angular offset beta = 0), azimuthal symmetry projects the background source
    into a continuous circle in the sky: the Einstein ring.

    This function reuses the validated Einstein-radius mathematics:
        theta_ring = theta_E = sqrt[ (4 * G * M / c^2) * (D_LS / (D_L * D_S)) ]

    CRUCIAL SCIENTIFIC DISTINCTION:
    - Einstein Ring (theta_ring):
      A weak-field geometric lensing phenomenon. Its angular size depends on the
      distances between observer, lens, and source. For astronomical lenses, the physical
      ring radius in the lens plane R_E = D_L * theta_E is of order 10^8 - 10^12 meters
      (fractions of an AU to parsecs).
    - Photon Ring / Photon Sphere (r_ph = 1.5 r_s, b_crit = 3*sqrt(3)/2 * r_s):
      An intrinsic strong-gravity feature of the black hole metric where light loops
      around the event horizon at r ~ 1.5 r_s (tens of kilometers for stellar black holes).
      It is completely independent of the distances to the source and observer.

    Args:
        mass_kg: Deflecting lens mass in kilograms (kg).
        observer_lens_distance_m: Distance from observer to lens (D_L) in meters.
        observer_source_distance_m: Distance from observer to source (D_S) in meters.
        lens_source_distance_m: Distance from lens to source (D_LS) in meters.
            If None, defaults to D_S - D_L.

    Returns:
        Einstein ring angular radius in radians (rad).
    """
    return calculate_einstein_angular_radius(
        mass_kg=mass_kg,
        observer_lens_distance_m=observer_lens_distance_m,
        observer_source_distance_m=observer_source_distance_m,
        lens_source_distance_m=lens_source_distance_m,
    )

"""Advanced Strong Gravitational Lensing: Singular Isothermal Sphere (SIS) Model.

Phase 1, Week 1, Day 8: SIS Density, Deflection, Lens Equation, Multiple Images,
Critical Curves, Caustics, and Point-Mass Comparison.

This module implements the analytical formulations of strong gravitational lensing
produced by a Singular Isothermal Sphere (SIS), commonly used to model elliptical
and spiral galaxies:
1. 3D Mass Density Profile:
       rho(r) = sigma_v^2 / (2 * pi * G * r^2)
2. Constant Physical Deflection:
       alpha_hat = 4 * pi * (sigma_v / c)^2
3. Reduced Deflection and SIS Einstein Angular Radius:
       alpha_red = (D_LS / D_S) * alpha_hat = theta_E
       theta_E = 4 * pi * (sigma_v / c)^2 * (D_LS / D_S)
       R_E = D_L * theta_E
4. One-Dimensional Signed SIS Lens Equation:
       beta = theta - theta_E * sgn(theta)
5. Multiple Images & Demagnification:
       - For 0 < |beta| < theta_E: 2 physical images
         theta_outer = beta + sgn(beta) * theta_E  (positive parity, mu_outer > 1)
         theta_inner = beta - sgn(beta) * theta_E  (negative parity, mu_inner < 0)
       - For |beta| > theta_E: 1 physical image
         theta_outer = beta + sgn(beta) * theta_E
       - For |beta| == theta_E: 1 physical image (central singularity is not an image)
       - For beta == 0: 1 continuous Einstein ring of angular radius theta_E
6. Tangential Critical Curve (|theta| = theta_E) and Point Caustic (beta = 0).
   Note: The ideal SIS possesses NO radial critical curve (radial eigenvalue lambda_r = 1 != 0).
7. Model Comparison between Point-Mass (Schwarzschild) and SIS Lensing.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from backend.physics_engine.constants import (
    GRAVITATIONAL_CONSTANT,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.gravitational_lensing import (
    PointMassLensResult,
    solve_point_mass_lens_equation,
)
from backend.physics_engine.units import (
    validate_finite_positive,
    validate_radius,
    validate_velocity_dispersion,
)


@dataclass(frozen=True)
class SISLensResult:
    """Immutable result structure containing Singular Isothermal Sphere (SIS) lens solutions.

    Attributes:
        beta_rad: Unlensed source angular position relative to optical axis in radians.
        theta_e_rad: SIS Einstein angular radius in radians.
        image_positions_rad: Tuple containing all physical image angular positions in radians.
        image_count: Number of physical point images (1 or 2; 2 for ring bounds at beta=0).
        outer_image_rad: Angular position of the outer image in radians.
        inner_image_rad: Angular position of the inner image in radians, or None if no inner image.
        magnification_outer: Signed magnification of the outer image (positive parity, mu > 1).
        magnification_inner: Signed magnification of the inner image (negative parity, mu < 0), or None.
        signed_magnifications: Tuple containing signed magnifications for all physical images.
        total_magnification: Total magnification (sum of absolute values of individual magnifications).
        is_einstein_ring: True if source is perfectly aligned (beta = 0), producing an Einstein ring.
        image_parities: Tuple of parities (+1 for outer image, -1 for inner image).
        residuals_rad: Tuple of lens equation residuals beta - (theta - theta_E * sgn(theta)).
    """

    beta_rad: float
    theta_e_rad: float
    image_positions_rad: tuple[float, ...]
    image_count: int
    outer_image_rad: float
    inner_image_rad: float | None
    magnification_outer: float
    magnification_inner: float | None
    signed_magnifications: tuple[float, ...]
    total_magnification: float
    is_einstein_ring: bool
    image_parities: tuple[int, ...]
    residuals_rad: tuple[float, ...]


@dataclass(frozen=True)
class SISCriticalCurvesResult:
    """Immutable structure representing SIS critical curves in the image plane and caustics in the source plane.

    Attributes:
        theta_e_rad: SIS Einstein angular radius in radians.
        tangential_critical_radius_rad: Angular radius of the tangential critical curve (|theta| = theta_E).
        tangential_caustic_position_rad: Angular position of the tangential caustic (beta = 0).
        has_radial_critical_curve: False (an ideal SIS possesses no radial critical curve).
        radial_critical_radius_rad: None (no radial critical curve exists for ideal SIS).
        radial_caustic_position_rad: None (no radial caustic exists for ideal SIS).
        notes: Physical explanation of the critical structures.
    """

    theta_e_rad: float
    tangential_critical_radius_rad: float
    tangential_caustic_position_rad: float
    has_radial_critical_curve: bool
    radial_critical_radius_rad: None
    radial_caustic_position_rad: None
    notes: str


@dataclass(frozen=True)
class LensingModelComparisonResult:
    """Immutable structure comparing Point-Mass and Singular Isothermal Sphere (SIS) lensing models.

    Attributes:
        beta_rad: Unlensed source angular position in radians.
        theta_e_rad: Normalized Einstein angular radius in radians (identical for both models).
        point_mass_result: PointMassLensResult from Day 7 point-mass lens solver.
        sis_result: SISLensResult from Day 8 SIS lens solver.
        point_mass_image_count: Number of images produced by the point-mass lens (always 2 for beta != 0).
        sis_image_count: Number of images produced by the SIS lens (2 for |beta| < theta_E, 1 otherwise).
        image_count_difference: Difference in image count (point_mass_image_count - sis_image_count).
        point_mass_total_magnification: Total magnification for the point-mass lens.
        sis_total_magnification: Total magnification for the SIS lens.
        point_mass_equation_formula: Theoretical scalar lens equation for point-mass model.
        sis_equation_formula: Theoretical scalar lens equation for SIS model.
        critical_curve_comparison: Descriptive summary comparing critical curves and caustics.
    """

    beta_rad: float
    theta_e_rad: float
    point_mass_result: PointMassLensResult
    sis_result: SISLensResult
    point_mass_image_count: int
    sis_image_count: int
    image_count_difference: int
    point_mass_total_magnification: float
    sis_total_magnification: float
    point_mass_equation_formula: str
    sis_equation_formula: str
    critical_curve_comparison: str


def calculate_sis_density(
    velocity_dispersion_m_s: float,
    radius_m: float,
) -> float:
    """Calculate the 3D mass density rho(r) of a Singular Isothermal Sphere (SIS).

    The Singular Isothermal Sphere describes a self-gravitating, spherically symmetric
    distribution of collisionless particles (stars or dark matter) with an isotropic
    Maxwellian velocity distribution characterized by a constant 1D velocity dispersion sigma_v:

        rho(r) = sigma_v^2 / (2 * pi * G * r^2)  [kg/m^3]

    Physical Assumptions and Limitations:
    - Spherical symmetry and hydrostatic equilibrium: dp/dr = -G M(r) rho(r) / r^2,
      where p(r) = rho(r) * sigma_v^2 is the isotropic pressure.
    - Central Singularity: rho(r) -> inf as r -> 0. In real galaxies, this non-physical
      singularity is replaced by a finite core radius r_core or central supermassive black hole.
    - Infinite Total Mass: Integrating 4 * pi * r^2 * rho(r) dr from 0 to R yields
      M(R) = (2 * sigma_v^2 / G) * R, which diverges linearly as R -> inf. Real galaxies
      possess a physical truncation or virial radius.

    Args:
        velocity_dispersion_m_s: 1D velocity dispersion in meters per second (m/s).
            Must be finite and > 0.
        radius_m: Physical radial distance from the lens center in meters (m).
            Must be finite and > 0.

    Returns:
        Mass density rho(r) in kilograms per cubic meter (kg/m^3).

    Raises:
        TypeError: If velocity_dispersion_m_s or radius_m is not numeric.
        ValueError: If velocity_dispersion_m_s or radius_m is non-positive, NaN, or infinite.
    """
    sigma_v = validate_velocity_dispersion(velocity_dispersion_m_s)
    r = validate_radius(radius_m)

    # rho(r) = sigma_v^2 / (2 * pi * G * r^2)
    numerator = sigma_v**2
    denominator = 2.0 * math.pi * GRAVITATIONAL_CONSTANT * (r**2)
    return numerator / denominator


def calculate_sis_physical_deflection_angle(
    velocity_dispersion_m_s: float,
) -> float:
    """Calculate the physical light deflection angle hat{alpha} produced by an SIS lens.

    Projecting the 3D SIS density profile along the line of sight yields the surface
    mass density Sigma(xi) = sigma_v^2 / (2 * G * xi), where xi is the impact parameter
    in the lens plane. The enclosed 2D cylinder mass within radius xi is:
        M_2D(xi) = pi * xi * sigma_v^2 / G

    Substituting into General Relativity's thin-lens deflection integral yields:
        hat{alpha} = 4 * G * M_2D(xi) / (c^2 * xi) = 4 * pi * (sigma_v / c)^2  [radians]

    Crucial Physical Feature:
    Unlike a point-mass lens (where hat{alpha} = 4GM / (c^2 * b) scales inversely with b),
    the physical deflection angle of an SIS is strictly CONSTANT, independent of the
    impact parameter xi. Every photon passing through an SIS lens is deflected by the
    exact same angle toward the lens center!

    Args:
        velocity_dispersion_m_s: 1D velocity dispersion in meters per second (m/s).
            Must be finite and > 0.

    Returns:
        Physical deflection angle hat{alpha} in radians (rad).

    Raises:
        TypeError: If velocity_dispersion_m_s is not numeric.
        ValueError: If velocity_dispersion_m_s is non-positive, NaN, or infinite.
    """
    sigma_v = validate_velocity_dispersion(velocity_dispersion_m_s)
    return 4.0 * math.pi * ((sigma_v / SPEED_OF_LIGHT) ** 2)


def calculate_sis_einstein_angular_radius(
    velocity_dispersion_m_s: float,
    observer_lens_distance_m: float,
    observer_source_distance_m: float,
    lens_source_distance_m: float | None = None,
) -> float:
    """Calculate the SIS Einstein angular radius theta_E in radians.

    In thin-lens geometry, the reduced deflection angle is:
        alpha_red = (D_LS / D_S) * hat{alpha}

    Because hat{alpha} = 4 * pi * (sigma_v / c)^2 is constant, the reduced deflection
    angle is identically equal to the SIS Einstein radius:
        theta_E = alpha_red = 4 * pi * (sigma_v / c)^2 * (D_LS / D_S)  [radians]

    Dimensionality Note:
    Radians are a dimensionless SI unit (m / m), but theta_E physically represents
    an angular radius on the observer's celestial sphere.

    Args:
        velocity_dispersion_m_s: 1D velocity dispersion in meters per second (m/s).
        observer_lens_distance_m: Distance from observer to lens (D_L) in meters.
        observer_source_distance_m: Distance from observer to source (D_S) in meters.
        lens_source_distance_m: Distance from lens to source (D_LS) in meters.
            If None, defaults to D_S - D_L.

    Returns:
        SIS Einstein angular radius theta_E in radians (rad).

    Raises:
        TypeError: If any input is non-numeric.
        ValueError: If velocity dispersion or distances are non-positive, NaN, infinite,
            or if the distance geometry is inconsistent (D_S <= D_L or D_LS inconsistent).
    """
    sigma_v = validate_velocity_dispersion(velocity_dispersion_m_s)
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
        tol = max(1.0, 1e-3 * d_s)
        if abs(d_ls - expected_d_ls) > tol:
            raise ValueError(
                f"Inconsistent lens geometry: lens-source distance D_LS ({d_ls} m) "
                f"violates Euclidean thin-lens geometry; expected D_LS ≈ D_S - D_L ({expected_d_ls} m)."
            )

    hat_alpha = calculate_sis_physical_deflection_angle(sigma_v)
    return hat_alpha * (d_ls / d_s)


def calculate_sis_einstein_radius_m(
    velocity_dispersion_m_s: float,
    observer_lens_distance_m: float,
    observer_source_distance_m: float,
    lens_source_distance_m: float | None = None,
) -> float:
    """Calculate the physical SIS Einstein radius R_E in the lens plane in meters.

    The physical radius corresponding to angular radius theta_E in the lens plane at D_L is:
        R_E = D_L * theta_E = 4 * pi * (sigma_v / c)^2 * (D_L * D_LS / D_S)  [meters]

    Args:
        velocity_dispersion_m_s: 1D velocity dispersion in meters per second (m/s).
        observer_lens_distance_m: Distance from observer to lens (D_L) in meters.
        observer_source_distance_m: Distance from observer to source (D_S) in meters.
        lens_source_distance_m: Distance from lens to source (D_LS) in meters.

    Returns:
        Physical SIS Einstein radius R_E in meters (m).
    """
    d_l = validate_finite_positive(
        observer_lens_distance_m, "observer_lens_distance_m", "m"
    )
    theta_e = calculate_sis_einstein_angular_radius(
        velocity_dispersion_m_s=velocity_dispersion_m_s,
        observer_lens_distance_m=d_l,
        observer_source_distance_m=observer_source_distance_m,
        lens_source_distance_m=lens_source_distance_m,
    )
    return d_l * theta_e


def calculate_sis_reduced_deflection_angle(
    velocity_dispersion_m_s: float,
    observer_lens_distance_m: float,
    observer_source_distance_m: float,
    lens_source_distance_m: float | None = None,
) -> float:
    """Calculate the reduced deflection angle magnitude alpha_red of an SIS lens.

    In thin-lens geometry, alpha_red = (D_LS / D_S) * hat{alpha}. For an SIS,
    alpha_red is identical to the Einstein angular radius theta_E.

    Args:
        velocity_dispersion_m_s: 1D velocity dispersion in meters per second (m/s).
        observer_lens_distance_m: Distance from observer to lens (D_L) in meters.
        observer_source_distance_m: Distance from observer to source (D_S) in meters.
        lens_source_distance_m: Distance from lens to source (D_LS) in meters.

    Returns:
        Reduced deflection angle in radians (rad).
    """
    return calculate_sis_einstein_angular_radius(
        velocity_dispersion_m_s=velocity_dispersion_m_s,
        observer_lens_distance_m=observer_lens_distance_m,
        observer_source_distance_m=observer_source_distance_m,
        lens_source_distance_m=lens_source_distance_m,
    )


def solve_sis_lens_equation(
    beta_rad: float,
    theta_e_rad: float,
) -> SISLensResult:
    """Solve the one-dimensional signed Singular Isothermal Sphere (SIS) lens equation.

    The scalar SIS lens equation for true source position beta and image position theta is:
        beta = theta - theta_E * sgn(theta)

    where sgn(theta) is +1 for theta > 0 and -1 for theta < 0.

    Physical Regimes and Image Configurations:
    1. Perfect Alignment (beta = 0):
       Axial symmetry produces a complete circular Einstein ring of radius |theta| = theta_E.
       Image bounds: theta_+ = +theta_E, theta_- = -theta_E.
       In ideal geometric optics, the magnification of the continuous ring diverges (infinity).
    2. Multiple-Image Region (0 < |beta| < theta_E):
       Two physical images are formed on opposite sides of the lens:
       - Outer image: On the same side as the source beta:
         theta_outer = beta + sgn(beta) * theta_E  (|theta_outer| > theta_E)
         Magnification: mu_outer = 1 + theta_E / |beta| > 1 (positive parity).
       - Inner image: On the opposite side of the lens from beta:
         theta_inner = beta - sgn(beta) * theta_E  (|theta_inner| < theta_E)
         Magnification: mu_inner = 1 - theta_E / |beta| < 0 (negative parity).
       Total magnification: mu_total = mu_outer + |mu_inner| = 2 * theta_E / |beta|.
    3. Single-Image Region (|beta| > theta_E):
       Only one physical image exists!
       The candidate inner image would have sgn(theta) conflicting with the inward deflection,
       meaning light would have to bend outward (unphysical). Hence:
       theta_outer = beta + sgn(beta) * theta_E
       theta_inner = None
       Total magnification: mu_total = mu_outer = 1 + theta_E / |beta|.
    4. Critical Boundary (|beta| == theta_E):
       Exactly 1 physical image at theta = 2 * beta. The second candidate root lands exactly
       at the coordinate singularity theta = 0, where the infinite mass density absorbs or
       scatters light without forming an image.

    Args:
        beta_rad: Unlensed source angular offset in radians.
        theta_e_rad: SIS Einstein angular radius in radians. Must be finite and > 0.

    Returns:
        SISLensResult containing physical image positions, image count, outer/inner assignments,
        signed magnifications, total magnification, ring status, parities, and residuals.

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

    is_ring = b_val == 0.0

    if is_ring:
        # beta == 0: Perfect alignment, continuous Einstein ring
        # Symmetric bounding points at +theta_E and -theta_E represent the ring
        th_outer = te
        th_inner = -te
        img_positions = (th_outer, th_inner)
        img_count = 2  # Representative ring bounding coordinates
        mag_outer = float("inf")
        mag_inner = float("-inf")
        signed_mags = (mag_outer, mag_inner)
        tot_mag = float("inf")
        parities = (1, -1)
        res_outer = 0.0
        res_inner = 0.0
        residuals = (res_outer, res_inner)

        return SISLensResult(
            beta_rad=b_val,
            theta_e_rad=te,
            image_positions_rad=img_positions,
            image_count=img_count,
            outer_image_rad=th_outer,
            inner_image_rad=th_inner,
            magnification_outer=mag_outer,
            magnification_inner=mag_inner,
            signed_magnifications=signed_mags,
            total_magnification=tot_mag,
            is_einstein_ring=True,
            image_parities=parities,
            residuals_rad=residuals,
        )

    abs_beta = abs(b_val)
    sgn_beta = 1.0 if b_val > 0.0 else -1.0

    # Outer image always exists on the same side as beta: |theta_outer| = |beta| + theta_E
    th_outer = b_val + sgn_beta * te
    mag_outer = 1.0 + (te / abs_beta)
    res_outer = b_val - (th_outer - te * (1.0 if th_outer > 0 else -1.0))

    if abs_beta < te:
        # Two-image regime (0 < |beta| < theta_E)
        # Inner image exists on the opposite side of the lens:
        th_inner = b_val - sgn_beta * te
        mag_inner = 1.0 - (te / abs_beta)  # strictly negative (negative parity)
        res_inner = b_val - (th_inner - te * (1.0 if th_inner > 0 else -1.0))

        img_positions = (th_outer, th_inner)
        img_count = 2
        signed_mags = (mag_outer, mag_inner)
        tot_mag = mag_outer + abs(mag_inner)  # equals 2 * theta_E / abs_beta
        parities = (1, -1)
        residuals = (res_outer, res_inner)

        return SISLensResult(
            beta_rad=b_val,
            theta_e_rad=te,
            image_positions_rad=img_positions,
            image_count=img_count,
            outer_image_rad=th_outer,
            inner_image_rad=th_inner,
            magnification_outer=mag_outer,
            magnification_inner=mag_inner,
            signed_magnifications=signed_mags,
            total_magnification=tot_mag,
            is_einstein_ring=False,
            image_parities=parities,
            residuals_rad=residuals,
        )
    else:
        # Single-image regime (|beta| >= theta_E)
        # For |beta| == theta_E, candidate inner root is theta=0 (central singularity, non-image)
        # For |beta| > theta_E, candidate inner root violates sgn(theta)
        img_positions = (th_outer,)
        img_count = 1
        signed_mags = (mag_outer,)
        tot_mag = mag_outer
        parities = (1,)
        residuals = (res_outer,)

        return SISLensResult(
            beta_rad=b_val,
            theta_e_rad=te,
            image_positions_rad=img_positions,
            image_count=img_count,
            outer_image_rad=th_outer,
            inner_image_rad=None,
            magnification_outer=mag_outer,
            magnification_inner=None,
            signed_magnifications=signed_mags,
            total_magnification=tot_mag,
            is_einstein_ring=False,
            image_parities=parities,
            residuals_rad=residuals,
        )


def calculate_sis_critical_curves_and_caustics(
    theta_e_rad: float,
) -> SISCriticalCurvesResult:
    """Determine the critical curves and caustics for an axisymmetric SIS lens.

    In gravitational lensing theory:
    - Critical curves are the loci in the image plane (theta) where the Jacobian determinant
      of the lens mapping vanishes (det J = 0), producing formal infinite magnification.
    - Caustics are the corresponding loci in the source plane (beta) obtained by mapping
      critical curves through the lens equation: beta = theta - alpha_red(theta).

    For an axisymmetric SIS lens:
        det J = (1 - theta_E / |theta|) * (1)
    1. Tangential Critical Curve:
       Vanishing tangential eigenvalue: 1 - theta_E / |theta| = 0 => |theta| = theta_E.
       In the image plane, this is a circle of radius theta_E: the Einstein ring.
    2. Tangential Caustic:
       Mapping |theta| = theta_E through beta = theta - theta_E * sgn(theta) gives:
       beta = 0.
       The tangential critical curve collapses to a single point: the optical axis (beta = 0).
    3. Radial Critical Curve:
       The radial eigenvalue is lambda_r = dbeta / dtheta = 1.
       Because lambda_r = 1 != 0 for all theta != 0, an ideal SIS possesses NO radial critical
       curve and NO radial caustic away from the central coordinate singularity.

    Args:
        theta_e_rad: SIS Einstein angular radius in radians. Must be finite and > 0.

    Returns:
        SISCriticalCurvesResult containing tangential radius, caustic point, and no-radial flags.
    """
    te = validate_finite_positive(theta_e_rad, "theta_e_rad", "rad")

    notes = (
        "Axisymmetric SIS has a tangential critical curve at |theta| = theta_E mapping to "
        "a point caustic at beta = 0. The radial eigenvalue lambda_r = 1 never vanishes away "
        "from the origin, so an ideal SIS has no radial critical curve."
    )

    return SISCriticalCurvesResult(
        theta_e_rad=te,
        tangential_critical_radius_rad=te,
        tangential_caustic_position_rad=0.0,
        has_radial_critical_curve=False,
        radial_critical_radius_rad=None,
        radial_caustic_position_rad=None,
        notes=notes,
    )


def compare_point_mass_and_sis(
    beta_rad: float,
    theta_e_rad: float,
) -> LensingModelComparisonResult:
    """Compare Point-Mass (Schwarzschild) and Singular Isothermal Sphere (SIS) lensing.

    Given identical source position beta and identical Einstein angular radius theta_E,
    this function performs a rigorous analytical side-by-side comparison of:
    1. Lens equations:
       - Point Mass: beta = theta - theta_E^2 / theta
       - SIS: beta = theta - theta_E * sgn(theta)
    2. Image multiplicity:
       - Point Mass: Always produces 2 physical images for any non-zero source position (beta != 0).
       - SIS: Produces 2 physical images ONLY in the strong-lensing regime (0 < |beta| < theta_E).
         For |beta| >= theta_E, the SIS produces exactly 1 physical image.
    3. Magnification and Parity:
       - Point Mass: Total magnification mu_tot = (u^2 + 2) / (u * sqrt(u^2 + 4)) where u = |beta| / theta_E.
       - SIS: Total magnification mu_tot = 2 * theta_E / |beta| (in 2-image region), or 1 + theta_E / |beta| (in 1-image region).
    4. Einstein Ring:
       - Both models produce a circular Einstein ring of radius theta_E under perfect alignment (beta = 0).

    Args:
        beta_rad: Unlensed source position in radians.
        theta_e_rad: Einstein angular radius in radians. Must be finite and > 0.

    Returns:
        LensingModelComparisonResult containing side-by-side evaluation.
    """
    point_mass_res = solve_point_mass_lens_equation(beta_rad, theta_e_rad)
    sis_res = solve_sis_lens_equation(beta_rad, theta_e_rad)

    # For point mass, for any beta != 0, exactly 2 images are produced
    pm_count = 2
    sis_count = sis_res.image_count

    crit_summary = (
        "Both models share a tangential critical curve at |theta| = theta_E corresponding "
        "to a point caustic at beta = 0. However, the point-mass lens produces 2 images for "
        "all non-zero beta, whereas the SIS lens transitions from 2 images to 1 image when "
        "the source moves outside the Einstein radius (|beta| >= theta_E)."
    )

    return LensingModelComparisonResult(
        beta_rad=float(beta_rad),
        theta_e_rad=float(theta_e_rad),
        point_mass_result=point_mass_res,
        sis_result=sis_res,
        point_mass_image_count=pm_count,
        sis_image_count=sis_count,
        image_count_difference=pm_count - sis_count,
        point_mass_total_magnification=point_mass_res.total_magnification,
        sis_total_magnification=sis_res.total_magnification,
        point_mass_equation_formula="beta = theta - theta_E^2 / theta",
        sis_equation_formula="beta = theta - theta_E * sgn(theta)",
        critical_curve_comparison=crit_summary,
    )


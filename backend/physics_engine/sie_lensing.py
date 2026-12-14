"""Singular Isothermal Ellipsoid (SIE) Lens Model and External Gravitational Shear.

Phase 1, Week 2, Day 9: SIE Mass Profile, Deflection Angle, External Shear Matrix,
Combined 2D Lens Equation Solver, Analytical Jacobian, Image Parity, Magnification,
Critical Curves, and Caustics.

This module implements the analytical and numerical formulations of strong gravitational
lensing produced by a Singular Isothermal Ellipsoid (SIE) with external tidal shear,
following the standard astrophysical conventions of Kormann, Schneider, and Bartelmann (1994):
1. Elliptical Convergence Profile (surface mass density normalized by critical density):
       kappa(x, y) = (b * sqrt(q)) / (2 * psi)
   where psi = sqrt(q^2 * x^2 + y^2), b is the characteristic angular scale (Einstein radius),
   and q in (0, 1] is the minor-to-major axis ratio (semi-minor along y, semi-major along x).
2. Analytical SIE Deflection Angles (Kormann et al. 1994):
       For q < 1, let Delta = sqrt(1 - q^2):
           alpha_x = (b * sqrt(q) / Delta) * arctan(Delta * x / psi)
           alpha_y = (b * sqrt(q) / Delta) * arctanh(Delta * y / psi)
       Circular Limit (q -> 1):
           alpha_x = b * x / sqrt(x^2 + y^2)
           alpha_y = b * y / sqrt(x^2 + y^2)
       which continuously and identically reduces to the Singular Isothermal Sphere (SIS).
3. Deflection Gradient and Poisson Consistency:
       d(alpha_x)/dx = (b * sqrt(q) * y^2) / (r^2 * psi)
       d(alpha_x)/dy = -(b * sqrt(q) * x * y) / (r^2 * psi)
       d(alpha_y)/dx = -(b * sqrt(q) * x * y) / (r^2 * psi)
       d(alpha_y)/dy = (b * sqrt(q) * x^2) / (r^2 * psi)
       Trace: d(alpha_x)/dx + d(alpha_y)/dy = (b * sqrt(q)) / psi = 2 * kappa(x, y)
       Irrotational: d(alpha_x)/dy = d(alpha_y)/dx
4. External Gravitational Shear:
       gamma_1 = gamma * cos(2 * phi_gamma)
       gamma_2 = gamma * sin(2 * phi_gamma)
       alpha_gamma = Gamma . theta = [gamma_1 * theta_x + gamma_2 * theta_y,
                                      gamma_2 * theta_x - gamma_1 * theta_y]
       Tr(Gamma) = 0, det(Gamma) = -gamma^2
5. 2D Lens Equation:
       beta = theta - alpha_SIE(theta) - alpha_gamma(theta)
6. Analytical Lens Jacobian & Magnification:
       A = I - grad(alpha_SIE) - Gamma
       det(A) = A_11 * A_22 - A_12^2
       mu = 1 / det(A)
       Parity = sgn(det(A))  (+1 for positive parity, -1 for negative parity)
7. Exact Tangential Critical Curve & Diamond (Astroid) Caustic:
       det(A) = 0 yields an exact, closed-form radial profile r_crit(phi) for each polar ray:
       r_crit(phi) = [(1 + gamma_1) * D_11(phi) + (1 - gamma_1) * D_22(phi) + 2 * gamma_2 * D_12(phi)] / (1 - gamma^2)
       where D_ij are the angular components of grad(alpha_SIE).
       Caustics are obtained by mapping the critical curve to the source plane via the lens equation.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence

import numpy as np
from scipy.optimize import root

from backend.physics_engine.units import validate_finite_positive


def validate_axis_ratio(q: float) -> float:
    """Validate that an axis ratio q is numeric, finite, and in the half-open interval (0, 1].

    Args:
        q: Minor-to-major axis ratio (semi-minor / semi-major).

    Returns:
        Validated axis ratio as a float.

    Raises:
        TypeError: If q is not numeric.
        ValueError: If q is NaN, infinite, <= 0, or > 1.
    """
    if not isinstance(q, (int, float)):
        raise TypeError(
            f"Invalid type for axis ratio q: expected float or int, got {type(q).__name__}."
        )
    val = float(q)
    if math.isnan(val):
        raise ValueError("Invalid axis ratio q: value cannot be NaN.")
    if math.isinf(val):
        raise ValueError(f"Invalid axis ratio q: value cannot be infinite ({val}).")
    if val <= 0.0 or val > 1.0:
        raise ValueError(
            f"Invalid axis ratio q: must satisfy 0 < q <= 1.0, got {val}."
        )
    return val


def validate_external_shear(gamma: float) -> float:
    """Validate that external shear magnitude gamma is numeric, finite, and non-negative (>= 0).

    Args:
        gamma: Dimensionless external shear magnitude.

    Returns:
        Validated shear magnitude as a float.

    Raises:
        TypeError: If gamma is not numeric.
        ValueError: If gamma is NaN, infinite, or negative.
    """
    if not isinstance(gamma, (int, float)):
        raise TypeError(
            f"Invalid type for external shear gamma: expected float or int, got {type(gamma).__name__}."
        )
    val = float(gamma)
    if math.isnan(val):
        raise ValueError("Invalid external shear gamma: value cannot be NaN.")
    if math.isinf(val):
        raise ValueError(f"Invalid external shear gamma: value cannot be infinite ({val}).")
    if val < 0.0:
        raise ValueError(
            f"Invalid external shear gamma: must be non-negative (>= 0), got {val}."
        )
    return val


def validate_shear_angle(phi_gamma_rad: float) -> float:
    """Validate that external shear position angle phi_gamma is numeric and finite.

    Args:
        phi_gamma_rad: External shear position angle in radians.

    Returns:
        Validated shear position angle as a float in radians.

    Raises:
        TypeError: If phi_gamma_rad is not numeric.
        ValueError: If phi_gamma_rad is NaN or infinite.
    """
    if not isinstance(phi_gamma_rad, (int, float)):
        raise TypeError(
            f"Invalid type for shear angle phi_gamma: expected float or int, got {type(phi_gamma_rad).__name__}."
        )
    val = float(phi_gamma_rad)
    if math.isnan(val):
        raise ValueError("Invalid shear angle phi_gamma: value cannot be NaN.")
    if math.isinf(val):
        raise ValueError(f"Invalid shear angle phi_gamma: value cannot be infinite ({val}).")
    return val


def validate_coordinate_2d(coord: Sequence[float], name: str = "coordinate") -> tuple[float, float]:
    """Validate that a 2D coordinate pair (x, y) contains two finite numeric values.

    Args:
        coord: 2-element sequence of floats.
        name: Name of the coordinate for descriptive error reporting.

    Returns:
        Validated tuple of two floats (x, y).

    Raises:
        TypeError: If coord is not a 2-element sequence of numbers.
        ValueError: If elements are NaN or infinite.
    """
    if not isinstance(coord, (tuple, list, np.ndarray)) or len(coord) != 2:
        raise TypeError(
            f"Expected 2-element sequence for {name}, got {type(coord).__name__} of length {len(coord) if hasattr(coord, '__len__') else 'unknown'}."
        )
    x, y = coord[0], coord[1]
    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
        raise TypeError(f"All components of {name} must be numeric floats or ints.")
    fx, fy = float(x), float(y)
    if math.isnan(fx) or math.isnan(fy):
        raise ValueError(f"Components of {name} cannot be NaN: ({fx}, {fy}).")
    if math.isinf(fx) or math.isinf(fy):
        raise ValueError(f"Components of {name} cannot be infinite: ({fx}, {fy}).")
    return fx, fy


@dataclass(frozen=True)
class SIELensImage:
    """Immutable representation of an individual lensed image produced by an SIE lens.

    Attributes:
        position_rad: Angular coordinates (theta_x, theta_y) in radians.
        magnification: Signed local point magnification mu = 1 / det(A).
        parity: Parity sign (+1 for positive / upright, -1 for negative / inverted).
        residual_rad: Euclidean norm of the lens equation residual ||beta - (theta - alpha)|| in radians.
    """

    position_rad: tuple[float, float]
    magnification: float
    parity: int
    residual_rad: float


@dataclass(frozen=True)
class SIELensResult:
    """Immutable container for full 2D lens equation solutions with an SIE and external shear.

    Attributes:
        beta_rad: Unlensed source position (beta_x, beta_y) in radians.
        b_rad: Characteristic Einstein angular scale b in radians.
        q: Axis ratio (0 < q <= 1).
        gamma: External shear magnitude (>= 0).
        phi_gamma_rad: External shear position angle in radians.
        images: Tuple of SIELensImage objects found by the solver.
        image_count: Total number of physical images found (typically 2 or 4; 4 for Einstein cross).
        total_magnification: Sum of absolute magnifications sum(|mu_i|).
        solver_converged: True if multi-start root-finder converged successfully.
    """

    beta_rad: tuple[float, float]
    b_rad: float
    q: float
    gamma: float
    phi_gamma_rad: float
    images: tuple[SIELensImage, ...]
    image_count: int
    total_magnification: float
    solver_converged: bool


@dataclass(frozen=True)
class SIECriticalCurveResult:
    """Immutable structure representing critical curves in image plane and caustics in source plane.

    Attributes:
        b_rad: Characteristic Einstein angular scale b in radians.
        q: Axis ratio (0 < q <= 1).
        gamma: External shear magnitude.
        phi_gamma_rad: External shear position angle in radians.
        critical_curve_points_rad: Tuple of (theta_x, theta_y) points along tangential critical curve.
        caustic_points_rad: Tuple of (beta_x, beta_y) points along the diamond / astroid caustic.
        has_radial_critical_curve: False (an ideal singular SIE has no non-zero radial critical curve).
        notes: Physical description of the critical and caustic topologies.
    """

    b_rad: float
    q: float
    gamma: float
    phi_gamma_rad: float
    critical_curve_points_rad: tuple[tuple[float, float], ...]
    caustic_points_rad: tuple[tuple[float, float], ...]
    has_radial_critical_curve: bool
    notes: str


def calculate_sie_convergence(x_rad: float, y_rad: float, b_rad: float, q: float) -> float:
    """Calculate the dimensionless convergence kappa(x, y) for a Singular Isothermal Ellipsoid.

    The convergence is defined following Kormann et al. (1994):
        kappa(x, y) = (b * sqrt(q)) / (2 * sqrt(q^2 * x^2 + y^2))

    Args:
        x_rad: Image-plane x-coordinate in radians.
        y_rad: Image-plane y-coordinate in radians.
        b_rad: Characteristic Einstein scale in radians (must be > 0).
        q: Axis ratio minor-to-major (0 < q <= 1).

    Returns:
        Dimensionless surface mass density kappa.

    Raises:
        ValueError: If (x, y) is at the singular origin (0, 0), or if b <= 0 or q not in (0, 1].
    """
    b = validate_finite_positive(b_rad, "Einstein angular scale b", "rad")
    q_val = validate_axis_ratio(q)
    x = float(x_rad)
    y = float(y_rad)
    if math.isnan(x) or math.isnan(y) or math.isinf(x) or math.isinf(y):
        raise ValueError(f"Coordinates must be finite, got ({x}, {y}).")

    psi_sq = q_val**2 * x**2 + y**2
    if psi_sq == 0.0:
        raise ValueError(
            "Convergence is singular and undefined at the origin (x=0, y=0)."
        )

    psi = math.sqrt(psi_sq)
    return 0.5 * b * math.sqrt(q_val) / psi


def calculate_sie_deflection(
    x_rad: float, y_rad: float, b_rad: float, q: float
) -> tuple[float, float]:
    """Calculate the 2D deflection angle vector (alpha_x, alpha_y) for a Singular Isothermal Ellipsoid.

    Follows the Kormann, Schneider & Bartelmann (1994) analytical formulation:
        For q < 1, let Delta = sqrt(1 - q^2) and psi = sqrt(q^2 * x^2 + y^2):
            alpha_x = (b * sqrt(q) / Delta) * arctan(Delta * x / psi)
            alpha_y = (b * sqrt(q) / Delta) * arctanh(Delta * y / psi)
        For circular limit q = 1:
            alpha_x = b * x / sqrt(x^2 + y^2)
            alpha_y = b * y / sqrt(x^2 + y^2)

    Args:
        x_rad: Image-plane angular coordinate x in radians.
        y_rad: Image-plane angular coordinate y in radians.
        b_rad: Characteristic Einstein scale in radians (must be > 0).
        q: Axis ratio minor-to-major (0 < q <= 1).

    Returns:
        Tuple of deflection angle components (alpha_x, alpha_y) in radians.

    Raises:
        ValueError: If (x, y) is at the singular origin (0, 0), or if parameters are invalid.
    """
    b = validate_finite_positive(b_rad, "Einstein angular scale b", "rad")
    q_val = validate_axis_ratio(q)
    x = float(x_rad)
    y = float(y_rad)
    if math.isnan(x) or math.isnan(y) or math.isinf(x) or math.isinf(y):
        raise ValueError(f"Coordinates must be finite, got ({x}, {y}).")

    r_sq = x**2 + y**2
    if r_sq == 0.0:
        raise ValueError(
            "Deflection angle is singular and discontinuous at the lens origin (x=0, y=0)."
        )

    # Circular limit q -> 1 (or within numerical tolerance |1 - q| < 1e-7)
    if abs(1.0 - q_val) < 1e-7:
        r = math.sqrt(r_sq)
        return b * x / r, b * y / r

    delta = math.sqrt(1.0 - q_val**2)
    psi = math.sqrt(q_val**2 * x**2 + y**2)

    # Argument for arctan: Delta * x / psi
    arg_x = delta * x / psi
    alpha_x = (b * math.sqrt(q_val) / delta) * math.atan(arg_x)

    # Argument for arctanh: Delta * y / psi
    # Mathematically, |Delta * y / psi| = Delta * |y| / sqrt(q^2*x^2 + y^2) <= Delta < 1.
    # To guard against floating-point precision edge-cases when x=0, clamp strictly to (-1, 1).
    arg_y = delta * y / psi
    clamped_arg_y = max(min(arg_y, 1.0 - 1e-15), -1.0 + 1e-15)
    alpha_y = (b * math.sqrt(q_val) / delta) * math.atanh(clamped_arg_y)

    return alpha_x, alpha_y


def calculate_external_shear_matrix(
    gamma: float, phi_gamma_rad: float
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Calculate the 2x2 symmetric, trace-free external shear matrix Gamma.

        Gamma = [[gamma_1,  gamma_2],
                 [gamma_2, -gamma_1]]
        where:
            gamma_1 = gamma * cos(2 * phi_gamma)
            gamma_2 = gamma * sin(2 * phi_gamma)
        with Tr(Gamma) = 0 and det(Gamma) = -gamma^2.

    Args:
        gamma: External shear magnitude (>= 0).
        phi_gamma_rad: Position angle of external shear in radians.

    Returns:
        2x2 tuple representing the shear matrix.
    """
    g = validate_external_shear(gamma)
    phi = validate_shear_angle(phi_gamma_rad)

    gamma_1 = g * math.cos(2.0 * phi)
    gamma_2 = g * math.sin(2.0 * phi)

    return ((gamma_1, gamma_2), (gamma_2, -gamma_1))


def calculate_external_shear_deflection(
    theta_x_rad: float, theta_y_rad: float, gamma: float, phi_gamma_rad: float
) -> tuple[float, float]:
    """Calculate the deflection angle contributed by external gravitational shear.

        alpha_gamma = Gamma . theta
        alpha_gamma_x = gamma_1 * theta_x + gamma_2 * theta_y
        alpha_gamma_y = gamma_2 * theta_x - gamma_1 * theta_y

    Args:
        theta_x_rad: Image position x in radians.
        theta_y_rad: Image position y in radians.
        gamma: External shear magnitude.
        phi_gamma_rad: Shear angle in radians.

    Returns:
        Tuple (alpha_gamma_x, alpha_gamma_y) in radians.
    """
    g = validate_external_shear(gamma)
    phi = validate_shear_angle(phi_gamma_rad)
    x = float(theta_x_rad)
    y = float(theta_y_rad)
    if math.isnan(x) or math.isnan(y) or math.isinf(x) or math.isinf(y):
        raise ValueError(f"Coordinates must be finite, got ({x}, {y}).")

    if g == 0.0:
        return 0.0, 0.0

    gamma_1 = g * math.cos(2.0 * phi)
    gamma_2 = g * math.sin(2.0 * phi)

    alpha_gx = gamma_1 * x + gamma_2 * y
    alpha_gy = gamma_2 * x - gamma_1 * y

    return alpha_gx, alpha_gy


def calculate_combined_lens_deflection(
    theta_x_rad: float,
    theta_y_rad: float,
    b_rad: float,
    q: float,
    gamma: float = 0.0,
    phi_gamma_rad: float = 0.0,
) -> tuple[float, float]:
    """Calculate the total deflection angle for an SIE lens plus external shear:

        alpha_total = alpha_SIE + alpha_gamma

    Args:
        theta_x_rad: Image coordinate x in radians.
        theta_y_rad: Image coordinate y in radians.
        b_rad: Einstein angular scale in radians.
        q: Axis ratio (0 < q <= 1).
        gamma: External shear magnitude (default 0.0).
        phi_gamma_rad: External shear angle in radians (default 0.0).

    Returns:
        Combined deflection angle tuple (alpha_x, alpha_y) in radians.
    """
    alpha_sie_x, alpha_sie_y = calculate_sie_deflection(theta_x_rad, theta_y_rad, b_rad, q)
    alpha_shear_x, alpha_shear_y = calculate_external_shear_deflection(
        theta_x_rad, theta_y_rad, gamma, phi_gamma_rad
    )
    return alpha_sie_x + alpha_shear_x, alpha_sie_y + alpha_shear_y


def calculate_lens_equation_residual(
    theta_rad: Sequence[float],
    beta_rad: Sequence[float],
    b_rad: float,
    q: float,
    gamma: float = 0.0,
    phi_gamma_rad: float = 0.0,
) -> tuple[float, float]:
    """Calculate the residual vector of the 2D lens equation:

        F(theta) = theta - alpha_combined(theta) - beta

    A physical image corresponds to a root F(theta) = 0.

    Args:
        theta_rad: Candidate image position (theta_x, theta_y) in radians.
        beta_rad: Unlensed source position (beta_x, beta_y) in radians.
        b_rad: Einstein angular scale in radians.
        q: Axis ratio (0 < q <= 1).
        gamma: External shear magnitude (default 0.0).
        phi_gamma_rad: External shear angle in radians (default 0.0).

    Returns:
        Residual tuple (F_x, F_y) in radians.
    """
    tx, ty = validate_coordinate_2d(theta_rad, "theta")
    bx, by = validate_coordinate_2d(beta_rad, "beta")

    alpha_x, alpha_y = calculate_combined_lens_deflection(tx, ty, b_rad, q, gamma, phi_gamma_rad)
    return (tx - alpha_x - bx, ty - alpha_y - by)


def calculate_lens_jacobian(
    theta_x_rad: float,
    theta_y_rad: float,
    b_rad: float,
    q: float,
    gamma: float = 0.0,
    phi_gamma_rad: float = 0.0,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Calculate the analytical 2D lens Jacobian matrix A_ij = d(beta_i) / d(theta_j).

        A = I - grad(alpha_SIE) - Gamma
          = [[1 - d(alpha_x)/dx - gamma_1,     -d(alpha_x)/dy - gamma_2],
             [-d(alpha_y)/dx - gamma_2,     1 - d(alpha_y)/dy + gamma_1]]

    The partial derivatives of the SIE deflection are exact:
        d(alpha_x)/dx = (b * sqrt(q) * y^2) / (r^2 * psi)
        d(alpha_x)/dy = -(b * sqrt(q) * x * y) / (r^2 * psi)
        d(alpha_y)/dx = d(alpha_x)/dy
        d(alpha_y)/dy = (b * sqrt(q) * x^2) / (r^2 * psi)
    where r^2 = x^2 + y^2 and psi = sqrt(q^2 * x^2 + y^2).

    Args:
        theta_x_rad: Image position x in radians.
        theta_y_rad: Image position y in radians.
        b_rad: Einstein angular scale in radians.
        q: Axis ratio (0 < q <= 1).
        gamma: External shear magnitude (default 0.0).
        phi_gamma_rad: External shear angle in radians (default 0.0).

    Returns:
        2x2 tuple ((A_11, A_12), (A_21, A_22)).
    """
    b = validate_finite_positive(b_rad, "Einstein angular scale b", "rad")
    q_val = validate_axis_ratio(q)
    g = validate_external_shear(gamma)
    phi = validate_shear_angle(phi_gamma_rad)

    x = float(theta_x_rad)
    y = float(theta_y_rad)
    r_sq = x**2 + y**2
    if r_sq == 0.0:
        raise ValueError("Jacobian is undefined at the singular origin (theta_x=0, theta_y=0).")

    psi = math.sqrt(q_val**2 * x**2 + y**2)
    b_sqrt_q = b * math.sqrt(q_val)
    denom = r_sq * psi

    # Derivatives of alpha_SIE
    dax_dx = (b_sqrt_q * y**2) / denom
    dax_dy = -(b_sqrt_q * x * y) / denom
    day_dx = dax_dy
    day_dy = (b_sqrt_q * x**2) / denom

    # Shear components
    gamma_1 = g * math.cos(2.0 * phi)
    gamma_2 = g * math.sin(2.0 * phi)

    A11 = 1.0 - dax_dx - gamma_1
    A12 = -dax_dy - gamma_2
    A21 = -day_dx - gamma_2
    A22 = 1.0 - day_dy + gamma_1

    return ((A11, A12), (A21, A22))


def calculate_image_magnification(
    theta_x_rad: float,
    theta_y_rad: float,
    b_rad: float,
    q: float,
    gamma: float = 0.0,
    phi_gamma_rad: float = 0.0,
) -> float:
    """Calculate the signed point magnification mu = 1 / det(A) of a lensed image.

    Args:
        theta_x_rad: Image position x in radians.
        theta_y_rad: Image position y in radians.
        b_rad: Einstein angular scale in radians.
        q: Axis ratio (0 < q <= 1).
        gamma: External shear magnitude.
        phi_gamma_rad: External shear angle in radians.

    Returns:
        Signed magnification mu.
    """
    A = calculate_lens_jacobian(theta_x_rad, theta_y_rad, b_rad, q, gamma, phi_gamma_rad)
    det_A = A[0][0] * A[1][1] - A[0][1] * A[1][0]
    if abs(det_A) < 1e-15:
        # Near-critical point; return signed large magnification
        sign = 1.0 if det_A >= 0.0 else -1.0
        return sign * 1e15
    return 1.0 / det_A


def classify_image_parity(det_A: float) -> int:
    """Classify the parity of an image based on the sign of the Jacobian determinant.

    Args:
        det_A: Determinant of the lens Jacobian matrix det(A).

    Returns:
        +1 for positive parity (det(A) > 0, upright image).
        -1 for negative parity (det(A) < 0, inverted image).
         0 for critical curve (det(A) == 0 within machine epsilon).
    """
    if abs(det_A) < 1e-14:
        return 0
    return 1 if det_A > 0.0 else -1


def solve_sie_lens_equation(
    beta_rad: Sequence[float],
    b_rad: float,
    q: float,
    gamma: float = 0.0,
    phi_gamma_rad: float = 0.0,
    grid_points: int = 21,
    tol: float = 1e-8,
) -> SIELensResult:
    """Solve the 2D lens equation for an SIE with external shear using a robust multi-start solver.

        beta = theta - alpha_SIE(theta) - alpha_gamma(theta)

    Uses SciPy's hybrid Powell / MINPACK solver from a structured grid of starting points
    covering the lensing domain, with analytical Jacobian evaluation, duplicate filtering,
    and rigorous residual validation.

    Args:
        beta_rad: Unlensed source position (beta_x, beta_y) in radians.
        b_rad: Characteristic Einstein angular scale b in radians.
        q: Axis ratio minor-to-major (0 < q <= 1).
        gamma: External shear magnitude (default 0.0).
        phi_gamma_rad: External shear angle in radians (default 0.0).
        grid_points: Number of 1D grid samples along each axis for multi-start (default 21).
        tol: Convergence tolerance for root residuals (default 1e-8).

    Returns:
        SIELensResult containing all identified physical images, magnifications, and parities.
    """
    bx, by = validate_coordinate_2d(beta_rad, "source position beta")
    b = validate_finite_positive(b_rad, "Einstein angular scale b", "rad")
    q_val = validate_axis_ratio(q)
    g = validate_external_shear(gamma)
    phi = validate_shear_angle(phi_gamma_rad)

    # Residual function for SciPy root
    def res_func(theta_vec: np.ndarray) -> np.ndarray:
        x, y = float(theta_vec[0]), float(theta_vec[1])
        if x == 0.0 and y == 0.0:
            return np.array([1e6, 1e6], dtype=np.float64)
        try:
            ax, ay = calculate_combined_lens_deflection(x, y, b, q_val, g, phi)
            return np.array([x - ax - bx, y - ay - by], dtype=np.float64)
        except ValueError:
            return np.array([1e6, 1e6], dtype=np.float64)

    # Analytical Jacobian function for SciPy root
    def jac_func(theta_vec: np.ndarray) -> np.ndarray:
        x, y = float(theta_vec[0]), float(theta_vec[1])
        if x == 0.0 and y == 0.0:
            return np.eye(2, dtype=np.float64)
        try:
            A = calculate_lens_jacobian(x, y, b, q_val, g, phi)
            return np.array([[A[0][0], A[0][1]], [A[1][0], A[1][1]]], dtype=np.float64)
        except ValueError:
            return np.eye(2, dtype=np.float64)

    # Assemble diverse starting guesses:
    # 1. 2D Cartesian grid spanning [-2.2 b, 2.2 b]
    span = 2.2 * b
    coords = np.linspace(-span, span, grid_points)
    initial_guesses: list[tuple[float, float]] = []

    for gx in coords:
        for gy in coords:
            if math.hypot(gx, gy) > 1e-5 * b:
                initial_guesses.append((float(gx), float(gy)))

    # 2. Add source position and circular SIS estimated roots
    beta_norm = math.hypot(bx, by)
    if beta_norm > 1e-12:
        unit_bx = bx / beta_norm
        unit_by = by / beta_norm
        initial_guesses.append((bx + b * unit_bx, by + b * unit_by))
        initial_guesses.append((bx - b * unit_bx, by - b * unit_by))
    else:
        # Symmetrical axes offsets
        initial_guesses.append((b, 0.0))
        initial_guesses.append((-b, 0.0))
        initial_guesses.append((0.0, b))
        initial_guesses.append((0.0, -b))

    found_roots: list[tuple[float, float]] = []
    cluster_threshold = max(1e-5 * b, 1e-8)
    max_residual = max(100.0 * tol, 1e-7 * b)

    for guess in initial_guesses:
        sol = root(res_func, np.array(guess, dtype=np.float64), jac=jac_func, method="hybr")
        if sol.success:
            rx, ry = float(sol.x[0]), float(sol.x[1])
            r_norm = math.hypot(rx, ry)
            # Skip unphysical near-origin solutions (singularity)
            if r_norm < 1e-7 * b:
                continue

            res = res_func(sol.x)
            res_norm = float(np.linalg.norm(res))

            if res_norm <= max_residual:
                # Check for duplicate of an already found image
                is_duplicate = False
                for ex, ey in found_roots:
                    if math.hypot(rx - ex, ry - ey) < cluster_threshold:
                        is_duplicate = True
                        break
                if not is_duplicate:
                    found_roots.append((rx, ry))

    # Construct immutable SIELensImage objects
    images_list: list[SIELensImage] = []
    for rx, ry in found_roots:
        A = calculate_lens_jacobian(rx, ry, b, q_val, g, phi)
        det_A = A[0][0] * A[1][1] - A[0][1] * A[1][0]
        mu = 1.0 / det_A if abs(det_A) >= 1e-15 else math.copysign(1e15, det_A)
        parity = classify_image_parity(det_A)
        res_x, res_y = calculate_lens_equation_residual((rx, ry), (bx, by), b, q_val, g, phi)
        res_norm = math.hypot(res_x, res_y)
        images_list.append(
            SIELensImage(
                position_rad=(rx, ry),
                magnification=mu,
                parity=parity,
                residual_rad=res_norm,
            )
        )

    # Sort images by polar angle atan2(y, x) for deterministic indexing
    images_list.sort(key=lambda img: math.atan2(img.position_rad[1], img.position_rad[0]))
    images_tuple = tuple(images_list)
    total_mag = sum(abs(img.magnification) for img in images_tuple)

    return SIELensResult(
        beta_rad=(bx, by),
        b_rad=b,
        q=q_val,
        gamma=g,
        phi_gamma_rad=phi,
        images=images_tuple,
        image_count=len(images_tuple),
        total_magnification=total_mag,
        solver_converged=len(images_tuple) > 0,
    )


def calculate_critical_curves_and_caustics(
    b_rad: float,
    q: float,
    gamma: float = 0.0,
    phi_gamma_rad: float = 0.0,
    num_points: int = 360,
) -> SIECriticalCurveResult:
    """Calculate the exact closed-form tangential critical curve and corresponding diamond caustic.

    For an SIE with external shear, the condition det(A) = 0 possesses an exact, closed-form
    analytical radial solution r_crit(phi) along any polar ray angle phi in [0, 2*pi):
        r_crit(phi) = [(1 + gamma_1) * D_11(phi) + (1 - gamma_1) * D_22(phi) + 2 * gamma_2 * D_12(phi)] / (1 - gamma^2)
    where:
        Omega(phi) = sqrt(q^2 * cos^2(phi) + sin^2(phi))
        D_11(phi) = (b * sqrt(q) * sin^2(phi)) / Omega(phi)
        D_22(phi) = (b * sqrt(q) * cos^2(phi)) / Omega(phi)
        D_12(phi) = -(b * sqrt(q) * sin(phi) * cos(phi)) / Omega(phi)

    The corresponding caustic in the source plane is obtained by evaluating the exact lens equation:
        beta_caustic(phi) = theta_crit(phi) - alpha_combined(theta_crit(phi))

    Note on Radial Critical Curve:
        Because the singular isothermal ellipsoid has no core radius (r_core = 0), the second
        eigenvalue of the Jacobian does not vanish at any finite non-zero radius. Thus, the ideal
        SIE model possesses NO finite radial critical curve, identical to the ideal SIS.

    Args:
        b_rad: Einstein angular scale in radians.
        q: Axis ratio minor-to-major (0 < q <= 1).
        gamma: External shear magnitude (must be < 1.0 for physical subcritical lensing).
        phi_gamma_rad: External shear angle in radians.
        num_points: Number of angular points along the curve (default 360).

    Returns:
        SIECriticalCurveResult containing points along critical curve and caustic.

    Raises:
        ValueError: If gamma >= 1.0 (shear-dominated supercritical regime).
    """
    b = validate_finite_positive(b_rad, "Einstein angular scale b", "rad")
    q_val = validate_axis_ratio(q)
    g = validate_external_shear(gamma)
    phi = validate_shear_angle(phi_gamma_rad)

    if g >= 1.0:
        raise ValueError(
            f"External shear gamma={g} must be subcritical (< 1.0) for standard isolated critical curve calculation."
        )

    gamma_1 = g * math.cos(2.0 * phi)
    gamma_2 = g * math.sin(2.0 * phi)
    denom = 1.0 - g**2

    critical_points: list[tuple[float, float]] = []
    caustic_points: list[tuple[float, float]] = []

    b_sqrt_q = b * math.sqrt(q_val)
    angles = np.linspace(0.0, 2.0 * math.pi, num_points, endpoint=False)

    for ang in angles:
        cos_p = math.cos(ang)
        sin_p = math.sin(ang)

        omega = math.sqrt(q_val**2 * cos_p**2 + sin_p**2)
        D11 = (b_sqrt_q * sin_p**2) / omega
        D22 = (b_sqrt_q * cos_p**2) / omega
        D12 = -(b_sqrt_q * sin_p * cos_p) / omega

        numerator = (1.0 + gamma_1) * D11 + (1.0 - gamma_1) * D22 + 2.0 * gamma_2 * D12
        r_crit = numerator / denom

        theta_crit_x = r_crit * cos_p
        theta_crit_y = r_crit * sin_p

        # Evaluate lens equation to obtain source-plane caustic
        alpha_x, alpha_y = calculate_combined_lens_deflection(
            theta_crit_x, theta_crit_y, b, q_val, g, phi
        )
        beta_caustic_x = theta_crit_x - alpha_x
        beta_caustic_y = theta_crit_y - alpha_y

        critical_points.append((theta_crit_x, theta_crit_y))
        caustic_points.append((beta_caustic_x, beta_caustic_y))

    notes = (
        f"Tangential critical curve evaluated analytically for SIE (b={b} rad, q={q_val}) "
        f"with external shear (gamma={g}, phi_gamma={phi} rad). The caustic forms a closed "
        f"astroid / diamond shape with 4 cusps. Sources within the diamond caustic produce 4 images "
        f"(quad / Einstein cross), while sources outside produce 2 images (double). "
        f"The ideal singular model has no radial critical curve at non-zero radius."
    )

    return SIECriticalCurveResult(
        b_rad=b,
        q=q_val,
        gamma=g,
        phi_gamma_rad=phi,
        critical_curve_points_rad=tuple(critical_points),
        caustic_points_rad=tuple(caustic_points),
        has_radial_critical_curve=False,
        notes=notes,
    )


"""Comprehensive test suite for Singular Isothermal Ellipsoid (SIE) & External Shear lensing.

Phase 1, Week 2, Day 9: Tests for validation, convergence, Kormann deflection, circular SIS limit,
external shear matrix, analytical Jacobian, Poisson equation consistency, multi-start 2D root solver,
four-image (Einstein cross) configurations, two-image configurations, parity signs, critical curves,
and diamond/astroid caustics.
"""

from __future__ import annotations

import math
import numpy as np
import pytest

from backend.physics_engine.sie_lensing import (
    SIECriticalCurveResult,
    SIELensImage,
    SIELensResult,
    calculate_combined_lens_deflection,
    calculate_critical_curves_and_caustics,
    calculate_external_shear_deflection,
    calculate_external_shear_matrix,
    calculate_image_magnification,
    calculate_lens_equation_residual,
    calculate_lens_jacobian,
    calculate_sie_convergence,
    calculate_sie_deflection,
    classify_image_parity,
    solve_sie_lens_equation,
    validate_axis_ratio,
    validate_coordinate_2d,
    validate_external_shear,
    validate_shear_angle,
)


# ==============================================================================
# 1. PARAMETER VALIDATION TESTS
# ==============================================================================

class TestSIEParameterValidation:
    """Tests for input validation functions."""

    def test_valid_axis_ratio(self) -> None:
        """Verify valid axis ratios within (0, 1] are accepted."""
        assert validate_axis_ratio(1.0) == 1.0
        assert validate_axis_ratio(0.7) == 0.7
        assert validate_axis_ratio(0.01) == 0.01

    def test_invalid_axis_ratio(self) -> None:
        """Verify q <= 0, q > 1, NaN, inf, or wrong types raise ValueError or TypeError."""
        with pytest.raises(ValueError, match="0 < q <= 1.0"):
            validate_axis_ratio(0.0)
        with pytest.raises(ValueError, match="0 < q <= 1.0"):
            validate_axis_ratio(-0.5)
        with pytest.raises(ValueError, match="0 < q <= 1.0"):
            validate_axis_ratio(1.05)
        with pytest.raises(ValueError, match="NaN"):
            validate_axis_ratio(float("nan"))
        with pytest.raises(ValueError, match="infinite"):
            validate_axis_ratio(float("inf"))
        with pytest.raises(TypeError):
            validate_axis_ratio("0.8")  # type: ignore[arg-type]

    def test_valid_external_shear(self) -> None:
        """Verify valid shear values >= 0 are accepted."""
        assert validate_external_shear(0.0) == 0.0
        assert validate_external_shear(0.05) == 0.05
        assert validate_external_shear(0.2) == 0.2

    def test_invalid_external_shear(self) -> None:
        """Verify negative, NaN, inf, or non-numeric shear raises errors."""
        with pytest.raises(ValueError, match="non-negative"):
            validate_external_shear(-0.01)
        with pytest.raises(ValueError, match="NaN"):
            validate_external_shear(float("nan"))
        with pytest.raises(ValueError, match="infinite"):
            validate_external_shear(float("inf"))
        with pytest.raises(TypeError):
            validate_external_shear("0.05")  # type: ignore[arg-type]

    def test_valid_shear_angle(self) -> None:
        """Verify shear angles are validated as finite numbers."""
        assert validate_shear_angle(0.0) == 0.0
        assert validate_shear_angle(math.pi / 4.0) == pytest.approx(math.pi / 4.0)
        assert validate_shear_angle(-math.pi) == pytest.approx(-math.pi)

    def test_invalid_shear_angle(self) -> None:
        """Verify NaN or infinite shear angles raise ValueError."""
        with pytest.raises(ValueError, match="NaN"):
            validate_shear_angle(float("nan"))
        with pytest.raises(ValueError, match="infinite"):
            validate_shear_angle(float("inf"))
        with pytest.raises(TypeError):
            validate_shear_angle("0.0")  # type: ignore[arg-type]

    def test_valid_coordinate_2d(self) -> None:
        """Verify 2D coordinates are validated correctly."""
        x, y = validate_coordinate_2d((1.5, -2.5))
        assert x == 1.5
        assert y == -2.5

    def test_invalid_coordinate_2d(self) -> None:
        """Verify wrong length, non-numeric, or NaN/inf coordinates raise errors."""
        with pytest.raises(TypeError):
            validate_coordinate_2d([1.0])  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            validate_coordinate_2d((1.0, 2.0, 3.0))  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            validate_coordinate_2d(("a", 1.0))  # type: ignore[arg-type]
        with pytest.raises(ValueError, match="NaN"):
            validate_coordinate_2d((float("nan"), 1.0))
        with pytest.raises(ValueError, match="infinite"):
            validate_coordinate_2d((1.0, float("inf")))


# ==============================================================================
# 2. CONVERGENCE & DEFLECTION TESTS
# ==============================================================================

class TestSIEDeflectionAndConvergence:
    """Tests for SIE surface mass density convergence and Kormann deflection angle."""

    def test_sie_convergence_positivity(self) -> None:
        """Verify kappa(x, y) > 0 for all points away from origin."""
        b = 1.0e-5  # rad
        q = 0.7
        kappa = calculate_sie_convergence(1.0e-5, 2.0e-5, b, q)
        assert kappa > 0.0
        # Expected: b*sqrt(q)/(2*sqrt(q^2*x^2 + y^2))
        expected_psi = math.sqrt(q**2 * (1.0e-5)**2 + (2.0e-5)**2)
        expected_kappa = 0.5 * b * math.sqrt(q) / expected_psi
        assert kappa == pytest.approx(expected_kappa, rel=1e-12)

    def test_sie_convergence_origin_singularity(self) -> None:
        """Verify calculate_sie_convergence raises ValueError at the origin."""
        with pytest.raises(ValueError, match="singular and undefined at the origin"):
            calculate_sie_convergence(0.0, 0.0, 1.0, 0.8)

    def test_sie_deflection_origin_singularity(self) -> None:
        """Verify calculate_sie_deflection raises ValueError at the origin."""
        with pytest.raises(ValueError, match="singular and discontinuous"):
            calculate_sie_deflection(0.0, 0.0, 1.0, 0.8)

    def test_circular_sis_limit_exact(self) -> None:
        """Verify that when q = 1.0, calculate_sie_deflection identically matches circular SIS."""
        b = 1.5e-5  # rad
        q = 1.0
        coords = [(1.0, 0.0), (0.0, 2.0), (-1.5, 2.5), (3.0, -4.0)]
        for x, y in coords:
            r = math.hypot(x, y)
            ax, ay = calculate_sie_deflection(x, y, b, q)
            assert ax == pytest.approx(b * x / r, rel=1e-12)
            assert ay == pytest.approx(b * y / r, rel=1e-12)
            assert math.hypot(ax, ay) == pytest.approx(b, rel=1e-12)

    def test_smooth_limit_as_q_approaches_one(self) -> None:
        """Verify that as q -> 1 from below, the Kormann formula converges smoothly to SIS."""
        b = 1.0
        x, y = 1.2, 0.8
        r = math.hypot(x, y)
        expected_ax = b * x / r
        expected_ay = b * y / r

        # Test q = 0.9999
        ax, ay = calculate_sie_deflection(x, y, b, 0.9999)
        assert ax == pytest.approx(expected_ax, rel=1e-3)
        assert ay == pytest.approx(expected_ay, rel=1e-3)

    def test_deflection_along_major_and_minor_axes(self) -> None:
        """Verify analytical formulas along the symmetry axes."""
        b = 1.0
        q = 0.7
        delta = math.sqrt(1.0 - q**2)

        # Along major axis (y = 0, x > 0):
        # arg_x = delta * x / (q * x) = delta / q
        # alpha_x = (b * sqrt(q) / delta) * atan(delta / q)
        expected_ax = (b * math.sqrt(q) / delta) * math.atan(delta / q)
        ax, ay = calculate_sie_deflection(2.5, 0.0, b, q)
        assert ax == pytest.approx(expected_ax, rel=1e-12)
        assert ay == pytest.approx(0.0, abs=1e-15)

        # Along minor axis (x = 0, y > 0):
        # arg_y = delta * y / y = delta
        # alpha_y = (b * sqrt(q) / delta) * atanh(delta)
        expected_ay = (b * math.sqrt(q) / delta) * math.atanh(delta)
        ax2, ay2 = calculate_sie_deflection(0.0, 3.2, b, q)
        assert ax2 == pytest.approx(0.0, abs=1e-15)
        assert ay2 == pytest.approx(expected_ay, rel=1e-12)

    def test_deflection_parity_symmetries(self) -> None:
        """Verify reflection symmetries: alpha_x is odd in x and even in y; alpha_y is even in x and odd in y."""
        b = 1.0
        q = 0.65
        x, y = 0.85, 1.15
        ax1, ay1 = calculate_sie_deflection(x, y, b, q)
        ax2, ay2 = calculate_sie_deflection(-x, y, b, q)
        ax3, ay3 = calculate_sie_deflection(x, -y, b, q)
        ax4, ay4 = calculate_sie_deflection(-x, -y, b, q)

        assert ax2 == pytest.approx(-ax1, rel=1e-12)
        assert ay2 == pytest.approx(ay1, rel=1e-12)

        assert ax3 == pytest.approx(ax1, rel=1e-12)
        assert ay3 == pytest.approx(-ay1, rel=1e-12)

        assert ax4 == pytest.approx(-ax1, rel=1e-12)
        assert ay4 == pytest.approx(-ay1, rel=1e-12)


# ==============================================================================
# 3. EXTERNAL SHEAR TESTS
# ==============================================================================

class TestExternalShear:
    """Tests for external tidal shear matrix and deflection."""

    def test_zero_shear_yields_zero_deflection(self) -> None:
        """Verify gamma = 0 produces zero shear deflection."""
        ax, ay = calculate_external_shear_deflection(1.0, 2.0, 0.0, 0.5)
        assert ax == 0.0
        assert ay == 0.0

    def test_shear_matrix_symmetry_and_trace(self) -> None:
        """Verify Gamma is symmetric and trace-free for arbitrary gamma and phi_gamma."""
        for g in [0.01, 0.05, 0.15, 0.3]:
            for phi in [0.0, math.pi / 6.0, math.pi / 4.0, math.pi / 3.0, 1.234]:
                matrix = calculate_external_shear_matrix(g, phi)
                gamma_1 = matrix[0][0]
                gamma_2 = matrix[0][1]
                # Symmetric:
                assert matrix[1][0] == pytest.approx(gamma_2, rel=1e-12)
                # Trace-free:
                trace = matrix[0][0] + matrix[1][1]
                assert trace == pytest.approx(0.0, abs=1e-15)
                # Determinant = -gamma^2:
                det = matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]
                assert det == pytest.approx(-(g**2), rel=1e-12)

    def test_shear_specific_orientations(self) -> None:
        """Verify specific position angles: phi=0, pi/4, pi/2."""
        g = 0.1
        # phi = 0: gamma_1 = g, gamma_2 = 0
        m0 = calculate_external_shear_matrix(g, 0.0)
        assert m0[0][0] == pytest.approx(g, rel=1e-12)
        assert m0[0][1] == pytest.approx(0.0, abs=1e-15)

        # phi = pi/4: gamma_1 = 0, gamma_2 = g
        m_45 = calculate_external_shear_matrix(g, math.pi / 4.0)
        assert m_45[0][0] == pytest.approx(0.0, abs=1e-15)
        assert m_45[0][1] == pytest.approx(g, rel=1e-12)

        # phi = pi/2: gamma_1 = -g, gamma_2 = 0
        m_90 = calculate_external_shear_matrix(g, math.pi / 2.0)
        assert m_90[0][0] == pytest.approx(-g, rel=1e-12)
        assert m_90[0][1] == pytest.approx(0.0, abs=1e-15)


# ==============================================================================
# 4. JACOBIAN, MAGNIFICATION & PARITY TESTS
# ==============================================================================

class TestLensJacobianAndMagnification:
    """Tests for the analytical lens Jacobian matrix, Poisson trace, and parity."""

    def test_poisson_equation_consistency(self) -> None:
        """Verify that Trace(grad(alpha_SIE)) = d(alpha_x)/dx + d(alpha_y)/dy == 2 * kappa(x, y)."""
        b = 1.0
        q = 0.75
        test_points = [(0.5, 0.5), (1.2, -0.7), (-0.3, 1.8), (2.0, 0.1)]
        for x, y in test_points:
            A = calculate_lens_jacobian(x, y, b, q, gamma=0.0, phi_gamma_rad=0.0)
            # A_11 = 1 - dax_dx, A_22 = 1 - day_dy
            # So trace(I - A) = dax_dx + day_dy
            trace_grad = (1.0 - A[0][0]) + (1.0 - A[1][1])
            kappa = calculate_sie_convergence(x, y, b, q)
            assert trace_grad == pytest.approx(2.0 * kappa, rel=1e-12)

    def test_jacobian_symmetry_irrotational(self) -> None:
        """Verify that d(alpha_x)/dy == d(alpha_y)/dx (gravitational deflection is curl-free)."""
        b = 1.0
        q = 0.6
        A = calculate_lens_jacobian(0.7, -1.3, b, q, gamma=0.05, phi_gamma_rad=0.3)
        assert A[0][1] == pytest.approx(A[1][0], rel=1e-12)

    def test_jacobian_numerical_finite_differences(self) -> None:
        """Verify analytical Jacobian against central finite differences."""
        b = 1.2
        q = 0.7
        g = 0.08
        phi = 0.4
        x, y = 0.9, 0.6
        eps = 1e-6

        # Central difference for d(beta_x)/dx, etc.
        bx_p_x, by_p_x = calculate_lens_equation_residual((x + eps, y), (0, 0), b, q, g, phi)
        bx_m_x, by_m_x = calculate_lens_equation_residual((x - eps, y), (0, 0), b, q, g, phi)
        num_A11 = (bx_p_x - bx_m_x) / (2.0 * eps)
        num_A21 = (by_p_x - by_m_x) / (2.0 * eps)

        bx_p_y, by_p_y = calculate_lens_equation_residual((x, y + eps), (0, 0), b, q, g, phi)
        bx_m_y, by_m_y = calculate_lens_equation_residual((x, y - eps), (0, 0), b, q, g, phi)
        num_A12 = (bx_p_y - bx_m_y) / (2.0 * eps)
        num_A22 = (by_p_y - by_m_y) / (2.0 * eps)

        A = calculate_lens_jacobian(x, y, b, q, g, phi)
        assert A[0][0] == pytest.approx(num_A11, rel=1e-5)
        assert A[0][1] == pytest.approx(num_A12, rel=1e-5)
        assert A[1][0] == pytest.approx(num_A21, rel=1e-5)
        assert A[1][1] == pytest.approx(num_A22, rel=1e-5)

    def test_image_parity_classification(self) -> None:
        """Verify classify_image_parity returns +1 for det>0, -1 for det<0, 0 for det=0."""
        assert classify_image_parity(0.5) == 1
        assert classify_image_parity(-0.2) == -1
        assert classify_image_parity(0.0) == 0
        assert classify_image_parity(1e-16) == 0


# ==============================================================================
# 5. 2D LENS EQUATION SOLVER TESTS (MULTI-IMAGE & EINSTEIN CROSS)
# ==============================================================================

class TestSIELensEquationSolver:
    """Tests for multi-start 2D root solver for SIE and external shear."""

    def test_circular_sis_solver_recovery(self) -> None:
        """Verify solver recovers standard 2-image SIS solutions when q=1 and gamma=0."""
        b = 1.0
        q = 1.0
        # Source at beta = (0.2, 0.0) with magnitude < b
        res = solve_sie_lens_equation(beta_rad=(0.2, 0.0), b_rad=b, q=q, gamma=0.0)
        assert res.solver_converged
        assert res.image_count == 2

        # Expected SIS images: theta_+ = beta + b = 1.2, theta_- = beta - b = -0.8
        positions = [img.position_rad for img in res.images]
        xs = sorted([p[0] for p in positions])
        assert xs[0] == pytest.approx(-0.8, abs=1e-6)
        assert xs[1] == pytest.approx(1.2, abs=1e-6)

        # Magnifications: mu_+ = 1 + b/beta = 1 + 5 = 6.0, mu_- = 1 - b/beta = 1 - 5 = -4.0
        # Check parities: one +1, one -1
        parities = sorted([img.parity for img in res.images])
        assert parities == [-1, 1]

    def test_einstein_cross_four_image_quad(self) -> None:
        """Verify an elliptical lens produces exactly 4 images for a source inside the astroid caustic."""
        b = 1.0
        q = 0.7
        gamma = 0.05
        phi_gamma = 0.0
        beta = (0.02, 0.01)

        result = solve_sie_lens_equation(
            beta_rad=beta, b_rad=b, q=q, gamma=gamma, phi_gamma_rad=phi_gamma
        )
        assert result.solver_converged
        assert result.image_count == 4, f"Expected 4 images for quad, got {result.image_count}"

        # Verify that all 4 images satisfy the lens equation with residual < 1e-7 rad
        for img in result.images:
            assert img.residual_rad < 1e-7
            # Image position must be non-zero
            r = math.hypot(*img.position_rad)
            assert r > 0.5 * b

        # Verify alternating parities (two positive, two negative)
        parities = [img.parity for img in result.images]
        assert parities.count(1) == 2
        assert parities.count(-1) == 2

        # Total magnification should be high (> 20)
        assert result.total_magnification > 20.0

    def test_two_image_double_regime(self) -> None:
        """Verify an elliptical lens produces 2 images when source is outside diamond caustic."""
        b = 1.0
        q = 0.7
        beta = (0.6, 0.6)  # Far outside the diamond caustic

        result = solve_sie_lens_equation(beta_rad=beta, b_rad=b, q=q, gamma=0.0)
        assert result.solver_converged
        assert result.image_count == 2

        for img in result.images:
            assert img.residual_rad < 1e-7

        # In double regime: one positive parity, one negative parity
        parities = [img.parity for img in result.images]
        assert parities.count(1) == 1
        assert parities.count(-1) == 1

    def test_centered_source_four_symmetric_images(self) -> None:
        """Verify centered source beta=(0, 0) with q < 1 produces 4 symmetric images along coordinate axes."""
        b = 1.0
        q = 0.7
        result = solve_sie_lens_equation(beta_rad=(0.0, 0.0), b_rad=b, q=q, gamma=0.0)
        assert result.solver_converged
        assert result.image_count == 4

        # Theoretical axial deflections:
        delta = math.sqrt(1.0 - q**2)
        ax_on_x = (b * math.sqrt(q) / delta) * math.atan(delta / q)
        ay_on_y = (b * math.sqrt(q) / delta) * math.atanh(delta)

        xs = [abs(img.position_rad[0]) for img in result.images if abs(img.position_rad[1]) < 1e-4]
        ys = [abs(img.position_rad[1]) for img in result.images if abs(img.position_rad[0]) < 1e-4]

        assert len(xs) == 2
        assert len(ys) == 2
        for x in xs:
            assert x == pytest.approx(ax_on_x, abs=1e-5)
        for y in ys:
            assert y == pytest.approx(ay_on_y, abs=1e-5)


# ==============================================================================
# 6. CRITICAL CURVES & CAUSTICS TESTS
# ==============================================================================

class TestCriticalCurvesAndCaustics:
    """Tests for exact closed-form critical curve and caustic computation."""

    def test_critical_curve_exact_determinant_zero(self) -> None:
        """Verify that every evaluated point on the analytical critical curve has det(A) == 0."""
        b = 1.0
        q = 0.75
        gamma = 0.06
        phi_gamma = 0.35

        cc_result = calculate_critical_curves_and_caustics(
            b_rad=b, q=q, gamma=gamma, phi_gamma_rad=phi_gamma, num_points=72
        )
        assert not cc_result.has_radial_critical_curve

        for tx, ty in cc_result.critical_curve_points_rad:
            A = calculate_lens_jacobian(tx, ty, b, q, gamma, phi_gamma)
            det_A = A[0][0] * A[1][1] - A[0][1] * A[1][0]
            assert det_A == pytest.approx(0.0, abs=1e-12)

    def test_circular_sis_caustic_collapses_to_point(self) -> None:
        """Verify that for q = 1 and gamma = 0, the caustic collapses to the origin beta = (0, 0)."""
        b = 1.0
        q = 1.0
        cc_result = calculate_critical_curves_and_caustics(b_rad=b, q=q, gamma=0.0, num_points=36)

        for bx, by in cc_result.caustic_points_rad:
            assert math.hypot(bx, by) == pytest.approx(0.0, abs=1e-12)

        for tx, ty in cc_result.critical_curve_points_rad:
            assert math.hypot(tx, ty) == pytest.approx(b, rel=1e-12)

    def test_astroid_caustic_four_cusps(self) -> None:
        """Verify that for q < 1, the tangential caustic forms a diamond/astroid shape with 4 cusps."""
        b = 1.0
        q = 0.7
        cc_result = calculate_critical_curves_and_caustics(b_rad=b, q=q, gamma=0.0, num_points=360)

        # The caustic points must extend along both x and y axes
        caustic_x = [p[0] for p in cc_result.caustic_points_rad]
        caustic_y = [p[1] for p in cc_result.caustic_points_rad]

        max_x = max(caustic_x)
        min_x = min(caustic_x)
        max_y = max(caustic_y)
        min_y = min(caustic_y)

        assert max_x > 0.05
        assert min_x < -0.05
        assert max_y > 0.05
        assert min_y < -0.05

        # Astroid is symmetric around the origin for zero shear
        assert max_x == pytest.approx(-min_x, rel=1e-4)
        assert max_y == pytest.approx(-min_y, rel=1e-4)

    def test_supercritical_shear_rejection(self) -> None:
        """Verify gamma >= 1.0 raises ValueError."""
        with pytest.raises(ValueError, match="subcritical"):
            calculate_critical_curves_and_caustics(b_rad=1.0, q=0.8, gamma=1.0)
        with pytest.raises(ValueError, match="subcritical"):
            calculate_critical_curves_and_caustics(b_rad=1.0, q=0.8, gamma=1.2)


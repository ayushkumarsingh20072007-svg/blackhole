"""Pytest suite for Phase 1 Week 1 Day 8: Advanced Strong Gravitational Lensing (SIS).

Validates:
- Singular Isothermal Sphere (SIS) 3D density profile rho(r) = sigma_v^2 / (2 * pi * G * r^2).
- Constant physical deflection angle hat{alpha} = 4 * pi * (sigma_v / c)^2.
- Reduced deflection angle and SIS Einstein angular radius theta_E = hat{alpha} * (D_LS / D_S).
- Physical Einstein radius R_E = D_L * theta_E on the lens plane.
- Geometry validation (D_S > D_L, D_LS ≈ D_S - D_L).
- One-dimensional signed SIS lens equation: beta = theta - theta_E * sgn(theta).
- Multiple image formation:
    * 0 < |beta| < theta_E: 2 physical images.
    * |beta| > theta_E: 1 physical image.
    * |beta| == theta_E: 1 physical image (central singularity is not an image).
    * beta == 0: continuous circular Einstein ring of radius theta_E.
- Signed image magnifications:
    * Outer image: mu_outer = 1 + theta_E / |beta| > 1 (positive parity).
    * Inner image: mu_inner = 1 - theta_E / |beta| < 0 (negative parity).
    * Total magnification: mu_tot = 2 * theta_E / |beta| (2-image) or 1 + theta_E / |beta| (1-image).
    * Divergent magnification at exact alignment (beta = 0 => inf, not NaN).
- Critical curves and caustics:
    * Tangential critical curve at |theta| = theta_E, mapping to point caustic at beta = 0.
    * No radial critical curve (radial eigenvalue lambda_r = 1 != 0).
- Side-by-side comparison between Point-Mass (Schwarzschild) and SIS models.
- Independent numerical benchmarks (sigma_v = 200 km/s, beta = 0.5 theta_E, beta = 2.0 theta_E).
- Strict input validation (non-positive sigma_v, non-positive r, invalid distances, non-finite values).
"""

from __future__ import annotations

import math
import pytest

from backend.physics_engine.constants import (
    GRAVITATIONAL_CONSTANT,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.sis_lensing import (
    LensingModelComparisonResult,
    SISCriticalCurvesResult,
    SISLensResult,
    calculate_sis_critical_curves_and_caustics,
    calculate_sis_density,
    calculate_sis_einstein_angular_radius,
    calculate_sis_einstein_radius_m,
    calculate_sis_physical_deflection_angle,
    calculate_sis_reduced_deflection_angle,
    compare_point_mass_and_sis,
    solve_sis_lens_equation,
)


class TestSISDensity:
    """Tests for SIS 3D mass density profile rho(r) = sigma_v^2 / (2 * pi * G * r^2)."""

    def test_density_calculation_benchmark(self) -> None:
        """Verify SIS density calculation against independent analytical value."""
        sigma_v = 200_000.0  # 200 km/s in m/s
        r = 1.0e20  # ~3.24 kpc

        expected_rho = (sigma_v**2) / (2.0 * math.pi * GRAVITATIONAL_CONSTANT * (r**2))
        rho = calculate_sis_density(sigma_v, r)

        assert rho == pytest.approx(expected_rho, rel=1e-14)
        assert rho > 0.0

    def test_density_inverse_square_radius_scaling(self) -> None:
        """Verify rho(2r) = 0.25 * rho(r)."""
        sigma_v = 220_000.0
        r1 = 1.0e19
        r2 = 2.0e19

        rho1 = calculate_sis_density(sigma_v, r1)
        rho2 = calculate_sis_density(sigma_v, r2)

        assert rho2 == pytest.approx(0.25 * rho1, rel=1e-14)

    def test_density_quadratic_velocity_dispersion_scaling(self) -> None:
        """Verify rho(2*sigma_v) = 4 * rho(sigma_v)."""
        r = 5.0e19
        s1 = 150_000.0
        s2 = 300_000.0

        rho1 = calculate_sis_density(s1, r)
        rho2 = calculate_sis_density(s2, r)

        assert rho2 == pytest.approx(4.0 * rho1, rel=1e-14)

    @pytest.mark.parametrize("invalid_val", [0.0, -100.0, float("nan"), float("inf")])
    def test_invalid_velocity_dispersion_rejected(self, invalid_val: float) -> None:
        """Reject non-positive or non-finite velocity dispersion."""
        with pytest.raises(ValueError):
            calculate_sis_density(invalid_val, 1e20)

    @pytest.mark.parametrize("invalid_r", [0.0, -1.0, float("nan"), float("inf")])
    def test_invalid_radius_rejected(self, invalid_r: float) -> None:
        """Reject non-positive or non-finite radius."""
        with pytest.raises(ValueError):
            calculate_sis_density(200_000.0, invalid_r)

    def test_non_numeric_types_rejected(self) -> None:
        """Reject non-numeric inputs."""
        with pytest.raises(TypeError):
            calculate_sis_density("200000", 1e20)  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            calculate_sis_density(200_000.0, "1e20")  # type: ignore[arg-type]


class TestSISDeflection:
    """Tests for physical deflection hat{alpha} and reduced deflection alpha_red."""

    def test_physical_deflection_constant_and_benchmark(self) -> None:
        """Verify physical deflection hat{alpha} = 4 * pi * (sigma_v / c)^2."""
        sigma_v = 200_000.0  # 200 km/s
        c = SPEED_OF_LIGHT

        expected_hat_alpha = 4.0 * math.pi * ((sigma_v / c) ** 2)
        hat_alpha = calculate_sis_physical_deflection_angle(sigma_v)

        assert hat_alpha == pytest.approx(expected_hat_alpha, rel=1e-15)
        assert hat_alpha == pytest.approx(5.592789e-6, rel=1e-6)

        # In arcseconds: ~1.1536 arcsec
        hat_alpha_arcsec = math.degrees(hat_alpha) * 3600.0
        assert hat_alpha_arcsec == pytest.approx(1.153596, rel=1e-5)

    def test_reduced_deflection_equals_einstein_radius(self) -> None:
        """Verify alpha_red = (D_LS / D_S) * hat{alpha} == theta_E."""
        sigma_v = 220_000.0
        d_l = 1.0e25
        d_s = 2.0e25
        d_ls = 1.0e25

        alpha_red = calculate_sis_reduced_deflection_angle(sigma_v, d_l, d_s, d_ls)
        theta_e = calculate_sis_einstein_angular_radius(sigma_v, d_l, d_s, d_ls)

        assert alpha_red == pytest.approx(theta_e, rel=1e-15)

    def test_deflection_quadratic_scaling_with_velocity(self) -> None:
        """Verify deflection scales as sigma_v^2."""
        s1 = 100_000.0
        s2 = 200_000.0

        a1 = calculate_sis_physical_deflection_angle(s1)
        a2 = calculate_sis_physical_deflection_angle(s2)

        assert a2 == pytest.approx(4.0 * a1, rel=1e-14)


class TestSISEinsteinRadius:
    """Tests for SIS Einstein angular radius theta_E and physical radius R_E."""

    def test_canonical_galactic_lens_benchmark(self) -> None:
        """Verify independent analytical benchmark:

        sigma_v = 200 km/s = 200,000 m/s
        D_L = 1 Gpc ≈ 3.085677581e25 m
        D_S = 2 Gpc ≈ 6.171355162e25 m
        D_LS = 1 Gpc ≈ 3.085677581e25 m
        D_LS / D_S = 0.5
        c = 299,792,458 m/s

        theta_E = 4 * pi * (200000 / 299792458)^2 * 0.5
                ≈ 2.79639459e-6 rad ≈ 0.5768 arcsec
        R_E = D_L * theta_E ≈ 8.62877e19 m ≈ 2.796 kpc
        """
        sigma_v = 200_000.0
        gpc_m = 3.085677581e25  # 1 Gpc in meters
        d_l = 1.0 * gpc_m
        d_s = 2.0 * gpc_m
        d_ls = 1.0 * gpc_m

        c = SPEED_OF_LIGHT
        expected_theta_e = 4.0 * math.pi * ((sigma_v / c) ** 2) * (d_ls / d_s)
        expected_r_e = d_l * expected_theta_e

        theta_e = calculate_sis_einstein_angular_radius(sigma_v, d_l, d_s, d_ls)
        r_e = calculate_sis_einstein_radius_m(sigma_v, d_l, d_s, d_ls)

        assert theta_e == pytest.approx(expected_theta_e, rel=1e-15)
        assert theta_e == pytest.approx(2.796395e-6, rel=1e-6)

        # Convert to arcseconds
        theta_e_arcsec = math.degrees(theta_e) * 3600.0
        assert theta_e_arcsec == pytest.approx(0.576798, rel=1e-5)

        assert r_e == pytest.approx(expected_r_e, rel=1e-15)
        # In kiloparsecs (1 kpc = 3.085677581e19 m)
        kpc_m = 3.085677581e19
        r_e_kpc = r_e / kpc_m
        assert r_e_kpc == pytest.approx(2.796395, rel=1e-6)

    def test_default_lens_source_distance_consistency(self) -> None:
        """Verify omitting D_LS defaults to D_S - D_L consistently."""
        sigma_v = 250_000.0
        d_l = 1.5e25
        d_s = 3.0e25
        d_ls = d_s - d_l

        te_explicit = calculate_sis_einstein_angular_radius(sigma_v, d_l, d_s, d_ls)
        te_default = calculate_sis_einstein_angular_radius(sigma_v, d_l, d_s)

        assert te_default == pytest.approx(te_explicit, rel=1e-15)

        re_explicit = calculate_sis_einstein_radius_m(sigma_v, d_l, d_s, d_ls)
        re_default = calculate_sis_einstein_radius_m(sigma_v, d_l, d_s)

        assert re_default == pytest.approx(re_explicit, rel=1e-15)

    def test_einstein_radius_scaling_with_distance_ratio(self) -> None:
        """Verify theta_E is strictly proportional to D_LS / D_S."""
        sigma_v = 200_000.0
        d_l = 1.0e25
        d_s1 = 2.0e25  # D_LS / D_S = 1/2 = 0.50
        d_s2 = 4.0e25  # D_LS / D_S = 3/4 = 0.75

        te1 = calculate_sis_einstein_angular_radius(sigma_v, d_l, d_s1)
        te2 = calculate_sis_einstein_angular_radius(sigma_v, d_l, d_s2)

        ratio_expected = 0.75 / 0.50  # 1.5
        assert (te2 / te1) == pytest.approx(ratio_expected, rel=1e-14)

    def test_unphysical_distance_ordering_rejected(self) -> None:
        """Reject unphysical configurations where D_S <= D_L."""
        sigma_v = 200_000.0
        d_l = 2.0e25

        # D_S == D_L
        with pytest.raises(ValueError, match="strictly greater than observer-lens distance"):
            calculate_sis_einstein_angular_radius(sigma_v, d_l, d_l)

        # D_S < D_L
        with pytest.raises(ValueError, match="strictly greater than observer-lens distance"):
            calculate_sis_einstein_angular_radius(sigma_v, d_l, 0.8 * d_l)

    def test_inconsistent_lens_source_distance_rejected(self) -> None:
        """Reject Euclidean geometry violations for D_LS."""
        sigma_v = 200_000.0
        d_l = 1.0e25
        d_s = 3.0e25  # expected D_LS = 2.0e25

        # D_LS >= D_S
        with pytest.raises(ValueError, match="greater than or equal to observer-source distance"):
            calculate_sis_einstein_angular_radius(sigma_v, d_l, d_s, 3.2e25)

        # Inconsistent D_LS (violates D_S - D_L by > 0.1%)
        with pytest.raises(ValueError, match="violates Euclidean thin-lens geometry"):
            calculate_sis_einstein_angular_radius(sigma_v, d_l, d_s, 2.5e25)

    @pytest.mark.parametrize("invalid_dist", [0.0, -1e20, float("nan"), float("inf")])
    def test_non_finite_or_negative_distances_rejected(self, invalid_dist: float) -> None:
        """Reject non-positive or non-finite distances."""
        with pytest.raises(ValueError):
            calculate_sis_einstein_angular_radius(200_000.0, invalid_dist, 2e25)
        with pytest.raises(ValueError):
            calculate_sis_einstein_angular_radius(200_000.0, 1e25, invalid_dist)


class TestSISLensEquation:
    """Tests for solve_sis_lens_equation(beta, theta_E)."""

    def test_multiple_image_benchmark_positive_beta(self) -> None:
        """Verify 2-image benchmark for beta = 0.5 * theta_E (> 0).

        Given beta = 0.5 * theta_E:
            theta_outer = beta + theta_E = 1.5 * theta_E
            theta_inner = beta - theta_E = -0.5 * theta_E
            mu_outer = 1 + 1 / 0.5 = 3.0 (positive parity)
            mu_inner = 1 - 1 / 0.5 = -1.0 (negative parity)
            mu_tot = |3.0| + |-1.0| = 4.0
            image_count = 2
        """
        te = 2.0e-6
        beta = 0.5 * te

        sol = solve_sis_lens_equation(beta, te)

        assert sol.image_count == 2
        assert sol.is_einstein_ring is False

        # Image positions
        assert sol.outer_image_rad == pytest.approx(1.5 * te, rel=1e-15)
        assert sol.inner_image_rad == pytest.approx(-0.5 * te, rel=1e-15)
        assert sol.image_positions_rad == (sol.outer_image_rad, sol.inner_image_rad)

        # Magnifications
        assert sol.magnification_outer == pytest.approx(3.0, rel=1e-15)
        assert sol.magnification_inner == pytest.approx(-1.0, rel=1e-15)
        assert sol.total_magnification == pytest.approx(4.0, rel=1e-15)
        assert sol.signed_magnifications == (sol.magnification_outer, sol.magnification_inner)

        # Parities
        assert sol.image_parities == (1, -1)

        # Residuals beta - (theta - theta_E * sgn(theta))
        assert abs(sol.residuals_rad[0]) < 1e-18
        assert abs(sol.residuals_rad[1]) < 1e-18

    def test_multiple_image_benchmark_negative_beta(self) -> None:
        """Verify 2-image benchmark for beta = -0.5 * theta_E (< 0).

        Given beta = -0.5 * theta_E:
            theta_outer = beta - theta_E = -1.5 * theta_E (|theta_outer| = 1.5 theta_E > theta_E)
            theta_inner = beta + theta_E = +0.5 * theta_E (|theta_inner| = 0.5 theta_E < theta_E)
            mu_outer = 1 + 1 / 0.5 = 3.0 (positive parity)
            mu_inner = 1 - 1 / 0.5 = -1.0 (negative parity)
            mu_tot = 4.0
            image_count = 2
        """
        te = 2.0e-6
        beta = -0.5 * te

        sol = solve_sis_lens_equation(beta, te)

        assert sol.image_count == 2
        assert sol.is_einstein_ring is False

        # Image positions
        assert sol.outer_image_rad == pytest.approx(-1.5 * te, rel=1e-15)
        assert sol.inner_image_rad == pytest.approx(+0.5 * te, rel=1e-15)

        # Magnifications
        assert sol.magnification_outer == pytest.approx(3.0, rel=1e-15)
        assert sol.magnification_inner == pytest.approx(-1.0, rel=1e-15)
        assert sol.total_magnification == pytest.approx(4.0, rel=1e-15)

        # Parities
        assert sol.image_parities == (1, -1)

        # Residuals
        assert abs(sol.residuals_rad[0]) < 1e-18
        assert abs(sol.residuals_rad[1]) < 1e-18

    def test_single_image_benchmark_positive_beta(self) -> None:
        """Verify 1-image benchmark for beta = 2.0 * theta_E (> theta_E).

        Given beta = 2.0 * theta_E:
            theta_outer = beta + theta_E = 3.0 * theta_E
            theta_inner = None (no physical root)
            mu_outer = 1 + 1 / 2.0 = 1.5
            mu_tot = 1.5
            image_count = 1
        """
        te = 2.0e-6
        beta = 2.0 * te

        sol = solve_sis_lens_equation(beta, te)

        assert sol.image_count == 1
        assert sol.is_einstein_ring is False

        assert sol.outer_image_rad == pytest.approx(3.0 * te, rel=1e-15)
        assert sol.inner_image_rad is None
        assert sol.magnification_outer == pytest.approx(1.5, rel=1e-15)
        assert sol.magnification_inner is None
        assert sol.total_magnification == pytest.approx(1.5, rel=1e-15)
        assert sol.image_parities == (1,)
        assert abs(sol.residuals_rad[0]) < 1e-18

    def test_single_image_benchmark_negative_beta(self) -> None:
        """Verify 1-image benchmark for beta = -2.0 * theta_E (< -theta_E).

        Given beta = -2.0 * theta_E:
            theta_outer = beta - theta_E = -3.0 * theta_E
            theta_inner = None
            mu_outer = 1 + 1 / 2.0 = 1.5
            mu_tot = 1.5
            image_count = 1
        """
        te = 2.0e-6
        beta = -2.0 * te

        sol = solve_sis_lens_equation(beta, te)

        assert sol.image_count == 1
        assert sol.is_einstein_ring is False

        assert sol.outer_image_rad == pytest.approx(-3.0 * te, rel=1e-15)
        assert sol.inner_image_rad is None
        assert sol.magnification_outer == pytest.approx(1.5, rel=1e-15)
        assert sol.magnification_inner is None
        assert sol.total_magnification == pytest.approx(1.5, rel=1e-15)
        assert sol.image_parities == (1,)
        assert abs(sol.residuals_rad[0]) < 1e-18

    def test_boundary_case_source_at_einstein_radius(self) -> None:
        """Verify boundary case |beta| == theta_E yields exactly 1 image.

        When beta = +theta_E:
            theta_outer = 2.0 * theta_E
            Candidate inner root is theta = 0 (central density singularity, not a valid image).
            image_count = 1
            mu_outer = 1 + 1 = 2.0
        """
        te = 1.5e-6
        # Positive boundary
        sol_pos = solve_sis_lens_equation(+te, te)
        assert sol_pos.image_count == 1
        assert sol_pos.outer_image_rad == pytest.approx(2.0 * te, rel=1e-15)
        assert sol_pos.inner_image_rad is None
        assert sol_pos.total_magnification == pytest.approx(2.0, rel=1e-15)

        # Negative boundary
        sol_neg = solve_sis_lens_equation(-te, te)
        assert sol_neg.image_count == 1
        assert sol_neg.outer_image_rad == pytest.approx(-2.0 * te, rel=1e-15)
        assert sol_neg.inner_image_rad is None
        assert sol_neg.total_magnification == pytest.approx(2.0, rel=1e-15)

    def test_perfect_alignment_einstein_ring(self) -> None:
        """Verify exact alignment beta = 0 produces continuous circular Einstein ring.

        At beta = 0:
            - Continuous ring at |theta| = theta_E
            - Ring bounding coordinates: +theta_E and -theta_E
            - is_einstein_ring is True
            - Ideal point-source magnification is infinite (float('inf')), not NaN
            - Residuals are strictly 0.0
        """
        te = 2.5e-6
        sol = solve_sis_lens_equation(0.0, te)

        assert sol.beta_rad == 0.0
        assert sol.is_einstein_ring is True
        assert sol.outer_image_rad == pytest.approx(+te, rel=1e-15)
        assert sol.inner_image_rad == pytest.approx(-te, rel=1e-15)

        assert math.isinf(sol.total_magnification)
        assert sol.total_magnification > 0.0
        assert not math.isnan(sol.total_magnification)

        assert math.isinf(sol.magnification_outer)
        assert math.isinf(sol.magnification_inner)

        assert abs(sol.residuals_rad[0]) < 1e-18
        assert abs(sol.residuals_rad[1]) < 1e-18

    def test_reflection_symmetry_under_sign_inversion(self) -> None:
        """Verify reflection symmetry: theta(beta) == -theta(-beta)."""
        te = 1.0e-6
        for u in [0.1, 0.3, 0.7, 1.0, 1.5, 3.0]:
            b_pos = +u * te
            b_neg = -u * te

            sol_pos = solve_sis_lens_equation(b_pos, te)
            sol_neg = solve_sis_lens_equation(b_neg, te)

            assert sol_neg.image_count == sol_pos.image_count
            assert sol_neg.outer_image_rad == pytest.approx(-sol_pos.outer_image_rad, rel=1e-15)
            if sol_pos.inner_image_rad is not None:
                assert sol_neg.inner_image_rad is not None
                assert sol_neg.inner_image_rad == pytest.approx(-sol_pos.inner_image_rad, rel=1e-15)
            assert sol_neg.total_magnification == pytest.approx(sol_pos.total_magnification, rel=1e-15)

    def test_result_immutability(self) -> None:
        """Verify SISLensResult is a frozen immutable dataclass."""
        sol = solve_sis_lens_equation(1.0e-6, 2.0e-6)
        with pytest.raises(Exception):
            sol.beta_rad = 5.0e-6  # type: ignore[misc]

    @pytest.mark.parametrize("invalid_te", [0.0, -1e-6, float("nan"), float("inf")])
    def test_invalid_theta_e_rejected(self, invalid_te: float) -> None:
        """Reject non-positive or non-finite theta_E."""
        with pytest.raises(ValueError):
            solve_sis_lens_equation(0.0, invalid_te)

    @pytest.mark.parametrize("invalid_beta", [float("nan"), float("inf"), float("-inf")])
    def test_non_finite_beta_rejected(self, invalid_beta: float) -> None:
        """Reject non-finite beta."""
        with pytest.raises(ValueError):
            solve_sis_lens_equation(invalid_beta, 1e-6)


class TestSISCriticalCurvesAndCaustics:
    """Tests for SIS critical curves and caustics."""

    def test_critical_curve_and_caustic_structure(self) -> None:
        """Verify tangential critical curve at |theta| = theta_E, point caustic at beta = 0, no radial curve."""
        te = 1.8e-6
        crit = calculate_sis_critical_curves_and_caustics(te)

        assert crit.theta_e_rad == te
        assert crit.tangential_critical_radius_rad == pytest.approx(te, rel=1e-15)
        assert crit.tangential_caustic_position_rad == 0.0
        assert crit.has_radial_critical_curve is False
        assert crit.radial_critical_radius_rad is None
        assert crit.radial_caustic_position_rad is None
        assert isinstance(crit.notes, str)

    def test_critical_result_immutability(self) -> None:
        """Verify SISCriticalCurvesResult is frozen."""
        crit = calculate_sis_critical_curves_and_caustics(1e-6)
        with pytest.raises(Exception):
            crit.theta_e_rad = 2e-6  # type: ignore[misc]

    @pytest.mark.parametrize("invalid_te", [0.0, -1e-6, float("nan"), float("inf")])
    def test_invalid_critical_theta_e_rejected(self, invalid_te: float) -> None:
        """Reject non-positive or non-finite theta_E."""
        with pytest.raises(ValueError):
            calculate_sis_critical_curves_and_caustics(invalid_te)


class TestModelComparison:
    """Tests for side-by-side comparison between Point-Mass and SIS models."""

    def test_strong_lensing_two_image_comparison(self) -> None:
        """Compare models in the strong-lensing regime beta = 0.5 * theta_E.

        Point-mass:
            Produces 2 images.
            theta_+ ≈ 1.28078 * theta_E, theta_- ≈ -0.78078 * theta_E
            Delta_theta = sqrt(0.5^2 + 4) * theta_E ≈ 2.06155 * theta_E > 2 theta_E
        SIS:
            Produces 2 images.
            theta_outer = 1.5 * theta_E, theta_inner = -0.5 * theta_E
            Delta_theta = 2.0 * theta_E (strictly constant!)
        """
        te = 1.0e-6
        beta = 0.5 * te

        comp = compare_point_mass_and_sis(beta, te)

        assert comp.point_mass_image_count == 2
        assert comp.sis_image_count == 2
        assert comp.image_count_difference == 0

        # Point-mass image separation exceeds 2*theta_E
        pm_sep = comp.point_mass_result.image_separation_rad
        assert pm_sep > 2.0 * te
        assert pm_sep == pytest.approx(math.sqrt(4.25) * te, rel=1e-14)

        # SIS image separation is strictly 2*theta_E
        sis_sep = comp.sis_result.outer_image_rad - comp.sis_result.inner_image_rad  # type: ignore[operator]
        assert sis_sep == pytest.approx(2.0 * te, rel=1e-15)

        # Magnifications
        assert comp.sis_total_magnification == pytest.approx(4.0, rel=1e-15)

    def test_transition_to_single_image_in_sis(self) -> None:
        """Verify that outside the Einstein radius (|beta| > theta_E), SIS has 1 image while PM has 2."""
        te = 1.0e-6
        beta = 1.5 * te

        comp = compare_point_mass_and_sis(beta, te)

        assert comp.point_mass_image_count == 2
        assert comp.sis_image_count == 1
        assert comp.image_count_difference == 1

        # Point mass retains secondary inner image
        assert comp.point_mass_result.theta_minus_rad < 0.0

        # SIS has NO inner image
        assert comp.sis_result.inner_image_rad is None

    def test_exact_alignment_both_produce_einstein_ring(self) -> None:
        """Verify that at beta = 0, both models produce a continuous Einstein ring of radius theta_E."""
        te = 2.0e-6
        comp = compare_point_mass_and_sis(0.0, te)

        assert comp.point_mass_result.is_einstein_ring is True
        assert comp.sis_result.is_einstein_ring is True

        assert math.isinf(comp.point_mass_total_magnification)
        assert math.isinf(comp.sis_total_magnification)

    def test_comparison_result_immutability(self) -> None:
        """Verify LensingModelComparisonResult is frozen."""
        comp = compare_point_mass_and_sis(1e-6, 2e-6)
        with pytest.raises(Exception):
            comp.beta_rad = 5e-6  # type: ignore[misc]


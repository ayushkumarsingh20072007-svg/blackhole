"""Pytest suite for Phase 1 Week 1 Day 7: Gravitational Lensing Foundations.

Validates:
- First-order weak-field light deflection angle against Einstein's 4GM/(bc^2) = 2rs/b.
- Solar limb deflection benchmark (Eddington 1919 eclipse value ~1.75 arcsec).
- Second-order asymptotic Schwarzschild light deflection and post-post-Newtonian correction.
- Deflection linear proportionality to mass and inverse proportionality to impact parameter.
- Einstein angular radius theta_E in thin-lens Euclidean geometry.
- Physical Einstein radius R_E in the lens plane.
- Geometry validation (D_S > D_L, D_LS ≈ D_S - D_L).
- Point-mass lens equation solutions (theta_+, theta_-) and exact lens residuals.
- Golden ratio benchmark for beta = theta_E.
- Perfect alignment (beta = 0), Einstein ring formation, infinite magnification, and image symmetry.
- Distinction between Einstein ring (extrinsic geometric) and black hole photon ring (intrinsic metric).
- Rigorous comparison against Day 6 numerical null-geodesic trajectory integration.
- Input validation (non-positive masses, invalid distances, non-numeric types, non-finite values).
"""

from __future__ import annotations

import math
import pytest

from backend.physics_engine.constants import (
    GRAVITATIONAL_CONSTANT,
    SOLAR_MASS,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.gravitational_lensing import (
    PointMassLensResult,
    calculate_einstein_angular_radius,
    calculate_einstein_radius_m,
    calculate_einstein_ring_angular_radius,
    calculate_second_order_deflection_angle,
    calculate_weak_field_deflection_angle,
    solve_point_mass_lens_equation,
)
from backend.physics_engine.photon_trajectory import simulate_photon_trajectory
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius


class TestWeakFieldDeflection:
    """Tests for leading-order weak-field deflection alpha = 4GM / (bc^2) = 2rs / b."""

    def test_canonical_10_solar_mass_benchmark(self) -> None:
        """Verify deflection for 10 solar mass black hole at b = 1000 rs.

        rs = 2GM / c^2 ≈ 29,533.393821 m
        b = 1000 rs
        alpha_1 = 2 rs / (1000 rs) = 2 / 1000 = 0.0020000000 rad.
        """
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b = 1000.0 * rs

        alpha = calculate_weak_field_deflection_angle(mass, b)
        assert alpha == pytest.approx(0.00200000, rel=1e-12)

    def test_solar_limb_deflection_benchmark(self) -> None:
        """Verify deflection at the solar limb (Eddington 1919 benchmark).

        M_sun = 1.98847e30 kg
        R_sun = 6.9634e8 m (IAU solar radius)
        rs_sun = 2 * G * M_sun / c^2 ≈ 2953.339382 m
        alpha_sun = 2 * rs_sun / R_sun ≈ 8.48275e-6 rad ≈ 1.7497 arcsec (~1.75").
        """
        m_sun = SOLAR_MASS
        r_sun = 6.9634e8  # meters
        rs_sun = (2.0 * GRAVITATIONAL_CONSTANT * m_sun) / (SPEED_OF_LIGHT**2)

        expected_rad = (2.0 * rs_sun) / r_sun
        expected_arcsec = math.degrees(expected_rad) * 3600.0

        alpha_rad = calculate_weak_field_deflection_angle(m_sun, r_sun)
        alpha_arcsec = math.degrees(alpha_rad) * 3600.0

        assert alpha_rad == pytest.approx(expected_rad, rel=1e-12)
        assert alpha_arcsec == pytest.approx(expected_arcsec, rel=1e-12)
        assert alpha_arcsec == pytest.approx(1.75, abs=0.01)

    def test_deflection_linear_proportionality_to_mass(self) -> None:
        """Verify alpha is strictly linear in mass M."""
        b = 1.0e9  # meters
        m1 = 1.0 * SOLAR_MASS
        m2 = 5.0 * SOLAR_MASS
        m3 = 10.0 * SOLAR_MASS

        a1 = calculate_weak_field_deflection_angle(m1, b)
        a2 = calculate_weak_field_deflection_angle(m2, b)
        a3 = calculate_weak_field_deflection_angle(m3, b)

        assert a2 == pytest.approx(5.0 * a1, rel=1e-14)
        assert a3 == pytest.approx(10.0 * a1, rel=1e-14)

    def test_deflection_inverse_proportionality_to_impact_parameter(self) -> None:
        """Verify alpha is inversely proportional to impact parameter b."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)

        b1 = 100.0 * rs
        b2 = 200.0 * rs
        b4 = 400.0 * rs

        a1 = calculate_weak_field_deflection_angle(mass, b1)
        a2 = calculate_weak_field_deflection_angle(mass, b2)
        a4 = calculate_weak_field_deflection_angle(mass, b4)

        assert a2 == pytest.approx(0.5 * a1, rel=1e-14)
        assert a4 == pytest.approx(0.25 * a1, rel=1e-14)

    @pytest.mark.parametrize("invalid_mass", [0.0, -100.0, float("nan"), float("inf"), float("-inf")])
    def test_invalid_mass_rejected(self, invalid_mass: float) -> None:
        """Reject non-positive or non-finite mass."""
        with pytest.raises(ValueError):
            calculate_weak_field_deflection_angle(invalid_mass, 1e8)

    @pytest.mark.parametrize("invalid_b", [0.0, -50.0, float("nan"), float("inf"), float("-inf")])
    def test_invalid_impact_parameter_rejected(self, invalid_b: float) -> None:
        """Reject non-positive or non-finite impact parameter."""
        with pytest.raises(ValueError):
            calculate_weak_field_deflection_angle(SOLAR_MASS, invalid_b)

    def test_invalid_types_rejected(self) -> None:
        """Reject non-numeric inputs."""
        with pytest.raises(TypeError):
            calculate_weak_field_deflection_angle("10", 1e8)  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            calculate_weak_field_deflection_angle(SOLAR_MASS, "1e8")  # type: ignore[arg-type]


class TestSecondOrderDeflection:
    """Tests for second-order asymptotic deflection alpha = 2rs/b + (15pi/16)(rs/b)^2."""

    def test_canonical_10_solar_mass_benchmark(self) -> None:
        """Verify second-order deflection for 10 solar mass black hole at b = 1000 rs.

        rs/b = 1e-3
        alpha_1 = 2e-3 rad = 0.00200000 rad
        term_2 = (15 * pi / 16) * 1e-6 ≈ 2.9452431127e-6 rad
        alpha_2 = 0.002002945243 rad
        """
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b = 1000.0 * rs

        alpha_2 = calculate_second_order_deflection_angle(mass, b)
        expected = 2.0e-3 + (15.0 * math.pi / 16.0) * (1.0e-6)

        assert alpha_2 == pytest.approx(expected, rel=1e-14)
        assert alpha_2 == pytest.approx(0.00200294524, rel=1e-7)

    def test_relative_second_order_correction(self) -> None:
        """Verify the relative correction (alpha_2 - alpha_1) / alpha_1 = (15pi/32)(rs/b)."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b = 1000.0 * rs

        alpha_1 = calculate_weak_field_deflection_angle(mass, b)
        alpha_2 = calculate_second_order_deflection_angle(mass, b)

        rel_diff = (alpha_2 - alpha_1) / alpha_1
        expected_rel = (15.0 * math.pi / 32.0) * (rs / b)  # ≈ 0.0014726215 (0.14726%)

        assert rel_diff == pytest.approx(expected_rel, rel=1e-12)
        assert rel_diff == pytest.approx(0.00147262, rel=1e-5)

    def test_second_order_strictly_exceeds_first_order(self) -> None:
        """Verify that alpha_2 > alpha_1 for any physical impact parameter."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)

        for mult in [10.0, 50.0, 100.0, 1000.0, 10000.0]:
            b = mult * rs
            a1 = calculate_weak_field_deflection_angle(mass, b)
            a2 = calculate_second_order_deflection_angle(mass, b)
            assert a2 > a1

    @pytest.mark.parametrize("invalid_mass", [0.0, -1.0, float("nan"), float("inf")])
    def test_invalid_mass_rejected(self, invalid_mass: float) -> None:
        """Reject non-positive or non-finite mass."""
        with pytest.raises(ValueError):
            calculate_second_order_deflection_angle(invalid_mass, 1e8)

    @pytest.mark.parametrize("invalid_b", [0.0, -100.0, float("nan"), float("inf")])
    def test_invalid_impact_parameter_rejected(self, invalid_b: float) -> None:
        """Reject non-positive or non-finite impact parameter."""
        with pytest.raises(ValueError):
            calculate_second_order_deflection_angle(SOLAR_MASS, invalid_b)


class TestEinsteinRadius:
    """Tests for Einstein angular radius theta_E and physical radius R_E."""

    def test_galactic_microlensing_benchmark(self) -> None:
        """Verify Einstein radius for a 1 M_sun lens in the Galactic bulge.

        Benchmark parameters:
            M = 1.0 M_sun
            D_L = 4 kpc ≈ 1.234271032e20 m
            D_S = 8 kpc ≈ 2.468542065e20 m
            D_LS = D_S - D_L = 4 kpc
            D_LS / (D_L * D_S) = 1 / (8 kpc) ≈ 4.05095e-21 m^-1
            rs = 2 * G * M / c^2 ≈ 2953.339382 m
            theta_E = sqrt(2 * rs * D_LS / (D_L * D_S)) ≈ 4.891638e-9 rad ≈ 1.00896 mas
            R_E = D_L * theta_E ≈ 6.03755e11 m ≈ 4.0358 AU
        """
        m = SOLAR_MASS
        kpc_m = 3.085677581e19  # 1 kiloparsec in meters
        d_l = 4.0 * kpc_m
        d_s = 8.0 * kpc_m
        d_ls = 4.0 * kpc_m

        rs = calculate_schwarzschild_radius(m)
        expected_theta_e = math.sqrt((2.0 * rs * d_ls) / (d_l * d_s))
        expected_r_e = d_l * expected_theta_e

        theta_e = calculate_einstein_angular_radius(m, d_l, d_s, d_ls)
        r_e = calculate_einstein_radius_m(m, d_l, d_s, d_ls)

        assert theta_e == pytest.approx(expected_theta_e, rel=1e-12)
        assert theta_e == pytest.approx(4.891638e-9, rel=1e-5)
        # Convert to milliarcseconds: theta_e * (180/pi) * 3600 * 1000
        theta_e_mas = math.degrees(theta_e) * 3.6e6
        assert theta_e_mas == pytest.approx(1.009, abs=0.005)

        assert r_e == pytest.approx(expected_r_e, rel=1e-12)
        assert r_e == pytest.approx(6.03755e11, rel=1e-5)
        # In AU (1 AU ≈ 1.495978707e11 m)
        r_e_au = r_e / 1.495978707e11
        assert r_e_au == pytest.approx(4.036, abs=0.01)

    def test_default_lens_source_distance_calculation(self) -> None:
        """Verify omitting D_LS defaults to D_S - D_L consistently."""
        m = 10.0 * SOLAR_MASS
        d_l = 1.0e19
        d_s = 3.0e19
        d_ls = d_s - d_l

        theta_e_explicit = calculate_einstein_angular_radius(m, d_l, d_s, d_ls)
        theta_e_default = calculate_einstein_angular_radius(m, d_l, d_s)

        assert theta_e_default == pytest.approx(theta_e_explicit, rel=1e-15)

        r_e_explicit = calculate_einstein_radius_m(m, d_l, d_s, d_ls)
        r_e_default = calculate_einstein_radius_m(m, d_l, d_s)

        assert r_e_default == pytest.approx(r_e_explicit, rel=1e-15)

    def test_einstein_radius_mass_square_root_scaling(self) -> None:
        """Verify theta_E scales strictly as sqrt(M)."""
        d_l = 1.0e20
        d_s = 2.0e20
        m1 = 1.0 * SOLAR_MASS
        m4 = 4.0 * SOLAR_MASS

        te1 = calculate_einstein_angular_radius(m1, d_l, d_s)
        te4 = calculate_einstein_angular_radius(m4, d_l, d_s)

        assert te4 == pytest.approx(2.0 * te1, rel=1e-14)

    def test_observer_source_distance_less_than_lens_rejected(self) -> None:
        """Reject unphysical geometry where source is closer than or at the lens (D_S <= D_L)."""
        m = SOLAR_MASS
        d_l = 2.0e19

        # D_S == D_L
        with pytest.raises(ValueError, match="strictly greater than observer-lens distance"):
            calculate_einstein_angular_radius(m, d_l, d_l)

        # D_S < D_L
        with pytest.raises(ValueError, match="strictly greater than observer-lens distance"):
            calculate_einstein_angular_radius(m, d_l, 0.5 * d_l)

    def test_inconsistent_lens_source_distance_rejected(self) -> None:
        """Reject Euclidean geometry violation where D_LS violates D_S - D_L."""
        m = SOLAR_MASS
        d_l = 1.0e19
        d_s = 3.0e19  # expected D_LS = 2.0e19

        # D_LS >= D_S
        with pytest.raises(ValueError, match="greater than or equal to observer-source distance"):
            calculate_einstein_angular_radius(m, d_l, d_s, 3.5e19)

        # Inconsistent D_LS (violates D_S - D_L by > 0.1%)
        with pytest.raises(ValueError, match="violates Euclidean thin-lens geometry"):
            calculate_einstein_angular_radius(m, d_l, d_s, 2.5e19)

    @pytest.mark.parametrize("invalid_dist", [0.0, -1.0, float("nan"), float("inf")])
    def test_non_finite_or_negative_distances_rejected(self, invalid_dist: float) -> None:
        """Reject non-positive or non-finite distances."""
        m = SOLAR_MASS
        with pytest.raises(ValueError):
            calculate_einstein_angular_radius(m, invalid_dist, 2e19)
        with pytest.raises(ValueError):
            calculate_einstein_angular_radius(m, 1e19, invalid_dist)


class TestPointMassLensEquation:
    """Tests for solve_point_mass_lens_equation(beta, theta_E)."""

    def test_golden_ratio_symmetric_benchmark(self) -> None:
        """Verify the exact golden ratio benchmark when beta = theta_E (u = 1).

        When beta = theta_E:
            theta_+ = (1 + sqrt(5))/2 * theta_E = phi * theta_E ≈ 1.6180339887 theta_E
            theta_- = (1 - sqrt(5))/2 * theta_E = -1/phi * theta_E ≈ -0.6180339887 theta_E
            separation = sqrt(5) * theta_E ≈ 2.2360679775 theta_E
            theta_+ * theta_- = -theta_E^2
            mu_+ = (3 / (2 * sqrt(5))) + 0.5 ≈ 1.170820393
            mu_- = -((3 / (2 * sqrt(5))) - 0.5) ≈ -0.170820393
            mu_tot = 3 / sqrt(5) ≈ 1.341640786
        """
        te = 1.0e-6  # rad
        beta = 1.0e-6  # rad

        sol = solve_point_mass_lens_equation(beta, te)

        phi = (1.0 + math.sqrt(5.0)) / 2.0
        expected_theta_plus = phi * te
        expected_theta_minus = (1.0 - phi) * te
        expected_sep = math.sqrt(5.0) * te

        assert sol.theta_plus_rad == pytest.approx(expected_theta_plus, rel=1e-14)
        assert sol.theta_minus_rad == pytest.approx(expected_theta_minus, rel=1e-14)
        assert sol.image_separation_rad == pytest.approx(expected_sep, rel=1e-14)

        # Roots product: theta_+ * theta_- == -theta_E^2
        assert (sol.theta_plus_rad * sol.theta_minus_rad) == pytest.approx(-(te**2), rel=1e-14)

        # Magnifications
        expected_mu_plus = (3.0 / (2.0 * math.sqrt(5.0))) + 0.5
        expected_mu_minus = -((3.0 / (2.0 * math.sqrt(5.0))) - 0.5)
        expected_mu_tot = 3.0 / math.sqrt(5.0)

        assert sol.magnification_plus == pytest.approx(expected_mu_plus, rel=1e-14)
        assert sol.magnification_minus == pytest.approx(expected_mu_minus, rel=1e-14)
        assert sol.total_magnification == pytest.approx(expected_mu_tot, rel=1e-14)

        # Lens equation residuals must be negligible (< 1e-18 rad)
        assert abs(sol.residual_plus_rad) < 1e-18
        assert abs(sol.residual_minus_rad) < 1e-18

        # Source is offset, not a full Einstein ring
        assert sol.is_einstein_ring is False

    def test_perfect_alignment_einstein_ring(self) -> None:
        """Verify solutions when beta = 0 (perfect alignment).

        At beta = 0:
            theta_+ = +theta_E
            theta_- = -theta_E
            separation = 2 * theta_E
            is_einstein_ring is True
            magnifications diverge (infinity on caustic)
        """
        te = 2.5e-6  # rad
        sol = solve_point_mass_lens_equation(0.0, te)

        assert sol.beta_rad == 0.0
        assert sol.theta_plus_rad == pytest.approx(+te, rel=1e-15)
        assert sol.theta_minus_rad == pytest.approx(-te, rel=1e-15)
        assert sol.image_separation_rad == pytest.approx(2.0 * te, rel=1e-15)
        assert sol.is_einstein_ring is True
        assert math.isinf(sol.total_magnification)
        assert math.isinf(sol.magnification_plus)
        assert math.isinf(sol.magnification_minus)

        # Residuals
        assert abs(sol.residual_plus_rad) < 1e-18
        assert abs(sol.residual_minus_rad) < 1e-18

    def test_negative_beta_antisymmetry(self) -> None:
        """Verify parity reflection for negative source position beta < 0."""
        te = 1.0e-6
        beta_pos = +2.0e-6
        beta_neg = -2.0e-6

        sol_pos = solve_point_mass_lens_equation(beta_pos, te)
        sol_neg = solve_point_mass_lens_equation(beta_neg, te)

        # Under beta -> -beta, image positions reflect through the origin:
        # theta_+ -> -theta_- and theta_- -> -theta_+
        assert sol_neg.theta_plus_rad == pytest.approx(-sol_pos.theta_minus_rad, rel=1e-14)
        assert sol_neg.theta_minus_rad == pytest.approx(-sol_pos.theta_plus_rad, rel=1e-14)
        assert sol_neg.image_separation_rad == pytest.approx(sol_pos.image_separation_rad, rel=1e-14)
        assert sol_neg.total_magnification == pytest.approx(sol_pos.total_magnification, rel=1e-14)

        # Under beta -> -beta, image roles and magnifications swap:
        # For beta_pos > 0: theta_+ is outer (mu > 0), theta_- is inner (mu < 0).
        # For beta_neg < 0: theta_- is outer (mu > 0), theta_+ is inner (mu < 0).
        assert sol_neg.magnification_minus == pytest.approx(sol_pos.magnification_plus, rel=1e-14)
        assert sol_neg.magnification_plus == pytest.approx(sol_pos.magnification_minus, rel=1e-14)
        assert sol_neg.magnification_minus > 0.0
        assert sol_neg.magnification_plus < 0.0

    def test_lens_residuals_across_wide_dynamic_range(self) -> None:
        """Verify beta = theta - theta_E^2 / theta holds across orders of magnitude."""
        te = 1.5e-6
        for beta in [1e-10, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4, 1e-2]:
            sol = solve_point_mass_lens_equation(beta, te)
            assert abs(sol.residual_plus_rad) < 1e-12
            assert abs(sol.residual_minus_rad) < 1e-12

    def test_result_immutability(self) -> None:
        """Verify PointMassLensResult is frozen and immutable."""
        sol = solve_point_mass_lens_equation(1e-6, 1e-6)
        with pytest.raises(Exception):
            sol.beta_rad = 2.0e-6  # type: ignore[misc]

    @pytest.mark.parametrize("invalid_te", [0.0, -1e-6, float("nan"), float("inf")])
    def test_invalid_theta_e_rejected(self, invalid_te: float) -> None:
        """Reject non-positive or non-finite theta_E."""
        with pytest.raises(ValueError):
            solve_point_mass_lens_equation(0.0, invalid_te)

    @pytest.mark.parametrize("invalid_beta", [float("nan"), float("inf"), float("-inf")])
    def test_non_finite_beta_rejected(self, invalid_beta: float) -> None:
        """Reject non-finite beta."""
        with pytest.raises(ValueError):
            solve_point_mass_lens_equation(invalid_beta, 1e-6)


class TestEinsteinRingVsPhotonRing:
    """Tests distinguishing the extrinsic Einstein ring from the intrinsic photon ring."""

    def test_einstein_ring_function_reproduction(self) -> None:
        """Verify calculate_einstein_ring_angular_radius matches calculate_einstein_angular_radius."""
        m = 10.0 * SOLAR_MASS
        d_l = 1.0e19
        d_s = 3.0e19

        theta_e = calculate_einstein_angular_radius(m, d_l, d_s)
        theta_ring = calculate_einstein_ring_angular_radius(m, d_l, d_s)

        assert theta_ring == pytest.approx(theta_e, rel=1e-15)

    def test_physical_scale_difference_einstein_vs_photon_ring(self) -> None:
        """Demonstrate that Einstein ring spans AU scales, while photon sphere is km scale.

        For a 10 solar mass black hole:
        - Photon sphere radius: r_ph = 1.5 * rs ≈ 44.3 km
        - Critical impact parameter: b_crit ≈ 76.7 km
        - Einstein physical radius (D_L = 1 kpc, D_S = 2 kpc):
          R_E = sqrt(2 * rs * D_L * D_LS / D_S) ~ 1.9e12 m ~ 12.7 AU (~1.9 billion km!)

        The Einstein ring is ~25 million times larger than the photon sphere.
        """
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        r_ph = 1.5 * rs
        b_crit = (3.0 * math.sqrt(3.0) / 2.0) * rs

        kpc = 3.085677581e19
        d_l = 1.0 * kpc
        d_s = 2.0 * kpc

        r_e = calculate_einstein_radius_m(mass, d_l, d_s)

        # Photon sphere is ~44.3 km
        assert r_ph == pytest.approx(44300.09, rel=1e-4)
        assert b_crit == pytest.approx(76730.01, rel=1e-4)

        # Einstein radius is ~9.5462e11 meters (~6.38 AU, ~954.6 billion meters)
        expected_re = math.sqrt(2.0 * rs * (1.0 * kpc * 1.0 * kpc) / (2.0 * kpc))
        assert r_e == pytest.approx(expected_re, rel=1e-12)
        assert r_e == pytest.approx(9.5462e11, rel=1e-4)

        ratio = r_e / r_ph
        assert ratio > 1.0e7  # More than twenty million times larger


class TestDay6NumericalTrajectoryComparison:
    """Scientific comparison against Day 6 numerical null-geodesic trajectory solver."""

    def test_weak_field_comparison_against_day6_geodesic(self) -> None:
        """Compare first-order, second-order, and Day 6 numerical deflection.

        Canonical benchmark:
            M = 10 M_sun
            b = 1000 rs
            R0 = 100 b = 100,000 rs

        Predictions:
            alpha_1 = 2 * rs / b = 0.00200000 rad
            alpha_2 = 2 * rs / b + (15pi/16)(rs/b)^2 = 0.00200294524 rad
            alpha_num (DOP853, finite boundary R0) = 0.00200295061 rad

        The numerical result differs from the 2nd-order asymptotic formula by only
        ~5.37e-9 rad (0.00027%), cleanly explaining the finite-boundary truncation effect.
        """
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b = 1000.0 * rs
        r0 = 100.0 * b

        alpha_1 = calculate_weak_field_deflection_angle(mass, b)
        alpha_2 = calculate_second_order_deflection_angle(mass, b)

        res = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=r0,
            rtol=1e-10,
        )

        assert res.total_deflection_rad is not None
        alpha_num = res.total_deflection_rad

        # 1. First-order is exactly 0.002 rad
        assert alpha_1 == pytest.approx(0.00200000, rel=1e-12)

        # 2. Second-order adds ~2.945e-6 rad (0.147%)
        assert alpha_2 == pytest.approx(0.00200294524, rel=1e-7)

        # 3. Numerical finite-boundary integration reproduces second-order to within 1e-8 rad
        diff_num_2nd = abs(alpha_num - alpha_2)
        assert diff_num_2nd < 1.0e-8
        assert diff_num_2nd == pytest.approx(5.37e-9, abs=1e-9)

        # 4. Difference against first order is dominated by the physical 2nd order term
        diff_num_1st = alpha_num - alpha_1
        assert diff_num_1st == pytest.approx(2.95e-6, abs=1e-7)


class TestMagnificationAndImageParityAudit:
    """Focused scientific audit suite for positive/negative beta image parity and magnification."""

    def test_positive_beta_image_roles_and_parity(self) -> None:
        """Verify image positions, roles, and signed magnifications for beta > 0.

        Analytical setup:
            theta_E = 1.0e-6 rad
            beta = 1.5e-6 rad (u = 1.5)
            theta_+ = (1.5 + sqrt(1.5^2 + 4)) / 2 * 1e-6 = (1.5 + 2.5) / 2 * 1e-6 = 2.0e-6 rad
            theta_- = (1.5 - 2.5) / 2 * 1e-6 = -0.5e-6 rad

        Image roles:
            - theta_+ = 2.0e-6 rad: Outer image on the same side as the source (|theta_+| = 2*theta_E > theta_E).
              Expected magnification: mu_+ = 1 / (1 - (1/2)^4) = 1 / (1 - 1/16) = 16/15 ≈ +1.066667 (positive parity).
            - theta_- = -0.5e-6 rad: Inner image on the opposite side of the lens (|theta_-| = 0.5*theta_E < theta_E).
              Expected magnification: mu_- = 1 / (1 - (2)^4) = 1 / (1 - 16) = -1/15 ≈ -0.066667 (negative parity).
            - Total magnification: mu_tot = |mu_+| + |mu_-| = 16/15 + 1/15 = 17/15 ≈ 1.133333.
        """
        te = 1.0e-6
        beta = 1.5e-6

        sol = solve_point_mass_lens_equation(beta, te)

        # 1. Exact image positions
        assert sol.theta_plus_rad == pytest.approx(2.0e-6, rel=1e-14)
        assert sol.theta_minus_rad == pytest.approx(-0.5e-6, rel=1e-14)

        # 2. Position magnitudes relative to Einstein radius
        assert abs(sol.theta_plus_rad) > te  # Outer image
        assert abs(sol.theta_minus_rad) < te  # Inner image

        # 3. Signed magnifications and parity
        expected_mu_plus = 16.0 / 15.0
        expected_mu_minus = -1.0 / 15.0
        expected_mu_tot = 17.0 / 15.0

        assert sol.magnification_plus == pytest.approx(expected_mu_plus, rel=1e-14)
        assert sol.magnification_minus == pytest.approx(expected_mu_minus, rel=1e-14)
        assert sol.magnification_plus > 1.0  # Positive parity
        assert sol.magnification_minus < 0.0  # Negative parity
        assert sol.total_magnification == pytest.approx(expected_mu_tot, rel=1e-14)
        assert sol.total_magnification == pytest.approx(
            abs(sol.magnification_plus) + abs(sol.magnification_minus), rel=1e-15
        )

        # 4. Lens equation residuals
        assert abs(sol.residual_plus_rad) < 1e-15
        assert abs(sol.residual_minus_rad) < 1e-15
        assert sol.is_einstein_ring is False

    def test_negative_beta_image_roles_and_parity(self) -> None:
        """Verify image positions, roles, and signed magnifications for beta < 0.

        Analytical setup:
            theta_E = 1.0e-6 rad
            beta = -1.5e-6 rad (u = 1.5)
            theta_+ = (-1.5 + 2.5) / 2 * 1e-6 = +0.5e-6 rad
            theta_- = (-1.5 - 2.5) / 2 * 1e-6 = -2.0e-6 rad

        Image roles:
            - theta_- = -2.0e-6 rad: Outer image on the same side as the source (|theta_-| = 2*theta_E > theta_E).
              Expected magnification: mu_- = 1 / (1 - (-1/2)^4) = 16/15 ≈ +1.066667 (positive parity!).
            - theta_+ = +0.5e-6 rad: Inner image on the opposite side of the lens (|theta_+| = 0.5*theta_E < theta_E).
              Expected magnification: mu_+ = 1 / (1 - 2^4) = -1/15 ≈ -0.066667 (negative parity!).
            - Total magnification: mu_tot = |mu_+| + |mu_-| = 17/15 ≈ 1.133333.
        """
        te = 1.0e-6
        beta = -1.5e-6

        sol = solve_point_mass_lens_equation(beta, te)

        # 1. Exact image positions
        assert sol.theta_plus_rad == pytest.approx(+0.5e-6, rel=1e-14)
        assert sol.theta_minus_rad == pytest.approx(-2.0e-6, rel=1e-14)

        # 2. Position magnitudes relative to Einstein radius
        assert abs(sol.theta_minus_rad) > te  # theta_- is now the OUTER image!
        assert abs(sol.theta_plus_rad) < te  # theta_+ is now the INNER image!

        # 3. Signed magnifications and parity
        expected_mu_minus = 16.0 / 15.0  # Outer image has positive parity
        expected_mu_plus = -1.0 / 15.0  # Inner image has negative parity
        expected_mu_tot = 17.0 / 15.0

        assert sol.magnification_minus == pytest.approx(expected_mu_minus, rel=1e-14)
        assert sol.magnification_plus == pytest.approx(expected_mu_plus, rel=1e-14)
        assert sol.magnification_minus > 1.0  # Positive parity for outer image
        assert sol.magnification_plus < 0.0  # Negative parity for inner image
        assert sol.total_magnification == pytest.approx(expected_mu_tot, rel=1e-14)
        assert sol.total_magnification == pytest.approx(
            abs(sol.magnification_plus) + abs(sol.magnification_minus), rel=1e-15
        )

        # 4. Lens equation residuals
        assert abs(sol.residual_plus_rad) < 1e-15
        assert abs(sol.residual_minus_rad) < 1e-15
        assert sol.is_einstein_ring is False

    @pytest.mark.parametrize("u", [0.01, 0.1, 0.5, 1.0, 2.0, 5.0, 20.0])
    def test_parametric_parity_and_jacobian_consistency(self, u: float) -> None:
        """Verify Jacobian formula mu = 1 / (1 - (theta_E / theta)^4) holds across scales for both signs."""
        te = 2.0e-6
        beta_pos = +u * te
        beta_neg = -u * te

        for beta in [beta_pos, beta_neg]:
            sol = solve_point_mass_lens_equation(beta, te)

            # Direct Jacobian determinant formula
            jac_mu_plus = 1.0 / (1.0 - (te / sol.theta_plus_rad) ** 4)
            jac_mu_minus = 1.0 / (1.0 - (te / sol.theta_minus_rad) ** 4)

            assert sol.magnification_plus == pytest.approx(jac_mu_plus, rel=1e-12)
            assert sol.magnification_minus == pytest.approx(jac_mu_minus, rel=1e-12)
            assert sol.total_magnification == pytest.approx(
                abs(jac_mu_plus) + abs(jac_mu_minus), rel=1e-12
            )

            # Outer vs inner image checks
            if beta > 0.0:
                assert abs(sol.theta_plus_rad) > te
                assert abs(sol.theta_minus_rad) < te
                assert sol.magnification_plus > 0.0
                assert sol.magnification_minus < 0.0
            else:
                assert abs(sol.theta_minus_rad) > te
                assert abs(sol.theta_plus_rad) < te
                assert sol.magnification_minus > 0.0
                assert sol.magnification_plus < 0.0

            # Residuals
            assert abs(sol.residual_plus_rad) < 1e-13
            assert abs(sol.residual_minus_rad) < 1e-13

    def test_perfect_alignment_caustic_divergence_properties(self) -> None:
        """Verify perfect alignment beta = 0 produces mathematically divergent magnification.

        Physical interpretation:
        - Points source directly behind point lens forms a circular Einstein ring at radius theta_E.
        - In point-source geometric optics, the cross-sectional area of the caustic vanishes,
          yielding infinite formal magnification.
        - Must be represented as float('inf') without NaN or division by zero.
        """
        te = 1.5e-6
        sol = solve_point_mass_lens_equation(0.0, te)

        # Signed solutions
        assert sol.theta_plus_rad == pytest.approx(+te, rel=1e-15)
        assert sol.theta_minus_rad == pytest.approx(-te, rel=1e-15)
        assert sol.image_separation_rad == pytest.approx(2.0 * te, rel=1e-15)

        # Single Einstein ring
        assert sol.is_einstein_ring is True

        # Mathematical divergence of magnification
        assert math.isinf(sol.total_magnification)
        assert sol.total_magnification > 0.0
        assert not math.isnan(sol.total_magnification)

        assert math.isinf(sol.magnification_plus)
        assert math.isinf(sol.magnification_minus)
        assert not math.isnan(sol.magnification_plus)
        assert not math.isnan(sol.magnification_minus)

        # Lens equation residuals at beta = 0
        assert sol.residual_plus_rad == pytest.approx(0.0, abs=1e-18)
        assert sol.residual_minus_rad == pytest.approx(0.0, abs=1e-18)


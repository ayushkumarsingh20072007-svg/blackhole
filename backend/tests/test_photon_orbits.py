"""Pytest suite for Phase 1 Week 1 Day 5: Photon Orbits & Null Geodesics.

Validates:
- Critical impact parameter b_critical = (3 * sqrt(3) / 2) * r_s
- Conversion to kilometers
- Null geodesic effective potential U(r) = (1 - r_s / r) / r^2
- Analytical peak U_max = 4 / (27 * r_s^2) = 1 / b_critical^2
- Numerical confirmation of local maximum at r = 1.5 * r_s (photon sphere)
- Trajectory classifications (CAPTURED, CRITICAL, SCATTERED) with tolerance
- Strict boundary conditions and invalid input rejection (mass, radius, impact parameter)
- Consistency with Day 1-4 Schwarzschild calculations
"""

from __future__ import annotations

import math
import pytest

from backend.physics_engine.constants import (
    GRAVITATIONAL_CONSTANT,
    M_SUN,
    SOLAR_MASS,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.photon_orbits import (
    CRITICAL_IMPACT_PARAMETER_RATIO,
    DEFAULT_TRAJECTORY_TOLERANCE,
    LightTrajectoryType,
    calculate_critical_impact_parameter,
    calculate_critical_impact_parameter_km,
    calculate_null_geodesic_effective_potential,
    calculate_photon_sphere_potential_maximum,
    classify_light_trajectory,
)
from backend.physics_engine.schwarzschild import (
    calculate_photon_sphere_radius,
    calculate_schwarzschild_radius,
)


class TestCriticalImpactParameter:
    """Test group A, B, C, D: Analytical critical impact parameter derivations."""

    def test_critical_impact_parameter_one_solar_mass(self) -> None:
        """A. Verify critical impact parameter for 1.0 M_sun against analytical formula."""
        mass = SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        expected_b_m = (3.0 * math.sqrt(3.0) / 2.0) * rs
        calculated_b_m = calculate_critical_impact_parameter(mass)

        assert calculated_b_m == pytest.approx(expected_b_m, rel=1e-15)
        # Analytical scale ~ 7672.995 meters (7.673 km)
        assert 7670.0 < calculated_b_m < 7676.0

    def test_critical_impact_parameter_ten_solar_masses(self) -> None:
        """B. Verify critical impact parameter for 10.0 M_sun against analytical formula."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        expected_b_m = (3.0 * math.sqrt(3.0) / 2.0) * rs
        calculated_b_m = calculate_critical_impact_parameter(mass)

        assert calculated_b_m == pytest.approx(expected_b_m, rel=1e-15)
        # Analytical scale ~ 76729.95 meters (76.73 km)
        assert 76720.0 < calculated_b_m < 76740.0

    def test_linear_mass_scaling(self) -> None:
        """C. Verify that critical impact parameter scales strictly linearly with mass."""
        mass_1 = 1.0 * SOLAR_MASS
        mass_5 = 5.0 * SOLAR_MASS
        mass_20 = 20.0 * SOLAR_MASS

        b_1 = calculate_critical_impact_parameter(mass_1)
        b_5 = calculate_critical_impact_parameter(mass_5)
        b_20 = calculate_critical_impact_parameter(mass_20)

        assert b_5 == pytest.approx(5.0 * b_1, rel=1e-14)
        assert b_20 == pytest.approx(20.0 * b_1, rel=1e-14)

    def test_conversion_to_kilometers(self) -> None:
        """D. Verify conversion to kilometers matches b_m / 1000 exactly."""
        mass = 10.0 * SOLAR_MASS
        b_m = calculate_critical_impact_parameter(mass)
        b_km = calculate_critical_impact_parameter_km(mass)

        assert b_km == pytest.approx(b_m / 1000.0, rel=1e-15)
        # Using exact constants: G = 6.67430e-11, SOLAR_MASS = 1.98847e30, c = 299792458.0
        # b_crit_km = 76.730007926... km
        assert b_km == pytest.approx(76.730008, rel=1e-5)

    def test_constant_ratio_exactness(self) -> None:
        """Verify the exact mathematical ratio b_crit / r_s = 3 * sqrt(3) / 2."""
        mass = 4.2e6 * SOLAR_MASS  # Supermassive black hole (Sgr A*)
        rs = calculate_schwarzschild_radius(mass)
        b = calculate_critical_impact_parameter(mass)
        assert b / rs == pytest.approx(CRITICAL_IMPACT_PARAMETER_RATIO, rel=1e-15)


class TestNullGeodesicEffectivePotential:
    """Test group E, F, G, H: Null geodesic effective potential and its peak."""

    def test_effective_potential_at_exterior_radii(self) -> None:
        """E. Verify effective potential U(r) = (1 - rs/r) / r^2 at several exterior radii."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)

        # Radii: 2*rs, 3*rs, 5*rs, 10*rs
        for multiple in [2.0, 3.0, 5.0, 10.0, 100.0]:
            r = multiple * rs
            expected_u = (1.0 - 1.0 / multiple) / (r**2)
            calculated_u = calculate_null_geodesic_effective_potential(mass, r)
            assert calculated_u == pytest.approx(expected_u, rel=1e-15)
            # U(r) must be positive outside the horizon
            assert calculated_u > 0.0

    def test_effective_potential_at_photon_sphere(self) -> None:
        """F. Verify effective potential evaluated at r_ph = 1.5 * rs equals 4 / (27 * rs^2)."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        r_ph = calculate_photon_sphere_radius(mass)

        calculated_u_at_ph = calculate_null_geodesic_effective_potential(mass, r_ph)
        expected_u_max = 4.0 / (27.0 * (rs**2))

        assert calculated_u_at_ph == pytest.approx(expected_u_max, rel=1e-15)

    def test_potential_maximum_formula_equality(self) -> None:
        """G. Verify calculate_photon_sphere_potential_maximum equals 4 / (27 * rs^2) and 1 / b_crit^2."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)

        u_max_analytical = calculate_photon_sphere_potential_maximum(mass)
        expected_formula = 4.0 / (27.0 * (rs**2))
        expected_from_b = 1.0 / (b_crit**2)

        assert u_max_analytical == pytest.approx(expected_formula, rel=1e-15)
        assert u_max_analytical == pytest.approx(expected_from_b, rel=1e-15)

    def test_numerical_peak_at_one_point_five_rs(self) -> None:
        """H. Numerically confirm that U(r) achieves a strict local maximum at r = 1.5 * rs."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        r_ph = 1.5 * rs
        u_peak = calculate_null_geodesic_effective_potential(mass, r_ph)

        # Test surrounding radii with small offsets delta
        for delta_frac in [1e-4, 1e-3, 1e-2, 0.05, 0.1]:
            r_inner = (1.5 - delta_frac) * rs
            r_outer = (1.5 + delta_frac) * rs

            u_inner = calculate_null_geodesic_effective_potential(mass, r_inner)
            u_outer = calculate_null_geodesic_effective_potential(mass, r_outer)

            # Both sides must be strictly strictly less than the peak value
            assert u_inner < u_peak, f"U inner ({u_inner}) >= U peak ({u_peak}) at r={r_inner}"
            assert u_outer < u_peak, f"U outer ({u_outer}) >= U peak ({u_peak}) at r={r_outer}"

    def test_asymptotic_behavior_approaching_infinity(self) -> None:
        """Verify U(r) -> 0 as r -> inf (falls off as 1/r^2)."""
        mass = 1.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)

        u_100rs = calculate_null_geodesic_effective_potential(mass, 100.0 * rs)
        u_1000rs = calculate_null_geodesic_effective_potential(mass, 1000.0 * rs)

        assert u_1000rs < u_100rs
        # At 1000 rs, (1 - 1/1000) / (1000 rs)^2 approx 1e-6 / rs^2
        assert u_1000rs == pytest.approx(0.999 / ((1000.0 * rs) ** 2), rel=1e-10)


class TestLightTrajectoryClassification:
    """Test group I, J, K: Trajectory classification into CAPTURED, CRITICAL, SCATTERED."""

    def test_captured_trajectory_classification(self) -> None:
        """I. Verify b < b_critical results in CAPTURED."""
        mass = 10.0 * SOLAR_MASS
        b_crit = calculate_critical_impact_parameter(mass)

        # Trajectories with b clearly below critical threshold
        captured_offsets = [0.1 * b_crit, 0.5 * b_crit, 0.9 * b_crit, 0.999 * b_crit]
        for b in captured_offsets:
            result = classify_light_trajectory(mass, b)
            assert result == LightTrajectoryType.CAPTURED

    def test_critical_trajectory_classification(self) -> None:
        """J. Verify b approximately equal to b_critical results in CRITICAL."""
        mass = 10.0 * SOLAR_MASS
        b_crit = calculate_critical_impact_parameter(mass)

        # Exactly at b_crit
        assert classify_light_trajectory(mass, b_crit) == LightTrajectoryType.CRITICAL

        # Within default tolerance (1e-5)
        b_within_lower = b_crit * (1.0 - 0.5 * DEFAULT_TRAJECTORY_TOLERANCE)
        b_within_upper = b_crit * (1.0 + 0.5 * DEFAULT_TRAJECTORY_TOLERANCE)
        assert classify_light_trajectory(mass, b_within_lower) == LightTrajectoryType.CRITICAL
        assert classify_light_trajectory(mass, b_within_upper) == LightTrajectoryType.CRITICAL

    def test_scattered_trajectory_classification(self) -> None:
        """K. Verify b > b_critical results in SCATTERED."""
        mass = 10.0 * SOLAR_MASS
        b_crit = calculate_critical_impact_parameter(mass)

        # Trajectories with b clearly above critical threshold
        scattered_offsets = [1.001 * b_crit, 1.1 * b_crit, 2.0 * b_crit, 10.0 * b_crit]
        for b in scattered_offsets:
            result = classify_light_trajectory(mass, b)
            assert result == LightTrajectoryType.SCATTERED

    def test_custom_tolerance_parameter(self) -> None:
        """Verify custom tolerance controls the width of the CRITICAL boundary."""
        mass = 10.0 * SOLAR_MASS
        b_crit = calculate_critical_impact_parameter(mass)

        # A 1% offset is SCATTERED under default tol (1e-5), but CRITICAL under 5% tol
        b_test = b_crit * 1.01
        assert classify_light_trajectory(mass, b_test, tolerance=1e-5) == LightTrajectoryType.SCATTERED
        assert classify_light_trajectory(mass, b_test, tolerance=0.05) == LightTrajectoryType.CRITICAL


class TestPhysicalBoundariesAndInputValidation:
    """Test group L, M, N, O: Strict error checking on mass, radius, impact parameter, non-finite values."""

    @pytest.mark.parametrize("invalid_mass", [0.0, -1.0, -1e30, float("nan"), float("inf"), float("-inf")])
    def test_invalid_mass_rejected(self, invalid_mass: float) -> None:
        """L & O. Verify invalid or non-finite mass is rejected across all functions."""
        with pytest.raises(ValueError):
            calculate_critical_impact_parameter(invalid_mass)

        with pytest.raises(ValueError):
            calculate_critical_impact_parameter_km(invalid_mass)

        with pytest.raises(ValueError):
            calculate_null_geodesic_effective_potential(invalid_mass, 1e6)

        with pytest.raises(ValueError):
            calculate_photon_sphere_potential_maximum(invalid_mass)

        with pytest.raises(ValueError):
            classify_light_trajectory(invalid_mass, 1e6)

    @pytest.mark.parametrize("invalid_radius", [0.0, -100.0, float("nan"), float("inf"), float("-inf")])
    def test_invalid_radius_rejected(self, invalid_radius: float) -> None:
        """M & O. Verify invalid or non-finite radius is rejected by effective potential."""
        mass = 10.0 * SOLAR_MASS
        with pytest.raises(ValueError):
            calculate_null_geodesic_effective_potential(mass, invalid_radius)

    def test_radius_at_or_inside_horizon_rejected(self) -> None:
        """M. Verify radius <= rs is rejected with descriptive error."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)

        # Exactly at event horizon
        with pytest.raises(ValueError, match="at or within the Schwarzschild event horizon"):
            calculate_null_geodesic_effective_potential(mass, rs)

        # Inside event horizon
        with pytest.raises(ValueError, match="at or within the Schwarzschild event horizon"):
            calculate_null_geodesic_effective_potential(mass, 0.9 * rs)

    @pytest.mark.parametrize("invalid_b", [0.0, -50.0, float("nan"), float("inf"), float("-inf")])
    def test_invalid_impact_parameter_rejected(self, invalid_b: float) -> None:
        """N & O. Verify non-positive or non-finite impact parameter is rejected."""
        mass = 10.0 * SOLAR_MASS
        with pytest.raises(ValueError):
            classify_light_trajectory(mass, invalid_b)

    def test_type_errors(self) -> None:
        """Verify TypeError on non-numeric inputs."""
        with pytest.raises(TypeError):
            calculate_critical_impact_parameter("1000")  # type: ignore[arg-type]

        with pytest.raises(TypeError):
            calculate_null_geodesic_effective_potential(100.0, "radius")  # type: ignore[arg-type]

        with pytest.raises(TypeError):
            classify_light_trajectory(100.0, None)  # type: ignore[arg-type]


class TestConsistencyWithEstablishedFoundations:
    """Test group P: Mathematical consistency between Day 1-4 and Day 5 models."""

    def test_ratio_consistency_with_photon_sphere(self) -> None:
        """P. Verify b_critical / r_ph == sqrt(3) identically."""
        for factor in [1.0, 10.0, 100.0, 1e6]:
            mass = factor * SOLAR_MASS
            b_crit = calculate_critical_impact_parameter(mass)
            r_ph = calculate_photon_sphere_radius(mass)

            ratio = b_crit / r_ph
            assert ratio == pytest.approx(math.sqrt(3.0), rel=1e-15)

    def test_potential_peak_equals_inverse_square_critical_impact_parameter(self) -> None:
        """P. Verify U(r_ph) == 1 / b_critical^2 across various astronomical masses."""
        for factor in [0.01, 1.0, 10.0, 1e6]:
            mass = factor * SOLAR_MASS
            u_max = calculate_photon_sphere_potential_maximum(mass)
            b_crit = calculate_critical_impact_parameter(mass)
            assert u_max == pytest.approx(1.0 / (b_crit**2), rel=1e-15)

    def test_enum_properties(self) -> None:
        """Verify LightTrajectoryType enum members and string representations."""
        assert LightTrajectoryType.CAPTURED.value == "CAPTURED"
        assert LightTrajectoryType.CRITICAL.value == "CRITICAL"
        assert LightTrajectoryType.SCATTERED.value == "SCATTERED"
        assert len(LightTrajectoryType) == 3


class TestExactNumericalBenchmarks:
    """Rigorous numerical consistency audit benchmarks for Day 5 photon-orbit implementation.

    Verifies calculations against exact analytical expressions derived from the project's
    established physical constants:
        G = 6.67430e-11 m^3 kg^-1 s^-2
        SOLAR_MASS = 1.98847e30 kg
        c = 299792458.0 m s^-1
    """

    def test_ten_solar_masses_exact_benchmarks(self) -> None:
        """Verify exact 10 solar mass benchmarks: rs, r_ph, b_crit, U_max."""
        mass_10 = 10.0 * SOLAR_MASS
        g_val = GRAVITATIONAL_CONSTANT
        c_val = SPEED_OF_LIGHT

        # Analytical rs = 2 * G * M / c^2
        # = 2 * 6.67430e-11 * 1.98847e31 / (299792458)^2 = 29533.393820668785 m
        expected_rs = (2.0 * g_val * mass_10) / (c_val**2)
        assert expected_rs == pytest.approx(29533.393820668785, rel=1e-15)

        rs = calculate_schwarzschild_radius(mass_10)
        assert rs == pytest.approx(29533.393820668785, rel=1e-14)

        # Photon sphere r_ph = 1.5 * rs = 44300.09073100318 m
        expected_r_ph = 1.5 * expected_rs
        assert expected_r_ph == pytest.approx(44300.09073100318, rel=1e-15)

        r_ph = calculate_photon_sphere_radius(mass_10)
        assert r_ph == pytest.approx(44300.09073100318, rel=1e-14)

        # Critical impact parameter b_crit = (3 * sqrt(3) / 2) * rs = 76730.00792600859 m
        expected_b_crit = (3.0 * math.sqrt(3.0) / 2.0) * expected_rs
        assert expected_b_crit == pytest.approx(76730.00792600859, rel=1e-15)

        b_crit = calculate_critical_impact_parameter(mass_10)
        assert b_crit == pytest.approx(76730.00792600859, rel=1e-14)

        b_crit_km = calculate_critical_impact_parameter_km(mass_10)
        assert b_crit_km == pytest.approx(76.73000792600859, rel=1e-14)

        # Potential maximum U_max = 4 / (27 * rs^2) = 1.698515497836534e-10 m^-2
        expected_u_max = 4.0 / (27.0 * (expected_rs**2))
        assert expected_u_max == pytest.approx(1.698515497836534e-10, rel=1e-15)

        u_max = calculate_photon_sphere_potential_maximum(mass_10)
        assert u_max == pytest.approx(1.698515497836534e-10, rel=1e-14)

        # Fundamental GR Identity: U_max == 1 / (b_crit^2)
        inv_b_squared = 1.0 / (b_crit**2)
        assert inv_b_squared == pytest.approx(u_max, rel=1e-15)

        # Evaluated potential at r_ph must match U_max identically
        u_at_ph = calculate_null_geodesic_effective_potential(mass_10, r_ph)
        assert u_at_ph == pytest.approx(u_max, rel=1e-15)

    def test_one_solar_mass_exact_benchmarks(self) -> None:
        """Verify exact 1 solar mass benchmarks: rs, r_ph, b_crit, U_max."""
        mass_1 = SOLAR_MASS
        g_val = GRAVITATIONAL_CONSTANT
        c_val = SPEED_OF_LIGHT

        expected_rs = (2.0 * g_val * mass_1) / (c_val**2)
        assert expected_rs == pytest.approx(2953.3393820668785, rel=1e-15)

        rs = calculate_schwarzschild_radius(mass_1)
        assert rs == pytest.approx(2953.3393820668785, rel=1e-14)

        r_ph = calculate_photon_sphere_radius(mass_1)
        assert r_ph == pytest.approx(4430.009073100318, rel=1e-14)

        b_crit = calculate_critical_impact_parameter(mass_1)
        assert b_crit == pytest.approx(7673.000792600859, rel=1e-14)

        u_max = calculate_photon_sphere_potential_maximum(mass_1)
        assert u_max == pytest.approx(1.698515497836534e-08, rel=1e-14)

        assert (1.0 / (b_crit**2)) == pytest.approx(u_max, rel=1e-15)



"""Pytest suite for Phase 1 Week 1 Day 6: Numerical Photon Trajectory Engine.

Validates:
- Numerical scattering for supercritical impact parameters (b > b_crit).
- Numerical capture for subcritical impact parameters (b < b_crit).
- Near-critical trajectory winding and maximum angle termination.
- Exact mathematical initial conditions (u0, v0).
- Turning point (periapsis) detection and outgoing escape detection.
- Horizon approach cutoff behaviour outside the coordinate singularity.
- Input validation and boundary enforcement (mass, impact parameter, starting radius).
- Consistency between Day 6 numerical integration and Day 5 analytical classifications.
- Weak-field gravitational deflection angle comparison against Einstein's 4GM/(bc^2).
- Result dataclass immutability and solver statistics.
"""

from __future__ import annotations

import math
import pytest

from backend.physics_engine.constants import (
    GRAVITATIONAL_CONSTANT,
    SOLAR_MASS,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.photon_orbits import (
    LightTrajectoryType,
    calculate_critical_impact_parameter,
    classify_light_trajectory,
)
from backend.physics_engine.photon_trajectory import (
    DEFAULT_ATOL,
    DEFAULT_HORIZON_BUFFER,
    DEFAULT_MAX_PHI_RAD,
    DEFAULT_RTOL,
    PhotonTrajectoryResult,
    TrajectoryTerminationReason,
    simulate_photon_trajectory,
    validate_trajectory_parameters,
)
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius


class TestInitialConditionsAndValidation:
    """Test verification of initial value setup and parameter validation."""

    def test_correct_initial_conditions_calculation(self) -> None:
        """Verify that u0 and (du/dphi)0 strictly satisfy the exact first-order orbit equation."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        b = 2.0 * b_crit
        r0 = 100.0 * rs

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=r0,
        )

        # Check initial values in returned trajectory
        u0_expected = 1.0 / r0
        v0_expected = math.sqrt(1.0 / (b**2) - (u0_expected**2) + rs * (u0_expected**3))

        assert result.phi_rad[0] == 0.0
        assert result.u_per_m[0] == pytest.approx(u0_expected, rel=1e-15)
        assert result.radius_m[0] == pytest.approx(r0, rel=1e-15)
        assert result.du_dphi_per_m_rad[0] == pytest.approx(v0_expected, rel=1e-14)

    @pytest.mark.parametrize("invalid_mass", [0.0, -100.0, float("nan"), float("inf"), float("-inf")])
    def test_invalid_mass_rejected(self, invalid_mass: float) -> None:
        """Reject non-positive or non-finite black hole mass."""
        with pytest.raises(ValueError):
            simulate_photon_trajectory(
                mass_kg=invalid_mass,
                impact_parameter_m=1e6,
                starting_radius_m=2e6,
            )

    @pytest.mark.parametrize("invalid_b", [0.0, -50.0, float("nan"), float("inf"), float("-inf")])
    def test_invalid_impact_parameter_rejected(self, invalid_b: float) -> None:
        """Reject non-positive or non-finite impact parameter."""
        with pytest.raises(ValueError):
            simulate_photon_trajectory(
                mass_kg=10.0 * SOLAR_MASS,
                impact_parameter_m=invalid_b,
                starting_radius_m=2e6,
            )

    def test_starting_radius_inside_or_at_horizon_rejected(self) -> None:
        """Reject starting radius r0 <= rs."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)

        with pytest.raises(ValueError, match="at or within the Schwarzschild event horizon"):
            simulate_photon_trajectory(
                mass_kg=mass,
                impact_parameter_m=1e5,
                starting_radius_m=rs,
            )

        with pytest.raises(ValueError, match="at or within the Schwarzschild event horizon"):
            simulate_photon_trajectory(
                mass_kg=mass,
                impact_parameter_m=1e5,
                starting_radius_m=0.8 * rs,
            )

    def test_starting_radius_less_than_or_equal_to_impact_parameter_rejected(self) -> None:
        """Reject starting radius R0 <= b (cannot be an asymptotic incoming ray)."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b = 5.0 * rs

        # R0 exactly equal to b
        with pytest.raises(ValueError, match="strictly greater than impact parameter"):
            simulate_photon_trajectory(
                mass_kg=mass,
                impact_parameter_m=b,
                starting_radius_m=b,
            )

        # R0 less than b
        with pytest.raises(ValueError, match="strictly greater than impact parameter"):
            simulate_photon_trajectory(
                mass_kg=mass,
                impact_parameter_m=b,
                starting_radius_m=0.9 * b,
            )

    @pytest.mark.parametrize("invalid_buf", [0.0, -0.01, 1.0, 1.5, float("nan"), float("inf")])
    def test_invalid_horizon_buffer_rejected(self, invalid_buf: float) -> None:
        """Reject non-physical horizon buffer (must be in (0, 1))."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        with pytest.raises(ValueError):
            simulate_photon_trajectory(
                mass_kg=mass,
                impact_parameter_m=2.0 * rs,
                starting_radius_m=10.0 * rs,
                horizon_buffer=invalid_buf,
            )

    def test_invalid_types_rejected(self) -> None:
        """Reject non-numeric inputs with TypeError."""
        with pytest.raises(TypeError):
            simulate_photon_trajectory("10", 1e5, 1e6)  # type: ignore[arg-type]


class TestScatteredTrajectories:
    """Test group: Supercritical impact parameters resulting in scattering."""

    def test_safely_supercritical_trajectory_scatters(self) -> None:
        """Verify b = 2.0 * b_crit scatters, turns, and escapes to infinity."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        b = 2.0 * b_crit
        r0 = 50.0 * rs

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=r0,
        )

        assert result.integration_success is True
        assert result.trajectory_type == LightTrajectoryType.SCATTERED
        assert result.termination_reason == TrajectoryTerminationReason.ESCAPED_TO_INFINITY

        # The closest approach must be outside the photon sphere (r_ph = 1.5 rs)
        assert result.closest_approach_radius_m is not None
        assert result.closest_approach_radius_m > 1.5 * rs

        # Final radius must match or exceed the starting release radius R0
        final_radius = result.radius_m[-1]
        assert final_radius == pytest.approx(r0, rel=1e-3)

        # Final radial velocity must be negative in u (meaning r is increasing, escaping)
        final_v = result.du_dphi_per_m_rad[-1]
        assert final_v < 0.0

    def test_radial_turning_point_properties(self) -> None:
        """Verify that at closest approach, du/dphi changes sign from positive to negative."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        b = 1.5 * b_crit
        r0 = 30.0 * rs

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=r0,
        )

        # u must start positive, increase to a peak, then decrease
        u_arr = result.u_per_m
        v_arr = result.du_dphi_per_m_rad

        assert v_arr[0] > 0.0  # infalling
        assert v_arr[-1] < 0.0  # outgoing

        # Max u corresponds to closest approach
        max_idx = int(u_arr.index(max(u_arr)))
        assert 0 < max_idx < len(u_arr) - 1

        # The turning point is where du/dphi crosses zero:
        # Before or at max_idx, v must be >= 0; after max_idx, v must be <= 0
        assert v_arr[max_idx - 1] > 0.0
        assert v_arr[max_idx + 1] < 0.0


class TestCapturedTrajectories:
    """Test group: Subcritical impact parameters resulting in horizon plunge."""

    def test_safely_subcritical_trajectory_captured(self) -> None:
        """Verify b = 0.5 * b_crit plunges and stops at the safe horizon buffer."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        b = 0.5 * b_crit
        r0 = 50.0 * rs
        buf = 0.01

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=r0,
            horizon_buffer=buf,
        )

        assert result.integration_success is True
        assert result.trajectory_type == LightTrajectoryType.CAPTURED
        assert result.termination_reason == TrajectoryTerminationReason.HORIZON_APPROACH

        # Stops at r_stop = (1 + buf) * rs
        r_stop_expected = (1.0 + buf) * rs
        final_radius = result.radius_m[-1]
        assert final_radius == pytest.approx(r_stop_expected, rel=1e-3)

        # Deflection angle is not applicable for captured photons
        assert result.total_deflection_rad is None

    def test_monotonically_infalling_captured_path(self) -> None:
        """Verify that a captured photon has du/dphi > 0 throughout its plunge."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b = 0.7 * calculate_critical_impact_parameter(mass)

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=30.0 * rs,
        )

        # du/dphi should remain positive from start to finish
        for v in result.du_dphi_per_m_rad:
            assert v > 0.0


class TestNearCriticalTrajectories:
    """Test group: Near-critical impact parameters approaching the photon sphere."""

    def test_near_critical_supercritical_multiple_revolutions(self) -> None:
        """Verify b slightly above b_crit executes multiple radians before escaping."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        # 0.01% above critical
        b = b_crit * (1.0 + 1e-4)
        r0 = 50.0 * rs

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=r0,
            max_phi_rad=8.0 * math.pi,
        )

        assert result.trajectory_type == LightTrajectoryType.SCATTERED
        # Total angle traversed should exceed a full circle (2*pi rad)
        assert result.phi_rad[-1] > 2.0 * math.pi
        # Periapsis should be very close to the photon sphere (1.5 rs)
        assert result.closest_approach_radius_m is not None
        assert 1.50 * rs < result.closest_approach_radius_m < 1.55 * rs

    def test_near_critical_subcritical_multiple_revolutions(self) -> None:
        """Verify b slightly below b_crit winds near the photon sphere before capture."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        # 0.01% below critical
        b = b_crit * (1.0 - 1e-4)
        r0 = 50.0 * rs

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=r0,
            max_phi_rad=8.0 * math.pi,
        )

        assert result.trajectory_type == LightTrajectoryType.CAPTURED
        # Traversed angle before capture should exceed 2*pi
        assert result.phi_rad[-1] > 2.0 * math.pi

    def test_max_angle_termination_for_critical_ray(self) -> None:
        """Verify that setting a restricted max_phi safely halts a winding ray."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        # Extremely close to b_crit (1e-7) with short max angle
        b = b_crit * (1.0 + 1e-7)
        short_max_phi = 3.0 * math.pi

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=50.0 * rs,
            max_phi_rad=short_max_phi,
        )

        # Hits max angle limit
        assert result.termination_reason == TrajectoryTerminationReason.MAX_ANGLE_EXCEEDED
        assert result.trajectory_type == LightTrajectoryType.CRITICAL
        assert result.phi_rad[-1] == pytest.approx(short_max_phi, rel=1e-3)


class TestPhysicalConsistencyAndWeakField:
    """Test group: Analytical vs numerical consistency and weak-field deflection."""

    def test_consistency_with_day5_analytical_classification(self) -> None:
        """Verify numerical and analytical classifications agree for non-critical cases."""
        mass = 10.0 * SOLAR_MASS
        b_crit = calculate_critical_impact_parameter(mass)
        rs = calculate_schwarzschild_radius(mass)

        # Clear subcritical cases
        for factor in [0.4, 0.6, 0.8]:
            b = factor * b_crit
            analytical_type = classify_light_trajectory(mass, b)
            num_res = simulate_photon_trajectory(mass, b, starting_radius_m=50.0 * rs)
            assert analytical_type == LightTrajectoryType.CAPTURED
            assert num_res.trajectory_type == LightTrajectoryType.CAPTURED

        # Clear supercritical cases
        for factor in [1.5, 2.0, 3.0]:
            b = factor * b_crit
            analytical_type = classify_light_trajectory(mass, b)
            num_res = simulate_photon_trajectory(mass, b, starting_radius_m=50.0 * rs)
            assert analytical_type == LightTrajectoryType.SCATTERED
            assert num_res.trajectory_type == LightTrajectoryType.SCATTERED

    def test_weak_field_gravitational_deflection_angle(self) -> None:
        """Weak-field test: Compare numerical deflection to Einstein's delta_phi = 4GM / (bc^2)
        and the 2nd-order Schwarzschild asymptotic expansion delta_phi = 2rs/b + (15pi/16)(rs/b)^2.

        For large impact parameter b >> rs (e.g. b = 1000 * rs), General Relativity predicts:
            Leading order: delta_phi_GR = 4 * G * M / (b * c^2) = 2 * r_s / b = 0.00200000 rad.
            2nd order: delta_phi_2nd = delta_phi_GR + (15pi/16) * (rs/b)^2 = 0.00200295 rad.

        The calibrated numerical integration from outer radius R0 = 100 * b reproduces
        the exact finite-boundary result of 0.00200295 rad, matching the 2nd-order GR
        expansion to within ~5.4e-9 rad (0.00027%).
        """
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)

        b = 1000.0 * rs
        r0 = 100.0 * b  # 100,000 * rs

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=r0,
            rtol=1e-10,
        )

        assert result.trajectory_type == LightTrajectoryType.SCATTERED
        assert result.total_deflection_rad is not None

        # 1. Theoretical leading-order GR deflection:
        delta_phi_gr = (4.0 * GRAVITATIONAL_CONSTANT * mass) / (b * (SPEED_OF_LIGHT**2))
        assert delta_phi_gr == pytest.approx(2.0 * rs / b, rel=1e-14)
        assert delta_phi_gr == pytest.approx(0.00200000, rel=1e-6)

        # 2. Exact 2nd-order Schwarzschild asymptotic formula:
        eps = rs / b
        delta_phi_2nd = 2.0 * eps + (15.0 * math.pi / 16.0) * (eps**2)
        assert delta_phi_2nd == pytest.approx(0.00200294524, rel=1e-6)

        # 3. Numerical result reproduction:
        assert result.total_deflection_rad == pytest.approx(0.00200295, abs=1e-7)

        # Relative difference against leading order is ~0.1475% (the 2nd-order term is 0.14726%)
        rel_diff_leading = (result.total_deflection_rad - delta_phi_gr) / delta_phi_gr
        assert rel_diff_leading == pytest.approx(0.001475, rel=0.01)

        # Difference against 2nd-order asymptotic formula is minuscule (< 1e-8 rad)
        diff_2nd = abs(result.total_deflection_rad - delta_phi_2nd)
        assert diff_2nd < 1e-8

    def test_result_immutability(self) -> None:
        """Verify PhotonTrajectoryResult is an immutable frozen dataclass."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b = 2.0 * calculate_critical_impact_parameter(mass)

        result = simulate_photon_trajectory(mass, b, starting_radius_m=20.0 * rs)
        with pytest.raises(Exception):
            result.mass_kg = 5.0  # type: ignore[misc]


class TestScientificAuditReliability:
    """Audit tests for finite-boundary deflection scaling and critical classification reliability."""

    def test_finite_boundary_deflection_convergence(self) -> None:
        """Verify that finite-radius deflection converges toward the 2nd-order asymptotic formula."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b = 1000.0 * rs
        eps = rs / b
        delta_phi_asymp = 2.0 * eps + (15.0 * math.pi / 16.0) * (eps**2)

        # Test R0 = 50b, 100b, 200b
        deflections = []
        for mult in [50.0, 100.0, 200.0]:
            r0 = mult * b
            res = simulate_photon_trajectory(mass, b, starting_radius_m=r0, rtol=1e-10)
            assert res.total_deflection_rad is not None
            deflections.append(res.total_deflection_rad)

        # All finite deflections must agree with asymptotic formula to within 1e-8 rad
        for dphi in deflections:
            assert dphi == pytest.approx(delta_phi_asymp, abs=1e-8)

    def test_premature_angle_cutoff_unresolved_not_critical(self) -> None:
        """Verify that max_phi cutoff on an incomplete ray is NOT falsely classified as CRITICAL."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        b = 2.0 * b_crit
        r0 = 50.0 * rs

        # Artificially tiny max_phi cut off before reaching closest approach
        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=r0,
            max_phi_rad=0.3,
        )

        assert result.termination_reason == TrajectoryTerminationReason.MAX_ANGLE_EXCEEDED
        # Crucial: trajectory_type must be None (unresolved), NOT LightTrajectoryType.CRITICAL
        assert result.trajectory_type is None

    def test_genuine_critical_orbit_classification_criteria(self) -> None:
        """Verify genuine critical winding satisfies photon sphere approach and is classified CRITICAL."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        b = b_crit * (1.0 + 1e-7)
        r0 = 50.0 * rs

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=r0,
            max_phi_rad=3.0 * math.pi,
        )

        assert result.termination_reason == TrajectoryTerminationReason.MAX_ANGLE_EXCEEDED
        assert result.trajectory_type == LightTrajectoryType.CRITICAL
        # Must approach photon sphere (1.5 rs) closely
        assert result.closest_approach_radius_m is not None
        assert abs(result.closest_approach_radius_m - 1.5 * rs) / (1.5 * rs) < 0.01


class TestPeriapsisAccuracyAndConsistency:
    """Regression and validation tests for turning-point (periapsis) root-finding and array consistency."""

    def test_canonical_benchmark_periapsis_accuracy(self) -> None:
        """Verify exact periapsis for canonical benchmark: M = 10 M_sun, b = 2.0 b_crit, R0 = 50 rs.

        Analytical:
            From u^2 (1 - rs*u) = 1/b^2 with b = 2 b_crit = 3*sqrt(3)*rs:
            27 x^3 - 27 x^2 + 1 = 0 where x = rs * u.
            Physical root in (0, 2/3) gives x ≈ 0.217567882.
            r_min = rs / x ≈ 4.5962666587 * rs.

        Previously, DOP853 discrete mesh reported:
            r_min / rs ≈ 4.620606 (due to step size discretization).
        With continuous dense output root finding:
            r_min / rs ≈ 4.5962667.
        """
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        b = 2.0 * b_crit
        r0 = 50.0 * rs

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=r0,
        )

        assert result.integration_success is True
        assert result.trajectory_type == LightTrajectoryType.SCATTERED
        assert result.closest_approach_radius_m is not None

        # Verify agreement with analytical periapsis: r_min ≈ 4.5962666587 * rs
        expected_r_min_rs = 4.5962666587
        actual_r_min_rs = result.closest_approach_radius_m / rs
        assert actual_r_min_rs == pytest.approx(expected_r_min_rs, rel=1e-5)

        # Verify strict consistency: min(radius_m) == closest_approach_radius_m
        min_radius = min(result.radius_m)
        assert min_radius == pytest.approx(result.closest_approach_radius_m, rel=1e-12)

        # Verify that at the turning point, radial velocity du/dphi is zero
        min_idx = result.radius_m.index(min_radius)
        assert result.du_dphi_per_m_rad[min_idx] == pytest.approx(0.0, abs=1e-10)

    @pytest.mark.parametrize("mult", [1.2, 1.5, 2.0, 3.0, 5.0])
    def test_supercritical_periapsis_matches_analytical_cubic_roots(self, mult: float) -> None:
        """Verify closest approach for supercritical impact parameters matches exact analytical cubic roots."""
        import numpy as np

        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        b = mult * b_crit
        r0 = 50.0 * rs

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=r0,
        )

        assert result.closest_approach_radius_m is not None

        # Analytical root of x^3 - x^2 + (rs/b)^2 = 0 where x = rs / r
        c0 = (rs / b) ** 2
        roots = np.roots([1.0, -1.0, 0.0, c0])
        valid_x = [r.real for r in roots if np.isreal(r) and 0.0 < r.real < (2.0 / 3.0)][0]
        r_analytical = rs / valid_x

        assert result.closest_approach_radius_m == pytest.approx(r_analytical, rel=1e-6)

        # Verify array consistency
        assert min(result.radius_m) == pytest.approx(result.closest_approach_radius_m, rel=1e-10)

    @pytest.mark.parametrize("mult", [0.3, 0.5, 0.8])
    def test_captured_trajectories_stopping_radius_consistency(self, mult: float) -> None:
        """Verify captured trajectories report closest approach equal to r_stop with strict array consistency."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        b = mult * b_crit
        buf = 0.01
        r_stop_expected = (1.0 + buf) * rs

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=50.0 * rs,
            horizon_buffer=buf,
        )

        assert result.trajectory_type == LightTrajectoryType.CAPTURED
        assert result.closest_approach_radius_m is not None
        assert result.closest_approach_radius_m == pytest.approx(r_stop_expected, rel=1e-12)
        assert min(result.radius_m) == pytest.approx(result.closest_approach_radius_m, rel=1e-8)

    def test_near_critical_periapsis_consistency(self) -> None:
        """Verify near-critical winding trajectory periapsis consistency."""
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        b_crit = calculate_critical_impact_parameter(mass)
        b = 1.0001 * b_crit

        result = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b,
            starting_radius_m=50.0 * rs,
            max_phi_rad=8.0 * math.pi,
        )

        assert result.closest_approach_radius_m is not None
        assert min(result.radius_m) == pytest.approx(result.closest_approach_radius_m, rel=1e-10)
        # Should be just above the photon sphere 1.5 rs
        assert result.closest_approach_radius_m > 1.5 * rs
        assert result.closest_approach_radius_m < 1.52 * rs

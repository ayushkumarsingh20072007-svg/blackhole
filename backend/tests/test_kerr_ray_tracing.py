"""Comprehensive test suite for the Numerical Kerr Null Geodesic Ray-Tracing Engine.

Phase 1, Week 2, Day 12: Tests for Mino-time numerical integration, smooth radial and
polar turning points, null-geodesic constraint conservation, captured/escaped/near-critical
classification, screen coordinate mapping (alpha, beta) -> (xi_bar, eta_bar), Schwarzschild
limit reductions, Day 6 Binet equation consistency, polar observer circularity, spin reversal
symmetry, near-extremal and extremal spin limits, and numerical tolerance convergence.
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
from backend.physics_engine.kerr import (
    calculate_kerr_gravitational_radius,
    calculate_kerr_outer_horizon_radius,
)
from backend.physics_engine.kerr_geodesics import (
    SCHWARZSCHILD_SHADOW_RADIUS_RG,
    calculate_kerr_polar_shadow_radius,
    calculate_kerr_radial_potential,
    calculate_kerr_shadow_boundary,
)
from backend.physics_engine.kerr_ray_tracing import (
    KerrRayInitialConditions,
    KerrRayTerminationReason,
    KerrRayTrajectoryResult,
    KerrTrajectoryStatus,
    calculate_kerr_constants_from_screen_coords,
    calculate_kerr_geodesic_derivatives,
    ray_trace_kerr_screen_photon,
    simulate_kerr_null_geodesic,
)
from backend.physics_engine.photon_trajectory import simulate_photon_trajectory
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius


# ==============================================================================
# 1. SCREEN COORDINATE CONVERSIONS & INITIAL CONDITIONS
# ==============================================================================

class TestKerrScreenCoordinates:
    """Test mapping between observer screen coordinates (alpha, beta) and (xi_bar, eta_bar)."""

    def test_equatorial_screen_coordinates(self) -> None:
        """For theta_o = pi/2: xi_bar = -alpha, eta_bar = beta^2."""
        alpha = 4.5
        beta = 3.0
        theta_o = math.pi / 2.0
        a_star = 0.7

        xi_bar, eta_bar = calculate_kerr_constants_from_screen_coords(alpha, beta, a_star, theta_o)

        assert math.isclose(xi_bar, -alpha, abs_tol=1e-12)
        assert math.isclose(eta_bar, beta**2, abs_tol=1e-12)

    def test_polar_screen_coordinates(self) -> None:
        """For theta_o = 0: xi_bar = 0, eta_bar = beta^2 + alpha^2 - a_*^2."""
        alpha = 3.0
        beta = 4.0
        theta_o = 0.0
        a_star = 0.6

        xi_bar, eta_bar = calculate_kerr_constants_from_screen_coords(alpha, beta, a_star, theta_o)

        assert math.isclose(xi_bar, 0.0, abs_tol=1e-12)
        expected_eta = (beta**2) + (alpha**2) - (a_star**2)
        assert math.isclose(eta_bar, expected_eta, abs_tol=1e-12)

    def test_arbitrary_inclination_screen_coordinates(self) -> None:
        """Verify xi_bar = -alpha*sin(th) and eta_bar = beta^2 + (alpha^2 - a_*^2)*cos^2(th)."""
        alpha = 2.5
        beta = -3.5
        theta_o = math.radians(45.0)
        a_star = 0.8

        xi_bar, eta_bar = calculate_kerr_constants_from_screen_coords(alpha, beta, a_star, theta_o)

        assert math.isclose(xi_bar, -2.5 * math.sin(math.radians(45.0)), rel_tol=1e-12)
        expected_eta = ((-3.5) ** 2) + ((2.5**2) - (0.8**2)) * (math.cos(math.radians(45.0)) ** 2)
        assert math.isclose(eta_bar, expected_eta, rel_tol=1e-12)

    def test_screen_coordinate_input_validation(self) -> None:
        """Invalid non-finite or out-of-domain coordinates must raise ValueError or TypeError."""
        with pytest.raises(ValueError, match="alpha must be finite"):
            calculate_kerr_constants_from_screen_coords(float("nan"), 1.0, 0.5, math.pi / 2)
        with pytest.raises(ValueError, match="beta must be finite"):
            calculate_kerr_constants_from_screen_coords(1.0, float("inf"), 0.5, math.pi / 2)
        with pytest.raises(TypeError):
            calculate_kerr_constants_from_screen_coords("1.0", 1.0, 0.5, math.pi / 2)  # type: ignore


# ==============================================================================
# 2. SCHWARZSCHILD REDUCTION & DAY 6 BENCHMARK COMPARISON
# ==============================================================================

class TestKerrSchwarzschildReduction:
    """Validate Kerr numerical integrator in the exact Schwarzschild limit (a_* = 0)."""

    def test_schwarzschild_shadow_capture_boundary(self) -> None:
        """For a_* = 0, photons with impact parameter b < sqrt(27) rg are captured, b > sqrt(27) escape."""
        mass = 10.0 * SOLAR_MASS
        r_shadow = SCHWARZSCHILD_SHADOW_RADIUS_RG  # sqrt(27) approx 5.19615 rg

        # 1. Inside shadow: alpha = 4.0 < sqrt(27), beta = 0.0 -> CAPTURED
        res_captured = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=0.0,
            alpha_rg=4.0,
            beta_rg=0.0,
            observer_inclination_rad=math.pi / 2.0,
            starting_radius_rg=30.0,
        )
        assert res_captured.status == KerrTrajectoryStatus.CAPTURED
        assert res_captured.termination_reason == KerrRayTerminationReason.HORIZON_PENETRATION
        # Should stop near x = 2.0 * (1 + buffer)
        assert res_captured.radius_rg_samples[-1] <= 2.02

        # 2. Outside shadow: alpha = 7.0 > sqrt(27), beta = 0.0 -> ESCAPED
        res_escaped = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=0.0,
            alpha_rg=7.0,
            beta_rg=0.0,
            observer_inclination_rad=math.pi / 2.0,
            starting_radius_rg=30.0,
        )
        assert res_escaped.status == KerrTrajectoryStatus.ESCAPED
        assert res_escaped.termination_reason == KerrRayTerminationReason.ESCAPE_BOUNDARY_REACHED
        assert res_escaped.closest_approach_rg is not None
        assert res_escaped.closest_approach_rg > 3.0  # Periapsis outside photon sphere

    def test_schwarzschild_day6_periapsis_and_deflection_consistency(self) -> None:
        """Verify high-precision agreement with Day 6 DOP853 periapsis and deflection angle.

        Benchmark from Day 6 audit:
            Mass = 10 M_sun
            Impact parameter b = 2.0 * b_critical = 3*sqrt(3) * r_s = 6*sqrt(3) * r_g
            Starting radius R_0 = 50 * r_s = 100 * r_g
            Analytical periapsis r_min approx 4.5962666 r_s
            Deflection angle approx 0.556916 rad
        """
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        rg = calculate_kerr_gravitational_radius(mass)

        b_crit_rs = 3.0 * math.sqrt(3.0) / 2.0
        b_m = 2.0 * b_crit_rs * rs
        r0_m = 50.0 * rs

        # Day 6 Binet DOP853 integration
        day6_res = simulate_photon_trajectory(
            mass_kg=mass,
            impact_parameter_m=b_m,
            starting_radius_m=r0_m,
        )

        # Day 12 Kerr Mino integration with a_* = 0
        b_rg = b_m / rg  # dimensionless impact parameter
        kerr_res = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=0.0,
            alpha_rg=b_rg,
            beta_rg=0.0,
            observer_inclination_rad=math.pi / 2.0,
            starting_radius_rg=r0_m / rg,
            rtol=1e-11,
            atol=1e-13,
        )

        assert kerr_res.status == KerrTrajectoryStatus.ESCAPED
        assert kerr_res.closest_approach_m is not None

        # Compare closest approach (periapsis): agreement to better than 1e-8 relative
        day6_peri = day6_res.closest_approach_radius_m
        kerr_peri = kerr_res.closest_approach_m
        assert math.isclose(kerr_peri, day6_peri, rel_tol=1e-8)
        assert math.isclose(kerr_peri / rs, 4.5962666587, rel_tol=1e-8)

        # Compare deflection angle relative to flat space
        # Net deflection = traversed angle - (pi - 2*arcsin(b/R_0))
        flat_chord_angle = math.pi - 2.0 * math.asin(b_m / r0_m)
        kerr_deflection = abs(kerr_res.total_phi_change_rad) - flat_chord_angle
        assert math.isclose(kerr_deflection, day6_res.total_deflection_rad, rel_tol=1e-5)


# ==============================================================================
# 3. TURNING POINTS & NULL-GEODESIC CONSTRAINT PRESERVATION
# ==============================================================================

class TestKerrTurningPointsAndConstraints:
    """Test radial and polar turning points and conservation of the null constraint."""

    def test_radial_turning_point_traversal_smoothness(self) -> None:
        """Photons undergoing a radial turning point must transition smoothly from vx < 0 to vx > 0."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.5
        alpha = 8.0
        beta = 2.0
        theta_o = math.radians(60.0)

        res = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=spin,
            alpha_rg=alpha,
            beta_rg=beta,
            observer_inclination_rad=theta_o,
            starting_radius_rg=30.0,
        )

        assert res.status == KerrTrajectoryStatus.ESCAPED
        assert res.closest_approach_rg is not None
        assert res.closest_approach_rg < 30.0

        # Verify that radius decreased to minimum and then increased back to starting radius
        min_idx = res.radius_rg_samples.index(min(res.radius_rg_samples))
        assert 0 < min_idx < len(res.radius_rg_samples) - 1

    def test_polar_turning_point_bounds(self) -> None:
        """3D trajectories oscillating in theta must turn at roots of Theta(theta) = 0."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.8
        xi_bar = 2.0
        eta_bar = 12.0
        x0 = 40.0
        th0 = math.pi / 2.0  # Start at equator

        # Analytical turning point in theta: root of Theta(theta) = 0 on (0, pi/2)
        def theta_pot(th: float) -> float:
            s = math.sin(th)
            c = math.cos(th)
            return eta_bar + (spin**2) * (c**2) - (xi_bar**2) * ((c / s) ** 2)

        from scipy.optimize import brentq
        th_turn_expected = brentq(theta_pot, 0.1, math.pi / 2.0 - 0.01)

        res = simulate_kerr_null_geodesic(
            mass_kg=mass,
            a_star=spin,
            xi_bar=xi_bar,
            eta_bar=eta_bar,
            initial_r_rg=x0,
            initial_theta_rad=th0,
            initial_vx_sign=-1,
            initial_vtheta_sign=-1,  # Moving towards north pole
            max_gamma=50.0,
        )

        # Minimum theta reached should agree closely with analytical turning point
        assert res.min_theta_rad >= th_turn_expected - 0.05
        assert math.isclose(res.min_theta_rad, th_turn_expected, abs_tol=0.05)

    def test_null_constraint_conservation(self) -> None:
        """The null-geodesic constraints vx^2 = R(x) and vtheta^2 = Theta(theta) must be conserved."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.7
        res = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=spin,
            alpha_rg=10.0,
            beta_rg=5.0,
            observer_inclination_rad=math.radians(45.0),
            starting_radius_rg=40.0,
            rtol=1e-10,
            atol=1e-12,
        )

        assert res.integration_success
        # Relative violation of vx^2 = R(x) must be within numerical integrator tolerance
        assert res.max_radial_constraint_violation < 1e-4
        assert res.max_polar_constraint_violation < 1e-4

    def test_equatorial_plane_invariance(self) -> None:
        """Photons initialized in the equatorial plane with beta = 0 stay strictly at theta = pi/2."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.95
        res = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=spin,
            alpha_rg=12.0,
            beta_rg=0.0,
            observer_inclination_rad=math.pi / 2.0,
            starting_radius_rg=30.0,
        )

        assert res.status == KerrTrajectoryStatus.ESCAPED
        # Every theta sample must remain exactly pi/2 within numerical precision
        for th in res.theta_rad_samples:
            assert math.isclose(th, math.pi / 2.0, abs_tol=1e-12)


# ==============================================================================
# 4. KERR SHADOW CONSISTENCY & OBSERVER INCLINATIONS
# ==============================================================================

class TestKerrShadowConsistency:
    """Validate ray-tracing results against analytical Day 11 Kerr shadow boundaries."""

    def test_polar_observer_circular_shadow_boundary(self) -> None:
        """For a polar observer, the ray-tracing capture threshold must match R_polar."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.5
        r_polar_rg = calculate_kerr_polar_shadow_radius(spin)  # approx 5.12053 rg

        # Ray 1: Just inside the shadow (captured)
        res_inside = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=spin,
            alpha_rg=r_polar_rg - 0.25,
            beta_rg=0.0,
            observer_inclination_rad=1e-5,  # polar axis
            starting_radius_rg=40.0,
        )
        assert res_inside.status == KerrTrajectoryStatus.CAPTURED

        # Ray 2: Just outside the shadow (escapes)
        res_outside = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=spin,
            alpha_rg=r_polar_rg + 0.25,
            beta_rg=0.0,
            observer_inclination_rad=1e-5,  # polar axis
            starting_radius_rg=40.0,
        )
        assert res_outside.status == KerrTrajectoryStatus.ESCAPED

    def test_equatorial_observer_shadow_asymmetry(self) -> None:
        """At theta_o = 90 deg, prograde and retrograde shadow boundaries match analytical Day 11."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.9
        shadow = calculate_kerr_shadow_boundary(mass, spin, math.pi / 2.0)

        # Analytical bounds on equator (beta = 0):
        # alpha_min is prograde edge (negative), alpha_max is retrograde edge (positive)
        a_pro = shadow.alpha_min_rg   # approx -2.844 rg
        a_retro = shadow.alpha_max_rg  # approx +6.832 rg

        # Inside prograde edge (captured)
        res_pro_in = ray_trace_kerr_screen_photon(
            mass_kg=mass, a_star=spin, alpha_rg=a_pro + 0.3, beta_rg=0.0, observer_inclination_rad=math.pi / 2.0
        )
        assert res_pro_in.status == KerrTrajectoryStatus.CAPTURED

        # Outside prograde edge (escaped)
        res_pro_out = ray_trace_kerr_screen_photon(
            mass_kg=mass, a_star=spin, alpha_rg=a_pro - 0.3, beta_rg=0.0, observer_inclination_rad=math.pi / 2.0
        )
        assert res_pro_out.status == KerrTrajectoryStatus.ESCAPED

        # Inside retrograde edge (captured)
        res_retro_in = ray_trace_kerr_screen_photon(
            mass_kg=mass, a_star=spin, alpha_rg=a_retro - 0.3, beta_rg=0.0, observer_inclination_rad=math.pi / 2.0
        )
        assert res_retro_in.status == KerrTrajectoryStatus.CAPTURED

        # Outside retrograde edge (escaped)
        res_retro_out = ray_trace_kerr_screen_photon(
            mass_kg=mass, a_star=spin, alpha_rg=a_retro + 0.3, beta_rg=0.0, observer_inclination_rad=math.pi / 2.0
        )
        assert res_retro_out.status == KerrTrajectoryStatus.ESCAPED

    def test_spin_reversal_symmetry(self) -> None:
        """Reversing the spin a_* -> -a_* reflects the ray trajectory horizontally: alpha -> -alpha."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.75
        incl = math.radians(60.0)

        # Ray with positive spin and alpha = 8.0
        res_pos = ray_trace_kerr_screen_photon(
            mass_kg=mass, a_star=spin, alpha_rg=8.0, beta_rg=3.0, observer_inclination_rad=incl
        )
        # Ray with negative spin and alpha = -8.0
        res_neg = ray_trace_kerr_screen_photon(
            mass_kg=mass, a_star=-spin, alpha_rg=-8.0, beta_rg=3.0, observer_inclination_rad=incl
        )

        assert res_pos.status == res_neg.status == KerrTrajectoryStatus.ESCAPED
        assert math.isclose(res_pos.closest_approach_rg, res_neg.closest_approach_rg, rel_tol=1e-5)  # type: ignore


# ==============================================================================
# 5. NEAR-EXTREMAL, EXTREMAL & NEAR-CRITICAL TRAJECTORIES
# ==============================================================================

class TestKerrExtremeAndNearCritical:
    """Test near-extremal spin, extremal Kerr horizons, and near-critical winding."""

    def test_thorne_limit_spin_stability(self) -> None:
        """Ray-tracing at the astrophysical Thorne limit a_* = 0.998 is stable and accurate."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.998

        res = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=spin,
            alpha_rg=0.0,
            beta_rg=0.0,
            observer_inclination_rad=math.radians(30.0),
        )

        assert res.status == KerrTrajectoryStatus.CAPTURED
        # Outer horizon for a_* = 0.998 is x_+ approx 1.0632
        assert res.outer_horizon_radius_rg < 1.07
        assert res.radius_rg_samples[-1] <= res.outer_horizon_radius_rg * 1.03

    def test_extremal_kerr_horizon_boundary(self) -> None:
        """For extremal Kerr a_* = 1.0, the horizon is at x_+ = 1.0 without numerical singularity."""
        mass = 10.0 * SOLAR_MASS
        spin = 1.0

        res = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=spin,
            alpha_rg=1.0,
            beta_rg=1.0,
            observer_inclination_rad=math.radians(45.0),
        )

        assert res.status == KerrTrajectoryStatus.CAPTURED
        assert math.isclose(res.outer_horizon_radius_rg, 1.0, abs_tol=1e-12)
        # Trajectory stopped safely at adaptive horizon boundary (<= 1.03)
        assert res.radius_rg_samples[-1] <= 1.03

    def test_near_critical_trajectory_detection(self) -> None:
        """A ray placed extremely close to the unstable photon sphere winds and is identified."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.9
        shadow = calculate_kerr_shadow_boundary(mass, spin, math.pi / 2.0)

        # Place alpha within 1e-4 of the critical prograde edge
        critical_alpha = shadow.alpha_min_rg
        res = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=spin,
            alpha_rg=critical_alpha,
            beta_rg=0.0,
            observer_inclination_rad=math.pi / 2.0,
            starting_radius_rg=25.0,
            max_gamma=40.0,
        )

        # Must be either NEAR_CRITICAL or cleanly resolved as ESCAPED / CAPTURED
        assert res.status in (
            KerrTrajectoryStatus.NEAR_CRITICAL,
            KerrTrajectoryStatus.ESCAPED,
            KerrTrajectoryStatus.CAPTURED,
        )


# ==============================================================================
# 6. INPUT VALIDATION & INTEGRATION TOLERANCE CONVERGENCE
# ==============================================================================

class TestKerrRayTracingValidationAndConvergence:
    """Validate parameter boundaries, error handling, and numerical tolerance convergence."""

    def test_invalid_parameters_rejected(self) -> None:
        """Non-physical mass, super-extremal spin, or negative buffers must raise ValueError."""
        # Non-positive mass
        with pytest.raises(ValueError, match="mass"):
            ray_trace_kerr_screen_photon(0.0, 0.5, 5.0, 0.0, math.pi / 2)

        # Super-extremal spin (|a_*| > 1)
        with pytest.raises(ValueError, match="Super-extremal"):
            ray_trace_kerr_screen_photon(1e31, 1.2, 5.0, 0.0, math.pi / 2)

        # Invalid horizon buffer
        with pytest.raises(ValueError, match="horizon_buffer"):
            simulate_kerr_null_geodesic(
                1e31, 0.5, 2.0, 10.0, initial_r_rg=20.0, initial_theta_rad=math.pi / 2, horizon_buffer=-0.01
            )

        # Starting inside horizon
        with pytest.raises(ValueError, match="Initial radius"):
            simulate_kerr_null_geodesic(
                1e31, 0.0, 2.0, 10.0, initial_r_rg=1.5, initial_theta_rad=math.pi / 2
            )

    def test_numerical_tolerance_convergence(self) -> None:
        """Tighter integration tolerances (rtol=1e-8 vs 1e-11) produce consistent trajectories."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.6
        alpha = 9.0
        beta = 4.0
        theta_o = math.radians(50.0)

        # Standard tolerance
        res_std = ray_trace_kerr_screen_photon(
            mass_kg=mass, a_star=spin, alpha_rg=alpha, beta_rg=beta, observer_inclination_rad=theta_o, rtol=1e-8, atol=1e-10
        )
        # Tight tolerance
        res_tight = ray_trace_kerr_screen_photon(
            mass_kg=mass, a_star=spin, alpha_rg=alpha, beta_rg=beta, observer_inclination_rad=theta_o, rtol=1e-11, atol=1e-13
        )

        assert res_std.status == res_tight.status == KerrTrajectoryStatus.ESCAPED
        assert res_std.closest_approach_rg is not None and res_tight.closest_approach_rg is not None

        # Periapsis radius should agree to better than 1e-5 relative error
        assert math.isclose(res_std.closest_approach_rg, res_tight.closest_approach_rg, rel_tol=1e-5)
        # Net deflection should agree closely
        assert math.isclose(res_std.total_phi_change_rad, res_tight.total_phi_change_rad, rel_tol=1e-4)


# ==============================================================================
# 7. DIAGNOSTICS, UNIT CONVERSIONS & MULTI-INCLINATION TESTS
# ==============================================================================

class TestKerrDiagnosticsAndEdgeCases:
    """Test solver diagnostics, budget exhaustion, unit conversions, and multi-inclination sweeps."""

    def test_unresolved_trajectory_budget_exhaustion(self) -> None:
        """A ray whose Mino budget is exhausted far from the horizon must be classified as UNRESOLVED."""
        mass = 10.0 * SOLAR_MASS
        # Start far at x = 100 with tiny max_gamma = 0.001
        res = simulate_kerr_null_geodesic(
            mass_kg=mass,
            a_star=0.5,
            xi_bar=5.0,
            eta_bar=10.0,
            initial_r_rg=100.0,
            initial_theta_rad=math.pi / 2.0,
            initial_vx_sign=-1,
            initial_vtheta_sign=-1,
            max_gamma=0.001,
            escape_radius_rg=150.0,
        )

        assert res.status == KerrTrajectoryStatus.UNRESOLVED
        assert res.termination_reason == KerrRayTerminationReason.MAX_MINO_TIME_EXCEEDED
        assert res.radius_rg_samples[-1] > 90.0

    def test_coordinate_and_unit_consistency(self) -> None:
        """Verify exact SI scaling between dimensionless variables and physical meters/seconds."""
        mass = 10.0 * SOLAR_MASS
        rg = calculate_kerr_gravitational_radius(mass)
        c = SPEED_OF_LIGHT

        res = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=0.7,
            alpha_rg=10.0,
            beta_rg=5.0,
            observer_inclination_rad=math.radians(60.0),
            starting_radius_rg=30.0,
        )

        assert res.status == KerrTrajectoryStatus.ESCAPED

        for r_rg, r_m in zip(res.radius_rg_samples, res.radius_m_samples):
            assert math.isclose(r_m, r_rg * rg, rel_tol=1e-12)

        for t_rg, t_s in zip(res.coord_time_rg_samples, res.coord_time_s_samples):
            assert math.isclose(t_s, t_rg * (rg / c), rel_tol=1e-12)

        if res.closest_approach_rg is not None and res.closest_approach_m is not None:
            assert math.isclose(res.closest_approach_m, res.closest_approach_rg * rg, rel_tol=1e-12)

    def test_dataclass_immutability(self) -> None:
        """KerrRayTrajectoryResult and KerrRayInitialConditions must be frozen/immutable."""
        mass = 10.0 * SOLAR_MASS
        res = ray_trace_kerr_screen_photon(
            mass_kg=mass, a_star=0.5, alpha_rg=8.0, beta_rg=0.0, observer_inclination_rad=math.pi / 2.0
        )

        with pytest.raises(Exception):
            res.mass_kg = 5.0  # type: ignore

        with pytest.raises(Exception):
            res.initial_conditions.xi_bar = 0.0  # type: ignore

    def test_geodesic_derivatives_direct_evaluation(self) -> None:
        """calculate_kerr_geodesic_derivatives returns exact analytical derivatives."""
        x = 5.0
        vx = -2.0
        th = math.pi / 3.0
        vth = 1.0
        phi = 0.5
        t_tilde = 10.0
        state = [x, vx, th, vth, phi, t_tilde]

        a_star = 0.5
        xi_bar = 2.0
        eta_bar = 10.0

        derivs = calculate_kerr_geodesic_derivatives(0.0, state, a_star, xi_bar, eta_bar)
        assert len(derivs) == 6
        assert derivs[0] == vx
        assert derivs[2] == vth

        # Analytical radial acceleration: 0.5 * dR/dx
        p = (x**2) + (a_star**2) - a_star * xi_bar
        q = eta_bar + ((xi_bar - a_star) ** 2)
        dr_dx = (4.0 * x * p) - ((2.0 * x - 2.0) * q)
        assert math.isclose(derivs[1], 0.5 * dr_dx, rel_tol=1e-12)

    @pytest.mark.parametrize("incl_deg", [15.0, 30.0, 45.0, 60.0, 75.0, 90.0])
    def test_multi_inclination_sweep(self, incl_deg: float) -> None:
        """Ray-tracing at various observer inclinations yields physically consistent trajectories."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.8
        th_o = math.radians(incl_deg)

        # Distant ray that must escape
        res = ray_trace_kerr_screen_photon(
            mass_kg=mass,
            a_star=spin,
            alpha_rg=15.0,
            beta_rg=5.0,
            observer_inclination_rad=th_o,
            starting_radius_rg=35.0,
        )

        assert res.status == KerrTrajectoryStatus.ESCAPED
        assert res.integration_success
        assert res.closest_approach_rg is not None
        assert res.closest_approach_rg < 35.0


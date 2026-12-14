"""Scientific validation tests for the Schwarzschild metric tensor and spacetime geometry (Day 4)."""

from __future__ import annotations

import math
from dataclasses import FrozenInstanceError
import pytest

from backend.physics_engine.constants import C, SOLAR_MASS, SPEED_OF_LIGHT
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius
from backend.physics_engine.schwarzschild_metric import (
    SchwarzschildMetricComponents,
    calculate_schwarzschild_metric_components,
    calculate_schwarzschild_metric_tensor,
    calculate_spacetime_interval,
)
from backend.physics_engine.time_dilation import gravitational_time_dilation_factor
from backend.physics_engine.units import validate_differential, validate_theta


class TestMetricComponents:
    """Validate calculation, signs, and values of the four diagonal metric components."""

    def test_all_four_metric_components_values(self) -> None:
        """Verify g_tt, g_rr, g_theta_theta, g_phi_phi against exact analytical equations."""
        mass = SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        r = 2.0 * rs
        theta = math.pi / 3.0  # 60 degrees

        comps = calculate_schwarzschild_metric_components(mass, r, theta)
        assert isinstance(comps, SchwarzschildMetricComponents)

        # Analytical expectations:
        # 1 - rs/r = 1 - 0.5 = 0.5
        expected_g_tt = -0.5 * (SPEED_OF_LIGHT**2)
        expected_g_rr = 1.0 / 0.5  # 2.0
        expected_g_th_th = r**2
        expected_g_ph_ph = (r**2) * (math.sin(theta) ** 2)

        assert comps.g_tt == pytest.approx(expected_g_tt, rel=1e-12)
        assert comps.g_rr == pytest.approx(expected_g_rr, rel=1e-12)
        assert comps.g_theta_theta == pytest.approx(expected_g_th_th, rel=1e-12)
        assert comps.g_phi_phi == pytest.approx(expected_g_ph_ph, rel=1e-12)

    def test_g_tt_strictly_negative_outside_horizon(self) -> None:
        """g_tt must be strictly negative for all r > r_s (timelike Killing vector)."""
        mass = 5.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)

        for mult in [1.001, 1.1, 2.0, 5.0, 10.0, 100.0]:
            comps = calculate_schwarzschild_metric_components(mass, mult * rs, math.pi / 2.0)
            assert comps.g_tt < 0.0

    def test_g_rr_strictly_positive_outside_horizon(self) -> None:
        """g_rr must be strictly positive for all r > r_s."""
        mass = 5.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)

        for mult in [1.001, 1.1, 2.0, 5.0, 10.0, 100.0]:
            comps = calculate_schwarzschild_metric_components(mass, mult * rs, math.pi / 2.0)
            assert comps.g_rr > 0.0

    def test_metric_at_different_radial_distances(self) -> None:
        """As r -> infinity, g_tt -> -c^2 and g_rr -> 1.0 (asymptotic Minkowski flatness)."""
        mass = SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)

        comps_near = calculate_schwarzschild_metric_components(mass, 2.0 * rs, math.pi / 4.0)
        assert comps_near.g_rr == pytest.approx(2.0, rel=1e-12)

        comps_far = calculate_schwarzschild_metric_components(mass, 1e8 * rs, math.pi / 4.0)
        assert comps_far.g_tt == pytest.approx(-(SPEED_OF_LIGHT**2), rel=1e-7)
        assert comps_far.g_rr == pytest.approx(1.0, rel=1e-7)

    def test_angular_components_at_equator(self) -> None:
        """At the equatorial plane (theta = pi/2), sin(theta) = 1, so g_phi_phi == g_theta_theta == r^2."""
        mass = 2.0 * SOLAR_MASS
        r = 50_000.0  # 50 km
        comps = calculate_schwarzschild_metric_components(mass, r, math.pi / 2.0)

        assert comps.g_theta_theta == pytest.approx(r**2, rel=1e-12)
        assert comps.g_phi_phi == pytest.approx(comps.g_theta_theta, rel=1e-15)

    def test_angular_components_at_poles(self) -> None:
        """At theta = 0 and theta = pi, sin(theta) = 0, so g_phi_phi must vanish."""
        mass = 3.0 * SOLAR_MASS
        r = 60_000.0

        comps_north = calculate_schwarzschild_metric_components(mass, r, 0.0)
        assert comps_north.g_phi_phi == 0.0

        comps_south = calculate_schwarzschild_metric_components(mass, r, math.pi)
        assert comps_south.g_phi_phi == pytest.approx(0.0, abs=1e-12)


class TestMetricTensor:
    """Validate complete 4x4 metric tensor matrix properties."""

    def test_tensor_shape_and_types(self) -> None:
        """Metric tensor must be an immutable 4x4 matrix (nested tuple of 4 tuples of length 4)."""
        tensor = calculate_schwarzschild_metric_tensor(SOLAR_MASS, 20_000.0, math.pi / 3.0)
        assert isinstance(tensor, tuple)
        assert len(tensor) == 4
        for row in tensor:
            assert isinstance(row, tuple)
            assert len(row) == 4
            for val in row:
                assert isinstance(val, float)

    def test_all_off_diagonal_components_are_zero(self) -> None:
        """By spherical symmetry and staticity, all g_mu_nu for mu != nu must be exactly 0.0."""
        tensor = calculate_schwarzschild_metric_tensor(SOLAR_MASS, 15_000.0, math.pi / 4.0)
        for i in range(4):
            for j in range(4):
                if i != j:
                    assert tensor[i][j] == 0.0

    def test_tensor_consistency_with_components_dataclass(self) -> None:
        """Diagonal tensor entries must exactly match SchwarzschildMetricComponents."""
        mass = 7.5 * SOLAR_MASS
        r = 45_000.0
        theta = 1.2

        comps = calculate_schwarzschild_metric_components(mass, r, theta)
        tensor = calculate_schwarzschild_metric_tensor(mass, r, theta)

        assert tensor[0][0] == comps.g_tt
        assert tensor[1][1] == comps.g_rr
        assert tensor[2][2] == comps.g_theta_theta
        assert tensor[3][3] == comps.g_phi_phi


class TestSpacetimeInterval:
    """Validate invariant spacetime interval ds^2 evaluations and causal classifications."""

    def test_timelike_interval(self) -> None:
        """Pure temporal displacement (dt > 0, dr=dtheta=dphi=0) yields ds^2 < 0 (timelike)."""
        mass = SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        r = 2.0 * rs
        dt = 1.0  # 1 second

        ds2 = calculate_spacetime_interval(
            mass_kg=mass,
            radius_m=r,
            theta_rad=math.pi / 2.0,
            dt_s=dt,
            dr_m=0.0,
            dtheta_rad=0.0,
            dphi_rad=0.0,
        )

        assert ds2 < 0.0
        # ds^2 = g_tt * dt^2 = -0.5 * c^2 * (1.0)^2
        expected_ds2 = -0.5 * (SPEED_OF_LIGHT**2)
        assert ds2 == pytest.approx(expected_ds2, rel=1e-12)

    def test_spacelike_interval(self) -> None:
        """Pure spatial displacement (dt = 0, dr > 0) yields ds^2 > 0 (spacelike)."""
        mass = SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        r = 3.0 * rs
        dr = 100.0  # 100 meters

        ds2 = calculate_spacetime_interval(
            mass_kg=mass,
            radius_m=r,
            theta_rad=math.pi / 2.0,
            dt_s=0.0,
            dr_m=dr,
            dtheta_rad=0.0,
            dphi_rad=0.0,
        )

        assert ds2 > 0.0
        # g_rr = 1 / (1 - 1/3) = 1.5
        expected_ds2 = 1.5 * (dr**2)
        assert ds2 == pytest.approx(expected_ds2, rel=1e-12)

    def test_null_interval_radial_photon(self) -> None:
        """A radially outward photon satisfies dr = c * (1 - rs/r) * dt, giving ds^2 = 0.0 (null)."""
        mass = SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        r = 4.0 * rs
        theta = math.pi / 2.0
        dt = 1e-3  # 1 millisecond

        # For a radial null path:
        # ds^2 = -(1 - rs/r)*c^2*dt^2 + (1 - rs/r)^(-1)*dr^2 = 0
        # dr^2 = c^2 * (1 - rs/r)^2 * dt^2
        # dr = c * (1 - rs/r) * dt
        dr_null = SPEED_OF_LIGHT * (1.0 - (rs / r)) * dt

        ds2 = calculate_spacetime_interval(
            mass_kg=mass,
            radius_m=r,
            theta_rad=theta,
            dt_s=dt,
            dr_m=dr_null,
            dtheta_rad=0.0,
            dphi_rad=0.0,
        )

        # ds^2 should be zero within machine epsilon relative to the scale of (c * dt)^2 (~ 1e11 m^2)
        scale = (SPEED_OF_LIGHT * dt) ** 2
        assert abs(ds2) / scale == pytest.approx(0.0, abs=1e-14)
        assert ds2 == pytest.approx(0.0, abs=1e-3)


class TestCrossValidationWithDay3TimeDilation:
    """CRITICAL CROSS-VALIDATION:

    For a stationary observer (dr = dtheta = dphi = 0), the metric reduces to:
        ds^2 = g_tt * dt^2 = -c^2 * dtau^2
    This implies:
        dtau / dt = sqrt(-g_tt / c^2) = sqrt(1 - rs / r)
    We cross-validate this against Day 3's gravitational_time_dilation_factor.
    """

    @pytest.mark.parametrize("radius_mult", [1.01, 1.1, 1.5, 2.0, 5.0, 10.0, 100.0])
    def test_metric_reproduces_day3_time_dilation_factor(self, radius_mult: float) -> None:
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        r = radius_mult * rs

        # Day 4 metric component calculation
        comps = calculate_schwarzschild_metric_components(mass, r, theta_rad=math.pi / 2.0)
        metric_derived_factor = math.sqrt(-comps.g_tt / (SPEED_OF_LIGHT**2))

        # Day 3 time dilation calculation
        day3_factor = gravitational_time_dilation_factor(mass, r)

        assert metric_derived_factor == pytest.approx(day3_factor, rel=1e-15)


class TestInputValidationAndBoundaries:
    """Validate rejection of invalid masses, radii, angles, and non-finite quantities."""

    def test_observer_at_or_inside_horizon_rejected(self) -> None:
        mass = SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)

        # Exactly at horizon
        with pytest.raises(ValueError, match="at or within the Schwarzschild event horizon"):
            calculate_schwarzschild_metric_components(mass, rs, math.pi / 2.0)
        with pytest.raises(ValueError, match="at or within the Schwarzschild event horizon"):
            calculate_schwarzschild_metric_tensor(mass, rs, math.pi / 2.0)

        # Inside horizon
        with pytest.raises(ValueError, match="at or within the Schwarzschild event horizon"):
            calculate_schwarzschild_metric_components(mass, 0.9 * rs, math.pi / 2.0)

    @pytest.mark.parametrize("invalid_mass", [0.0, -1.0, float("nan"), float("inf"), float("-inf")])
    def test_invalid_mass_rejected(self, invalid_mass: float) -> None:
        with pytest.raises(ValueError):
            calculate_schwarzschild_metric_components(invalid_mass, 1e7, math.pi / 2.0)

    @pytest.mark.parametrize("invalid_theta", [-0.01, -1.0, math.pi + 0.01, 4.0, float("nan"), float("inf")])
    def test_invalid_theta_rejected(self, invalid_theta: float) -> None:
        with pytest.raises(ValueError):
            calculate_schwarzschild_metric_components(SOLAR_MASS, 1e7, invalid_theta)

    @pytest.mark.parametrize("invalid_diff", [float("nan"), float("inf"), float("-inf")])
    def test_invalid_differentials_rejected(self, invalid_diff: float) -> None:
        with pytest.raises(ValueError):
            calculate_spacetime_interval(SOLAR_MASS, 1e7, 1.0, invalid_diff, 0.0, 0.0, 0.0)
        with pytest.raises(ValueError):
            calculate_spacetime_interval(SOLAR_MASS, 1e7, 1.0, 0.0, invalid_diff, 0.0, 0.0)

    def test_units_validation_helpers_direct(self) -> None:
        assert validate_theta(0.0) == 0.0
        assert validate_theta(math.pi) == math.pi
        assert validate_differential(-5.5, "dr") == -5.5

        with pytest.raises(TypeError):
            validate_theta("pi")  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            validate_differential("dt", "dt")  # type: ignore[arg-type]

    def test_dataclass_immutability(self) -> None:
        comps = calculate_schwarzschild_metric_components(SOLAR_MASS, 1e7, math.pi / 2.0)
        with pytest.raises(FrozenInstanceError):
            comps.g_tt = 1.0  # type: ignore[misc]

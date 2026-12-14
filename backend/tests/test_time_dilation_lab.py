"""Unit and scientific validation tests for the Time Dilation Laboratory (Day 3)."""

from __future__ import annotations

import math
from dataclasses import FrozenInstanceError
import pytest

from backend.physics_engine.constants import SOLAR_MASS
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius
from backend.physics_engine.time_dilation import (
    ClockRateComparison,
    compare_clock_rates,
    coordinate_time_interval,
    gravitational_time_dilation_factor,
    proper_time_interval,
)
from backend.physics_engine.time_dilation_lab import (
    TimeDilationExperiment,
    run_proper_time_experiment,
    run_time_dilation_experiment,
)


class TestTimeDilationValues:
    """Scientific validation of Schwarzschild time dilation factors at standard benchmark radii."""

    def test_factor_at_ten_schwarzschild_radii(self) -> None:
        """At r = 10 * r_s, factor = sqrt(1 - 1/10) = sqrt(0.9) ~ 0.948683."""
        exp = run_time_dilation_experiment(SOLAR_MASS, radius_multiple=10.0)
        expected = math.sqrt(1.0 - 0.1)  # sqrt(0.9) ~ 0.948683298
        assert exp.dilation_factor == pytest.approx(expected, rel=1e-12)
        assert exp.dilation_factor == pytest.approx(0.948683, rel=1e-5)

    def test_factor_at_two_schwarzschild_radii(self) -> None:
        """At r = 2 * r_s, factor = sqrt(1 - 1/2) = sqrt(0.5) = 1/sqrt(2) ~ 0.707107."""
        exp = run_time_dilation_experiment(SOLAR_MASS, radius_multiple=2.0)
        expected = math.sqrt(0.5)  # ~ 0.707106781
        assert exp.dilation_factor == pytest.approx(expected, rel=1e-12)
        assert exp.dilation_factor == pytest.approx(0.707107, rel=1e-5)

    def test_factor_at_one_point_one_schwarzschild_radii(self) -> None:
        """At r = 1.1 * r_s, factor = sqrt(1 - 1/1.1) = sqrt(0.1/1.1) ~ 0.301511."""
        exp = run_time_dilation_experiment(SOLAR_MASS, radius_multiple=1.1)
        expected = math.sqrt(1.0 - (1.0 / 1.1))  # sqrt(1/11) ~ 0.301511344
        assert exp.dilation_factor == pytest.approx(expected, rel=1e-12)
        assert exp.dilation_factor == pytest.approx(0.301511, rel=1e-5)

    def test_factor_approaches_one_far_away(self) -> None:
        """Far from the black hole (r >> r_s), the factor asymptotically approaches 1.0."""
        exp_large = run_time_dilation_experiment(SOLAR_MASS, radius_multiple=1e8)
        assert exp_large.dilation_factor < 1.0
        assert exp_large.dilation_factor == pytest.approx(1.0, rel=1e-8)


class TestExplicitInputInterpretations:
    """Validate explicit, non-ambiguous input handling for both forward and reverse experiments."""

    def test_forward_experiment_coordinate_time_input(self) -> None:
        """run_time_dilation_experiment: input is coordinate time dt at infinity.
        
        Proper time dtau experienced by the static observer must be strictly smaller:
            dtau = dt * factor < dt
        """
        coord_time = 3600.0  # 1 hour at infinity
        exp = run_time_dilation_experiment(
            SOLAR_MASS, radius_multiple=2.0, coordinate_time_s=coord_time
        )
        assert exp.coordinate_time_s == coord_time
        assert exp.proper_time_s < coord_time
        assert exp.proper_time_s == pytest.approx(coord_time * math.sqrt(0.5), rel=1e-12)

    def test_forward_experiment_backward_compatibility_alias(self) -> None:
        """run_time_dilation_experiment preserves keyword alias time_interval_s."""
        exp = run_time_dilation_experiment(
            SOLAR_MASS, radius_multiple=2.0, time_interval_s=3600.0
        )
        assert exp.coordinate_time_s == 3600.0
        assert exp.proper_time_s == pytest.approx(3600.0 * math.sqrt(0.5), rel=1e-12)

    def test_reverse_experiment_proper_time_input(self) -> None:
        """run_proper_time_experiment: input is proper time dtau on local wristwatch.
        
        Coordinate time dt elapsed at infinity must be strictly larger:
            dt = dtau / factor > dtau
        """
        proper_time = 3600.0  # 1 hour on astronaut's watch
        exp = run_proper_time_experiment(
            SOLAR_MASS, radius_multiple=2.0, proper_time_s=proper_time
        )
        assert exp.proper_time_s == proper_time
        assert exp.coordinate_time_s > proper_time
        assert exp.coordinate_time_s == pytest.approx(proper_time / math.sqrt(0.5), rel=1e-12)
        assert exp.coordinate_time_s == pytest.approx(3600.0 * math.sqrt(2.0), rel=1e-12)

    def test_two_experiments_exact_reversibility(self) -> None:
        """Passing output proper time from forward experiment into reverse experiment recovers initial coordinate time."""
        mass = 15.0 * SOLAR_MASS
        mult = 3.0
        initial_dt = 5000.0

        # Step 1: Forward experiment with coordinate time input
        fwd = run_time_dilation_experiment(mass, radius_multiple=mult, coordinate_time_s=initial_dt)
        computed_dtau = fwd.proper_time_s

        # Step 2: Reverse experiment with calculated proper time input
        rev = run_proper_time_experiment(mass, radius_multiple=mult, proper_time_s=computed_dtau)
        recovered_dt = rev.coordinate_time_s

        assert recovered_dt == pytest.approx(initial_dt, rel=1e-14)
        assert rev.dilation_factor == pytest.approx(fwd.dilation_factor, rel=1e-15)

    def test_coordinate_time_reversibility(self) -> None:
        """coordinate_time_interval exactly inverts proper_time_interval."""
        mass = 12.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        r = 3.5 * rs
        initial_dt = 7200.0  # 2 hours

        # Forward: dt -> dtau
        dtau = proper_time_interval(initial_dt, mass, r)
        # Reverse: dtau -> dt
        recovered_dt = coordinate_time_interval(dtau, mass, r)

        assert recovered_dt == pytest.approx(initial_dt, rel=1e-14)

    def test_mass_scaling_invariance_at_fixed_multiple(self) -> None:
        """Doubling mass while keeping the same r/r_s multiple yields identical time dilation factor."""
        mass_1 = 5.0 * SOLAR_MASS
        mass_2 = 10.0 * SOLAR_MASS  # Doubled mass

        exp_1 = run_time_dilation_experiment(mass_1, radius_multiple=2.5)
        exp_2 = run_time_dilation_experiment(mass_2, radius_multiple=2.5)

        # Factor depends purely on r/r_s = alpha: sqrt(1 - 1/alpha)
        assert exp_1.dilation_factor == pytest.approx(exp_2.dilation_factor, rel=1e-15)
        assert exp_2.schwarzschild_radius_m == pytest.approx(2.0 * exp_1.schwarzschild_radius_m, rel=1e-15)
        assert exp_2.observer_radius_m == pytest.approx(2.0 * exp_1.observer_radius_m, rel=1e-15)


class TestClockComparison:
    """Validate compare_clock_rates and ClockRateComparison."""

    def test_compare_clock_rates(self) -> None:
        mass = 10.0 * SOLAR_MASS
        rs = calculate_schwarzschild_radius(mass)
        r1 = 2.0 * rs
        r2 = 10.0 * rs

        comp = compare_clock_rates(mass, r1, r2)
        assert isinstance(comp, ClockRateComparison)

        f1, f2 = comp  # Unpackable as tuple
        assert f1 == pytest.approx(math.sqrt(0.5), rel=1e-12)
        assert f2 == pytest.approx(math.sqrt(0.9), rel=1e-12)

        # Observer 1 is closer to the horizon, so clock 1 ticks slower than clock 2:
        assert comp.relative_clock_rate == pytest.approx(f1 / f2, rel=1e-15)
        assert comp.relative_clock_rate < 1.0


class TestBoundaryConditionsAndValidation:
    """Validate that unphysical inputs and horizon boundaries are strictly rejected."""

    def test_observer_at_event_horizon_rejected(self) -> None:
        """An observer at radius_multiple = 1.0 (r = r_s) must be rejected."""
        with pytest.raises(ValueError, match="strictly greater than 1.0"):
            run_time_dilation_experiment(SOLAR_MASS, radius_multiple=1.0)
        with pytest.raises(ValueError, match="strictly greater than 1.0"):
            run_proper_time_experiment(SOLAR_MASS, radius_multiple=1.0)

    def test_observer_inside_horizon_rejected(self) -> None:
        """An observer at radius_multiple < 1.0 (r < r_s) must be rejected."""
        with pytest.raises(ValueError, match="strictly greater than 1.0"):
            run_time_dilation_experiment(SOLAR_MASS, radius_multiple=0.8)
        with pytest.raises(ValueError, match="strictly greater than 1.0"):
            run_proper_time_experiment(SOLAR_MASS, radius_multiple=0.8)

    @pytest.mark.parametrize("invalid_mass", [0.0, -10.0, float("nan"), float("inf"), float("-inf")])
    def test_invalid_mass_rejected(self, invalid_mass: float) -> None:
        with pytest.raises(ValueError):
            run_time_dilation_experiment(invalid_mass, radius_multiple=2.0)
        with pytest.raises(ValueError):
            run_proper_time_experiment(invalid_mass, radius_multiple=2.0)

    @pytest.mark.parametrize("invalid_mult", [float("nan"), float("inf"), float("-inf")])
    def test_invalid_radius_multiple_rejected(self, invalid_mult: float) -> None:
        with pytest.raises(ValueError):
            run_time_dilation_experiment(SOLAR_MASS, radius_multiple=invalid_mult)
        with pytest.raises(ValueError):
            run_proper_time_experiment(SOLAR_MASS, radius_multiple=invalid_mult)

    @pytest.mark.parametrize("invalid_time", [-1.0, -100.0, float("nan"), float("inf"), float("-inf")])
    def test_invalid_time_interval_rejected(self, invalid_time: float) -> None:
        with pytest.raises(ValueError):
            run_time_dilation_experiment(SOLAR_MASS, radius_multiple=2.0, coordinate_time_s=invalid_time)
        with pytest.raises(ValueError):
            run_proper_time_experiment(SOLAR_MASS, radius_multiple=2.0, proper_time_s=invalid_time)
        with pytest.raises(ValueError):
            coordinate_time_interval(invalid_time, SOLAR_MASS, 3.0 * calculate_schwarzschild_radius(SOLAR_MASS))

    def test_type_error_rejection(self) -> None:
        with pytest.raises(TypeError):
            run_time_dilation_experiment("solar", 2.0)  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            run_time_dilation_experiment(SOLAR_MASS, "two")  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            run_time_dilation_experiment(SOLAR_MASS, 2.0, coordinate_time_s="hour")  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            run_proper_time_experiment(SOLAR_MASS, 2.0, proper_time_s="hour")  # type: ignore[arg-type]

    def test_dataclass_immutability(self) -> None:
        """Ensure TimeDilationExperiment dataclass is strictly frozen (immutable)."""
        exp = run_time_dilation_experiment(SOLAR_MASS, radius_multiple=2.0)
        with pytest.raises(FrozenInstanceError):
            exp.dilation_factor = 0.99  # type: ignore[misc]
        with pytest.raises(FrozenInstanceError):
            exp.black_hole_mass_kg = 5e30  # type: ignore[misc]

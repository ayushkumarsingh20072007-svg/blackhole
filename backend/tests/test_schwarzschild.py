"""Unit tests for Schwarzschild black hole calculations and time dilation."""

from __future__ import annotations

import math
import pytest

from backend.physics_engine.constants import EARTH_MASS, SOLAR_MASS
from backend.physics_engine.schwarzschild import (
    PHOTON_SPHERE_TO_SCHWARZSCHILD_RATIO,
    photon_sphere_radius,
    photon_sphere_to_schwarzschild_ratio,
    schwarzschild_radius,
)
from backend.physics_engine.time_dilation import (
    gravitational_time_dilation_factor,
    proper_time_interval,
)
from backend.physics_engine.units import validate_mass, validate_radius, validate_stationary_radius


class TestSchwarzschildRadii:
    """Test analytical Schwarzschild and photon sphere radius formulas."""

    def test_schwarzschild_radius_solar_mass(self) -> None:
        """Verify r_s for 1 solar mass: ~2953.34 meters (~2.95 km)."""
        rs = schwarzschild_radius(SOLAR_MASS)
        # Expected: 2 * 6.67430e-11 * 1.98847e30 / (299792458)^2 = 2953.339382...
        expected = (2.0 * 6.67430e-11 * 1.98847e30) / (299_792_458.0**2)
        assert rs == pytest.approx(expected, rel=1e-12)
        assert rs == pytest.approx(2953.34, rel=1e-4)

    def test_schwarzschild_radius_earth_mass(self) -> None:
        """Verify r_s for Earth mass: ~8.87 millimeters (8.87e-3 m)."""
        rs = schwarzschild_radius(EARTH_MASS)
        # Expected: 2 * 6.67430e-11 * 5.9722e24 / (299792458)^2 = 0.0088701...
        expected = (2.0 * 6.67430e-11 * 5.9722e24) / (299_792_458.0**2)
        assert rs == pytest.approx(expected, rel=1e-12)
        assert rs == pytest.approx(8.87e-3, rel=1e-3)

    def test_mass_scaling_linearity(self) -> None:
        """Verify that doubling mass exactly doubles the Schwarzschild radius: r_s(2M) = 2 * r_s(M)."""
        mass = 3.5 * SOLAR_MASS
        rs_single = schwarzschild_radius(mass)
        rs_double = schwarzschild_radius(2.0 * mass)
        assert rs_double == pytest.approx(2.0 * rs_single, rel=1e-15)

    def test_photon_sphere_ratio(self) -> None:
        """Verify the photon sphere is exactly 1.5 times the Schwarzschild radius: r_ph = 1.5 * r_s."""
        mass = 10.0 * SOLAR_MASS
        rs = schwarzschild_radius(mass)
        r_ph = photon_sphere_radius(mass)

        assert r_ph == pytest.approx(1.5 * rs, rel=1e-15)
        assert (r_ph / rs) == pytest.approx(1.5, rel=1e-15)
        assert photon_sphere_to_schwarzschild_ratio() == 1.5
        assert PHOTON_SPHERE_TO_SCHWARZSCHILD_RATIO == 1.5


class TestGravitationalTimeDilation:
    """Test gravitational time dilation factor and proper time measurements."""

    def test_time_dilation_approaches_one_at_large_distance(self) -> None:
        """As r -> infinity, the time dilation factor must approach 1 (flat Minkowski spacetime)."""
        mass = SOLAR_MASS
        rs = schwarzschild_radius(mass)

        factor_10_rs = gravitational_time_dilation_factor(mass, 10.0 * rs)
        factor_100_rs = gravitational_time_dilation_factor(mass, 100.0 * rs)
        factor_10000_rs = gravitational_time_dilation_factor(mass, 10_000.0 * rs)
        factor_infinity_limit = gravitational_time_dilation_factor(mass, 1e12 * rs)

        assert 0.0 < factor_10_rs < factor_100_rs < factor_10000_rs < factor_infinity_limit
        assert factor_infinity_limit == pytest.approx(1.0, rel=1e-10)

    def test_time_dilation_at_photon_sphere(self) -> None:
        """At r = r_ph = 1.5 * r_s, factor = sqrt(1 - 1/1.5) = sqrt(1/3) ~ 0.57735."""
        mass = SOLAR_MASS
        r_ph = photon_sphere_radius(mass)
        factor = gravitational_time_dilation_factor(mass, r_ph)
        expected = math.sqrt(1.0 - (1.0 / 1.5))  # sqrt(1/3)
        assert factor == pytest.approx(expected, rel=1e-12)

    def test_proper_time_interval_scaling(self) -> None:
        """Proper time dtau must equal dt * factor and scale linearly with dt."""
        mass = 5.0 * SOLAR_MASS
        radius = 4.0 * schwarzschild_radius(mass)
        factor = gravitational_time_dilation_factor(mass, radius)

        dt = 3600.0  # 1 hour
        dtau = proper_time_interval(dt, mass, radius)
        assert dtau == pytest.approx(dt * factor, rel=1e-15)
        assert dtau < dt  # Time runs slower in a stronger gravitational field


class TestInputValidationAndPhysicalBoundaries:
    """Validate that invalid, unphysical, or out-of-domain inputs are strictly rejected."""

    @pytest.mark.parametrize("invalid_mass", [0.0, -1.0, -1e30, float("nan"), float("inf"), float("-inf")])
    def test_invalid_mass_rejected_by_schwarzschild(self, invalid_mass: float) -> None:
        with pytest.raises(ValueError):
            schwarzschild_radius(invalid_mass)

    @pytest.mark.parametrize("invalid_mass", [0.0, -1.0, float("nan"), float("inf")])
    def test_invalid_mass_rejected_by_photon_sphere(self, invalid_mass: float) -> None:
        with pytest.raises(ValueError):
            photon_sphere_radius(invalid_mass)

    @pytest.mark.parametrize("invalid_mass", [0.0, -100.0, float("nan"), float("inf")])
    def test_invalid_mass_rejected_by_time_dilation(self, invalid_mass: float) -> None:
        with pytest.raises(ValueError):
            gravitational_time_dilation_factor(invalid_mass, 1e10)

    @pytest.mark.parametrize("invalid_radius", [0.0, -500.0, float("nan"), float("inf")])
    def test_invalid_radius_rejected_by_time_dilation(self, invalid_radius: float) -> None:
        with pytest.raises(ValueError):
            gravitational_time_dilation_factor(SOLAR_MASS, invalid_radius)

    def test_radius_at_event_horizon_rejected(self) -> None:
        """A stationary observer cannot exist at r = r_s (Killing vector is null)."""
        mass = SOLAR_MASS
        rs = schwarzschild_radius(mass)
        with pytest.raises(ValueError, match="at or within the Schwarzschild event horizon"):
            gravitational_time_dilation_factor(mass, rs)

    def test_radius_inside_event_horizon_rejected(self) -> None:
        """A stationary observer cannot exist at r < r_s (Killing vector is spacelike)."""
        mass = SOLAR_MASS
        rs = schwarzschild_radius(mass)
        with pytest.raises(ValueError, match="at or within the Schwarzschild event horizon"):
            gravitational_time_dilation_factor(mass, 0.5 * rs)

    def test_units_validation_helpers(self) -> None:
        """Directly verify units.py validation helpers."""
        assert validate_mass(100.0) == 100.0
        assert validate_radius(5000.0) == 5000.0
        assert validate_stationary_radius(4000.0, 3000.0) == 4000.0

        with pytest.raises(TypeError):
            validate_mass("not a number")  # type: ignore[arg-type]

        with pytest.raises(ValueError, match="cannot be NaN"):
            validate_mass(float("nan"))

        with pytest.raises(ValueError, match="cannot be infinite"):
            validate_radius(float("inf"))

        with pytest.raises(ValueError, match="strictly positive"):
            validate_radius(0.0)

        with pytest.raises(ValueError, match="at or within the Schwarzschild event horizon"):
            validate_stationary_radius(2000.0, 3000.0)


"""Unit tests for the Schwarzschild black hole property calculator (Day 2)."""

from __future__ import annotations

import math
import pytest

from backend.physics_engine.black_hole_calculator import (
    REFERENCE_EXAMPLES,
    BlackHoleCalculator,
    BlackHoleProperties,
    MassUnit,
    get_reference_examples,
)
from backend.physics_engine.constants import EARTH_MASS, SOLAR_MASS
from backend.physics_engine.schwarzschild import (
    calculate_event_horizon_diameter,
    calculate_event_horizon_diameter_km,
    calculate_photon_sphere_radius,
    calculate_photon_sphere_radius_km,
    calculate_schwarzschild_radius,
    calculate_schwarzschild_radius_km,
)


class TestExtendedSchwarzschildFunctions:
    """Validate extended analytical functions in schwarzschild.py."""

    def test_calculate_schwarzschild_radius_sun(self) -> None:
        """Sun's Schwarzschild radius is approximately 2.953 km (2953.34 m)."""
        rs_m = calculate_schwarzschild_radius(SOLAR_MASS)
        rs_km = calculate_schwarzschild_radius_km(SOLAR_MASS)
        assert rs_m == pytest.approx(2953.34, rel=1e-4)
        assert rs_km == pytest.approx(2.95334, rel=1e-4)
        assert rs_km == pytest.approx(rs_m / 1000.0, rel=1e-15)

    def test_calculate_schwarzschild_radius_earth(self) -> None:
        """Earth's Schwarzschild radius is approximately 8.87 mm (0.00887 m)."""
        rs_m = calculate_schwarzschild_radius(EARTH_MASS)
        rs_km = calculate_schwarzschild_radius_km(EARTH_MASS)
        assert rs_m == pytest.approx(8.87e-3, rel=1e-3)
        assert rs_km == pytest.approx(8.87e-6, rel=1e-3)

    def test_event_horizon_diameter(self) -> None:
        """Event horizon diameter must be exactly 2 * Schwarzschild radius."""
        mass = 15.0 * SOLAR_MASS
        rs_m = calculate_schwarzschild_radius(mass)
        diam_m = calculate_event_horizon_diameter(mass)
        diam_km = calculate_event_horizon_diameter_km(mass)

        assert diam_m == pytest.approx(2.0 * rs_m, rel=1e-15)
        assert diam_km == pytest.approx(diam_m / 1000.0, rel=1e-15)

    def test_photon_sphere_radius_and_km_conversion(self) -> None:
        """Photon sphere is 1.5 * r_s and km conversion is exact."""
        mass = 4.0 * SOLAR_MASS
        rs_m = calculate_schwarzschild_radius(mass)
        r_ph_m = calculate_photon_sphere_radius(mass)
        r_ph_km = calculate_photon_sphere_radius_km(mass)

        assert r_ph_m == pytest.approx(1.5 * rs_m, rel=1e-15)
        assert r_ph_km == pytest.approx(r_ph_m / 1000.0, rel=1e-15)


class TestBlackHoleCalculator:
    """Validate BlackHoleCalculator calculations and result structure."""

    def test_calculate_from_solar_masses_single(self) -> None:
        """Verify calculation for 1.0 Solar Mass."""
        res = BlackHoleCalculator.calculate_from_solar_masses(1.0)
        assert isinstance(res, BlackHoleProperties)
        assert res.input_mass == 1.0
        assert res.input_unit == "M_sun"
        assert res.mass_kg == pytest.approx(SOLAR_MASS, rel=1e-12)
        assert res.schwarzschild_radius_km == pytest.approx(2.95334, rel=1e-4)
        assert res.schwarzschild_radius_m == pytest.approx(2953.34, rel=1e-4)
        assert res.photon_sphere_radius_km == pytest.approx(1.5 * res.schwarzschild_radius_km, rel=1e-15)
        assert res.event_horizon_diameter_km == pytest.approx(2.0 * res.schwarzschild_radius_km, rel=1e-15)

    def test_ten_solar_masses_scaling(self) -> None:
        """Ten solar masses produce exactly ten times the Sun's Schwarzschild radius."""
        res_1 = BlackHoleCalculator.calculate_from_solar_masses(1.0)
        res_10 = BlackHoleCalculator.calculate_from_solar_masses(10.0)

        assert res_10.input_mass == 10.0
        assert res_10.mass_kg == pytest.approx(10.0 * SOLAR_MASS, rel=1e-12)
        assert res_10.schwarzschild_radius_m == pytest.approx(10.0 * res_1.schwarzschild_radius_m, rel=1e-14)
        assert res_10.schwarzschild_radius_km == pytest.approx(10.0 * res_1.schwarzschild_radius_km, rel=1e-14)
        assert res_10.photon_sphere_radius_km == pytest.approx(10.0 * res_1.photon_sphere_radius_km, rel=1e-14)
        assert res_10.event_horizon_diameter_km == pytest.approx(10.0 * res_1.event_horizon_diameter_km, rel=1e-14)

    def test_calculate_from_earth_masses(self) -> None:
        """Verify Earth mass calculation: ~8.87 mm."""
        res = BlackHoleCalculator.calculate_from_earth_masses(1.0)
        assert res.input_mass == 1.0
        assert res.input_unit == "M_earth"
        assert res.mass_kg == pytest.approx(EARTH_MASS, rel=1e-12)
        assert res.schwarzschild_radius_m == pytest.approx(8.87e-3, rel=1e-3)
        assert res.schwarzschild_radius_km == pytest.approx(8.87e-6, rel=1e-3)
        assert res.photon_sphere_radius_km == pytest.approx(1.5 * res.schwarzschild_radius_km, rel=1e-15)

    def test_calculate_from_kg(self) -> None:
        """Verify direct SI kilogram input."""
        mass_kg = 5e31
        res = BlackHoleCalculator.calculate_from_kg(mass_kg)
        assert res.input_mass == mass_kg
        assert res.input_unit == "kg"
        assert res.mass_kg == mass_kg
        expected_rs_m = (2.0 * 6.67430e-11 * mass_kg) / (299_792_458.0**2)
        assert res.schwarzschild_radius_m == pytest.approx(expected_rs_m, rel=1e-12)
        assert res.schwarzschild_radius_km == pytest.approx(expected_rs_m / 1000.0, rel=1e-12)

    def test_calculate_polymorphic_interface(self) -> None:
        """Verify the unified calculate() method with string and enum unit flags."""
        res_kg = BlackHoleCalculator.calculate(1e30, unit=MassUnit.KILOGRAMS)
        assert res_kg.input_unit == "kg"

        res_solar = BlackHoleCalculator.calculate(25.0, unit="solar")
        assert res_solar.input_unit == "M_sun"
        assert res_solar.mass_kg == pytest.approx(25.0 * SOLAR_MASS, rel=1e-12)

        res_earth = BlackHoleCalculator.calculate(3.0, unit="earth")
        assert res_earth.input_unit == "M_earth"
        assert res_earth.mass_kg == pytest.approx(3.0 * EARTH_MASS, rel=1e-12)

    def test_unsupported_unit_rejected(self) -> None:
        with pytest.raises(ValueError, match="Unsupported mass unit 'parsec'"):
            BlackHoleCalculator.calculate(10.0, unit="parsec")

    @pytest.mark.parametrize("invalid_val", [0.0, -5.0, float("nan"), float("inf"), float("-inf")])
    def test_invalid_mass_rejected_by_calculator(self, invalid_val: float) -> None:
        with pytest.raises(ValueError):
            BlackHoleCalculator.calculate_from_kg(invalid_val)
        with pytest.raises(ValueError):
            BlackHoleCalculator.calculate_from_solar_masses(invalid_val)
        with pytest.raises(ValueError):
            BlackHoleCalculator.calculate_from_earth_masses(invalid_val)


class TestReferenceExamples:
    """Validate canonical astronomical benchmark examples."""

    def test_reference_examples_keys_and_values(self) -> None:
        examples = get_reference_examples()
        assert "earth_mass" in examples
        assert "sun_mass" in examples
        assert "10_solar_mass" in examples
        assert "100_solar_mass" in examples
        assert "1_million_solar_mass" in examples

        # Sun ~ 2.953 km
        sun = examples["sun_mass"]
        assert sun.schwarzschild_radius_km == pytest.approx(2.95334, rel=1e-4)

        # 10 Solar Masses ~ 29.53 km
        bh_10 = examples["10_solar_mass"]
        assert bh_10.schwarzschild_radius_km == pytest.approx(29.5334, rel=1e-4)

        # 100 Solar Masses ~ 295.33 km
        bh_100 = examples["100_solar_mass"]
        assert bh_100.schwarzschild_radius_km == pytest.approx(295.334, rel=1e-4)

        # 1 Million Solar Masses ~ 2.953 million km (~ 0.02 AU)
        bh_1m = examples["1_million_solar_mass"]
        assert bh_1m.schwarzschild_radius_km == pytest.approx(2_953_336.7, rel=1e-4)

        # Constant reference matches function output
        assert REFERENCE_EXAMPLES["sun_mass"] == sun


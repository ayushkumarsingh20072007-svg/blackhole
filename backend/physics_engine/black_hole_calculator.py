"""Reusable Schwarzschild black hole property calculator.

Provides a unified, structured calculator for Schwarzschild black hole parameters
across different astronomical and laboratory mass units (kg, solar masses M_sun,
and Earth masses M_earth).

All physical evaluations rely directly on exact General Relativity formulas
implemented in `backend.physics_engine.schwarzschild` and validated physical constants.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Final, Mapping

from backend.physics_engine.constants import EARTH_MASS, SOLAR_MASS
from backend.physics_engine.schwarzschild import (
    calculate_event_horizon_diameter_km,
    calculate_photon_sphere_radius_km,
    calculate_schwarzschild_radius,
    calculate_schwarzschild_radius_km,
)
from backend.physics_engine.units import validate_finite_positive


class MassUnit(str, Enum):
    """Supported input units of mass for black hole calculations."""

    KILOGRAMS = "kg"
    SOLAR_MASSES = "M_sun"
    EARTH_MASSES = "M_earth"


@dataclass(frozen=True)
class BlackHoleProperties:
    """Structured, immutable analytical properties of a Schwarzschild black hole.

    Attributes:
        input_mass: Original numerical mass value provided by the caller.
        input_unit: Unit string corresponding to `input_mass` ("kg", "M_sun", or "M_earth").
        mass_kg: Equivalent mass converted to standard SI kilograms (kg).
        schwarzschild_radius_m: Event horizon radius r_s in meters (m).
        schwarzschild_radius_km: Event horizon radius r_s in kilometers (km).
        photon_sphere_radius_km: Unstable circular photon orbit radius r_ph in kilometers (km).
        event_horizon_diameter_km: Event horizon diameter d_s in kilometers (km).
    """

    input_mass: float
    input_unit: str
    mass_kg: float
    schwarzschild_radius_m: float
    schwarzschild_radius_km: float
    photon_sphere_radius_km: float
    event_horizon_diameter_km: float


class BlackHoleCalculator:
    """Analytical calculator for ideal Schwarzschild black hole parameters."""

    @staticmethod
    def calculate_from_kg(mass_kg: float) -> BlackHoleProperties:
        """Calculate black hole properties from mass in kilograms.

        Args:
            mass_kg: Mass in kilograms (kg). Must be finite and strictly positive (> 0).

        Returns:
            BlackHoleProperties dataclass containing analytical scales.

        Raises:
            TypeError: If mass_kg is not a float or integer.
            ValueError: If mass_kg is NaN, infinite, zero, or negative.
        """
        validated_kg = validate_finite_positive(mass_kg, "mass", "kg")
        rs_m = calculate_schwarzschild_radius(validated_kg)
        rs_km = calculate_schwarzschild_radius_km(validated_kg)
        r_ph_km = calculate_photon_sphere_radius_km(validated_kg)
        diam_km = calculate_event_horizon_diameter_km(validated_kg)

        return BlackHoleProperties(
            input_mass=validated_kg,
            input_unit=MassUnit.KILOGRAMS.value,
            mass_kg=validated_kg,
            schwarzschild_radius_m=rs_m,
            schwarzschild_radius_km=rs_km,
            photon_sphere_radius_km=r_ph_km,
            event_horizon_diameter_km=diam_km,
        )

    @staticmethod
    def calculate_from_solar_masses(solar_masses: float) -> BlackHoleProperties:
        """Calculate black hole properties from mass expressed in solar masses (M_sun).

        Args:
            solar_masses: Mass in units of solar masses (M_sun). Must be finite and > 0.

        Returns:
            BlackHoleProperties dataclass containing analytical scales.

        Raises:
            TypeError: If solar_masses is not a float or integer.
            ValueError: If solar_masses is NaN, infinite, zero, or negative.
        """
        validated_input = validate_finite_positive(solar_masses, "solar mass", "M_sun")
        mass_kg = validated_input * SOLAR_MASS
        rs_m = calculate_schwarzschild_radius(mass_kg)
        rs_km = calculate_schwarzschild_radius_km(mass_kg)
        r_ph_km = calculate_photon_sphere_radius_km(mass_kg)
        diam_km = calculate_event_horizon_diameter_km(mass_kg)

        return BlackHoleProperties(
            input_mass=validated_input,
            input_unit=MassUnit.SOLAR_MASSES.value,
            mass_kg=mass_kg,
            schwarzschild_radius_m=rs_m,
            schwarzschild_radius_km=rs_km,
            photon_sphere_radius_km=r_ph_km,
            event_horizon_diameter_km=diam_km,
        )

    @staticmethod
    def calculate_from_earth_masses(earth_masses: float) -> BlackHoleProperties:
        """Calculate black hole properties from mass expressed in Earth masses (M_earth).

        Args:
            earth_masses: Mass in units of Earth masses (M_earth). Must be finite and > 0.

        Returns:
            BlackHoleProperties dataclass containing analytical scales.

        Raises:
            TypeError: If earth_masses is not a float or integer.
            ValueError: If earth_masses is NaN, infinite, zero, or negative.
        """
        validated_input = validate_finite_positive(earth_masses, "Earth mass", "M_earth")
        mass_kg = validated_input * EARTH_MASS
        rs_m = calculate_schwarzschild_radius(mass_kg)
        rs_km = calculate_schwarzschild_radius_km(mass_kg)
        r_ph_km = calculate_photon_sphere_radius_km(mass_kg)
        diam_km = calculate_event_horizon_diameter_km(mass_kg)

        return BlackHoleProperties(
            input_mass=validated_input,
            input_unit=MassUnit.EARTH_MASSES.value,
            mass_kg=mass_kg,
            schwarzschild_radius_m=rs_m,
            schwarzschild_radius_km=rs_km,
            photon_sphere_radius_km=r_ph_km,
            event_horizon_diameter_km=diam_km,
        )

    @classmethod
    def calculate(
        cls, mass: float, unit: MassUnit | str = MassUnit.KILOGRAMS
    ) -> BlackHoleProperties:
        """Calculate black hole properties for any supported mass unit.

        Args:
            mass: Magnitude of mass. Must be finite and strictly positive (> 0).
            unit: Unit specification: "kg", "M_sun" (or "solar"), "M_earth" (or "earth").

        Returns:
            BlackHoleProperties dataclass containing analytical scales.

        Raises:
            ValueError: If unit is unrecognized or mass is non-positive / invalid.
        """
        unit_str = unit.value if isinstance(unit, MassUnit) else str(unit).strip().lower()

        if unit_str in ("kg", "kilogram", "kilograms"):
            return cls.calculate_from_kg(mass)
        elif unit_str in ("m_sun", "solar", "solarmass", "solar_mass", "solar_masses"):
            return cls.calculate_from_solar_masses(mass)
        elif unit_str in ("m_earth", "earth", "earthmass", "earth_mass", "earth_masses"):
            return cls.calculate_from_earth_masses(mass)
        else:
            raise ValueError(
                f"Unsupported mass unit '{unit}'. Supported units: 'kg', 'M_sun', 'M_earth'."
            )


def get_reference_examples() -> Mapping[str, BlackHoleProperties]:
    """Generate canonical reference calculation examples across astronomical scales.

    These examples serve as theoretical benchmarks for Schwarzschild radius scaling.
    Note: These represent the theoretical horizon size IF the corresponding mass
    were compressed into a black hole; neither the Earth nor the Sun are black holes.

    Benchmarks:
        - Earth mass: 1.0 M_earth (~5.9722e24 kg)
        - Sun mass: 1.0 M_sun (~1.98847e30 kg)
        - 10 solar mass: 10.0 M_sun (stellar-mass black hole)
        - 100 solar mass: 100.0 M_sun (intermediate-mass black hole)
        - 1 million solar mass: 1.0e6 M_sun (supermassive black hole scale)

    Returns:
        Mapping of benchmark labels to BlackHoleProperties dataclass instances.
    """
    calc = BlackHoleCalculator
    return {
        "earth_mass": calc.calculate_from_earth_masses(1.0),
        "sun_mass": calc.calculate_from_solar_masses(1.0),
        "10_solar_mass": calc.calculate_from_solar_masses(10.0),
        "100_solar_mass": calc.calculate_from_solar_masses(100.0),
        "1_million_solar_mass": calc.calculate_from_solar_masses(1_000_000.0),
    }


# Immutable reference benchmarks registry
REFERENCE_EXAMPLES: Final[Mapping[str, BlackHoleProperties]] = get_reference_examples()


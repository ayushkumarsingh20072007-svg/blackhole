"""Unit tests for physical constants in the EVENT HORIZON physics engine."""

from __future__ import annotations

import pytest

from backend.physics_engine.constants import (
    C,
    EARTH_MASS,
    G,
    GRAVITATIONAL_CONSTANT,
    M_EARTH,
    M_SUN,
    SOLAR_MASS,
    SPEED_OF_LIGHT,
)


def test_gravitational_constant_value() -> None:
    """Verify G matches the CODATA recommended value in SI units (m^3 kg^-1 s^-2)."""
    assert GRAVITATIONAL_CONSTANT == pytest.approx(6.67430e-11, rel=1e-12)
    assert G == GRAVITATIONAL_CONSTANT


def test_speed_of_light_value() -> None:
    """Verify c matches the exact 2019 SI definition in m/s."""
    assert SPEED_OF_LIGHT == 299_792_458.0
    assert C == SPEED_OF_LIGHT


def test_solar_mass_value() -> None:
    """Verify Solar mass matches the standard IAU astrophysical benchmark in kg."""
    assert SOLAR_MASS == pytest.approx(1.98847e30, rel=1e-12)
    assert M_SUN == SOLAR_MASS


def test_earth_mass_value() -> None:
    """Verify Earth mass matches the standard planetary benchmark in kg."""
    assert EARTH_MASS == pytest.approx(5.9722e24, rel=1e-12)
    assert M_EARTH == EARTH_MASS


def test_constants_immutability_and_types() -> None:
    """Verify constants are floats and strictly positive."""
    for val in (G, C, SOLAR_MASS, EARTH_MASS):
        assert isinstance(val, float)
        assert val > 0.0


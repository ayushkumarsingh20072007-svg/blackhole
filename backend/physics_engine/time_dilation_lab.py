"""Gravitational time dilation experiment laboratory module.

Provides structured experiment protocols for analyzing proper vs coordinate time
intervals at varying radial distances outside a Schwarzschild black hole.

Explicit Input Interpretations:
1. `run_time_dilation_experiment`:
   - Input is explicitly **coordinate time** (dt) measured by a distant observer at spatial infinity.
   - Calculates the corresponding **proper time** (dtau) experienced by the static observer:
     dtau = dt * sqrt(1 - r_s / r)
   - In the returned record, `coordinate_time_s` is the input reference time and `proper_time_s` is the calculated local proper time.

2. `run_proper_time_experiment`:
   - Input is explicitly **proper time** (dtau) measured locally on the static observer's wristwatch.
   - Calculates the corresponding **coordinate time** (dt) elapsed at spatial infinity:
     dt = dtau / sqrt(1 - r_s / r)
   - In the returned record, `proper_time_s` is the input reference time and `coordinate_time_s` is the calculated distant coordinate time.

All calculations rely directly on Einstein's field equations and analytical
Schwarzschild metric evaluations implemented in `time_dilation.py` and `schwarzschild.py`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius
from backend.physics_engine.time_dilation import (
    coordinate_time_interval,
    gravitational_time_dilation_factor,
    proper_time_interval,
)
from backend.physics_engine.units import (
    validate_mass,
    validate_time_interval,
)


@dataclass(frozen=True)
class TimeDilationExperiment:
    """Immutable record of a gravitational time dilation experiment.

    The returned values represent the consistent physical pairing of proper time (dtau)
    and coordinate time (dt) for a static observer in Schwarzschild spacetime:
        dtau = dt * sqrt(1 - r_s / r)
        dt = dtau / sqrt(1 - r_s / r)

    Attributes:
        black_hole_mass_kg: Mass of the black hole in kilograms (kg).
        schwarzschild_radius_m: Schwarzschild event horizon radius r_s in meters (m).
        observer_radius_m: Radial distance of the static observer from the black hole center in meters (m).
        radius_multiple_rs: Observer radial coordinate expressed as a multiple of r_s (r / r_s).
        dilation_factor: Dimensionless gravitational time dilation factor dtau / dt = sqrt(1 - r_s / r).
        proper_time_s: Proper time interval (dtau) measured locally on the observer's clock in seconds (s).
        coordinate_time_s: Coordinate time interval (dt) measured by a clock at infinity in seconds (s).
    """

    black_hole_mass_kg: float
    schwarzschild_radius_m: float
    observer_radius_m: float
    radius_multiple_rs: float
    dilation_factor: float
    proper_time_s: float
    coordinate_time_s: float


def _validate_radius_multiple(radius_multiple: float) -> float:
    """Validate that radius_multiple is numeric, finite, not NaN, and strictly > 1.0."""
    if not isinstance(radius_multiple, (int, float)):
        raise TypeError(
            f"Expected numeric radius_multiple, got {type(radius_multiple).__name__}."
        )
    mult = float(radius_multiple)
    if math.isnan(mult):
        raise ValueError("Invalid radius_multiple: cannot be NaN.")
    if math.isinf(mult):
        raise ValueError("Invalid radius_multiple: cannot be infinite.")
    if mult <= 1.0:
        raise ValueError(
            f"Observer radius multiple must be strictly greater than 1.0 (outside event horizon), "
            f"got {mult}. A stationary observer cannot exist at or within r <= r_s."
        )
    return mult


def run_time_dilation_experiment(
    black_hole_mass_kg: float,
    radius_multiple: float,
    coordinate_time_s: float = 3600.0,
    *,
    time_interval_s: float | None = None,
) -> TimeDilationExperiment:
    """Run a time dilation experiment where the input is distant COORDINATE TIME (dt).

    Given an elapsed time interval dt recorded by distant observers at spatial infinity
    (or on Earth in weak gravity), this experiment calculates the corresponding elapsed
    proper time dtau experienced locally by a stationary observer hovering at radial distance r:
        dtau = coordinate_time_s * sqrt(1 - r_s / r)

    Geometric Distinction:
        `radius_multiple` defines the observer's radial distance r from the *center*
        of the black hole (r = radius_multiple * r_s), NOT altitude above the horizon
        (altitude h = (radius_multiple - 1) * r_s).

    Args:
        black_hole_mass_kg: Mass of the black hole in kilograms (kg). Must be strictly positive.
        radius_multiple: Radial distance from center in multiples of r_s. Must be strictly > 1.0.
        coordinate_time_s: Reference time interval at infinity in seconds (s). Must be non-negative.
                           Defaults to 3600.0 s (1 hour).
        time_interval_s: Backward compatibility keyword alias for coordinate_time_s.

    Returns:
        TimeDilationExperiment: Dataclass where coordinate_time_s is the input dt and
                                proper_time_s is the calculated local proper time dtau.

    Raises:
        TypeError: If any parameter is not numeric.
        ValueError: If mass or time interval are invalid, or if radius_multiple <= 1.0.
    """
    effective_dt = time_interval_s if time_interval_s is not None else coordinate_time_s

    m = validate_mass(black_hole_mass_kg)
    dt = validate_time_interval(effective_dt, "coordinate time")
    mult = _validate_radius_multiple(radius_multiple)

    rs_m = calculate_schwarzschild_radius(m)
    r_m = mult * rs_m

    factor = gravitational_time_dilation_factor(m, r_m)
    dtau = proper_time_interval(dt, m, r_m)

    return TimeDilationExperiment(
        black_hole_mass_kg=m,
        schwarzschild_radius_m=rs_m,
        observer_radius_m=r_m,
        radius_multiple_rs=mult,
        dilation_factor=factor,
        proper_time_s=dtau,
        coordinate_time_s=dt,
    )


def run_proper_time_experiment(
    black_hole_mass_kg: float,
    radius_multiple: float,
    proper_time_s: float = 3600.0,
) -> TimeDilationExperiment:
    """Run a time dilation experiment where the input is local PROPER TIME (dtau).

    Given an elapsed time interval dtau recorded locally on the wristwatch of a stationary
    observer hovering at radial distance r, this experiment calculates the corresponding
    elapsed coordinate time dt measured by distant observers at spatial infinity:
        dt = proper_time_s / sqrt(1 - r_s / r)

    Args:
        black_hole_mass_kg: Mass of the black hole in kilograms (kg). Must be strictly positive.
        radius_multiple: Radial distance from center in multiples of r_s. Must be strictly > 1.0.
        proper_time_s: Local elapsed time on the observer's wristwatch in seconds (s). Must be non-negative.
                       Defaults to 3600.0 s (1 hour).

    Returns:
        TimeDilationExperiment: Dataclass where proper_time_s is the input dtau and
                                coordinate_time_s is the calculated distant coordinate time dt.

    Raises:
        TypeError: If any parameter is not numeric.
        ValueError: If mass or proper_time_s are invalid, or if radius_multiple <= 1.0.
    """
    m = validate_mass(black_hole_mass_kg)
    dtau = validate_time_interval(proper_time_s, "proper time")
    mult = _validate_radius_multiple(radius_multiple)

    rs_m = calculate_schwarzschild_radius(m)
    r_m = mult * rs_m

    factor = gravitational_time_dilation_factor(m, r_m)
    dt = coordinate_time_interval(dtau, m, r_m)

    return TimeDilationExperiment(
        black_hole_mass_kg=m,
        schwarzschild_radius_m=rs_m,
        observer_radius_m=r_m,
        radius_multiple_rs=mult,
        dilation_factor=factor,
        proper_time_s=dtau,
        coordinate_time_s=dt,
    )

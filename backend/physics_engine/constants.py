"""Scientifically accepted physical and astrophysical constants in SI units.

All values adhere to standard scientific definitions:
- Gravitational constant: CODATA recommended value.
- Speed of light: Exact 2019 SI definition.
- Solar mass & Earth mass: Standard astronomical values (IAU / NASA).
"""

from typing import Final

# Newtonian constant of gravitation
# Symbol: G
# SI Unit: m^3 * kg^-1 * s^-2  (cubic meters per kilogram second-squared)
# Reference: CODATA recommended value
GRAVITATIONAL_CONSTANT: Final[float] = 6.67430e-11
G: Final[float] = GRAVITATIONAL_CONSTANT

# Speed of light in vacuum
# Symbol: c
# SI Unit: m * s^-1  (meters per second)
# Reference: Exact definition under the 2019 redefinition of SI base units
SPEED_OF_LIGHT: Final[float] = 299_792_458.0
C: Final[float] = SPEED_OF_LIGHT

# Standard solar mass (one solar mass equivalent)
# Symbol: M_sun (M_odot)
# SI Unit: kg  (kilograms)
# Reference: IAU nominal / standard astrophysical solar mass
SOLAR_MASS: Final[float] = 1.98847e30
M_SUN: Final[float] = SOLAR_MASS

# Standard Earth mass (reference for planetary-scale black hole calculations)
# Symbol: M_earth (M_oplus)
# SI Unit: kg  (kilograms)
# Reference: NASA Earth Fact Sheet / IAU nominal planetary mass
EARTH_MASS: Final[float] = 5.9722e24
M_EARTH: Final[float] = EARTH_MASS

# Planck constant
# Symbol: h
# SI Unit: J * s (joule seconds)
# Reference: Exact definition under the 2019 redefinition of SI base units
PLANCK_CONSTANT: Final[float] = 6.62607015e-34
H_PLANCK: Final[float] = PLANCK_CONSTANT

# Elementary charge
# Symbol: e
# SI Unit: C (coulombs)
# Reference: Exact definition under the 2019 redefinition of SI base units
ELEMENTARY_CHARGE: Final[float] = 1.602176634e-19
E_CHARGE: Final[float] = ELEMENTARY_CHARGE

# Energy and frequency conversion factors for X-ray/optical spectroscopy
# 1 keV = 1000 * e [J];  nu [Hz] = E [keV] * KEV_TO_HZ
KEV_TO_JOULE: Final[float] = 1000.0 * ELEMENTARY_CHARGE
KEV_TO_HZ: Final[float] = KEV_TO_JOULE / PLANCK_CONSTANT

# Illustrative default emission line: neutral Fe K-alpha rest energy (6.4 keV)
FE_K_ALPHA_REST_ENERGY_KEV: Final[float] = 6.4
FE_K_ALPHA_REST_FREQ_HZ: Final[float] = FE_K_ALPHA_REST_ENERGY_KEV * KEV_TO_HZ



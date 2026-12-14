"""Relativistic Spectral Imaging & Doppler Spectroscopy Engine.

Phase 1, Week 3, Day 16: Frequency-Resolved Radiative Transfer along Kerr Null
Geodesics, Liouville Specific-Intensity Transformation (I_nu / nu^3 = invariant),
Gaussian Emission-Line Broadening & Continuum Modeling, Solid-Angle Spectral Flux
Integration, and Bounded 3D Spectral Image Cubes without Redundant Geodesic Solves.

Scientific Foundation:
----------------------
1. Phase-Space Photon Density Invariance (Liouville's Theorem in General Relativity):
   Along any vacuum null geodesic in Kerr spacetime:
       I_nu / nu^3 = invariant
   Therefore, relating specific intensity measured by an observer (nu_obs) to that
   emitted in the disk's comoving rest frame (nu_emit = nu_obs / g):
       I_{nu, obs}(nu_obs) = g^3 * I_{nu, emit}(nu_obs / g)
   where g = nu_obs / nu_emit = (-k_mu u^mu_obs) / (-k_mu u^mu_emit) is the exact
   General Relativistic frequency shift combining gravitational time dilation and
   relativistic Doppler shift from the Keplerian equatorial circular orbit.

2. Distinction of Radiometric Quantities:
   - Specific Intensity (Spectral Radiance) I_nu: [W m^-2 sr^-1 Hz^-1] equiv.
   - Spectral Flux Density F_nu: Solid-angle integral over the observer screen:
         F_nu(nu_obs) = integral_screen I_{nu, obs}(nu_obs, alpha, beta) dOmega
     where dOmega = (r_g / D)^2 d(alpha/r_g) d(beta/r_g) [sr] for observer distance D = r_0.
   - True Bolometric Radiance I_bol:
         I_{bol, obs} = integral_0^inf I_{nu, obs}(nu_obs) dnu_obs = g^4 * I_{bol, emit}
     consistent with the Day 15 Lambertian convention I_{bol, emit}(r) = F_emit(r) / pi.
     NOTE: Full-domain bolometric conservation holds STRICTLY when A_line = 1, A_cont = 0,
     bolometric_consistent = True, and sigma_nu << nu_0. With any non-zero power-law
     continuum (whose integral diverges on (0, inf)) or finite bandpass clipping,
     spectral integrals over [freq_min_hz, freq_max_hz] are strictly BAND-LIMITED:
         integral_{nu_min}^{nu_max} I_{nu,obs}(nu_obs) dnu_obs
           = g^4 * integral_{nu_min/g}^{nu_max/g} I_{nu,emit}(nu_emit) dnu_emit.
   - Band-Integrated Observed Flux F_obs:
         F_obs = integral_{nu_min}^{nu_max} F_{nu, obs}(nu_obs) dnu_obs [W m^-2 equiv].

3. Simplified Local Emission Spectrum (Assumptions):
   The local comoving spectrum is modeled as an illustrative Gaussian emission line
   (e.g., Fe K-alpha at E_0 = 6.4 keV) plus an optional power-law continuum, modulated
   by the radial Page-Thorne (1974) or power-law emissivity profile. This is an
   analytical radiative emission prescription on top of exact Kerr geodesics, NOT a
   full GRMHD or non-LTE disk-atmosphere radiative-transfer simulation.
"""

from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import math
import time
from typing import Any, Callable, Final
import zlib

import numpy as np

from backend.physics_engine.constants import (
    FE_K_ALPHA_REST_ENERGY_KEV,
    FE_K_ALPHA_REST_FREQ_HZ,
    KEV_TO_HZ,
    PLANCK_CONSTANT,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.kerr import validate_kerr_spin
from backend.physics_engine.relativistic_imaging import (
    AccretionDiskModel,
    CameraModel,
    DiskCrossing,
    DiskOpacityMode,
    ImagePixelStatus,
    MAX_SUPPORTED_OBSERVER_DISTANCE_RG,
    MIN_SUPPORTED_OBSERVER_DISTANCE_RG,
    RayPixelResult,
    calculate_disk_flux_emitted,
    calculate_lambertian_bolometric_radiance,
    calculate_monochromatic_intensity,
    trace_single_imaging_ray,
    validate_supported_observer_distance_rg,
)

# Bounded computation safeguards
MAX_SPECTRAL_RESOLUTION: Final[int] = 96
MIN_SPECTRAL_RESOLUTION: Final[int] = 16
MAX_SPECTRAL_BINS: Final[int] = 81
MIN_SPECTRAL_BINS: Final[int] = 5
MAX_SPECTRAL_VOXELS: Final[int] = 400_000


# ==============================================================================
# 1. UNIT CONVERSIONS & VALIDATION HELPERS
# ==============================================================================

def _validate_positive_finite(value: float, name: str) -> float:
    fval = float(value)
    if not math.isfinite(fval) or fval <= 0.0:
        raise ValueError(f"{name} must be finite and strictly positive, got {value}.")
    return fval


def _validate_non_negative_finite(value: float, name: str) -> float:
    fval = float(value)
    if not math.isfinite(fval) or fval < 0.0:
        raise ValueError(f"{name} must be finite and non-negative, got {value}.")
    return fval


def energy_kev_to_frequency_hz(energy_kev: float) -> float:
    """Convert photon energy E in keV to frequency nu = E / h in Hz."""
    e = _validate_positive_finite(energy_kev, "energy_kev")
    return e * KEV_TO_HZ


def frequency_hz_to_energy_kev(freq_hz: float) -> float:
    """Convert photon frequency nu in Hz to energy E = h * nu in keV."""
    nu = _validate_positive_finite(freq_hz, "freq_hz")
    return nu / KEV_TO_HZ


def frequency_hz_to_wavelength_angstrom(freq_hz: float) -> float:
    """Convert frequency nu in Hz to vacuum wavelength lambda = c / nu in Angstroms (1e-10 m)."""
    nu = _validate_positive_finite(freq_hz, "freq_hz")
    return (SPEED_OF_LIGHT / nu) * 1.0e10


def wavelength_angstrom_to_frequency_hz(wavelength_angstrom: float) -> float:
    """Convert vacuum wavelength lambda in Angstroms (1e-10 m) to frequency nu = c / lambda in Hz."""
    lam = _validate_positive_finite(wavelength_angstrom, "wavelength_angstrom")
    return SPEED_OF_LIGHT / (lam * 1.0e-10)


# ==============================================================================
# 2. SPECTRAL EMISSION & FREQUENCY BAND CONFIGURATION
# ==============================================================================

@dataclass(frozen=True)
class SpectralLineModel:
    """Local rest-frame spectral emission model for the equatorial accretion disk.

    Models an illustrative Gaussian emission line plus optional power-law continuum:
        I_{nu,emit}(nu, r) = I_bol_emit(r) * [ A_line * phi_line(nu) + A_cont * phi_cont(nu) ]

    When `bolometric_consistent=True` (default):
        phi_line(nu) = (1 / (Z_pos * sqrt(2*pi) * sigma_nu)) * exp(-(nu - nu_0)^2 / (2 * sigma_nu^2))  [Hz^-1] for nu > 0 (0 for nu <= 0)
        where Z_pos = 0.5 * [1 + erf(nu_0 / (sqrt(2) * sigma_nu))] normalizes the Gaussian over positive physical frequencies nu in (0, +inf).
        phi_cont(nu) = (1 / nu_0) * (nu / nu_0)^(-continuum_index)                                      [Hz^-1]
    Normalization domain & limits:
      - Positive-frequency truncated Gaussian phi_line(nu) integrates identically to 1.0 over (0, +inf)
        for ALL positive line widths sigma_nu > 0; for narrow lines (sigma_nu << nu_0, e.g. Fe K-alpha),
        Z_pos = 1 to <1e-300, reproducing the untruncated Gaussian identically.
      - Continuum phi_cont(nu) has per-Hz dimensions via 1/nu_0, NOT unit total integral: a pure
        power law diverges over (0, +inf) and equals ln(nu_max/nu_min) (for alpha_c=1) or
        [(nu_max/nu_0)^(1-alpha_c) - (nu_min/nu_0)^(1-alpha_c)] / (1-alpha_c) on [nu_min, nu_max].
      - Therefore, integral_0^inf I_{nu,emit} dnu == I_bol_emit(r) = F_emit(r) / pi holds strictly
        for pure line emission (A_line = 1, A_cont = 0) across all positive line widths. When A_cont > 0
        or integrating over a fixed finite bandpass, the integral is strictly band-limited.

    When `bolometric_consistent=False`:
        phi_line(nu) = A_line * exp(-(nu - nu_0)^2 / (2 * sigma_nu^2))  [dimensionless]
        phi_cont(nu) = A_cont * (nu / nu_0)^(-continuum_index)          [dimensionless]
    representing unnormalized dimensionless shape weights rather than Hz^-1 densities.
    """

    rest_frequency_hz: float = FE_K_ALPHA_REST_FREQ_HZ
    line_width_hz: float = 0.08 * KEV_TO_HZ
    line_amplitude: float = 1.0
    continuum_amplitude: float = 0.0
    continuum_index: float = 1.0
    bolometric_consistent: bool = True
    line_name: str = "Fe K-alpha (6.4 keV illustrative)"

    def __post_init__(self) -> None:
        _validate_positive_finite(self.rest_frequency_hz, "rest_frequency_hz")
        _validate_positive_finite(self.line_width_hz, "line_width_hz")
        la = _validate_non_negative_finite(self.line_amplitude, "line_amplitude")
        ca = _validate_non_negative_finite(self.continuum_amplitude, "continuum_amplitude")
        if la + ca <= 0.0:
            raise ValueError("At least one of line_amplitude or continuum_amplitude must be > 0.")
        ci = float(self.continuum_index)
        if not math.isfinite(ci) or ci < -5.0 or ci > 10.0:
            raise ValueError(f"continuum_index must be finite in [-5.0, 10.0], got {self.continuum_index}.")


@dataclass(frozen=True)
class SpectralBandConfig:
    """Frequency grid specification for spectral cube rendering and integration."""

    freq_min_hz: float = 2.0 * KEV_TO_HZ
    freq_max_hz: float = 9.0 * KEV_TO_HZ
    num_bins: int = 41
    active_frequency_hz: float | None = None

    def __post_init__(self) -> None:
        f_min = _validate_positive_finite(self.freq_min_hz, "freq_min_hz")
        f_max = _validate_positive_finite(self.freq_max_hz, "freq_max_hz")
        if f_min >= f_max:
            raise ValueError(f"freq_min_hz ({f_min}) must be strictly less than freq_max_hz ({f_max}).")
        if not isinstance(self.num_bins, int) or self.num_bins < MIN_SPECTRAL_BINS or self.num_bins > MAX_SPECTRAL_BINS:
            raise ValueError(
                f"num_bins must be an integer in [{MIN_SPECTRAL_BINS}, {MAX_SPECTRAL_BINS}], got {self.num_bins}."
            )
        if self.active_frequency_hz is not None:
            _validate_positive_finite(self.active_frequency_hz, "active_frequency_hz")

    def build_frequency_grid(self) -> np.ndarray:
        """Return monotonically increasing frequency array in Hz."""
        return np.linspace(self.freq_min_hz, self.freq_max_hz, self.num_bins, dtype=np.float64)


# ==============================================================================
# 3. SPECTRAL EMISSION EVALUATION & LIOUVILLE INVARIANT TRANSFER
# ==============================================================================

def gaussian_positive_frequency_norm(rest_frequency_hz: float, line_width_hz: float) -> float:
    """Return positive-frequency Gaussian normalization constant Z_+ = int_0^inf N(nu_0, sigma_nu^2) dnu."""
    nu0 = _validate_positive_finite(rest_frequency_hz, "rest_frequency_hz")
    sigma = _validate_positive_finite(line_width_hz, "line_width_hz")
    return 0.5 * (1.0 + math.erf(nu0 / (math.sqrt(2.0) * sigma)))


def evaluate_line_profile_hz(
    nu_emit_array: np.ndarray | float,
    line_model: SpectralLineModel,
) -> np.ndarray:
    """Evaluate the local rest-frame spectral shape at positive emitted frequencies nu > 0."""
    nu = np.asarray(nu_emit_array, dtype=np.float64)
    nu0 = line_model.rest_frequency_hz
    sigma = line_model.line_width_hz

    gauss = np.exp(-0.5 * ((nu - nu0) / sigma) ** 2)
    gauss = np.where(nu > 0.0, gauss, 0.0)
    if line_model.bolometric_consistent:
        z_pos = gaussian_positive_frequency_norm(nu0, sigma)
        line_term = (line_model.line_amplitude / (z_pos * math.sqrt(2.0 * math.pi) * sigma)) * gauss
    else:
        line_term = line_model.line_amplitude * gauss

    if line_model.continuum_amplitude > 0.0:
        safe_ratio = np.maximum(1e-12, nu / nu0)
        cont_raw = np.power(safe_ratio, -line_model.continuum_index)
        # Zero out non-positive emitted frequencies safely
        cont_raw = np.where(nu > 0.0, cont_raw, 0.0)
        if line_model.bolometric_consistent:
            cont_term = (line_model.continuum_amplitude / nu0) * cont_raw
        else:
            cont_term = line_model.continuum_amplitude * cont_raw
    else:
        cont_term = 0.0

    return line_term + cont_term


def analytical_emitted_band_integral(
    i_bol_emit: float,
    line_model: SpectralLineModel,
    freq_min_hz: float,
    freq_max_hz: float,
) -> float:
    """Exact closed-form integral of emitted spectrum over finite band [freq_min_hz, freq_max_hz].

    Requires `line_model.bolometric_consistent=True` so phi_line and phi_cont carry [Hz^-1] units.
    Returns integral_{nu_min}^{nu_max} I_{nu,emit}(nu) dnu in [W m^-2 sr^-1 equiv].
    """
    _validate_non_negative_finite(i_bol_emit, "i_bol_emit")
    f_a = _validate_positive_finite(freq_min_hz, "freq_min_hz")
    f_b = _validate_positive_finite(freq_max_hz, "freq_max_hz")
    if f_a >= f_b:
        raise ValueError("freq_min_hz must be strictly less than freq_max_hz.")
    if not line_model.bolometric_consistent:
        raise ValueError("analytical_emitted_band_integral requires bolometric_consistent=True.")

    nu0 = line_model.rest_frequency_hz
    sigma = line_model.line_width_hz
    inv_sqrt2_sigma = 1.0 / (math.sqrt(2.0) * sigma)
    z_pos = gaussian_positive_frequency_norm(nu0, sigma)

    line_int = 0.0
    if line_model.line_amplitude > 0.0:
        line_int = (
            0.5
            * line_model.line_amplitude
            * (math.erf((f_b - nu0) * inv_sqrt2_sigma) - math.erf((f_a - nu0) * inv_sqrt2_sigma))
            / z_pos
        )

    cont_int = 0.0
    if line_model.continuum_amplitude > 0.0:
        alpha = line_model.continuum_index
        # Handle optional nu/nu0 clamp at 1e-12 strictly above threshold
        eff_a = max(f_a, 1e-12 * nu0)
        eff_b = max(f_b, eff_a)
        if abs(alpha - 1.0) < 1e-12:
            cont_int = line_model.continuum_amplitude * math.log(eff_b / eff_a)
        else:
            p = 1.0 - alpha
            cont_int = line_model.continuum_amplitude * (
                ((eff_b / nu0) ** p) - ((eff_a / nu0) ** p)
            ) / p

    return float(i_bol_emit) * (line_int + cont_int)


def analytical_observed_band_integral(
    i_bol_emit: float,
    g_factor: float,
    line_model: SpectralLineModel,
    freq_min_hz: float,
    freq_max_hz: float,
) -> float:
    """Exact closed-form observer-frame bandpass integral via Liouville bandpass mapping:

        integral_{nu_min}^{nu_max} g^3 * I_{nu,emit}(nu_obs / g) dnu_obs
            = g^4 * integral_{nu_min / g}^{nu_max / g} I_{nu,emit}(nu_emit) dnu_emit.
    """
    g = _validate_positive_finite(g_factor, "g_factor")
    return (g ** 4) * analytical_emitted_band_integral(
        i_bol_emit=i_bol_emit,
        line_model=line_model,
        freq_min_hz=freq_min_hz / g,
        freq_max_hz=freq_max_hz / g,
    )


def evaluate_local_emitted_specific_intensity(
    nu_emit_hz: float,
    radius_rg: float,
    r_in_rg: float,
    r_out_rg: float,
    a_star: float,
    disk: AccretionDiskModel,
    line_model: SpectralLineModel,
) -> float:
    """Evaluate local rest-frame specific intensity I_{nu,emit}(nu_emit, r) on the disk.

    Combines the Day 15 Lambertian radial radiance I_bol_emit(r) = F_emit(r) / pi
    with the Gaussian emission line and optional power-law continuum.
    """
    _validate_positive_finite(nu_emit_hz, "nu_emit_hz")
    f_emit = calculate_disk_flux_emitted(
        radius_rg=radius_rg,
        r_in_rg=r_in_rg,
        r_out_rg=r_out_rg,
        a_star=a_star,
        model=disk.emission_model,
        power_law_index=disk.power_law_index,
        base_flux=disk.base_flux,
        orientation=disk.orientation,
    )
    if f_emit <= 0.0:
        return 0.0
    i_bol_emit = calculate_lambertian_bolometric_radiance(f_emit)
    shape = float(evaluate_line_profile_hz(nu_emit_hz, line_model))
    return i_bol_emit * shape


def compute_crossing_weights(
    crossings: tuple[DiskCrossing, ...],
    disk: AccretionDiskModel,
) -> list[tuple[DiskCrossing, float]]:
    """Return observer-to-emitter ordered crossings paired with optical-depth transmission weights."""
    if not crossings:
        return []
    if disk.opacity_mode == DiskOpacityMode.OPAQUE:
        return [(crossings[0], 1.0)]
    if disk.opacity_mode == DiskOpacityMode.OPTICALLY_THIN:
        return [(c, 1.0) for c in crossings]
    tau = max(0.0, disk.optical_depth)
    return [(c, math.exp(-k * tau)) for k, c in enumerate(crossings)]


def compute_pixel_spectral_intensity_profile(
    crossings: tuple[DiskCrossing, ...],
    freqs_obs_hz: np.ndarray,
    disk: AccretionDiskModel,
    line_model: SpectralLineModel,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Compute observed specific intensity I_{nu,obs}(nu_obs) across freqs_obs_hz for one pixel.

    Applies Liouville's invariant transfer law I_{nu,obs}(nu_obs) = g^3 * I_{nu,emit}(nu_obs / g)
    to every recorded disk intersection, weighting deeper crossings by exp(-k*tau) without
    double counting or redundant geodesic integration.

    Returns:
        Tuple of 1D arrays (total_i_nu, direct_n0_i_nu, lensed_n1_i_nu, subring_ge2_i_nu).
    """
    n_f = len(freqs_obs_hz)
    tot = np.zeros(n_f, dtype=np.float64)
    d_n0 = np.zeros(n_f, dtype=np.float64)
    l_n1 = np.zeros(n_f, dtype=np.float64)
    s_n2 = np.zeros(n_f, dtype=np.float64)

    weighted = compute_crossing_weights(crossings, disk)
    for crossing, weight in weighted:
        g = crossing.frequency_shift_g
        if g <= 0.0 or weight <= 0.0:
            continue
        i_bol_emit = crossing.emitted_radiance
        if i_bol_emit <= 0.0 and crossing.emitted_flux > 0.0:
            i_bol_emit = calculate_lambertian_bolometric_radiance(crossing.emitted_flux)
        if i_bol_emit <= 0.0:
            continue

        nu_emit = freqs_obs_hz / g
        i_nu_emit = i_bol_emit * evaluate_line_profile_hz(nu_emit, line_model)
        i_nu_obs = weight * (g ** 3) * i_nu_emit

        tot += i_nu_obs
        if crossing.order == 0:
            d_n0 += i_nu_obs
        elif crossing.order == 1:
            l_n1 += i_nu_obs
        else:
            s_n2 += i_nu_obs

    return tot, d_n0, l_n1, s_n2


# ==============================================================================
# 4. SINGLE-RAY SPECTROSCOPY DIAGNOSTIC
# ==============================================================================

@dataclass(frozen=True)
class SpectralRayResult:
    """Detailed single-pixel spectral ray-tracing and Doppler spectroscopy result."""

    ray_result: RayPixelResult
    frequencies_hz: tuple[float, ...]
    energies_kev: tuple[float, ...]
    wavelengths_angstrom: tuple[float, ...]
    total_specific_intensity: tuple[float, ...]
    direct_specific_intensity: tuple[float, ...]
    lensed_specific_intensity: tuple[float, ...]
    subring_specific_intensity: tuple[float, ...]
    shifted_line_peak_hz: float | None
    shifted_line_peak_kev: float | None
    shifted_line_width_hz: float | None
    integrated_bolometric_from_spectrum: float
    liouville_invariant_residual: float


def trace_spectral_ray(
    alpha_rg: float,
    beta_rg: float,
    mass_kg: float,
    a_star: float,
    camera: CameraModel,
    disk: AccretionDiskModel,
    line_model: SpectralLineModel | None = None,
    band: SpectralBandConfig | None = None,
) -> SpectralRayResult:
    """Trace one null ray and compute its full observer-frame spectrum and invariants."""
    lm = line_model if line_model is not None else SpectralLineModel()
    bd = band if band is not None else SpectralBandConfig()
    validate_supported_observer_distance_rg(camera.distance_rg)

    ray = trace_single_imaging_ray(
        alpha_rg=alpha_rg,
        beta_rg=beta_rg,
        mass_kg=mass_kg,
        a_star=a_star,
        camera=camera,
        disk=disk,
    )

    freqs_hz = bd.build_frequency_grid()
    tot, d_n0, l_n1, s_n2 = compute_pixel_spectral_intensity_profile(
        crossings=ray.crossings,
        freqs_obs_hz=freqs_hz,
        disk=disk,
        line_model=lm,
    )

    energies_kev = freqs_hz / KEV_TO_HZ
    wavelengths_a = (SPEED_OF_LIGHT / freqs_hz) * 1.0e10

    g_prim = ray.frequency_shift_g
    shifted_peak_hz = (g_prim * lm.rest_frequency_hz) if g_prim is not None else None
    shifted_peak_kev = (shifted_peak_hz / KEV_TO_HZ) if shifted_peak_hz is not None else None
    shifted_width_hz = (g_prim * lm.line_width_hz) if g_prim is not None else None
    int_bol = float(np.trapezoid(tot, freqs_hz))

    # Verify I_nu / nu^3 invariance at shifted peak frequency for primary hit
    liouville_res = 0.0
    if ray.crossings and g_prim is not None and g_prim > 0.0:
        c0 = ray.crossings[0]
        i_emit_base = calculate_lambertian_bolometric_radiance(c0.emitted_flux)
        nu_e0 = lm.rest_frequency_hz
        nu_o0 = g_prim * nu_e0
        i_emit_0 = i_emit_base * float(evaluate_line_profile_hz(nu_e0, lm))
        i_obs_0 = calculate_monochromatic_intensity(
            nu_obs_hz=nu_o0,
            g_factor=g_prim,
            nu_emit_profile=lambda nu_e: i_emit_base * float(evaluate_line_profile_hz(nu_e, lm)),
        )
        inv_emit = i_emit_0 / (nu_e0 ** 3)
        inv_obs = i_obs_0 / (nu_o0 ** 3)
        liouville_res = abs(inv_obs - inv_emit) / max(1e-30, inv_emit)

    return SpectralRayResult(
        ray_result=ray,
        frequencies_hz=tuple(float(x) for x in freqs_hz),
        energies_kev=tuple(float(x) for x in energies_kev),
        wavelengths_angstrom=tuple(float(x) for x in wavelengths_a),
        total_specific_intensity=tuple(float(x) for x in tot),
        direct_specific_intensity=tuple(float(x) for x in d_n0),
        lensed_specific_intensity=tuple(float(x) for x in l_n1),
        subring_specific_intensity=tuple(float(x) for x in s_n2),
        shifted_line_peak_hz=shifted_peak_hz,
        shifted_line_peak_kev=shifted_peak_kev,
        shifted_line_width_hz=shifted_width_hz,
        integrated_bolometric_from_spectrum=int_bol,
        liouville_invariant_residual=liouville_res,
    )


# ==============================================================================
# 5. BOUNDED 3D SPECTRAL IMAGE CUBE & OBSERVER-FRAME SPECTRUM
# ==============================================================================

def _encode_rgba_png(width: int, height: int, rgba_bytes: bytearray) -> str | None:
    try:
        raw_scanlines = bytearray()
        stride = width * 4
        for row in range(height):
            raw_scanlines.append(0)
            raw_scanlines.extend(rgba_bytes[row * stride : (row + 1) * stride])
        compressed = zlib.compress(bytes(raw_scanlines), level=6)

        def chunk(tag: bytes, data: bytes) -> bytes:
            length = len(data).to_bytes(4, "big")
            crc = zlib.crc32(tag + data).to_bytes(4, "big")
            return length + tag + data + crc

        ihdr = (
            width.to_bytes(4, "big")
            + height.to_bytes(4, "big")
            + (8).to_bytes(1, "big")
            + (6).to_bytes(1, "big")
            + (0).to_bytes(1, "big")
            + (0).to_bytes(1, "big")
            + (0).to_bytes(1, "big")
        )
        png_bytes = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")
        return "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")
    except Exception:
        return None


def _spectral_slice_png(
    slice_matrix: np.ndarray,
    status_matrix: list[list[str]],
    max_val: float,
) -> str | None:
    ny, nx = slice_matrix.shape
    rgba = bytearray(nx * ny * 4)
    scale = max(1e-30, max_val)
    idx = 0
    for r in range(ny):
        for c in range(nx):
            st = status_matrix[r][c]
            val = float(slice_matrix[r, c])
            if st == ImagePixelStatus.SHADOW.value:
                rv, gv, bv = 0, 0, 0
            elif val <= 0.0:
                rv, gv, bv = 7, 10, 20
            else:
                # Inferno-like spectral brightness colormap
                t = math.pow(min(1.0, max(0.0, val / scale)), 0.42)
                rv = int(min(255, 255 * math.pow(t, 0.58)))
                gv = int(min(255, 225 * math.pow(t, 1.35)))
                bv = int(min(255, 255 * (0.28 * (1.0 - t) + 0.72 * math.pow(t, 2.8))))
            rgba[idx] = rv
            rgba[idx + 1] = gv
            rgba[idx + 2] = bv
            rgba[idx + 3] = 255
            idx += 4
    return _encode_rgba_png(nx, ny, rgba)


def _redshift_png(
    redshift_matrix: list[list[float | None]],
    status_matrix: list[list[str]],
) -> str | None:
    ny = len(status_matrix)
    nx = len(status_matrix[0]) if ny > 0 else 0
    rgba = bytearray(nx * ny * 4)
    idx = 0
    for r in range(ny):
        for c in range(nx):
            st = status_matrix[r][c]
            g = redshift_matrix[r][c]
            if st == ImagePixelStatus.SHADOW.value:
                rv, gv, bv = 0, 0, 0
            elif g is None:
                rv, gv, bv = 7, 10, 20
            elif g >= 1.0:
                t = min(1.0, (g - 1.0) / 0.65)
                rv = int(230 - 150 * t)
                gv = int(240 - 40 * t)
                bv = 255
            else:
                t = min(1.0, (1.0 - g) / 0.65)
                rv = 255
                gv = int(215 - 145 * t)
                bv = int(170 - 150 * t)
            rgba[idx] = rv
            rgba[idx + 1] = gv
            rgba[idx + 2] = bv
            rgba[idx + 3] = 255
            idx += 4
    return _encode_rgba_png(nx, ny, rgba)


@dataclass(frozen=True)
class SpectralCubeResult:
    """Complete Day 16 relativistic spectral cube and observer-frame spectroscopy result.

    Note on Radiometric Integrals:
      - `integrated_bolometric_matrix` and `integrated_observed_flux` compute band-limited
        trapezoidal integrals over [frequencies_hz[0], frequencies_hz[-1]]. They converge to
        `bolometric_model_matrix` (Day 15 g^4 * F_emit / pi) ONLY for pure normalized line
        emission (bolometric_consistent=True, line_amplitude=1, continuum_amplitude=0) when
        the configured bandpass spans the shifted line profile without truncation.
    """

    mass_kg: float
    a_star: float
    inclination_deg: float
    distance_rg: float
    nx: int
    ny: int
    num_bins: int
    alphas: tuple[float, ...]
    betas: tuple[float, ...]
    frequencies_hz: tuple[float, ...]
    energies_kev: tuple[float, ...]
    wavelengths_angstrom: tuple[float, ...]
    active_bin_index: int
    active_frequency_hz: float
    active_energy_kev: float
    spectral_cube: list[list[list[float]]]
    redshift_matrix: list[list[float | None]]
    disk_radius_matrix: list[list[float | None]]
    status_matrix: list[list[str]]
    order_matrix: list[list[int | None]]
    integrated_bolometric_matrix: list[list[float]]
    bolometric_model_matrix: list[list[float]]
    flux_density_spectrum: tuple[float, ...]
    screen_flux_spectrum: tuple[float, ...]
    direct_flux_spectrum: tuple[float, ...]
    lensed_flux_spectrum: tuple[float, ...]
    subring_flux_spectrum: tuple[float, ...]
    integrated_observed_flux: float
    peak_observed_energy_kev: float
    min_frequency_shift: float | None
    max_frequency_shift: float | None
    red_wing_flux_fraction: float
    blue_wing_flux_fraction: float
    shadow_pixel_fraction: float
    disk_pixel_fraction: float
    solid_angle_pixel_sr: float
    render_time_seconds: float
    active_slice_png_base64: str | None
    redshift_map_png_base64: str | None
    line_model: SpectralLineModel


def render_spectral_cube(
    mass_kg: float = 1.98847e31,
    a_star: float = 0.9,
    camera: CameraModel | None = None,
    disk: AccretionDiskModel | None = None,
    line_model: SpectralLineModel | None = None,
    band: SpectralBandConfig | None = None,
    nx: int = 32,
    ny: int = 32,
    generate_png: bool = True,
    progress_callback: Callable[[float], None] | None = None,
    cancel_token: Any | None = None,
    max_workers: int = 8,
) -> SpectralCubeResult:
    """Compute a 3D frequency-resolved spectral image cube and integrated spectrum.

    Traces all N_x * N_y Kerr null geodesics ONCE and evaluates the observer-frame
    spectral transfer across all frequency bins using cached intersection records
    (r_disk, g, lensing_order), preventing redundant ODE integrations.
    """
    t0 = time.time()
    spin = validate_kerr_spin(a_star)
    cam = camera if camera is not None else CameraModel()
    validate_supported_observer_distance_rg(cam.distance_rg)
    dsk = disk if disk is not None else AccretionDiskModel()
    lm = line_model if line_model is not None else SpectralLineModel()
    bd = band if band is not None else SpectralBandConfig()

    if nx < MIN_SPECTRAL_RESOLUTION or ny < MIN_SPECTRAL_RESOLUTION or nx > MAX_SPECTRAL_RESOLUTION or ny > MAX_SPECTRAL_RESOLUTION:
        raise ValueError(
            f"Spectral image dimensions must be within [{MIN_SPECTRAL_RESOLUTION}, {MAX_SPECTRAL_RESOLUTION}], got ({nx}, {ny})."
        )
    if nx * ny * bd.num_bins > MAX_SPECTRAL_VOXELS:
        raise ValueError(
            f"Total spectral voxels {nx * ny * bd.num_bins} exceeds bounded limit {MAX_SPECTRAL_VOXELS}."
        )

    alphas = np.linspace(cam.alpha_min_rg, cam.alpha_max_rg, nx)
    betas = np.linspace(cam.beta_max_rg, cam.beta_min_rg, ny)
    freqs_hz = bd.build_frequency_grid()
    energies_kev = freqs_hz / KEV_TO_HZ
    wavelengths_a = (SPEED_OF_LIGHT / freqs_hz) * 1.0e10

    # 1. Single-pass vacuum null geodesic integration across screen pixels
    all_rows: list[list[RayPixelResult]] = [[] for _ in range(ny)]

    def trace_row(row_idx: int) -> tuple[int, list[RayPixelResult]]:
        if cancel_token is not None and cancel_token.is_set():
            raise InterruptedError("Spectral rendering cancelled by user.")
        b_val = float(betas[row_idx])
        row_pixels = [
            trace_single_imaging_ray(float(a_val), b_val, mass_kg, spin, cam, dsk)
            for a_val in alphas
        ]
        return row_idx, row_pixels

    completed = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(trace_row, r) for r in range(ny)]
        for fut in futures:
            if cancel_token is not None and cancel_token.is_set():
                raise InterruptedError("Spectral rendering cancelled by user.")
            r_idx, r_pix = fut.result()
            all_rows[r_idx] = r_pix
            completed += 1
            if progress_callback is not None:
                progress_callback(0.85 * (completed / ny))

    # 2. Vectorized spectral evaluation over cached crossings (zero redundant geodesics)
    cube = np.zeros((bd.num_bins, ny, nx), dtype=np.float64)
    spec_total = np.zeros(bd.num_bins, dtype=np.float64)
    spec_direct = np.zeros(bd.num_bins, dtype=np.float64)
    spec_lensed = np.zeros(bd.num_bins, dtype=np.float64)
    spec_subring = np.zeros(bd.num_bins, dtype=np.float64)

    redshift_matrix: list[list[float | None]] = []
    radius_matrix: list[list[float | None]] = []
    status_matrix: list[list[str]] = []
    order_matrix: list[list[int | None]] = []
    bolometric_model_matrix: list[list[float]] = []

    shadow_cnt = 0
    disk_cnt = 0
    valid_g: list[float] = []

    for r_idx in range(ny):
        row_z: list[float | None] = []
        row_r: list[float | None] = []
        row_s: list[str] = []
        row_o: list[int | None] = []
        row_bm: list[float] = []
        for c_idx in range(nx):
            p = all_rows[r_idx][c_idx]
            row_z.append(p.frequency_shift_g)
            row_r.append(p.disk_radius_rg)
            row_s.append(p.status.value)
            row_o.append(p.dominant_order)
            row_bm.append(p.observed_bolometric_intensity)

            if p.status == ImagePixelStatus.SHADOW:
                shadow_cnt += 1
            elif p.status in (
                ImagePixelStatus.DISK_PRIMARY,
                ImagePixelStatus.DISK_SECONDARY,
                ImagePixelStatus.DISK_TERTIARY,
                ImagePixelStatus.DISK_HIGHER_ORDER,
            ):
                disk_cnt += 1
            if p.frequency_shift_g is not None:
                valid_g.append(p.frequency_shift_g)

            if p.crossings:
                tot_i, d_i, l_i, s_i = compute_pixel_spectral_intensity_profile(
                    crossings=p.crossings,
                    freqs_obs_hz=freqs_hz,
                    disk=dsk,
                    line_model=lm,
                )
                cube[:, r_idx, c_idx] = tot_i
                spec_total += tot_i
                spec_direct += d_i
                spec_lensed += l_i
                spec_subring += s_i

        redshift_matrix.append(row_z)
        radius_matrix.append(row_r)
        status_matrix.append(row_s)
        order_matrix.append(row_o)
        bolometric_model_matrix.append(row_bm)

    if progress_callback is not None:
        progress_callback(0.95)

    # 3. Solid-angle integration over celestial screen:
    # dOmega = (d_alpha_phys / D) * (d_beta_phys / D) = (1 / distance_rg^2) * d_alpha_rg * d_beta_rg
    d_alpha_rg = float(alphas[1] - alphas[0]) if nx > 1 else 1.0
    d_beta_rg = float(abs(betas[0] - betas[1])) if ny > 1 else 1.0
    d_area_rg2 = d_alpha_rg * d_beta_rg
    solid_angle_pixel_sr = d_area_rg2 / (cam.distance_rg ** 2)

    screen_flux_spectrum = spec_total * d_area_rg2
    flux_density_spectrum = spec_total * solid_angle_pixel_sr
    direct_flux_spectrum = spec_direct * solid_angle_pixel_sr
    lensed_flux_spectrum = spec_lensed * solid_angle_pixel_sr
    subring_flux_spectrum = spec_subring * solid_angle_pixel_sr

    # Band-limited frequency integration over [freq_min_hz, freq_max_hz]
    # (Equals true bolometric g^4 * I_bol_emit only when A_line=1, A_cont=0 and band spans shifted line)
    integrated_observed_flux = float(np.trapezoid(flux_density_spectrum, freqs_hz))
    int_bol_grid = np.trapezoid(cube, freqs_hz, axis=0)
    integrated_bolometric_matrix = [
        [float(int_bol_grid[r, c]) for c in range(nx)]
        for r in range(ny)
    ]

    # Active slice & spectral line wing diagnostics
    target_freq = bd.active_frequency_hz if bd.active_frequency_hz is not None else lm.rest_frequency_hz
    active_idx = int(np.argmin(np.abs(freqs_hz - target_freq)))
    peak_idx = int(np.argmax(flux_density_spectrum))
    peak_obs_kev = float(energies_kev[peak_idx])

    red_mask = freqs_hz < lm.rest_frequency_hz
    blue_mask = freqs_hz >= lm.rest_frequency_hz
    red_flux = float(np.trapezoid(flux_density_spectrum[red_mask], freqs_hz[red_mask])) if np.sum(red_mask) >= 2 else 0.0
    blue_flux = float(np.trapezoid(flux_density_spectrum[blue_mask], freqs_hz[blue_mask])) if np.sum(blue_mask) >= 2 else 0.0
    tot_wb = red_flux + blue_flux
    red_frac = (red_flux / tot_wb) if tot_wb > 0.0 else 0.0
    blue_frac = (blue_flux / tot_wb) if tot_wb > 0.0 else 0.0

    # PNG renderings
    active_png = None
    redshift_png = None
    if generate_png:
        cube_max = float(np.max(cube)) if cube.size > 0 else 1.0
        active_png = _spectral_slice_png(cube[active_idx], status_matrix, cube_max)
        redshift_png = _redshift_png(redshift_matrix, status_matrix)

    spectral_cube_list = [
        [[float(cube[k, r, c]) for c in range(nx)] for r in range(ny)]
        for k in range(bd.num_bins)
    ]

    if progress_callback is not None:
        progress_callback(1.0)

    return SpectralCubeResult(
        mass_kg=mass_kg,
        a_star=spin,
        inclination_deg=math.degrees(cam.inclination_rad),
        distance_rg=cam.distance_rg,
        nx=nx,
        ny=ny,
        num_bins=bd.num_bins,
        alphas=tuple(float(a) for a in alphas),
        betas=tuple(float(b) for b in betas),
        frequencies_hz=tuple(float(f) for f in freqs_hz),
        energies_kev=tuple(float(e) for e in energies_kev),
        wavelengths_angstrom=tuple(float(w) for w in wavelengths_a),
        active_bin_index=active_idx,
        active_frequency_hz=float(freqs_hz[active_idx]),
        active_energy_kev=float(energies_kev[active_idx]),
        spectral_cube=spectral_cube_list,
        redshift_matrix=redshift_matrix,
        disk_radius_matrix=radius_matrix,
        status_matrix=status_matrix,
        order_matrix=order_matrix,
        integrated_bolometric_matrix=integrated_bolometric_matrix,
        bolometric_model_matrix=bolometric_model_matrix,
        flux_density_spectrum=tuple(float(x) for x in flux_density_spectrum),
        screen_flux_spectrum=tuple(float(x) for x in screen_flux_spectrum),
        direct_flux_spectrum=tuple(float(x) for x in direct_flux_spectrum),
        lensed_flux_spectrum=tuple(float(x) for x in lensed_flux_spectrum),
        subring_flux_spectrum=tuple(float(x) for x in subring_flux_spectrum),
        integrated_observed_flux=integrated_observed_flux,
        peak_observed_energy_kev=peak_obs_kev,
        min_frequency_shift=min(valid_g) if valid_g else None,
        max_frequency_shift=max(valid_g) if valid_g else None,
        red_wing_flux_fraction=red_frac,
        blue_wing_flux_fraction=blue_frac,
        shadow_pixel_fraction=shadow_cnt / (nx * ny),
        disk_pixel_fraction=disk_cnt / (nx * ny),
        solid_angle_pixel_sr=solid_angle_pixel_sr,
        render_time_seconds=round(time.time() - t0, 4),
        active_slice_png_base64=active_png,
        redshift_map_png_base64=redshift_png,
        line_model=lm,
    )

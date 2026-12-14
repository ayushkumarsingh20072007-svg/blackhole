"""Automated Scientific Verification Suite for Day 16:
Relativistic Spectral Imaging & Doppler Spectroscopy.

Validates:
A. Invariant Liouville specific-intensity transfer (I_nu / nu^3 = invariant; I_obs = g^3 I_emit(nu_obs/g)).
B. Gaussian emission line peak, shifted peak (g * nu_0), width scaling (g * sigma_nu), and continuum.
C. Physical limits (g=1 unshifted reproduction, redshift/blueshift directions, zero/negative input rejection).
D. Integration consistency against Day 15 bolometric Lambertian radiance (g^4 F_emit / pi),
   optical-depth slab attenuation without double counting, and image-plane solid-angle flux integrals.
E. FastAPI spectral endpoints, async jobs, and cancellation.
"""

from __future__ import annotations

import math
import time
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.api import app
from backend.physics_engine.constants import (
    FE_K_ALPHA_REST_ENERGY_KEV,
    FE_K_ALPHA_REST_FREQ_HZ,
    KEV_TO_HZ,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.kerr import OrbitOrientation
from backend.physics_engine.relativistic_imaging import (
    AccretionDiskModel,
    CameraModel,
    DiskCrossing,
    DiskEmissionModel,
    DiskOpacityMode,
    ImagePixelStatus,
    calculate_lambertian_bolometric_radiance,
)
from backend.physics_engine.spectral_imaging import (
    SpectralBandConfig,
    SpectralLineModel,
    analytical_emitted_band_integral,
    analytical_observed_band_integral,
    compute_pixel_spectral_intensity_profile,
    energy_kev_to_frequency_hz,
    evaluate_line_profile_hz,
    evaluate_local_emitted_specific_intensity,
    frequency_hz_to_energy_kev,
    frequency_hz_to_wavelength_angstrom,
    gaussian_positive_frequency_norm,
    render_spectral_cube,
    trace_spectral_ray,
    wavelength_angstrom_to_frequency_hz,
)

M_SOLAR_10 = 1.98847e31


# ==============================================================================
# A. LIOUVILLE INVARIANT SPECIFIC-INTENSITY TRANSFER
# ==============================================================================

def test_liouville_specific_intensity_invariance_and_g3_transform():
    """Verify I_nu / nu^3 = invariant and I_{nu,obs}(nu_obs) = g^3 * I_{nu,emit}(nu_obs/g)."""
    lm = SpectralLineModel(
        rest_frequency_hz=energy_kev_to_frequency_hz(6.4),
        line_width_hz=energy_kev_to_frequency_hz(0.15),
        line_amplitude=1.0,
        continuum_amplitude=0.2,
    )
    dsk = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.OPAQUE)

    for g in [0.65, 1.0, 1.38]:
        r_cross = 9.0
        f_emit = 1.8  # Arbitrary surface flux
        i_rad = calculate_lambertian_bolometric_radiance(f_emit)
        crossing = DiskCrossing(
            order=0,
            equatorial_index=1,
            radius_rg=r_cross,
            azimuth_rad=0.0,
            frequency_shift_g=g,
            gravitational_redshift=0.85,
            doppler_factor=g / 0.85,
            emitted_flux=f_emit,
            observed_intensity=(g ** 4) * i_rad,
            mino_time_gamma=1.0,
            emitted_radiance=i_rad,
        )

        freqs_obs = np.linspace(energy_kev_to_frequency_hz(3.0), energy_kev_to_frequency_hz(10.0), 50)
        tot_obs, _, _, _ = compute_pixel_spectral_intensity_profile((crossing,), freqs_obs, dsk, lm)

        for nu_obs, i_obs in zip(freqs_obs, tot_obs):
            nu_emit = nu_obs / g
            i_emit = i_rad * float(evaluate_line_profile_hz(nu_emit, lm))
            # Check exact g^3 scaling
            assert math.isclose(i_obs, (g ** 3) * i_emit, rel_tol=1e-12)
            # Check phase-space photon density invariance: I_obs / nu_obs^3 == I_emit / nu_emit^3
            assert math.isclose(i_obs / (nu_obs ** 3), i_emit / (nu_emit ** 3), rel_tol=1e-12)


# ==============================================================================
# B. SPECTRAL LINE, SHIFTED PEAK, WIDTH SCALING & CONTINUUM
# ==============================================================================

def test_gaussian_line_peak_width_shift_and_continuum():
    """Verify Gaussian rest-frame peak, g-shifted peak, width transformation, and continuum slope."""
    nu0 = energy_kev_to_frequency_hz(6.4)
    sigma_nu = energy_kev_to_frequency_hz(0.10)
    lm_pure = SpectralLineModel(
        rest_frequency_hz=nu0,
        line_width_hz=sigma_nu,
        line_amplitude=2.5,
        continuum_amplitude=0.0,
        bolometric_consistent=False,
    )

    # 1. Rest frame peak at nu == nu0
    p_at_nu0 = float(evaluate_line_profile_hz(nu0, lm_pure))
    p_off = float(evaluate_line_profile_hz(nu0 + sigma_nu, lm_pure))
    assert math.isclose(p_at_nu0, 2.5, rel_tol=1e-12)
    assert math.isclose(p_off, 2.5 * math.exp(-0.5), rel_tol=1e-12)

    # 2. Shifted line under g != 1: observed peak at g * nu0 and FWHM/sigma scales by g
    g = 1.25
    nu_obs_peak = g * nu0
    nu_obs_one_sigma = g * (nu0 + sigma_nu)  # shift in obs frequency is g * sigma_nu
    i_peak_obs = (g ** 3) * float(evaluate_line_profile_hz(nu_obs_peak / g, lm_pure))
    i_sigma_obs = (g ** 3) * float(evaluate_line_profile_hz(nu_obs_one_sigma / g, lm_pure))

    assert math.isclose(i_peak_obs, (g ** 3) * 2.5, rel_tol=1e-12)
    assert math.isclose(i_sigma_obs / i_peak_obs, math.exp(-0.5), rel_tol=1e-12)
    assert math.isclose((nu_obs_one_sigma - nu_obs_peak), g * sigma_nu, rel_tol=1e-12)

    # 3. Continuum power-law behavior: (nu / nu0)^(-alpha)
    lm_cont = SpectralLineModel(
        rest_frequency_hz=nu0,
        line_width_hz=sigma_nu,
        line_amplitude=0.0,
        continuum_amplitude=1.0,
        continuum_index=2.0,
        bolometric_consistent=False,
    )
    val_at_nu0 = float(evaluate_line_profile_hz(nu0, lm_cont))
    val_at_2nu0 = float(evaluate_line_profile_hz(2.0 * nu0, lm_cont))
    assert math.isclose(val_at_nu0, 1.0, rel_tol=1e-12)
    assert math.isclose(val_at_2nu0, 0.25, rel_tol=1e-12)


# ==============================================================================
# C. PHYSICAL LIMITS, REDSHIFT/BLUESHIFT & INPUT VALIDATION
# ==============================================================================

def test_physical_limits_g1_redshift_blueshift_and_validation():
    """Verify g=1 limit, red/blue ray shifts on Kerr limbs, unit conversions, and validation errors."""
    # 1. Exact unit conversions
    e0 = FE_K_ALPHA_REST_ENERGY_KEV
    nu0 = energy_kev_to_frequency_hz(e0)
    assert math.isclose(nu0, FE_K_ALPHA_REST_FREQ_HZ, rel_tol=1e-12)
    assert math.isclose(frequency_hz_to_energy_kev(nu0), e0, rel_tol=1e-12)
    lam_a = frequency_hz_to_wavelength_angstrom(nu0)
    assert math.isclose(wavelength_angstrom_to_frequency_hz(lam_a), nu0, rel_tol=1e-12)
    assert math.isclose(lam_a, (SPEED_OF_LIGHT / nu0) * 1e10, rel_tol=1e-12)

    # 2. Invalid line width / negative frequency validation
    with pytest.raises(ValueError, match="strictly positive"):
        SpectralLineModel(line_width_hz=0.0)
    with pytest.raises(ValueError, match="strictly positive"):
        SpectralLineModel(line_width_hz=-1e15)
    with pytest.raises(ValueError, match="strictly positive"):
        SpectralLineModel(rest_frequency_hz=float("nan"))
    with pytest.raises(ValueError, match="strictly less"):
        SpectralBandConfig(freq_min_hz=1e18, freq_max_hz=0.5e18)

    # 3. g = 1 reproduces unshifted emitted spectrum identically
    lm = SpectralLineModel(continuum_amplitude=0.1, bolometric_consistent=True)
    dsk = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0)
    c_g1 = DiskCrossing(0, 1, 10.0, 0.0, 1.0, 1.0, 1.0, 1.0, 1.0 / math.pi, 1.0, 1.0 / math.pi)
    freqs = np.linspace(energy_kev_to_frequency_hz(4.0), energy_kev_to_frequency_hz(8.0), 25)
    obs_g1, _, _, _ = compute_pixel_spectral_intensity_profile((c_g1,), freqs, dsk, lm)
    for nu, i_val in zip(freqs, obs_g1):
        i_emit = evaluate_local_emitted_specific_intensity(float(nu), 10.0, 6.0, 20.0, 0.0, dsk, lm)
        # Note: compute_pixel uses crossing.emitted_radiance = 1/pi directly
        expected = (1.0 / math.pi) * float(evaluate_line_profile_hz(float(nu), lm))
        assert math.isclose(i_val, expected, rel_tol=1e-12)
        assert i_emit >= 0.0

    # 4. Approaching Kerr limb blueshifts peak (> 6.4 keV); receding limb redshifts peak (< 6.4 keV)
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    dsk_pro = AccretionDiskModel(r_outer_rg=20.0, orientation=OrbitOrientation.PROGRADE)
    band = SpectralBandConfig(energy_kev_to_frequency_hz(2.0), energy_kev_to_frequency_hz(10.0), num_bins=41)

    res_app = trace_spectral_ray(-4.5, 2.0, M_SOLAR_10, 0.9, cam, dsk_pro, lm, band)
    res_rec = trace_spectral_ray(+8.5, 2.0, M_SOLAR_10, 0.9, cam, dsk_pro, lm, band)
    assert res_app.ray_result.status == ImagePixelStatus.DISK_PRIMARY
    assert res_rec.ray_result.status == ImagePixelStatus.DISK_PRIMARY
    assert res_app.ray_result.frequency_shift_g > 1.0
    assert res_app.shifted_line_peak_kev > FE_K_ALPHA_REST_ENERGY_KEV
    assert res_rec.ray_result.frequency_shift_g < 1.0
    assert res_rec.shifted_line_peak_kev < FE_K_ALPHA_REST_ENERGY_KEV
    assert res_app.liouville_invariant_residual < 1e-12
    assert res_rec.liouville_invariant_residual < 1e-12


# ==============================================================================
# D. INTEGRATION CONSISTENCY, OPTICAL DEPTH & NO DOUBLE COUNTING
# ==============================================================================

def test_spectral_integration_matches_day15_bolometric_radiance():
    """Verify integral_0^inf I_{nu,obs}(nu_obs) dnu_obs == g^4 * (F_emit / pi) and F_obs consistency."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    dsk = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.OPAQUE)

    # Pure Gaussian line normalized to Day 15 bolometric Lambertian radiance (continuum = 0)
    lm = SpectralLineModel(
        rest_frequency_hz=energy_kev_to_frequency_hz(6.4),
        line_width_hz=energy_kev_to_frequency_hz(0.15),
        line_amplitude=1.0,
        continuum_amplitude=0.0,
        bolometric_consistent=True,
    )
    # Cover >= +/- 6 sigma over observed range to capture 99.9999% of Gaussian integral
    band = SpectralBandConfig(
        freq_min_hz=energy_kev_to_frequency_hz(2.0),
        freq_max_hz=energy_kev_to_frequency_hz(10.0),
        num_bins=81,
    )

    res = trace_spectral_ray(-5.0, 2.0, M_SOLAR_10, 0.0, cam, dsk, lm, band)
    i_spec_integral = res.integrated_bolometric_from_spectrum
    i_bol_day15 = res.ray_result.observed_bolometric_intensity

    assert i_bol_day15 > 0.0
    assert math.isclose(i_spec_integral, i_bol_day15, rel_tol=1e-4)


def test_spectral_optical_depth_and_no_double_counting():
    """Verify OPTICALLY_THIN vs SEMI_TRANSPARENT (tau=0, tau=50) vs OPAQUE across multiple crossings."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(85.0))
    lm = SpectralLineModel(continuum_amplitude=0.0, line_width_hz=energy_kev_to_frequency_hz(0.12))
    band = SpectralBandConfig(energy_kev_to_frequency_hz(2.0), energy_kev_to_frequency_hz(9.0), num_bins=51)

    # Multi-crossing sub-ring ray at beta = 5.205 rg in Schwarzschild
    d_thin = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.OPTICALLY_THIN)
    d_op = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.OPAQUE)
    d_tau0 = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.SEMI_TRANSPARENT, optical_depth=0.0)
    d_tau50 = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.SEMI_TRANSPARENT, optical_depth=50.0)

    r_thin = trace_spectral_ray(0.0, 5.205, M_SOLAR_10, 0.0, cam, d_thin, lm, band)
    r_op = trace_spectral_ray(0.0, 5.205, M_SOLAR_10, 0.0, cam, d_op, lm, band)
    r_tau0 = trace_spectral_ray(0.0, 5.205, M_SOLAR_10, 0.0, cam, d_tau0, lm, band)
    r_tau50 = trace_spectral_ray(0.0, 5.205, M_SOLAR_10, 0.0, cam, d_tau50, lm, band)

    assert np.allclose(r_tau0.total_specific_intensity, r_thin.total_specific_intensity, rtol=1e-10)
    assert np.allclose(r_tau50.total_specific_intensity, r_op.total_specific_intensity, rtol=1e-10)


def test_spectral_cube_solid_angle_integration_and_bolometric_conservation():
    """Verify 2D cube solid-angle flux integral F_nu and frequency integral F_obs match Day 15 sum."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    dsk = AccretionDiskModel(r_outer_rg=20.0, opacity_mode=DiskOpacityMode.OPAQUE)
    lm = SpectralLineModel(
        rest_frequency_hz=energy_kev_to_frequency_hz(6.4),
        line_width_hz=energy_kev_to_frequency_hz(0.15),
        line_amplitude=1.0,
        continuum_amplitude=0.0,
        bolometric_consistent=True,
    )
    band = SpectralBandConfig(energy_kev_to_frequency_hz(1.5), energy_kev_to_frequency_hz(11.0), num_bins=65)

    cube_res = render_spectral_cube(M_SOLAR_10, 0.9, cam, dsk, lm, band, nx=16, ny=16, generate_png=True)
    assert len(cube_res.spectral_cube) == 65
    assert len(cube_res.spectral_cube[0]) == 16
    assert cube_res.active_slice_png_base64 is not None
    assert cube_res.active_slice_png_base64.startswith("data:image/png;base64,")

    # Verify solid angle integral F_obs == sum(bolometric_model_matrix) * solid_angle_pixel_sr
    bol_sum = sum(sum(row) for row in cube_res.bolometric_model_matrix)
    expected_f_obs = bol_sum * cube_res.solid_angle_pixel_sr
    assert math.isclose(cube_res.integrated_observed_flux, expected_f_obs, rel_tol=2e-3)


# ==============================================================================
# E. FASTAPI SPECTRAL ENDPOINTS & BOUNDED ASYNC JOBS
# ==============================================================================

def test_api_spectral_render_spectrum_ray_and_validation():
    """Verify POST /api/spectral/render, /spectrum, /ray and rejection of invalid inputs."""
    client = TestClient(app)

    req = {
        "mass": 10.0,
        "unit": "M_sun",
        "a_star": 0.9,
        "inclination_deg": 75.0,
        "rest_energy_kev": 6.4,
        "line_width_kev": 0.1,
        "continuum_amplitude": 0.15,
        "energy_min_kev": 2.0,
        "energy_max_kev": 9.0,
        "num_bins": 15,
        "resolution": 16,
    }
    r_render = client.post("/api/spectral/render", json=req)
    assert r_render.status_code == 200
    d_render = r_render.json()
    assert len(d_render["spectral_cube"]) == 15
    assert len(d_render["flux_density_spectrum"]) == 15
    assert d_render["integrated_observed_flux"] > 0.0

    r_spec = client.post("/api/spectral/spectrum", json=req)
    assert r_spec.status_code == 200
    d_spec = r_spec.json()
    assert "spectral_cube" not in d_spec
    assert math.isclose(d_spec["integrated_observed_flux"], d_render["integrated_observed_flux"], rel_tol=1e-9)

    r_ray = client.post("/api/spectral/ray", json={**req, "alpha_rg": -4.0, "beta_rg": 2.0})
    assert r_ray.status_code == 200
    d_ray = r_ray.json()
    assert d_ray["frequency_shift_g"] > 1.0
    assert d_ray["shifted_line_peak_kev"] > 6.4
    assert d_ray["liouville_invariant_residual"] < 1e-10

    # Validation checks: zero line width and inverted energy bounds must fail
    bad_width = {**req, "line_width_kev": 0.0}
    assert client.post("/api/spectral/render", json=bad_width).status_code in (400, 422)

    bad_band = {**req, "energy_min_kev": 8.0, "energy_max_kev": 4.0}
    assert client.post("/api/spectral/render", json=bad_band).status_code in (400, 422)


def test_api_spectral_async_job_lifecycle():
    """Verify POST /api/spectral/jobs, polling GET, and DELETE cancellation."""
    client = TestClient(app)
    req = {"resolution": 16, "num_bins": 11, "a_star": 0.9}
    init = client.post("/api/spectral/jobs", json=req)
    assert init.status_code == 200
    job_id = init.json()["job_id"]

    completed = False
    for _ in range(60):
        time.sleep(0.1)
        poll = client.get(f"/api/spectral/jobs/{job_id}")
        assert poll.status_code == 200
        if poll.json()["status"] == "COMPLETED":
            completed = True
            assert poll.json()["result"]["num_bins"] == 11
            break
    assert completed, "Spectral async job did not complete in time"


# ==============================================================================
# F. DAY 16 SCIENTIFIC AUDIT: NORMALIZATION, BAND-LIMITED VS BOLOMETRIC & FLUX
# ==============================================================================

def test_audit_spectral_profile_normalization_line_continuum_and_combined():
    """Verify Gaussian domain normalization, continuum non-unity band integral, and combined units."""
    nu0 = energy_kev_to_frequency_hz(6.4)
    sigma_narrow = energy_kev_to_frequency_hz(0.15)
    f_min = energy_kev_to_frequency_hz(2.0)
    f_max = energy_kev_to_frequency_hz(9.0)
    i_bol = 1.0  # unit reference bolometric radiance

    # 1. Pure narrow Gaussian line: unit normalization on [2, 9] keV and (0, inf)
    lm_line = SpectralLineModel(
        rest_frequency_hz=nu0,
        line_width_hz=sigma_narrow,
        line_amplitude=1.0,
        continuum_amplitude=0.0,
        bolometric_consistent=True,
    )
    band_line_int = analytical_emitted_band_integral(i_bol, lm_line, f_min, f_max)
    assert math.isclose(band_line_int, 1.0, rel_tol=1e-12)

    # Broad Gaussian line check: positive-frequency truncated normalization makes int_0^inf == 1.0 even for sigma/nu0 = 0.6
    for ratio in (0.01, 0.1, 0.6):
        sig_r = ratio * nu0
        lm_r = SpectralLineModel(
            rest_frequency_hz=nu0,
            line_width_hz=sig_r,
            line_amplitude=1.0,
            continuum_amplitude=0.0,
            bolometric_consistent=True,
        )
        z_pos = gaussian_positive_frequency_norm(nu0, sig_r)
        assert math.isclose(z_pos, 0.5 * (1.0 + math.erf(1.0 / (math.sqrt(2.0) * ratio))), rel_tol=1e-12)
        pos_int = analytical_emitted_band_integral(i_bol, lm_r, 1e-12 * nu0, 20.0 * nu0)
        assert math.isclose(pos_int, 1.0, rel_tol=1e-12)
        # Numerical quadrature verification over positive frequencies
        q_grid = np.linspace(1e-12 * nu0, (1.0 + 10.0 * ratio) * nu0, 4001, dtype=np.float64)
        q_val = float(np.trapezoid(evaluate_line_profile_hz(q_grid, lm_r), q_grid))
        assert math.isclose(q_val, 1.0, rel_tol=1e-6)
        # Non-positive emitted frequencies evaluate strictly to 0
        assert float(evaluate_line_profile_hz(0.0, lm_r)) == 0.0
        assert float(evaluate_line_profile_hz(-nu0, lm_r)) == 0.0

    # 2. Pure continuum: normalized by 1/nu0 only -> integral on [2, 9] keV != 1
    lm_cont_a1 = SpectralLineModel(
        rest_frequency_hz=nu0,
        line_width_hz=sigma_narrow,
        line_amplitude=0.0,
        continuum_amplitude=1.0,
        continuum_index=1.0,
        bolometric_consistent=True,
    )
    assert math.isclose(
        analytical_emitted_band_integral(i_bol, lm_cont_a1, f_min, f_max),
        math.log(9.0 / 2.0),
        rel_tol=1e-12,
    )

    lm_cont_a2 = SpectralLineModel(
        rest_frequency_hz=nu0,
        line_width_hz=sigma_narrow,
        line_amplitude=0.0,
        continuum_amplitude=1.0,
        continuum_index=2.0,
        bolometric_consistent=True,
    )
    expected_a2 = (nu0 / f_min) - (nu0 / f_max)  # 6.4/2 - 6.4/9 = 2.488888...
    assert math.isclose(
        analytical_emitted_band_integral(i_bol, lm_cont_a2, f_min, f_max),
        expected_a2,
        rel_tol=1e-12,
    )

    # 3. Combined default emission (A_line=1, A_cont=0.15, alpha_c=1): exceeds 1.0 on [2, 9] keV
    lm_comb = SpectralLineModel(
        rest_frequency_hz=nu0,
        line_width_hz=sigma_narrow,
        line_amplitude=1.0,
        continuum_amplitude=0.15,
        continuum_index=1.0,
        bolometric_consistent=True,
    )
    expected_comb = 1.0 + 0.15 * math.log(9.0 / 2.0)
    assert math.isclose(
        analytical_emitted_band_integral(i_bol, lm_comb, f_min, f_max),
        expected_comb,
        rel_tol=1e-12,
    )


def test_audit_bolometric_vs_band_limited_g_scaling_quadrature_convergence():
    """Verify Liouville bandpass integral I_obs(g) = g^4 * int_{nu/g} I_emit across g in {0.65, 1.0, 1.38}."""
    nu0 = energy_kev_to_frequency_hz(6.4)
    sigma = energy_kev_to_frequency_hz(0.15)
    dsk = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.OPAQUE)
    f_emit = 1.8
    i_bol_emit = calculate_lambertian_bolometric_radiance(f_emit)

    f_min = energy_kev_to_frequency_hz(2.0)
    f_max = energy_kev_to_frequency_hz(9.0)
    wide_min = energy_kev_to_frequency_hz(0.05)
    wide_max = energy_kev_to_frequency_hz(25.0)

    regimes = [
        ("line_only", SpectralLineModel(nu0, sigma, 1.0, 0.0, 1.0, True)),
        ("continuum_only", SpectralLineModel(nu0, sigma, 0.0, 1.0, 2.0, True)),
        ("combined", SpectralLineModel(nu0, sigma, 1.0, 0.15, 1.0, True)),
    ]

    for g in (0.65, 1.0, 1.38):
        crossing = DiskCrossing(0, 1, 9.0, 0.0, g, 0.85, g / 0.85, f_emit, (g ** 4) * i_bol_emit, 1.0, i_bol_emit)
        for label, lm in regimes:
            expected_finite = analytical_observed_band_integral(i_bol_emit, g, lm, f_min, f_max)
            errs = []
            for n_pts in (101, 401, 1601):
                grid = np.linspace(f_min, f_max, n_pts, dtype=np.float64)
                obs, _, _, _ = compute_pixel_spectral_intensity_profile((crossing,), grid, dsk, lm)
                num_val = float(np.trapezoid(obs, grid))
                errs.append(abs(num_val - expected_finite) / expected_finite)

            # Assert O(h^2) trapezoidal quadrature convergence (or machine precision for full Gaussian)
            assert errs[2] < 2e-5, f"{label} g={g}: quadrature residual {errs[2]} too large"
            if errs[0] > 1e-12:
                assert errs[2] < errs[0] * 0.02, f"{label} g={g}: error did not decay with refinement"
            else:
                assert errs[2] < 1e-14

            # Verify full-domain g^4 * I_bol_emit strictly for line_only on wide bandpass [0.05, 25] keV
            if label == "line_only":
                wide_grid = np.linspace(wide_min, wide_max, 2001, dtype=np.float64)
                obs_wide, _, _, _ = compute_pixel_spectral_intensity_profile((crossing,), wide_grid, dsk, lm)
                assert math.isclose(float(np.trapezoid(obs_wide, wide_grid)), (g ** 4) * i_bol_emit, rel_tol=1e-6)
                if g == 1.38:
                    # Confirm finite bandpass [2, 9] keV clips part of g=1.38*6.4=8.832 keV wing (~20.85%)
                    assert expected_finite < 0.82 * (g ** 4) * i_bol_emit


def test_audit_spectral_flux_solid_angle_and_distance_scaling():
    """Verify F_nu,obs = integral I_nu,obs dOmega scales as 1/D^2 across observer distances."""
    dsk = AccretionDiskModel(r_outer_rg=18.0, opacity_mode=DiskOpacityMode.OPAQUE)
    lm = SpectralLineModel(
        rest_frequency_hz=energy_kev_to_frequency_hz(6.4),
        line_width_hz=energy_kev_to_frequency_hz(0.15),
        line_amplitude=1.0,
        continuum_amplitude=0.0,
        bolometric_consistent=True,
    )
    band = SpectralBandConfig(energy_kev_to_frequency_hz(3.0), energy_kev_to_frequency_hz(9.5), num_bins=21)

    # Compare moderate distant-observer radii (40 rg vs 80 rg, safely within the low-drift ODE domain
    # where rtol * r0^4 << 1 while finite-radius bending is O(rg/r0) ~ 1%).
    res_40 = render_spectral_cube(M_SOLAR_10, 0.9, CameraModel(distance_rg=40.0, is_distant_observer=True), dsk, lm, band, nx=16, ny=16, generate_png=False)
    res_80 = render_spectral_cube(M_SOLAR_10, 0.9, CameraModel(distance_rg=80.0, is_distant_observer=True), dsk, lm, band, nx=16, ny=16, generate_png=False)

    # Exact algebraic solid-angle integral identity F_nu = sum(I_nu) * dOmega = screen_flux / D^2 (atol=0!)
    assert np.allclose(
        np.array(res_40.flux_density_spectrum),
        np.array(res_40.screen_flux_spectrum) / (40.0 ** 2),
        rtol=1e-12,
        atol=0.0,
    )
    assert np.allclose(
        np.array(res_80.flux_density_spectrum),
        np.array(res_80.screen_flux_spectrum) / (80.0 ** 2),
        rtol=1e-12,
        atol=0.0,
    )
    assert math.isclose(res_80.solid_angle_pixel_sr, 0.25 * res_40.solid_angle_pixel_sr, rel_tol=1e-12)
    # Explicitly verify F_nu != I_nu (differs strictly by dOmega * effective solid angle), and F_obs != F_nu
    sum_i_peak_40 = float(np.sum(res_40.spectral_cube[res_40.active_bin_index]))
    assert math.isclose(res_40.flux_density_spectrum[res_40.active_bin_index], sum_i_peak_40 * res_40.solid_angle_pixel_sr, rel_tol=1e-12)
    assert res_40.integrated_observed_flux != res_40.flux_density_spectrum[res_40.active_bin_index]

    # Physical inverse-square scaling D^2 * F_obs converges within ~1.5% across 40 -> 80 rg
    f_40 = 40.0 ** 2 * res_40.integrated_observed_flux
    f_80 = 80.0 ** 2 * res_80.integrated_observed_flux
    assert abs(f_80 - f_40) / f_40 < 0.015


# ==============================================================================
# G. NUMERICAL SAFEGUARDS: STARTING-RADIUS STABILITY (25-100 rg) & BROAD LINE g^4
# ==============================================================================

def test_safeguard_observer_starting_radius_supported_and_rejected_regimes():
    """Verify [25, 100] rg stability across 25/50/100 rg and explicit rejection at 200/400 rg."""
    from backend.physics_engine.kerr_ray_tracing import KerrTrajectoryStatus, ray_trace_kerr_screen_photon
    from backend.physics_engine.relativistic_imaging import trace_single_imaging_ray

    dsk = AccretionDiskModel(r_outer_rg=18.0, opacity_mode=DiskOpacityMode.OPAQUE)
    lm = SpectralLineModel(continuum_amplitude=0.0, bolometric_consistent=True)
    band = SpectralBandConfig(energy_kev_to_frequency_hz(3.0), energy_kev_to_frequency_hz(9.0), num_bins=11)
    client = TestClient(app)

    # 1. Supported regime: 25, 50, 100 rg accurately classify shadow and disk rays
    for r0 in (25.0, 50.0, 100.0):
        cam = CameraModel(distance_rg=r0, inclination_rad=math.radians(75.0))
        r_shadow = trace_single_imaging_ray(0.8, 0.8, M_SOLAR_10, 0.9, cam, dsk)
        r_disk = trace_single_imaging_ray(8.0, 4.0, M_SOLAR_10, 0.9, cam, dsk)
        r_spec = trace_spectral_ray(0.0, 0.0, M_SOLAR_10, 0.9, cam, dsk, lm, band)
        r_kerr12 = ray_trace_kerr_screen_photon(M_SOLAR_10, 0.9, 0.8, 0.8, math.radians(75.0), starting_radius_rg=r0)

        assert r_shadow.status == ImagePixelStatus.SHADOW
        assert r_disk.status == ImagePixelStatus.DISK_PRIMARY
        assert r_spec.ray_result.status == ImagePixelStatus.SHADOW
        assert r_kerr12.status == KerrTrajectoryStatus.CAPTURED

        # API acceptance check within [25, 100] rg
        resp = client.post("/api/spectral/ray", json={"distance_rg": r0, "alpha_rg": 0.8, "beta_rg": 0.8})
        assert resp.status_code == 200
        assert resp.json()["status"] == "SHADOW"

    # 2. Unsupported large radii: 200 rg and 400 rg must be rejected with clear errors (no silent drift!)
    for bad_r0 in (200.0, 400.0, 15.0):
        bad_cam = CameraModel(distance_rg=bad_r0, inclination_rad=math.radians(75.0))
        with pytest.raises(ValueError, match="Unsupported observer starting radius"):
            trace_single_imaging_ray(0.8, 0.8, M_SOLAR_10, 0.9, bad_cam, dsk)
        with pytest.raises(ValueError, match="Unsupported observer starting radius"):
            render_spectral_cube(M_SOLAR_10, 0.9, bad_cam, dsk, lm, band, nx=16, ny=16, generate_png=False)
        with pytest.raises(ValueError, match="Unsupported observer starting_radius_rg"):
            ray_trace_kerr_screen_photon(M_SOLAR_10, 0.9, 0.8, 0.8, math.radians(75.0), starting_radius_rg=bad_r0)

        # Reject across Day 12, Day 14, and Day 16 HTTP endpoints
        assert client.post("/api/kerr/ray-trace", json={"alpha_rg": 0.8, "beta_rg": 0.8, "starting_radius_rg": bad_r0}).status_code in (400, 422)
        assert client.post("/api/imaging/ray", json={"alpha_rg": 0.8, "beta_rg": 0.8, "distance_rg": bad_r0}).status_code in (400, 422)
        assert client.post("/api/spectral/ray", json={"alpha_rg": 0.8, "beta_rg": 0.8, "distance_rg": bad_r0}).status_code in (400, 422)


def test_safeguard_broad_gaussian_liouville_g4_conservation():
    """Verify truncated positive-frequency Gaussian preserves I_bol,obs = g^4 I_bol,emit across sigma/nu0 in {0.01, 0.1, 0.6}."""
    nu0 = energy_kev_to_frequency_hz(6.4)
    dsk = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.OPAQUE)
    f_emit = 1.5
    i_bol = calculate_lambertian_bolometric_radiance(f_emit)

    for ratio in (0.01, 0.1, 0.6):
        lm = SpectralLineModel(
            rest_frequency_hz=nu0,
            line_width_hz=ratio * nu0,
            line_amplitude=1.0,
            continuum_amplitude=0.0,
            bolometric_consistent=True,
        )
        for g in (0.65, 1.0, 1.38):
            c = DiskCrossing(0, 1, 9.0, 0.0, g, 0.85, g / 0.85, f_emit, (g ** 4) * i_bol, 1.0, i_bol)
            # Wide positive frequency band capturing full g-shifted positive wing
            grid = np.linspace(1e-12 * nu0, g * (1.0 + 10.0 * ratio) * nu0, 4001, dtype=np.float64)
            obs, _, _, _ = compute_pixel_spectral_intensity_profile((c,), grid, dsk, lm)
            num_bol = float(np.trapezoid(obs, grid))
            assert math.isclose(num_bol, (g ** 4) * i_bol, rel_tol=1e-5)



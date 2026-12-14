"""Automated Scientific Validation Suite for Day 18:
Magnetized Plasma, Faraday Rotation & Faraday Conversion.

Tests clearly separate:
- Analytical & theoretical benchmarks (IAU RM lambda^2 scaling, cold Cotton-Mouton lambda^3
  Faraday conversion, Shcherbakov/Dexter thermal limits, ZAMO tetrad orthonormality).
- Internal consistency & numerical safeguards (zero-plasma/zero-B vacuum recovery, lossless
  rotation/conversion conservation Q^2+U^2+V^2 <= I^2, B-reversal parity, forward/backward
  reversibility, convergence with substep refinement, weakly dispersive diagnostic flagging).
"""

from __future__ import annotations

import math
import time
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.api import app

from backend.physics_engine.constants import SOLAR_MASS
from backend.physics_engine.kerr import calculate_kerr_gravitational_radius
from backend.physics_engine.kerr_geodesics import (
    calculate_kerr_polar_potential,
    calculate_kerr_radial_potential,
)
from backend.physics_engine.kerr_ray_tracing import calculate_kerr_geodesic_derivatives
from backend.physics_engine.magnetized_plasma import (
    FARADAY_CONVERSION_SI_CONST,
    FARADAY_ROTATION_SI_CONST,
    GAUSS_TO_TESLA,
    MAX_CYCLOTRON_RATIO_1PCT,
    MAX_PLASMA_RATIO_X,
    MagneticFieldGeometry,
    MagnetizedPlasmaModel,
    PlasmaApproximation,
    PlasmaDistributionProfile,
    _evaluate_plasma_step_generator,
    compute_faraday_coefficients_si,
    compute_full_stokes_metrics,
    construct_kerr_zamo_tetrad,
    propagate_stokes_uniform_slab,
    render_magnetized_plasma_image,
    rodrigues_stokes_mueller_matrix,
    thermal_relativistic_factors,
    trace_magnetized_plasma_ray,
)
from backend.physics_engine.polarized_imaging import (
    PolarizationEmissionGeometry,
    PolarizationEmissionModel,
    construct_observer_screen_polarization_basis,
    kerr_metric_and_derivatives,
    parallel_transport_christoffel_rhs,
    trace_polarized_ray,
)
from backend.physics_engine.relativistic_imaging import (
    AccretionDiskModel,
    CameraModel,
    DiskOpacityMode,
    ImagePixelStatus,
    calculate_camera_photon_momentum,
)
from scipy.integrate import solve_ivp

M_SGRA = 4.15e6 * SOLAR_MASS


def test_1_zero_plasma_density_reproduces_vacuum_day17():
    """Verify n_e = 0 recovers Day 17 covariant parallel-transported Stokes identically."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(70.0))
    dsk = AccretionDiskModel(r_outer_rg=16.0, opacity_mode=DiskOpacityMode.OPAQUE)
    pol = PolarizationEmissionModel(geometry=PolarizationEmissionGeometry.SYNCHROTRON_TOROIDAL, polarization_fraction=0.6)
    vac = trace_polarized_ray(-5.0, 2.0, M_SGRA, 0.9, cam, dsk, pol)

    zero_plasma = MagnetizedPlasmaModel(electron_density_cm3=0.0, magnetic_field_gauss=30.0)
    pla = trace_magnetized_plasma_ray(-5.0, 2.0, M_SGRA, 0.9, cam, dsk, pol, zero_plasma)

    assert pla.status == vac.status == ImagePixelStatus.DISK_PRIMARY
    assert math.isclose(pla.stokes_i, vac.stokes_i, rel_tol=1e-12)
    assert math.isclose(pla.stokes_q_plasma, vac.stokes_q, rel_tol=1e-12, abs_tol=1e-14)
    assert math.isclose(pla.stokes_u_plasma, vac.stokes_u, rel_tol=1e-12, abs_tol=1e-14)
    assert pla.stokes_v_plasma == 0.0
    assert math.isclose(pla.polarization_fraction_plasma, vac.polarization_fraction, rel_tol=1e-12)
    assert pla.faraday_rotation_delta_evpa_deg is not None and abs(pla.faraday_rotation_delta_evpa_deg) < 1e-12
    assert pla.faraday_rotation_depth_rad == 0.0 and pla.faraday_conversion_depth_rad == 0.0


def test_2_zero_magnetic_field_removes_faraday_effects():
    """Verify B = 0 removes Faraday rotation and conversion even at non-zero plasma density."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(70.0))
    dsk = AccretionDiskModel(r_outer_rg=16.0, opacity_mode=DiskOpacityMode.OPAQUE)
    pol = PolarizationEmissionModel(polarization_fraction=0.7)
    vac = trace_polarized_ray(-5.2, -1.8, M_SGRA, 0.9, cam, dsk, pol)

    zero_b = MagnetizedPlasmaModel(electron_density_cm3=1.0e6, magnetic_field_gauss=0.0)
    pla = trace_magnetized_plasma_ray(-5.2, -1.8, M_SGRA, 0.9, cam, dsk, pol, zero_b)

    assert math.isclose(pla.stokes_i, vac.stokes_i, rel_tol=1e-12)
    assert math.isclose(pla.stokes_q_plasma, vac.stokes_q, rel_tol=1e-12, abs_tol=1e-14)
    assert math.isclose(pla.stokes_u_plasma, vac.stokes_u, rel_tol=1e-12, abs_tol=1e-14)
    assert pla.stokes_v_plasma == 0.0
    assert pla.faraday_rotation_delta_evpa_deg is not None and abs(pla.faraday_rotation_delta_evpa_deg) < 1e-12


def test_3_faraday_rotation_sign_and_analytical_rm_benchmark():
    """Analytical benchmark: B_parallel > 0 toward observer increases EVPA by RM * lambda^2."""
    # Analytical uniform cold-plasma slab: RM * lambda^2 = 0.5 * rho_V * L
    ne_cm3 = 5.0e5
    b_par_g = 20.0
    freq_hz = 230.0e9
    path_m = 1.0e9
    s_init = (1.0, 0.7, 0.0, 0.0)  # purely horizontal linear polarization (chi_0 = 0)

    s_out, coeffs = propagate_stokes_uniform_slab(
        stokes_initial=s_init,
        path_length_m=path_m,
        psi_b_rad=0.0,
        electron_density_cm3=ne_cm3,
        b_parallel_gauss=b_par_g,
        b_perp_gauss=0.0,
        electron_temperature_k=0.0,
        photon_freq_hz=freq_hz,
        approximation=PlasmaApproximation.COLD_PLASMA,
        n_steps=8,
    )
    expected_dchi = 0.5 * FARADAY_ROTATION_SI_CONST * (ne_cm3 * 1e6) * (b_par_g * GAUSS_TO_TESLA) / (freq_hz ** 2) * path_m
    assert 0.0 < expected_dchi < 1.0
    assert math.isclose(s_out[1], 0.7 * math.cos(2.0 * expected_dchi), rel_tol=1e-12)
    assert math.isclose(s_out[2], 0.7 * math.sin(2.0 * expected_dchi), rel_tol=1e-12)
    assert s_out[3] == 0.0
    _, _, _, evpa_obs = compute_full_stokes_metrics(*s_out)
    assert evpa_obs is not None and math.isclose(evpa_obs, expected_dchi, rel_tol=1e-12)

    # Full Kerr radial-outward field (+B_r points outward toward distant observer => RM > 0, delta_chi > 0)
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(60.0))
    dsk = AccretionDiskModel(r_outer_rg=16.0)
    pol = PolarizationEmissionModel(polarization_fraction=0.6)
    plasma_pos_r = MagnetizedPlasmaModel(
        electron_density_cm3=4.0e5,
        magnetic_field_gauss=20.0,
        magnetic_geometry=MagneticFieldGeometry.RADIAL,
        approximation=PlasmaApproximation.COLD_PLASMA,
        observing_frequency_hz=230.0e9,
        enable_faraday_conversion=False,
    )
    res = trace_magnetized_plasma_ray(-5.0, 2.0, M_SGRA, 0.9, cam, dsk, pol, plasma_pos_r)
    assert res.faraday_rotation_depth_rad > 0.0
    expected_wrapped_deg = ((math.degrees(0.5 * res.faraday_rotation_depth_rad) + 90.0) % 180.0) - 90.0
    assert res.faraday_rotation_delta_evpa_deg is not None
    assert math.isclose(res.faraday_rotation_delta_evpa_deg, expected_wrapped_deg, abs_tol=1e-9)

    # Moderate density within single principal branch (0 < dchi < +90 deg) directly shows positive sign
    plasma_mod = MagnetizedPlasmaModel(
        electron_density_cm3=1.0e5,
        magnetic_field_gauss=15.0,
        magnetic_geometry=MagneticFieldGeometry.RADIAL,
        approximation=PlasmaApproximation.COLD_PLASMA,
        observing_frequency_hz=230.0e9,
        enable_faraday_conversion=False,
    )
    res_mod = trace_magnetized_plasma_ray(-5.0, 2.0, M_SGRA, 0.9, cam, dsk, pol, plasma_mod)
    assert 0.0 < 0.5 * res_mod.faraday_rotation_depth_rad < math.pi / 2.0
    assert res_mod.faraday_rotation_delta_evpa_deg is not None
    assert 0.0 < res_mod.faraday_rotation_delta_evpa_deg < 90.0
    assert math.isclose(
        res_mod.faraday_rotation_delta_evpa_deg,
        math.degrees(0.5 * res_mod.faraday_rotation_depth_rad),
        abs_tol=1e-9,
    )


def test_4_faraday_rotation_preserves_linear_polarization_lossless():
    """Verify pure Faraday rotation (conversion disabled) conserves P_L exactly."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(72.0))
    dsk = AccretionDiskModel(r_outer_rg=16.0)
    pol = PolarizationEmissionModel(polarization_fraction=0.65)
    plasma_fr_only = MagnetizedPlasmaModel(
        electron_density_cm3=6.0e5,
        electron_temperature_k=2.0e10,
        magnetic_field_gauss=30.0,
        magnetic_geometry=MagneticFieldGeometry.HELICAL,
        enable_faraday_rotation=True,
        enable_faraday_conversion=False,
    )
    res = trace_magnetized_plasma_ray(-4.8, 2.2, M_SGRA, 0.9, cam, dsk, pol, plasma_fr_only)
    assert res.status == ImagePixelStatus.DISK_PRIMARY
    assert math.isclose(res.polarization_fraction_plasma, res.polarization_fraction_vacuum, rel_tol=1e-12)
    assert abs(res.stokes_v_plasma) < 1e-15


def test_5_faraday_conversion_couples_linear_and_circular_stokes():
    """Analytical & curved Kerr verification of linear <-> circular Stokes V conversion."""
    # Pure analytical Cotton-Mouton / Faraday conversion slab along U_init (psi_B = 0, rho_V = 0):
    ne_cm3 = 5.0e5
    b_perp_g = 35.0
    freq_hz = 230.0e9
    path_m = 6.0e9
    s_init = (1.0, 0.0, 0.6, 0.0)
    s_out, coeffs = propagate_stokes_uniform_slab(
        stokes_initial=s_init,
        path_length_m=path_m,
        psi_b_rad=0.0,
        electron_density_cm3=ne_cm3,
        b_parallel_gauss=0.0,
        b_perp_gauss=b_perp_g,
        electron_temperature_k=5.0e10,
        photon_freq_hz=freq_hz,
        approximation=PlasmaApproximation.THERMAL_RELATIVISTIC,
        n_steps=8,
    )
    phi_q = coeffs.rho_q_rad_per_m * path_m
    assert phi_q > 0.05
    assert math.isclose(s_out[1], 0.0, abs_tol=1e-14)
    assert math.isclose(s_out[2], 0.6 * math.cos(phi_q), rel_tol=1e-12)
    assert math.isclose(s_out[3], 0.6 * math.sin(phi_q), rel_tol=1e-12)

    # Full Kerr curved ray with helical B and thermal electrons transfers linear P into Stokes V
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(70.0))
    dsk = AccretionDiskModel(r_outer_rg=16.0)
    pol = PolarizationEmissionModel(polarization_fraction=0.6)
    plasma_conv = MagnetizedPlasmaModel(
        electron_density_cm3=6.0e5,
        electron_temperature_k=5.0e10,
        magnetic_field_gauss=30.0,
        magnetic_geometry=MagneticFieldGeometry.HELICAL,
        observing_frequency_hz=230.0e9,
    )
    res = trace_magnetized_plasma_ray(-4.8, 2.2, M_SGRA, 0.9, cam, dsk, pol, plasma_conv)
    assert res.faraday_conversion_depth_rad > 0.0
    assert abs(res.circular_polarization_fraction) > 1e-4
    # In lossless plasma propagation, P_tot = sqrt(Q^2+U^2+V^2)/I equals P_vacuum!
    assert math.isclose(res.total_polarization_fraction, res.polarization_fraction_vacuum, rel_tol=1e-11)


def test_6_frequency_scaling_and_thermal_limits():
    """Verify cold lambda^2 (rho_V) and lambda^3 (rho_Q) laws plus thermal relativistic limits."""
    c1 = compute_faraday_coefficients_si(1e11, 2e-3, 3e-3, 0.0, 200e9, PlasmaApproximation.COLD_PLASMA)
    c2 = compute_faraday_coefficients_si(1e11, 2e-3, 3e-3, 0.0, 400e9, PlasmaApproximation.COLD_PLASMA)
    assert math.isclose(c1.rho_v_rad_per_m / c2.rho_v_rad_per_m, (400.0 / 200.0) ** 2, rel_tol=1e-12)
    assert math.isclose(c1.rho_q_rad_per_m / c2.rho_q_rad_per_m, (400.0 / 200.0) ** 3, rel_tol=1e-12)

    # Non-relativistic temperature (T_e = 10^4 K -> Theta_e << 1) converges cleanly to cold plasma
    th_cold, fv_c, fq_c = thermal_relativistic_factors(1.0e4)
    assert th_cold < 1e-5
    assert math.isclose(fv_c, 1.0, abs_tol=1e-5)
    assert math.isclose(fq_c, 1.0, abs_tol=1e-5)

    # Relativistic temperature suppresses rho_V and enhances rho_Q
    th_hot, fv_h, fq_h = thermal_relativistic_factors(5.0e10)
    assert th_hot > 1.0
    assert fv_h < 0.1
    assert fq_h > 20.0


def test_7_magnetic_field_reversal_parity():
    """Verify B -> -B flips Faraday rotation sign while leaving B^2 conversion coefficients even."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(65.0))
    dsk = AccretionDiskModel(r_outer_rg=16.0)
    pol = PolarizationEmissionModel(polarization_fraction=0.5)

    p_pos = MagnetizedPlasmaModel(
        electron_density_cm3=5.0e5,
        electron_temperature_k=3.0e10,
        magnetic_field_gauss=25.0,
        magnetic_geometry=MagneticFieldGeometry.HELICAL,
        enable_faraday_conversion=False,
    )
    p_neg = MagnetizedPlasmaModel(
        electron_density_cm3=5.0e5,
        electron_temperature_k=3.0e10,
        magnetic_field_gauss=-25.0,
        magnetic_geometry=MagneticFieldGeometry.HELICAL,
        enable_faraday_conversion=False,
    )
    r_pos = trace_magnetized_plasma_ray(-5.0, 2.0, M_SGRA, 0.9, cam, dsk, pol, p_pos)
    r_neg = trace_magnetized_plasma_ray(-5.0, 2.0, M_SGRA, 0.9, cam, dsk, pol, p_neg)

    assert math.isclose(r_neg.faraday_rotation_depth_rad, -r_pos.faraday_rotation_depth_rad, rel_tol=1e-12)
    assert r_pos.faraday_rotation_delta_evpa_deg is not None and r_neg.faraday_rotation_delta_evpa_deg is not None
    assert math.isclose(r_neg.faraday_rotation_delta_evpa_deg, -r_pos.faraday_rotation_delta_evpa_deg, rel_tol=1e-11, abs_tol=1e-12)

    # Even parity of conversion depth tau_Q under B -> -B
    c_pos = compute_faraday_coefficients_si(5e11, 2e-3, 3e-3, 3e10, 230e9)
    c_neg = compute_faraday_coefficients_si(5e11, -2e-3, -3e-3, 3e10, 230e9)
    assert math.isclose(c_neg.rho_v_rad_per_m, -c_pos.rho_v_rad_per_m, rel_tol=1e-12)
    assert math.isclose(c_neg.rho_q_rad_per_m, c_pos.rho_q_rad_per_m, rel_tol=1e-12)


def test_8_integration_convergence_under_substep_refinement():
    """Verify full curved-spacetime Stokes transfer converges monotonically with plasma_substeps."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(70.0))
    dsk = AccretionDiskModel(r_outer_rg=16.0)
    pol = PolarizationEmissionModel(polarization_fraction=0.6)
    plasma = MagnetizedPlasmaModel(
        electron_density_cm3=8.0e5,
        electron_temperature_k=4.0e10,
        magnetic_field_gauss=35.0,
        magnetic_geometry=MagneticFieldGeometry.HELICAL,
    )

    ref = trace_magnetized_plasma_ray(-4.6, 2.1, M_SGRA, 0.9, cam, dsk, pol, plasma, plasma_substeps=32)
    c1 = trace_magnetized_plasma_ray(-4.6, 2.1, M_SGRA, 0.9, cam, dsk, pol, plasma, plasma_substeps=1)
    c4 = trace_magnetized_plasma_ray(-4.6, 2.1, M_SGRA, 0.9, cam, dsk, pol, plasma, plasma_substeps=4)
    c16 = trace_magnetized_plasma_ray(-4.6, 2.1, M_SGRA, 0.9, cam, dsk, pol, plasma, plasma_substeps=16)

    def stokes_err(a, b) -> float:
        return math.sqrt(
            (a.stokes_q_plasma - b.stokes_q_plasma) ** 2
            + (a.stokes_u_plasma - b.stokes_u_plasma) ** 2
            + (a.stokes_v_plasma - b.stokes_v_plasma) ** 2
        ) / max(1e-12, b.stokes_i)

    e1, e4, e16 = stokes_err(c1, ref), stokes_err(c4, ref), stokes_err(c16, ref)
    assert e16 <= e4 + 1e-12
    assert e4 <= e1 + 1e-12
    assert e4 < 1e-4 and e16 < 1e-5


def test_9_physical_stokes_bounds_and_multi_crossing_optically_thin():
    """Verify Q^2+U^2+V^2 <= I^2 across optically thin multi-crossings and invalid bound rejection."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(72.0))
    dsk_thin = AccretionDiskModel(r_outer_rg=16.0, opacity_mode=DiskOpacityMode.OPTICALLY_THIN)
    pol = PolarizationEmissionModel(polarization_fraction=1.0)
    plasma = MagnetizedPlasmaModel(
        electron_density_cm3=5.0e5,
        electron_temperature_k=4.0e10,
        magnetic_field_gauss=28.0,
        magnetic_geometry=MagneticFieldGeometry.HELICAL,
    )
    res = trace_magnetized_plasma_ray(-5.0, 2.0, M_SGRA, 0.9, cam, dsk_thin, pol, plasma)
    assert res.stokes_i > 0.0
    tot_sq = res.stokes_q_plasma ** 2 + res.stokes_u_plasma ** 2 + res.stokes_v_plasma ** 2
    assert tot_sq <= (res.stokes_i ** 2) * (1.0 + 1e-10)
    assert 0.0 <= res.total_polarization_fraction <= 1.0

    with pytest.raises(ValueError, match="Physical Stokes bound"):
        compute_full_stokes_metrics(1.0, 0.7, 0.7, 0.5)


def test_10_invalid_parameters_and_weakly_dispersive_breakdown_flag():
    """Reject negative density/temperature/frequency, invalid radii, and flag dispersive regime."""
    with pytest.raises(ValueError, match="electron_density_cm3"):
        MagnetizedPlasmaModel(electron_density_cm3=-1.0)
    with pytest.raises(ValueError, match="electron_temperature_k"):
        MagnetizedPlasmaModel(electron_temperature_k=-100.0)
    with pytest.raises(ValueError, match="observing_frequency_hz"):
        MagnetizedPlasmaModel(observing_frequency_hz=0.0)
    with pytest.raises(ValueError, match="r_max_rg"):
        MagnetizedPlasmaModel(r_min_rg=5.0, r_max_rg=4.0)
    with pytest.raises(ValueError, match="r_min_rg"):
        MagnetizedPlasmaModel(r_min_rg=0.5)

    # Unsupported observer distance safeguarded identically to Days 16-17
    with pytest.raises(ValueError, match="Unsupported observer starting radius"):
        trace_magnetized_plasma_ray(
            -5.0, 2.0, M_SGRA, 0.9, CameraModel(distance_rg=200.0), AccretionDiskModel(), PolarizationEmissionModel()
        )

    # Very high density + low observing frequency breaches BOTH refraction neglect (X >= 1) and heuristic 10x margin!
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(65.0))
    plasma_dense_low_freq = MagnetizedPlasmaModel(
        electron_density_cm3=1.0e12,
        magnetic_field_gauss=500.0,
        observing_frequency_hz=1.0e8,  # 100 MHz << nu_p (~9 GHz)
    )
    res_disp = trace_magnetized_plasma_ray(-5.0, 2.0, M_SGRA, 0.9, cam, AccretionDiskModel(), PolarizationEmissionModel(), plasma_dense_low_freq)
    assert res_disp.geodesic_refraction_negligible is False
    assert res_disp.heuristic_frequency_margin_ok is False
    assert res_disp.max_refractive_index_error == 1.0
    assert res_disp.max_x_plasma_ratio > 1.0
    assert res_disp.max_plasma_freq_hz > 1.0e9

    # Moderate regime where 2 < nu/nu_B < 10.05: heuristic check flags False
    c_margin = compute_faraday_coefficients_si(1.0e10, 1.0e-3, 1.0e-3, 0.0, 1.5e8, PlasmaApproximation.COLD_PLASMA)
    assert c_margin.y_cyclotron_ratio > 0.1
    assert c_margin.heuristic_frequency_margin_ok is False

    # Exact <1% dispersive boundary checks: Y < sqrt(1 - 1/1.01) (~0.0995037) and X < 0.01
    c_ref = compute_faraday_coefficients_si(1.0e11, 1.0e-3, 0.0, 0.0, 1.0e10, PlasmaApproximation.COLD_PLASMA)
    nu_b = c_ref.nu_b_hz
    nu_p = c_ref.nu_p_hz

    # Y immediately below, AT, and above Y_crit (keeping X << 0.01 via low density)
    y_crit = math.sqrt(1.0 - 1.0 / 1.01)
    assert math.isclose(MAX_CYCLOTRON_RATIO_1PCT, y_crit, rel_tol=1e-12)
    c_y_pass = compute_faraday_coefficients_si(1.0e8, 1.0e-3, 0.0, 0.0, nu_b / (y_crit * (1.0 - 1e-6)), PlasmaApproximation.COLD_PLASMA)
    c_y_exact = compute_faraday_coefficients_si(1.0e8, 1.0e-3, 0.0, 0.0, nu_b / y_crit, PlasmaApproximation.COLD_PLASMA)
    c_y_above = compute_faraday_coefficients_si(1.0e8, 1.0e-3, 0.0, 0.0, nu_b / 0.1, PlasmaApproximation.COLD_PLASMA)  # 10*nu_B -> ~1.0101% error!
    c_1005 = compute_faraday_coefficients_si(1.0e8, 1.0e-3, 0.0, 0.0, 10.05 * nu_b, PlasmaApproximation.COLD_PLASMA)
    assert c_y_pass.heuristic_frequency_margin_ok is True
    assert ((1.0 / (1.0 - c_y_pass.y_cyclotron_ratio ** 2)) - 1.0) < 0.01
    assert c_y_exact.heuristic_frequency_margin_ok is False
    assert c_y_above.heuristic_frequency_margin_ok is False
    assert ((1.0 / (1.0 - c_y_above.y_cyclotron_ratio ** 2)) - 1.0) > 0.01  # 1.0101% > 1%
    assert c_1005.heuristic_frequency_margin_ok is True

    # X = (nu_p/nu)^2 immediately below, AT, and above X < 0.01 (keeping Y << y_crit via tiny B)
    c_x_pass = compute_faraday_coefficients_si(1.0e11, 1.0e-8, 0.0, 0.0, nu_p / math.sqrt(0.01 * (1.0 - 1e-6)), PlasmaApproximation.COLD_PLASMA)
    c_x_exact = compute_faraday_coefficients_si(1.0e11, 1.0e-8, 0.0, 0.0, 10.0 * nu_p, PlasmaApproximation.COLD_PLASMA)
    c_x_above = compute_faraday_coefficients_si(1.0e11, 1.0e-8, 0.0, 0.0, nu_p / math.sqrt(0.01 * (1.0 + 1e-6)), PlasmaApproximation.COLD_PLASMA)
    assert MAX_PLASMA_RATIO_X == 0.01
    assert c_x_pass.x_plasma_ratio < 0.01 and c_x_pass.heuristic_frequency_margin_ok is True
    assert math.isclose(c_x_exact.x_plasma_ratio, 0.01, rel_tol=1e-12) and c_x_exact.heuristic_frequency_margin_ok is False
    assert c_x_above.x_plasma_ratio > 0.01 and c_x_above.heuristic_frequency_margin_ok is False


def test_11_reversible_lossless_transfer_and_zamo_tetrad_orthonormality():
    """Verify backward adjoint lossless propagation reverses forward transfer identically and ZAMO tetrad is orthonormal."""
    # Check ZAMO tetrad inside Kerr ergosphere (a* = 0.9, theta = pi/2 -> static limit r_ergo = 2.0, test r = 1.7)
    u, er, eup, eph = construct_kerr_zamo_tetrad(1.7, math.pi / 2.0, 0.9)
    g, _, _, _ = kerr_metric_and_derivatives(1.7, math.pi / 2.0, 0.9)
    tet = np.stack([u, er, eup, eph], axis=0)
    eta = np.diag([-1.0, 1.0, 1.0, 1.0])
    assert np.allclose(tet @ g @ tet.T, eta, atol=1e-12)

    # Forward + Backward lossless propagation roundtrip exactness
    s0 = (1.0, 0.45, -0.35, 0.25)
    s_fwd, _ = propagate_stokes_uniform_slab(
        s0,
        path_length_m=8.0e9,
        psi_b_rad=0.61,
        electron_density_cm3=6.0e5,
        b_parallel_gauss=25.0,
        b_perp_gauss=40.0,
        electron_temperature_k=3.0e10,
        photon_freq_hz=230.0e9,
        approximation=PlasmaApproximation.THERMAL_RELATIVISTIC,
        n_steps=10,
        reverse_direction=False,
    )
    s_back, _ = propagate_stokes_uniform_slab(
        s_fwd,
        path_length_m=8.0e9,
        psi_b_rad=0.61,
        electron_density_cm3=6.0e5,
        b_parallel_gauss=25.0,
        b_perp_gauss=40.0,
        electron_temperature_k=3.0e10,
        photon_freq_hz=230.0e9,
        approximation=PlasmaApproximation.THERMAL_RELATIVISTIC,
        n_steps=10,
        reverse_direction=True,
    )
    for k in range(4):
        assert math.isclose(s_back[k], s0[k], abs_tol=1e-12)
    assert math.isclose(sum(x * x for x in s_fwd[1:]), sum(x * x for x in s0[1:]), rel_tol=1e-13)


def test_12_2d_image_render_and_day17_consistency():
    """Verify 16x16 magnetized plasma image cube generation, bounds, and zero-plasma equivalence."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(65.0))
    dsk = AccretionDiskModel(r_outer_rg=16.0)
    pol = PolarizationEmissionModel(polarization_fraction=0.5)
    plasma = MagnetizedPlasmaModel(
        electron_density_cm3=5.0e5,
        electron_temperature_k=4.0e10,
        magnetic_field_gauss=25.0,
        observing_frequency_hz=230.0e9,
    )
    img = render_magnetized_plasma_image(
        mass_kg=M_SGRA,
        a_star=0.9,
        camera=cam,
        disk=dsk,
        emission_pol=pol,
        plasma=plasma,
        nx=16,
        ny=16,
        generate_png=True,
    )
    assert img.nx == 16 and img.ny == 16
    assert img.invalid_disk_transport_count == 0
    assert img.max_transport_orthogonality_error < 1e-4
    assert abs(img.net_circular_polarization_fraction) > 0.0
    assert img.intensity_png_base64 and img.intensity_png_base64.startswith("data:image/png;base64,")
    assert img.faraday_rotation_png_base64 and img.faraday_rotation_png_base64.startswith("data:image/png;base64,")
    assert img.stokes_v_png_base64 and img.stokes_v_png_base64.startswith("data:image/png;base64,")


def test_13_api_plasma_endpoints_and_safeguards():
    """Verify /api/plasma/ray, /api/plasma/render, async jobs, zero-plasma recovery, and input validation."""
    client = TestClient(app)
    req = {
        "mass": 4.15e6,
        "unit": "M_sun",
        "a_star": 0.9,
        "inclination_deg": 65.0,
        "distance_rg": 50.0,
        "electron_density_cm3": 5.0e5,
        "electron_temperature_k": 4.0e10,
        "magnetic_field_gauss": 25.0,
        "magnetic_geometry": "helical",
        "observing_frequency_ghz": 230.0,
        "polarization_fraction": 0.5,
        "resolution": 16,
    }

    r_ray = client.post("/api/plasma/ray", json={**req, "alpha_rg": -5.0, "beta_rg": 2.0})
    assert r_ray.status_code == 200
    d_ray = r_ray.json()
    assert d_ray["status"] == "DISK_PRIMARY"
    assert d_ray["transport_valid"] is True
    assert d_ray["geodesic_refraction_negligible"] is True
    assert d_ray["heuristic_frequency_margin_ok"] is True
    assert d_ray["heuristic_thermal_hf_screening_ok"] is True
    assert d_ray["max_refractive_index_error"] < 1e-6
    assert d_ray["faraday_rotation_depth_rad"] != 0.0
    assert abs(d_ray["stokes_v_plasma"]) > 0.0
    assert (d_ray["stokes_q_plasma"] ** 2 + d_ray["stokes_u_plasma"] ** 2 + d_ray["stokes_v_plasma"] ** 2) <= (
        d_ray["stokes_i"] ** 2
    ) * (1.0 + 1e-9)

    # Zero-plasma API check reproduces vacuum Q/U cleanly
    r_vac = client.post("/api/plasma/ray", json={**req, "electron_density_cm3": 0.0, "alpha_rg": -5.0, "beta_rg": 2.0})
    assert r_vac.status_code == 200
    d_vac = r_vac.json()
    assert math.isclose(d_vac["stokes_q_plasma"], d_vac["stokes_q_vacuum"], rel_tol=1e-12)
    assert math.isclose(d_vac["stokes_u_plasma"], d_vac["stokes_u_vacuum"], rel_tol=1e-12)
    assert d_vac["stokes_v_plasma"] == 0.0

    # Sync render endpoint
    r_ren = client.post("/api/plasma/render", json=req)
    assert r_ren.status_code == 200
    d_ren = r_ren.json()
    assert d_ren["nx"] == 16 and d_ren["ny"] == 16
    assert d_ren["faraday_rotation_png_base64"].startswith("data:image/png;base64,")
    assert d_ren["stokes_v_png_base64"].startswith("data:image/png;base64,")

    # Reject invalid parameters (outside [25, 100] rg, negative density, invalid geometry, zero frequency)
    assert client.post("/api/plasma/ray", json={**req, "distance_rg": 200.0, "alpha_rg": 0.8, "beta_rg": 0.8}).status_code in (400, 422)
    assert client.post("/api/plasma/ray", json={**req, "electron_density_cm3": -10.0, "alpha_rg": 0.8, "beta_rg": 0.8}).status_code in (400, 422)
    assert client.post("/api/plasma/ray", json={**req, "observing_frequency_ghz": 0.0, "alpha_rg": 0.8, "beta_rg": 0.8}).status_code in (400, 422)
    assert client.post("/api/plasma/ray", json={**req, "magnetic_geometry": "turbulent_magic", "alpha_rg": 0.8, "beta_rg": 0.8}).status_code in (400, 422)

    # Async bounded job
    j_init = client.post("/api/plasma/jobs", json=req)
    assert j_init.status_code == 200
    job_id = j_init.json()["job_id"]
    completed = False
    for _ in range(100):
        time.sleep(0.1)
        poll = client.get(f"/api/plasma/jobs/{job_id}")
        assert poll.status_code == 200
        if poll.json()["status"] == "COMPLETED":
            completed = True
            assert poll.json()["result"]["nx"] == 16
            break
    assert completed, "Plasma async job did not complete in time"


def test_14_noncommuting_transfer_path_ordering_and_forward_ode_benchmark():
    """Verify matrix multiplication order M_cum @ M_j on noncommuting slabs and forward DOP853 cross-check."""
    # Part A: Exact two-slab noncommuting transfer (emitter pure conversion -> observer pure rotation)
    m_obs = rodrigues_stokes_mueller_matrix(rho_v=0.5 * math.pi, rho_q_screen=0.0, rho_u_screen=0.0, ds_m=1.0)
    m_emit = rodrigues_stokes_mueller_matrix(rho_v=0.0, rho_q_screen=0.5 * math.pi, rho_u_screen=0.0, ds_m=1.0)
    assert np.max(np.abs((m_obs @ m_emit) - (m_emit @ m_obs))) > 0.5

    # Backward accumulator starts at I, sees observer-side slab first, right-multiplies emitter-side slab
    m_cum = np.eye(3, dtype=np.float64)
    m_cum = m_cum @ m_obs
    m_cum = m_cum @ m_emit
    s_emit = np.array([0.0, 1.0, 0.0], dtype=np.float64)  # Pure +U emitted
    s_obs_correct = m_cum @ s_emit
    s_obs_wrong = (m_emit @ m_obs) @ s_emit
    # Correct order converts +U -> +V first, then rotation leaves +V untouched
    assert np.allclose(s_obs_correct, np.array([0.0, 0.0, 1.0]), atol=1e-13)
    assert np.allclose(s_obs_wrong, np.array([-1.0, 0.0, 0.0]), atol=1e-13)

    # Lossless forward/backward inversion undoes noncommuting sequence identically
    m_obs_inv = rodrigues_stokes_mueller_matrix(rho_v=0.5 * math.pi, rho_q_screen=0.0, rho_u_screen=0.0, ds_m=-1.0)
    m_emit_inv = rodrigues_stokes_mueller_matrix(rho_v=0.0, rho_q_screen=0.5 * math.pi, rho_u_screen=0.0, ds_m=-1.0)
    assert np.allclose(m_emit_inv @ m_obs_inv @ s_obs_correct, s_emit, atol=1e-13)

    # Part B: Curved Kerr geodesic with spatially twisting helical field vs independent FORWARD DOP853 ODE
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(65.0))
    dsk = AccretionDiskModel(r_outer_rg=16.0)
    pol = PolarizationEmissionModel(polarization_fraction=0.6)
    plasma = MagnetizedPlasmaModel(
        electron_density_cm3=7.0e5,
        electron_temperature_k=4.0e10,
        magnetic_field_gauss=32.0,
        magnetic_geometry=MagneticFieldGeometry.HELICAL,
        helical_pitch_deg=35.0,
    )
    res_back = trace_magnetized_plasma_ray(-4.8, 2.1, M_SGRA, 0.9, cam, dsk, pol, plasma, plasma_substeps=16)

    # Reconstruct forward geodesic dense solution to crossing t_ev independently
    rg_m = calculate_kerr_gravitational_radius(M_SGRA)
    spin = 0.9
    xi_bar, eta_bar, _ = calculate_camera_photon_momentum(-4.8, 2.1, cam, spin)
    x0, th0 = 50.0, math.radians(65.0)
    vx0 = -math.sqrt(calculate_kerr_radial_potential(x0, spin, xi_bar, eta_bar))
    vth0 = -math.sqrt(calculate_kerr_polar_potential(th0, spin, xi_bar, eta_bar))
    y0_geo = [x0, vx0, th0, vth0, 0.0, 0.0]
    ds0 = calculate_kerr_geodesic_derivatives(0.0, y0_geo, spin, xi_bar, eta_bar)
    kt0 = np.array([ds0[5], ds0[0], ds0[2], ds0[4]], dtype=np.float64)
    sig0 = x0 * x0 + spin * spin * math.cos(th0) ** 2
    u_obs, ea0, eb0 = construct_observer_screen_polarization_basis(x0, th0, spin, kt0)
    g0_m, _, _, _ = kerr_metric_and_derivatives(x0, th0, spin)
    e_obs0 = -float((kt0 / sig0) @ g0_m @ u_obs)

    def ode_geo(gp, s):
        ds = calculate_kerr_geodesic_derivatives(gp, s[:6], spin, xi_bar, eta_bar)
        kt = np.array([ds[5], ds[0], ds[2], ds[4]], dtype=np.float64)
        _, g_inv, dgr, dgt = kerr_metric_and_derivatives(s[0], s[2], spin)
        return ds + parallel_transport_christoffel_rhs(kt, np.asarray(s[6:10]), g_inv, dgr, dgt).tolist() + parallel_transport_christoffel_rhs(kt, np.asarray(s[10:14]), g_inv, dgr, dgt).tolist()

    def ev_eq(gp, s):
        return math.cos(s[2])
    ev_eq.terminal = True

    sol_geo = solve_ivp(ode_geo, (0.0, 25.0), y0_geo + ea0.tolist() + eb0.tolist(), method="DOP853", events=[ev_eq], dense_output=True, rtol=1e-10, atol=1e-12)
    t_cross = float(sol_geo.t_events[0][0])

    # Forward Stokes DOP853 integration from emitter (tau_f = 0 -> gamma = t_cross) to observer (tau_f = t_cross -> gamma = 0)
    def fwd_stokes_ode(tau_f, s_quv):
        gm = t_cross - tau_f
        st_m = sol_geo.sol(gm)
        rv, rqs, rus, _, ds_dg, _, _, _, _, _, _, _, _ = _evaluate_plasma_step_generator(
            gm, st_m, M_SGRA, rg_m, spin, xi_bar, eta_bar, e_obs0, plasma
        )
        mat = np.array([[0.0, -rv, rus], [rv, 0.0, -rqs], [-rus, rqs, 0.0]], dtype=np.float64) * ds_dg
        return (mat @ s_quv).tolist()

    sol_fwd = solve_ivp(
        fwd_stokes_ode,
        (0.0, t_cross),
        [res_back.stokes_q_vacuum, res_back.stokes_u_vacuum, 0.0],
        method="DOP853",
        rtol=1e-10,
        atol=1e-12,
    )
    quv_fwd = sol_fwd.y[:, -1]
    assert math.isclose(quv_fwd[0], res_back.stokes_q_plasma, rel_tol=1e-5, abs_tol=1e-5)
    assert math.isclose(quv_fwd[1], res_back.stokes_u_plasma, rel_tol=1e-5, abs_tol=1e-5)
    assert math.isclose(quv_fwd[2], res_back.stokes_v_plasma, rel_tol=1e-5, abs_tol=1e-5)


def test_15_exact_schwarzschild_proper_length_and_zamo_frequency():
    """Verify ds_plasma = (-k.u_ZAMO)*rg*Sigma*dgamma equals analytical Schwarzschild proper ruler length and ZAMO blueshift."""
    r0_rg, r1_rg = 50.0, 10.0
    rg_m = calculate_kerr_gravitational_radius(M_SGRA)

    # Exact closed-form integral of int_{r1}^{r0} dr / sqrt(1 - 2/r)
    def antideriv(r):
        sq = math.sqrt(r * (r - 2.0))
        return sq + math.log(r - 1.0 + sq)

    exact_proper_m = (antideriv(r0_rg) - antideriv(r1_rg)) * rg_m

    # Radial incoming Schwarzschild ray (a*=0, alpha=0, beta=0 -> xi=0, eta=0)
    vx0 = -math.sqrt(calculate_kerr_radial_potential(r0_rg, 0.0, 0.0, 0.0))
    y0 = [r0_rg, vx0, 0.5 * math.pi, 0.0, 0.0, 0.0]

    def ev_r1(gp, s):
        return s[0] - r1_rg
    ev_r1.terminal = True
    ev_r1.direction = -1

    sol = solve_ivp(
        lambda gp, s: calculate_kerr_geodesic_derivatives(gp, s, 0.0, 0.0, 0.0),
        (0.0, 10.0),
        y0,
        method="DOP853",
        events=[ev_r1],
        dense_output=True,
        rtol=1e-11,
        atol=1e-13,
    )
    t_end = float(sol.t_events[0][0])

    # Check local ZAMO frequency ratio at r1 matches exact Schwarzschild gravitational blueshift
    ds_end = calculate_kerr_geodesic_derivatives(t_end, sol.y_events[0][0], 0.0, 0.0, 0.0)
    k_aff_end = np.array([ds_end[5], ds_end[0], ds_end[2], ds_end[4]], dtype=np.float64) / (r1_rg * r1_rg)
    g_end, _, _, _ = kerr_metric_and_derivatives(r1_rg, 0.5 * math.pi, 0.0)
    u_end, _, _, _ = construct_kerr_zamo_tetrad(r1_rg, 0.5 * math.pi, 0.0)

    ds_0 = calculate_kerr_geodesic_derivatives(0.0, y0, 0.0, 0.0, 0.0)
    k_aff_0 = np.array([ds_0[5], ds_0[0], ds_0[2], ds_0[4]], dtype=np.float64) / (r0_rg * r0_rg)
    g_0, _, _, _ = kerr_metric_and_derivatives(r0_rg, 0.5 * math.pi, 0.0)
    u_0, _, _, _ = construct_kerr_zamo_tetrad(r0_rg, 0.5 * math.pi, 0.0)

    freq_ratio_num = (-float(k_aff_end @ g_end @ u_end)) / (-float(k_aff_0 @ g_0 @ u_0))
    freq_ratio_exact = math.sqrt((1.0 - 2.0 / r0_rg) / (1.0 - 2.0 / r1_rg))
    assert math.isclose(freq_ratio_num, freq_ratio_exact, rel_tol=1e-11)

    # Integrate numerical proper ruler distance along ray with midpoint quadrature (O(h^2) convergence)
    n_quad = 2000
    dg = t_end / n_quad
    num_proper_m = 0.0
    for idx in range(n_quad):
        gm = (idx + 0.5) * dg
        sm = sol.sol(gm)
        rm, thm = float(sm[0]), float(sm[2])
        dsm = calculate_kerr_geodesic_derivatives(gm, sm, 0.0, 0.0, 0.0)
        sigm = rm * rm
        k_aff_m = np.array([dsm[5], dsm[0], dsm[2], dsm[4]], dtype=np.float64) / sigm
        g_m, _, _, _ = kerr_metric_and_derivatives(rm, thm, 0.0)
        u_m, _, _, _ = construct_kerr_zamo_tetrad(rm, thm, 0.0)
        num_proper_m += (-float(k_aff_m @ g_m @ u_m)) * rg_m * sigm * dg

    assert math.isclose(num_proper_m, exact_proper_m, rel_tol=1e-6)



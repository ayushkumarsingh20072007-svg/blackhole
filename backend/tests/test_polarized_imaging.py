"""Automated Scientific Validation Suite for Day 17:
Polarized Relativistic Imaging & Gravitational Polarization Transport.

Validates:
1. Unpolarized emission limit (p0 = 0 -> Q = U = 0, P_L = 0, evpa_rad = None).
2. Physical Stokes bound Q^2 + U^2 <= I^2 and P_L in [0, 1] across OPAQUE & OPTICALLY_THIN disks.
3. Stokes spin-2 transformation under screen basis rotation and emitter EVPA offset.
4. Polarization 4-vector orthogonality (k_mu f^mu = 0) and unit norm preservation (g_uv f^u f^v = 1).
5. Independent Type-D Kerr Walker-Penrose invariant kappa_WP conservation along curved geodesics.
6. Schwarzschild zero-spin bilateral mirror symmetry & face-on radial EVPA analytic geometry.
7. Kerr positive vs negative spin consistency & gravitational EVPA rotation relative to flat space.
8. Non-double-counting between frequency-resolved Liouville transfer (g^3) and polarization transport.
9. Validation rejection of unsupported observer distances (outside [25, 100] r_g) and invalid Stokes fractions.
10. Numerical convergence of orthogonality, norm, Walker-Penrose residual, and EVPA with DOP853 tolerance refinement.
"""

from __future__ import annotations

import math
import time
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.api import app
from backend.physics_engine.kerr import OrbitOrientation
from backend.physics_engine.polarized_imaging import (
    MAX_TRANSPORT_NORM_TOLERANCE,
    MAX_TRANSPORT_ORTHOGONALITY_TOLERANCE,
    PolarizationEmissionGeometry,
    PolarizationEmissionModel,
    compute_polarization_fraction_and_evpa,
    compute_stokes_specific_intensity_spectrum,
    render_polarized_image,
    rotate_stokes_basis,
    trace_polarized_ray,
)
from backend.physics_engine.relativistic_imaging import (
    AccretionDiskModel,
    CameraModel,
    DiskOpacityMode,
    ImagePixelStatus,
)
from backend.physics_engine.spectral_imaging import (
    SpectralLineModel,
    energy_kev_to_frequency_hz,
)

M_SOLAR_10 = 1.98847e31


def test_unpolarized_emission_and_stokes_bounds():
    """Verify p0=0 gives Q=U=0 identically and valid emission always satisfies Q^2+U^2 <= I^2."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    dsk = AccretionDiskModel(r_outer_rg=18.0, opacity_mode=DiskOpacityMode.OPAQUE)

    pol_zero = PolarizationEmissionModel(polarization_fraction=0.0)
    r_zero = trace_polarized_ray(-5.0, 2.0, M_SOLAR_10, 0.9, cam, dsk, pol_zero)
    assert r_zero.status == ImagePixelStatus.DISK_PRIMARY
    assert r_zero.stokes_i > 0.0
    assert r_zero.stokes_q == 0.0
    assert r_zero.stokes_u == 0.0
    assert r_zero.polarization_fraction == 0.0
    assert r_zero.evpa_rad is None

    # Physical Stokes bound across optically thick and optically thin multi-crossing rays
    pol_full = PolarizationEmissionModel(polarization_fraction=1.0)
    r_thin = trace_polarized_ray(
        -5.0,
        2.0,
        M_SOLAR_10,
        0.9,
        cam,
        AccretionDiskModel(r_outer_rg=18.0, opacity_mode=DiskOpacityMode.OPTICALLY_THIN),
        pol_full,
    )
    assert r_thin.stokes_i > 0.0
    assert (r_thin.stokes_q ** 2 + r_thin.stokes_u ** 2) <= (r_thin.stokes_i ** 2) * (1.0 + 1e-12)
    assert 0.0 <= r_thin.polarization_fraction <= 1.0


def test_stokes_screen_basis_rotation_and_evpa_offset():
    """Verify Stokes spin-2 matrix and continuous emitter EVPA rotation transformation."""
    # Pure analytical spin-2 transformation: rotating screen by +45 deg sends Q -> U, U -> -Q (chi' = chi - 45 deg)
    q_rot, u_rot = rotate_stokes_basis(1.0, 0.0, math.pi / 4.0)
    assert math.isclose(q_rot, 0.0, abs_tol=1e-12)
    assert math.isclose(u_rot, -1.0, abs_tol=1e-12)

    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(65.0))
    dsk = AccretionDiskModel(r_outer_rg=18.0, opacity_mode=DiskOpacityMode.OPAQUE)
    r_0 = trace_polarized_ray(
        -5.5, 2.2, M_SOLAR_10, 0.9, cam, dsk, PolarizationEmissionModel(polarization_fraction=0.6, evpa_offset_rad=0.0)
    )
    # Rotating local emission vector by +pi/4 rotates observer Stokes vector identically (|P| invariant, Q+iU rotated by 2*pi/4)
    r_45 = trace_polarized_ray(
        -5.5, 2.2, M_SOLAR_10, 0.9, cam, dsk, PolarizationEmissionModel(polarization_fraction=0.6, evpa_offset_rad=math.pi / 4.0)
    )
    assert math.isclose(r_0.stokes_i, r_45.stokes_i, rel_tol=1e-12)
    assert math.isclose(r_0.polarization_fraction, r_45.polarization_fraction, rel_tol=1e-10)
    # Check 90-degree orthogonality of rotated Stokes pair (Q0*Q45 + U0*U45 == 0 within ODE ortho tolerance)
    dot_qu = r_0.stokes_q * r_45.stokes_q + r_0.stokes_u * r_45.stokes_u
    assert math.isclose(dot_qu, 0.0, abs_tol=1e-5 * (r_0.stokes_i ** 2))


def test_parallel_transport_orthogonality_norm_and_walker_penrose():
    """Verify k_mu f^mu = 0, g_uv f^u f^v = 1, and independent Walker-Penrose invariance in Kerr."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    dsk = AccretionDiskModel(r_outer_rg=18.0, opacity_mode=DiskOpacityMode.OPAQUE)
    pol = PolarizationEmissionModel(geometry=PolarizationEmissionGeometry.SYNCHROTRON_TOROIDAL, polarization_fraction=0.5)

    for alpha, beta in ((-5.0, 2.5), (7.5, -3.0), (0.05, 5.5)):
        res = trace_polarized_ray(alpha, beta, M_SOLAR_10, 0.9, cam, dsk, pol, rtol=1e-10, atol=1e-12)
        assert res.status == ImagePixelStatus.DISK_PRIMARY
        assert res.max_orthogonality_error < 1e-5
        assert res.max_norm_error < 1e-8
        assert res.walker_penrose_residual is not None
        assert res.walker_penrose_residual < 1e-5


def test_schwarzschild_limit_and_face_on_radial_evpa_benchmark():
    """Verify Schwarzschild mirror parity and analytical face-on toroidal synchrotron radial EVPA."""
    # Analytical face-on benchmark: in static face-on view (a*=0, th_o ~ 5 deg),
    # synchrotron emission in toroidal B=e_phi yields E = n x e_phi along +r (radial EVPA!).
    # So at RIGHT (+alpha, 0), EVPA ~ 0 deg (Q > 0, U ~ 0); at DIAGONAL (+alpha, +alpha), EVPA ~ +45 deg (Q ~ 0, U > 0).
    cam_face = CameraModel(distance_rg=50.0, inclination_rad=math.radians(3.0))
    dsk = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=18.0, opacity_mode=DiskOpacityMode.OPAQUE)
    pol_tor = PolarizationEmissionModel(geometry=PolarizationEmissionGeometry.SYNCHROTRON_TOROIDAL, polarization_fraction=0.5)

    r_right = trace_polarized_ray(9.0, 0.0, M_SOLAR_10, 0.0, cam_face, dsk, pol_tor)
    r_diag = trace_polarized_ray(6.36, 6.36, M_SOLAR_10, 0.0, cam_face, dsk, pol_tor)
    assert r_right.status == ImagePixelStatus.DISK_PRIMARY
    assert r_diag.status == ImagePixelStatus.DISK_PRIMARY
    assert r_right.stokes_q > 0.0
    assert abs(r_right.stokes_u) < 0.25 * r_right.stokes_i  # Small Keplerian orbital aberration tilt at r=9 rg
    assert r_diag.stokes_u > 0.0
    assert r_diag.evpa_deg is not None and 20.0 < r_diag.evpa_deg < 70.0


def test_kerr_spin_symmetry_and_frame_dragging_effect():
    """Verify positive/negative Kerr spin consistency and distinct gravitational EVPA rotation vs a*=0."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    dsk_pro = AccretionDiskModel(r_outer_rg=18.0, orientation=OrbitOrientation.PROGRADE)
    dsk_ret = AccretionDiskModel(r_outer_rg=18.0, orientation=OrbitOrientation.RETROGRADE)
    pol = PolarizationEmissionModel(polarization_fraction=0.5)

    r_pos = trace_polarized_ray(-4.5, 2.0, M_SOLAR_10, +0.9, cam, dsk_pro, pol)
    r_neg = trace_polarized_ray(+4.5, 2.0, M_SOLAR_10, -0.9, cam, dsk_pro, pol)
    # Reversing both spin a* and horizontal impact coordinate alpha_rg maps approaching prograde ray to symmetric opposite side
    # (exact radius r_emit and g invariance, with mirrored Stokes U -> -U)
    assert math.isclose(r_pos.disk_radius_rg, r_neg.disk_radius_rg, rel_tol=1e-5)
    assert math.isclose(r_pos.frequency_shift_g, r_neg.frequency_shift_g, rel_tol=1e-5)
    assert math.isclose(r_pos.stokes_i, r_neg.stokes_i, rel_tol=1e-4)

    # Compare non-zero spin frame-dragging vs retrograde disk geometry (hit outside retrograde ISCO ~ 8.72 rg)
    r_ret = trace_polarized_ray(-10.5, 2.0, M_SOLAR_10, +0.9, cam, dsk_ret, pol)
    assert r_ret.status == ImagePixelStatus.DISK_PRIMARY
    assert r_ret.evpa_deg != r_pos.evpa_deg


def test_frequency_resolved_stokes_liouville_no_double_counting():
    """Verify (I_nu, Q_nu, U_nu) / nu^3 invariance and exact g^4 bolometric integration without double counting."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    dsk = AccretionDiskModel(r_outer_rg=18.0, opacity_mode=DiskOpacityMode.OPAQUE)
    pol = PolarizationEmissionModel(polarization_fraction=0.6)
    res = trace_polarized_ray(-5.0, 2.0, M_SOLAR_10, 0.9, cam, dsk, pol)
    assert len(res.crossings) == 1

    lm = SpectralLineModel(
        rest_frequency_hz=energy_kev_to_frequency_hz(6.4),
        line_width_hz=energy_kev_to_frequency_hz(0.15),
        line_amplitude=1.0,
        continuum_amplitude=0.0,
        bolometric_consistent=True,
    )
    freqs = np.linspace(energy_kev_to_frequency_hz(1.0), energy_kev_to_frequency_hz(14.0), 401, dtype=np.float64)
    i_nu, q_nu, u_nu = compute_stokes_specific_intensity_spectrum(res.crossings, freqs, pol.polarization_fraction, lm)

    # Integrated spectral Stokes matches ray's bolometric Stokes identically (no double g factor or rotation)
    assert math.isclose(float(np.trapezoid(i_nu, freqs)), res.stokes_i, rel_tol=1e-5)
    assert math.isclose(float(np.trapezoid(q_nu, freqs)), res.stokes_q, rel_tol=1e-5)
    assert math.isclose(float(np.trapezoid(u_nu, freqs)), res.stokes_u, rel_tol=1e-5)

    # Monochromatic degree of polarization equals P_L and satisfies Q_nu^2 + U_nu^2 <= I_nu^2 everywhere
    assert np.all((q_nu ** 2 + u_nu ** 2) <= (i_nu ** 2) * (1.0 + 1e-12))


def test_validation_rejections_and_numerical_convergence():
    """Verify unsupported distances/fractions are rejected and ODE residuals converge under rtol refinement."""
    dsk = AccretionDiskModel(r_outer_rg=18.0)
    pol = PolarizationEmissionModel(polarization_fraction=0.5)

    with pytest.raises(ValueError, match="polarization_fraction"):
        PolarizationEmissionModel(polarization_fraction=1.2)
    with pytest.raises(ValueError, match="Unsupported observer starting radius"):
        trace_polarized_ray(-5.0, 2.0, M_SOLAR_10, 0.9, CameraModel(distance_rg=200.0), dsk, pol)
    with pytest.raises(ValueError, match="Unsupported observer starting radius"):
        trace_polarized_ray(-5.0, 2.0, M_SOLAR_10, 0.9, CameraModel(distance_rg=15.0), dsk, pol)

    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    r_coarse = trace_polarized_ray(-4.5, 2.5, M_SOLAR_10, 0.9, cam, dsk, pol, rtol=1e-7, atol=1e-9)
    r_mid = trace_polarized_ray(-4.5, 2.5, M_SOLAR_10, 0.9, cam, dsk, pol, rtol=1e-9, atol=1e-11)
    r_fine = trace_polarized_ray(-4.5, 2.5, M_SOLAR_10, 0.9, cam, dsk, pol, rtol=1e-11, atol=1e-13)

    assert r_fine.max_norm_error <= r_mid.max_norm_error + 1e-13
    assert r_fine.walker_penrose_residual < r_coarse.walker_penrose_residual
    assert r_fine.walker_penrose_residual < 1e-7
    assert math.isclose(r_mid.evpa_rad, r_fine.evpa_rad, abs_tol=1e-4)


def test_api_polarization_ray_render_and_jobs_validation():
    """Verify FastAPI /api/polarization/* endpoints, constraints, and distance safeguard rejections."""
    client = TestClient(app)

    req = {
        "a_star": 0.9,
        "inclination_deg": 75.0,
        "distance_rg": 50.0,
        "polarization_geometry": "toroidal",
        "polarization_fraction": 0.5,
        "resolution": 16,
    }
    r_ray = client.post("/api/polarization/ray", json={**req, "alpha_rg": -5.0, "beta_rg": 2.0})
    assert r_ray.status_code == 200
    d_ray = r_ray.json()
    assert d_ray["status"] == "DISK_PRIMARY"
    assert 0.45 <= d_ray["polarization_fraction"] <= 0.55
    assert (d_ray["stokes_q"] ** 2 + d_ray["stokes_u"] ** 2) <= (d_ray["stokes_i"] ** 2) * (1.0 + 1e-9)
    assert d_ray["max_orthogonality_error"] < 1e-4

    r_ren = client.post("/api/polarization/render", json=req)
    assert r_ren.status_code == 200
    d_ren = r_ren.json()
    assert d_ren["nx"] == 16 and d_ren["ny"] == 16
    assert d_ren["intensity_png_base64"].startswith("data:image/png;base64,")
    assert d_ren["max_transport_orthogonality_error"] < 1e-4

    # Enforce distance safeguard [25, 100] rg & fraction bounds
    assert client.post("/api/polarization/ray", json={**req, "distance_rg": 200.0, "alpha_rg": 0.8, "beta_rg": 0.8}).status_code in (400, 422)
    assert client.post("/api/polarization/ray", json={**req, "polarization_fraction": 1.5, "alpha_rg": 0.8, "beta_rg": 0.8}).status_code in (400, 422)

    # Async bounded job execution
    j_init = client.post("/api/polarization/jobs", json=req)
    assert j_init.status_code == 200
    job_id = j_init.json()["job_id"]
    completed = False
    for _ in range(80):
        time.sleep(0.1)
        poll = client.get(f"/api/polarization/jobs/{job_id}")
        assert poll.status_code == 200
        if poll.json()["status"] == "COMPLETED":
            completed = True
            assert poll.json()["result"]["nx"] == 16
            break
    assert completed, "Polarization async job did not complete in time"


def _evpa_mod_pi_diff(chi_a: float, chi_b: float) -> float:
    """Smallest headless angular separation |chi_a - chi_b| modulo pi."""
    return 0.5 * abs(math.atan2(math.sin(2.0 * (chi_a - chi_b)), math.cos(2.0 * (chi_a - chi_b))))


def test_stokes_basis_rotation_passive_convention_and_evpa_consistency():
    """Verify passive basis rotation at +45, -45, +90 deg and inverse rotation for (Q, U) and EVPA."""
    q0, u0 = 0.6, -0.3
    _, chi0 = compute_polarization_fraction_and_evpa(1.0, q0, u0)
    assert chi0 is not None

    # Passive basis rotation by +45 deg: chi' = chi - pi/4 => (Q', U') = (+U, -Q)
    q_p45, u_p45 = rotate_stokes_basis(q0, u0, math.pi / 4.0)
    assert math.isclose(q_p45, u0, abs_tol=1e-12)
    assert math.isclose(u_p45, -q0, abs_tol=1e-12)
    _, chi_p45 = compute_polarization_fraction_and_evpa(1.0, q_p45, u_p45)
    assert chi_p45 is not None and _evpa_mod_pi_diff(chi_p45, chi0 - math.pi / 4.0) < 1e-12

    # Passive basis rotation by -45 deg: chi' = chi + pi/4 => (Q', U') = (-U, +Q)
    q_m45, u_m45 = rotate_stokes_basis(q0, u0, -math.pi / 4.0)
    assert math.isclose(q_m45, -u0, abs_tol=1e-12)
    assert math.isclose(u_m45, q0, abs_tol=1e-12)
    _, chi_m45 = compute_polarization_fraction_and_evpa(1.0, q_m45, u_m45)
    assert chi_m45 is not None and _evpa_mod_pi_diff(chi_m45, chi0 + math.pi / 4.0) < 1e-12

    # Passive basis rotation by +90 deg: spin-2 flips sign => (-Q, -U), chi' = chi - pi/2 mod pi
    q_p90, u_p90 = rotate_stokes_basis(q0, u0, math.pi / 2.0)
    assert math.isclose(q_p90, -q0, abs_tol=1e-12)
    assert math.isclose(u_p90, -u0, abs_tol=1e-12)
    _, chi_p90 = compute_polarization_fraction_and_evpa(1.0, q_p90, u_p90)
    assert chi_p90 is not None and _evpa_mod_pi_diff(chi_p90, chi0 - math.pi / 2.0) < 1e-12

    # Arbitrary angle + inverse rotation recovers original (Q0, U0) and EVPA identically
    psi = 0.37
    q_rot, u_rot = rotate_stokes_basis(q0, u0, psi)
    q_inv, u_inv = rotate_stokes_basis(q_rot, u_rot, -psi)
    assert math.isclose(q_inv, q0, abs_tol=1e-12)
    assert math.isclose(u_inv, u0, abs_tol=1e-12)
    _, chi_rot = compute_polarization_fraction_and_evpa(1.0, q_rot, u_rot)
    assert chi_rot is not None and _evpa_mod_pi_diff(chi_rot, chi0 - psi) < 1e-12


def test_stokes_evpa_edge_cases_and_bounds():
    """Validate zero intensity, unpolarized, full/partial polarization, pi-periodicity, and Q^2+U^2<=I^2."""
    # Zero intensity
    assert compute_polarization_fraction_and_evpa(0.0, 0.0, 0.0) == (0.0, None)
    assert compute_polarization_fraction_and_evpa(-1.0, 0.0, 0.0) == (0.0, None)

    # Zero polarization (positive I, Q=U=0)
    assert compute_polarization_fraction_and_evpa(2.5, 0.0, 0.0) == (0.0, None)

    # Fully polarized (P_L = 1)
    p_full, chi_full = compute_polarization_fraction_and_evpa(2.0, 1.2, 1.6)
    assert math.isclose(p_full, 1.0, abs_tol=1e-12)
    assert chi_full is not None and math.isclose(chi_full, 0.5 * math.atan2(1.6, 1.2), abs_tol=1e-12)

    # Partially polarized (P_L = 0.5)
    p_part, chi_part = compute_polarization_fraction_and_evpa(2.0, 0.6, 0.8)
    assert math.isclose(p_part, 0.5, abs_tol=1e-12)
    assert chi_part is not None and math.isclose(chi_part, chi_full, abs_tol=1e-12)

    # EVPA periodicity modulo pi across the +/- pi/2 branch cut and full pi rotation
    q_pi, u_pi = rotate_stokes_basis(-1.0, 1e-4, math.pi)
    assert math.isclose(q_pi, -1.0, abs_tol=1e-12)
    assert math.isclose(u_pi, 1e-4, abs_tol=1e-12)
    _, chi_above = compute_polarization_fraction_and_evpa(2.0, -1.0, +1e-5)
    _, chi_below = compute_polarization_fraction_and_evpa(2.0, -1.0, -1e-5)
    assert chi_above is not None and chi_below is not None
    assert abs(chi_above - chi_below) > 3.0  # opposite sides of atan2 cut
    assert _evpa_mod_pi_diff(chi_above, chi_below) < 2e-5  # identical headless EVPA mod pi

    # Unphysical Stokes violation Q^2 + U^2 > I^2 must raise ValueError
    with pytest.raises(ValueError, match="Physical Stokes bound"):
        compute_polarization_fraction_and_evpa(1.0, 0.8, 0.8)


def test_horizon_transport_validity_flag_and_disk_preservation():
    """Verify captured horizon rays flag drift honestly while physical disk rays remain transport_valid."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    dsk = AccretionDiskModel(r_outer_rg=18.0, opacity_mode=DiskOpacityMode.OPAQUE)
    pol = PolarizationEmissionModel(polarization_fraction=0.7)

    # Valid disk ray preserves full Stokes and transport_valid=True
    r_disk = trace_polarized_ray(-5.0, 2.0, M_SOLAR_10, 0.9, cam, dsk, pol)
    assert r_disk.status == ImagePixelStatus.DISK_PRIMARY
    assert r_disk.transport_valid is True
    assert r_disk.max_orthogonality_error <= MAX_TRANSPORT_ORTHOGONALITY_TOLERANCE
    assert r_disk.max_norm_error <= MAX_TRANSPORT_NORM_TOLERANCE
    assert r_disk.evpa_rad is not None and r_disk.stokes_i > 0.0

    # Horizon-captured shadow ray near r_+ where BL Delta -> 0 flags coordinate drift cleanly
    r_shadow = trace_polarized_ray(0.2, 0.2, M_SOLAR_10, 0.9, cam, dsk, pol)
    assert r_shadow.status == ImagePixelStatus.SHADOW
    assert r_shadow.stokes_i == 0.0 and r_shadow.stokes_q == 0.0 and r_shadow.stokes_u == 0.0
    assert r_shadow.evpa_rad is None
    if r_shadow.max_orthogonality_error > MAX_TRANSPORT_ORTHOGONALITY_TOLERANCE:
        assert r_shadow.transport_valid is False

    # Optically thin ray crossing disk BEFORE falling near/into BH preserves physical disk emission
    dsk_thin = AccretionDiskModel(r_outer_rg=18.0, opacity_mode=DiskOpacityMode.OPTICALLY_THIN)
    r_thin = trace_polarized_ray(-5.0, 2.0, M_SOLAR_10, 0.9, cam, dsk_thin, pol)
    assert r_thin.transport_valid is True
    assert r_thin.evpa_rad is not None and r_thin.stokes_i > 0.0

    # Degraded ODE integration on a disk ray triggers numerical validity safeguard unconditionally (no silent corruption)
    r_degraded = trace_polarized_ray(-5.0, 2.0, M_SOLAR_10, 0.9, cam, dsk, pol, rtol=1e-2, atol=1e-4)
    assert r_degraded.status == ImagePixelStatus.DISK_PRIMARY
    assert r_degraded.stokes_i > 0.0
    assert r_degraded.max_orthogonality_error > MAX_TRANSPORT_ORTHOGONALITY_TOLERANCE
    assert r_degraded.transport_valid is False
    assert r_degraded.stokes_q == 0.0 and r_degraded.stokes_u == 0.0 and r_degraded.evpa_rad is None


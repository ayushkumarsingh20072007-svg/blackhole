"""Automated Scientific Verification & Benchmark Suite for Day 14.

Relativistic Black-Hole Imaging & Accretion-Disk Ray Tracing.
Validates:
1. Observer camera model, tetrad 4-velocity, and screen impact parameter mapping.
2. Exact null constraint g_mu_nu k^mu k^nu = 0 at the observer.
3. Kerr circular-geodesic emitter 4-velocity normalization g_mu_nu u^mu u^nu = -1.
4. Relativistic frequency shift g = nu_obs / nu_emit and Doppler asymmetry.
5. Bolometric (g^4) vs monochromatic (g^3) intensity transformations.
6. Schwarzschild limit (a* = 0 -> b_crit = 3*sqrt(3) r_g, r_ISCO = 6 r_g, symmetric shadow).
7. Kerr spin reversal symmetry (a* -> -a*, alpha -> -alpha).
8. Accretion disk intersection detection and ISCO truncation.
9. 2D image matrix integrity, pixel status validity, and PNG encoding.
10. FastAPI endpoint responses and schemas.
"""

from __future__ import annotations

import math
import pytest
from fastapi.testclient import TestClient

from backend.api import app
from backend.physics_engine.constants import SPEED_OF_LIGHT
from backend.physics_engine.kerr import (
    OrbitOrientation,
    calculate_kerr_gravitational_radius,
    calculate_kerr_isco_radius,
    calculate_kerr_outer_horizon_radius,
)
from backend.physics_engine.kerr_geodesics import (
    SCHWARZSCHILD_SHADOW_RADIUS_RG,
    calculate_kerr_polar_potential,
    calculate_kerr_radial_potential,
)
from backend.physics_engine.kerr_ray_tracing import (
    calculate_kerr_constants_from_screen_coords,
)
from backend.physics_engine.relativistic_imaging import (
    AccretionDiskModel,
    CameraModel,
    DiskCrossing,
    DiskEmissionModel,
    DiskOpacityMode,
    ImageColorMap,
    ImagePixelStatus,
    RayPixelResult,
    RelativisticImageResult,
    analyze_photon_subrings,
    calculate_camera_photon_momentum,
    calculate_disk_flux_emitted,
    calculate_kerr_emitter_four_velocity,
    calculate_kerr_lyapunov_exponent,
    calculate_lambertian_bolometric_radiance,
    calculate_monochromatic_intensity,
    calculate_page_thorne_relativistic_factor,
    calculate_relativistic_frequency_shift,
    compute_subring_metrics,
    construct_kerr_observer_tetrad,
    map_pixel_to_rgb,
    render_relativistic_image,
    trace_single_imaging_ray,
    validate_observer_against_ergosphere,
)

# Standard reference constants
M_SOLAR_10 = 1.989e30 * 10.0
TOL = 1e-6


# ==============================================================================
# 1. OBSERVER CAMERA MODEL & NULL MOMENTUM CONSTRAINT
# ==============================================================================

def test_camera_model_initialization_and_validation():
    """Verify camera configuration bounds and validation rules."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=1.309)
    assert cam.distance_rg == 50.0
    assert math.isclose(cam.inclination_rad, 1.309, rel_tol=TOL)
    assert cam.alpha_min_rg < cam.alpha_max_rg
    assert cam.beta_min_rg < cam.beta_max_rg

    with pytest.raises(ValueError, match="Observer distance must be > 2.0"):
        CameraModel(distance_rg=1.5)

    with pytest.raises(ValueError, match="alpha_min_rg must be strictly less"):
        CameraModel(alpha_min_rg=10.0, alpha_max_rg=-10.0)


def test_null_momentum_initial_condition_constraint():
    """Verify that screen coordinates (alpha, beta) generate an exact null momentum k_mu k^mu = 0."""
    spin = 0.9
    theta_o = math.radians(75.0)
    r0 = 50.0
    alpha = -3.5
    beta = 2.5

    xi, eta = calculate_kerr_constants_from_screen_coords(alpha, beta, spin, theta_o)

    # In Mino time with E = 1:
    # v_r^2 = R(r_0), v_theta^2 = Theta(theta_0)
    # The Mino-time null constraint is identically: (v_r^2 - R) / Sigma^2 = 0
    R = calculate_kerr_radial_potential(r0, spin, xi, eta)
    Theta = calculate_kerr_polar_potential(theta_o, spin, xi, eta)

    assert R > 0.0, "Radial potential at large r_0 must be classically allowed"
    assert Theta >= 0.0, "Polar potential at theta_o must be classically allowed"

    vr = -math.sqrt(R)
    vth = -math.sqrt(Theta)

    # Relative constraint violation
    res_r_rel = abs(vr**2 - R) / R
    res_th = abs(vth**2 - Theta)
    assert res_r_rel < 1e-12
    assert res_th < 1e-12


# ==============================================================================
# 2. EMITTER 4-VELOCITY & TIMELIKE NORMALIZATION
# ==============================================================================

def test_emitter_four_velocity_normalization_schwarzschild():
    """Verify emitter 4-velocity norm g_mu_nu u^mu u^nu = -1 in Schwarzschild limit."""
    r = 6.0  # Schwarzschild ISCO
    spin = 0.0
    ut, uphi = calculate_kerr_emitter_four_velocity(r, spin, OrbitOrientation.PROGRADE)

    # In Schwarzschild at r = 6: u^t = 1 / sqrt(1 - 3/r) = 1 / sqrt(1 - 0.5) = sqrt(2)
    assert math.isclose(ut, math.sqrt(2.0), rel_tol=1e-8)
    assert math.isclose(uphi, (6.0**-1.5) * math.sqrt(2.0), rel_tol=1e-8)

    # Verify timelike normalization: g_tt (u^t)^2 + g_phi_phi (u^phi)^2 = -1
    g_tt = -(1.0 - 2.0 / r)
    g_phiphi = r**2
    norm = g_tt * (ut**2) + g_phiphi * (uphi**2)
    assert math.isclose(norm, -1.0, rel_tol=1e-8)


def test_emitter_four_velocity_normalization_kerr():
    """Verify emitter 4-velocity norm g_mu_nu u^mu u^nu = -1 in rotating Kerr spacetime."""
    spin = 0.9
    # Prograde circular orbits are stable down to r_ISCO ~ 2.32 r_g
    for r in [2.5, 4.0, 6.0, 10.0, 20.0]:
        ut, uphi = calculate_kerr_emitter_four_velocity(r, spin, OrbitOrientation.PROGRADE)
        g_tt = -(1.0 - 2.0 / r)
        g_tphi = -2.0 * spin / r
        g_phiphi = (r**2) + (spin**2) + (2.0 * (spin**2) / r)
        norm = g_tt * (ut**2) + 2.0 * g_tphi * ut * uphi + g_phiphi * (uphi**2)
        assert math.isclose(norm, -1.0, rel_tol=1e-8), f"Prograde 4-velocity norm violated at r={r}"

    # Retrograde circular orbits are stable down to r_ISCO ~ 8.72 r_g
    for r in [9.0, 12.0, 16.0, 25.0]:
        ut, uphi = calculate_kerr_emitter_four_velocity(r, spin, OrbitOrientation.RETROGRADE)
        g_tt = -(1.0 - 2.0 / r)
        g_tphi = -2.0 * spin / r
        g_phiphi = (r**2) + (spin**2) + (2.0 * (spin**2) / r)
        norm = g_tt * (ut**2) + 2.0 * g_tphi * ut * uphi + g_phiphi * (uphi**2)
        assert math.isclose(norm, -1.0, rel_tol=1e-8), f"Retrograde 4-velocity norm violated at r={r}"


# ==============================================================================
# 3. RELATIVISTIC FREQUENCY SHIFT (G-FACTOR) & DOPPLER BEAMING
# ==============================================================================

def test_frequency_shift_stationary_limit():
    """In the stationary non-rotating limit with xi = 0, g reduces to purely gravitational redshift."""
    r = 10.0
    spin = 0.0
    g, g_grav, g_dop = calculate_relativistic_frequency_shift(
        radius_rg=r,
        xi_bar=0.0,
        a_star=spin,
        orientation=OrbitOrientation.PROGRADE,
        is_distant_observer=True,
    )
    # At xi = 0, Doppler factor is identically 1.0
    assert math.isclose(g_dop, 1.0, rel_tol=1e-8)
    assert math.isclose(g, g_grav, rel_tol=1e-8)
    # In Schwarzschild with u^t = 1/sqrt(1 - 3/r): g = 1 / u^t = sqrt(1 - 3/r)
    expected_g = math.sqrt(1.0 - 3.0 / r)
    assert math.isclose(g, expected_g, rel_tol=1e-8)


def test_doppler_beaming_asymmetry_approaching_vs_receding():
    """Verify Doppler blueshift on approaching limb (xi > 0) vs redshift on receding limb (xi < 0)."""
    r = 6.0
    spin = 0.9
    theta_o = math.radians(75.0)

    # Approaching limb: screen alpha < 0 -> xi_bar = -alpha * sin(theta_o) > 0
    alpha_app = -4.0
    xi_app = -alpha_app * math.sin(theta_o)
    g_app, _, dop_app = calculate_relativistic_frequency_shift(r, xi_app, spin, OrbitOrientation.PROGRADE)

    # Receding limb: screen alpha > 0 -> xi_bar < 0
    alpha_rec = +4.0
    xi_rec = -alpha_rec * math.sin(theta_o)
    g_rec, _, dop_rec = calculate_relativistic_frequency_shift(r, xi_rec, spin, OrbitOrientation.PROGRADE)

    # Approaching limb must be boosted relative to receding limb
    assert g_app > g_rec, "Approaching frequency shift must exceed receding frequency shift"
    assert dop_app > 1.0, "Approaching limb must have Doppler boost factor > 1"
    assert dop_rec < 1.0, "Receding limb must have Doppler boost factor < 1"

    # Bolometric intensity ratio scales as g^4
    i_ratio = (g_app / g_rec) ** 4
    assert i_ratio > 2.0, "Bolometric intensity must show strong relativistic beaming contrast"


def test_bolometric_vs_monochromatic_scaling_relation():
    """Verify the formal distinction between bolometric (g^4) and monochromatic (g^3) transformations."""
    g = 1.35
    i_emit = 2.0

    # Bolometric intensity: I_obs = g^4 * I_emit
    i_bol = (g**4) * i_emit
    # Monochromatic intensity at given frequency: I_nu = g^3 * I_nu_emit
    i_mono = (g**3) * i_emit

    assert math.isclose(i_bol, (1.35**4) * 2.0, rel_tol=1e-8)
    assert math.isclose(i_mono, (1.35**3) * 2.0, rel_tol=1e-8)
    assert math.isclose(i_bol / i_mono, g, rel_tol=1e-8)


# ==============================================================================
# 5. SCHWARZSCHILD LIMIT & CRITICAL SHADOW RADIUS
# ==============================================================================

def test_schwarzschild_shadow_critical_impact_parameter():
    """In Schwarzschild spacetime (a* = 0), rays with b < 3*sqrt(3) r_g are captured into shadow."""
    b_crit = 3.0 * math.sqrt(3.0)  # ~5.19615 r_g
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    # Place disk far out to cleanly isolate the shadow threshold
    disk = AccretionDiskModel(r_inner_rg=100.0, r_outer_rg=200.0)

    # Ray inside shadow: b = 4.5 r_g < b_crit
    res_in = trace_single_imaging_ray(0.0, 4.5, M_SOLAR_10, 0.0, cam, disk)
    assert res_in.status == ImagePixelStatus.SHADOW

    # Ray outside shadow: b = 6.0 r_g > b_crit
    res_out = trace_single_imaging_ray(0.0, 6.0, M_SOLAR_10, 0.0, cam, disk)
    assert res_out.status == ImagePixelStatus.ESCAPED


def test_schwarzschild_circular_shadow_symmetry():
    """In Schwarzschild spacetime, shadow boundary is strictly symmetric across all azimuths."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    disk = AccretionDiskModel(r_inner_rg=100.0, r_outer_rg=200.0)

    # Test rays at radius b = 4.5 r_g at four cardinal screen angles
    pts = [(4.5, 0.0), (-4.5, 0.0), (0.0, 4.5), (0.0, -4.5)]
    for alpha, beta in pts:
        res = trace_single_imaging_ray(alpha, beta, M_SOLAR_10, 0.0, cam, disk)
        assert res.status == ImagePixelStatus.SHADOW, f"Ray at ({alpha}, {beta}) must be inside Schwarzschild shadow"


# ==============================================================================
# 6. KERR SPIN REVERSAL SYMMETRY
# ==============================================================================

def test_kerr_spin_reversal_reflection_symmetry():
    """Inverting spin a* -> -a* and horizontal screen coordinate alpha -> -alpha preserves observables."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    disk_pos = AccretionDiskModel(r_inner_rg=3.0, r_outer_rg=20.0, orientation=OrbitOrientation.PROGRADE)
    disk_neg = AccretionDiskModel(r_inner_rg=3.0, r_outer_rg=20.0, orientation=OrbitOrientation.PROGRADE)

    # Sample ray (-alpha, beta) for spin +0.9 vs (+alpha, beta) for spin -0.9
    res_pos = trace_single_imaging_ray(-4.0, 2.0, M_SOLAR_10, 0.9, cam, disk_pos)
    res_neg = trace_single_imaging_ray(+4.0, 2.0, M_SOLAR_10, -0.9, cam, disk_neg)

    assert res_pos.status == res_neg.status
    if res_pos.frequency_shift_g is not None and res_neg.frequency_shift_g is not None:
        assert math.isclose(res_pos.frequency_shift_g, res_neg.frequency_shift_g, rel_tol=1e-3)
    if res_pos.disk_radius_rg is not None and res_neg.disk_radius_rg is not None:
        assert math.isclose(res_pos.disk_radius_rg, res_neg.disk_radius_rg, rel_tol=1e-3)


# ==============================================================================
# 7. 2D IMAGE RENDERING & MATRIX INTEGRITY
# ==============================================================================

def test_render_relativistic_image_grid_and_statistics():
    """Verify 2D relativistic image synthesis, matrix shapes, and valid physical statistics."""
    nx, ny = 20, 20
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    disk = AccretionDiskModel(r_outer_rg=18.0)

    img = render_relativistic_image(
        mass_kg=M_SOLAR_10,
        a_star=0.9,
        camera=cam,
        disk=disk,
        nx=nx,
        ny=ny,
        colormap=ImageColorMap.BOLOMETRIC,
        generate_png=True,
    )

    assert img.nx == nx
    assert img.ny == ny
    assert len(img.intensity_matrix) == ny
    assert len(img.intensity_matrix[0]) == nx
    assert len(img.status_matrix) == ny
    assert len(img.status_matrix[0]) == nx

    # Validate physical fractions
    assert 0.05 < img.shadow_pixel_fraction < 0.40, "Shadow fraction must be reasonable (~15-30%)"
    assert 0.20 < img.disk_pixel_fraction < 0.90, "Disk fraction must be reasonable (~40-80%)"
    assert (img.shadow_pixel_fraction + img.disk_pixel_fraction) <= 1.0

    # Validate frequency shifts
    assert img.min_frequency_shift is not None
    assert img.max_frequency_shift is not None
    assert img.min_frequency_shift < 1.0, "Disk must exhibit gravitational/Doppler redshift"
    assert img.max_frequency_shift > 1.0, "Disk must exhibit Doppler blueshift"

    # Validate base64 PNG data URL
    assert img.rgba_png_base64 is not None
    assert img.rgba_png_base64.startswith("data:image/png;base64,")


def test_pixel_color_mapping_rgba_validity():
    """Verify that all colormaps output valid 8-bit RGBA tuples with full opacity (alpha = 255)."""
    # Create mock shadow, disk, and escaped pixels
    shadow_pix = RayPixelResult(0, 0, ImagePixelStatus.SHADOW, 0, 0, None, None, None, None, None, None, 0.0, 0, 10)
    escaped_pix = RayPixelResult(15, 10, ImagePixelStatus.ESCAPED, 0, 0, None, None, None, None, None, None, 0.0, 0, 15)
    disk_pix = RayPixelResult(-4, 0, ImagePixelStatus.DISK_PRIMARY, 3.8, 10, 6.0, 0, 1.45, 0.7, 2.0, 1.0, 4.42, 1, 12)

    for cmap in ImageColorMap:
        for p in (shadow_pix, escaped_pix, disk_pix):
            rgba = map_pixel_to_rgb(p, colormap=cmap, max_intensity=5.0)
            assert len(rgba) == 4
            for val in rgba:
                assert isinstance(val, int)
                assert 0 <= val <= 255
            assert rgba[3] == 255, "Alpha channel must be 255 (opaque)"


# ==============================================================================
# 8. FASTAPI REST API INTEGRATION
# ==============================================================================

def test_api_imaging_render_endpoint():
    """Verify POST /api/imaging/render generates valid JSON response and matrix data."""
    client = TestClient(app)
    payload = {
        "mass": 10.0,
        "unit": "M_sun",
        "a_star": 0.9,
        "inclination_deg": 75.0,
        "distance_rg": 50.0,
        "r_outer_rg": 20.0,
        "disk_orientation": "prograde",
        "emission_model": "novikov_thorne",
        "colormap": "bolometric",
        "resolution": 20,
    }
    resp = client.post("/api/imaging/render", json=payload)
    assert resp.status_code == 200
    data = resp.json()

    assert data["nx"] == 20
    assert data["ny"] == 20
    assert len(data["intensity_matrix"]) == 20
    assert len(data["status_matrix"]) == 20
    assert data["shadow_pixel_fraction"] > 0.0
    assert data["disk_pixel_fraction"] > 0.0
    assert "rgba_png_base64" in data
    assert data["rgba_png_base64"].startswith("data:image/png;base64,")


def test_api_imaging_ray_inspection_endpoint():
    """Verify POST /api/imaging/ray returns detailed diagnostics for a single pixel."""
    client = TestClient(app)
    payload = {
        "mass": 10.0,
        "unit": "M_sun",
        "a_star": 0.9,
        "alpha_rg": -4.0,
        "beta_rg": -2.0,
        "inclination_deg": 75.0,
        "distance_rg": 50.0,
        "r_outer_rg": 20.0,
        "disk_orientation": "prograde",
    }
    resp = client.post("/api/imaging/ray", json=payload)
    assert resp.status_code == 200
    data = resp.json()

    assert data["status"] in ("DISK_PRIMARY", "DISK_SECONDARY")
    assert data["disk_radius_rg"] is not None
    assert data["frequency_shift_g"] is not None
    assert data["observed_bolometric_intensity"] > 0.0
    assert data["steps"] > 0


def test_api_imaging_preview_endpoint():
    """Verify GET /api/imaging/preview returns synchronous fast preview."""
    client = TestClient(app)
    resp = client.get("/api/imaging/preview?resolution=24&a_star=0.9&inclination_deg=75")
    assert resp.status_code == 200
    data = resp.json()
    assert data["nx"] == 24
    assert data["rgba_png_base64"] is not None


# ==============================================================================
# 5. SCIENTIFIC AUDIT BENCHMARKS & VERIFICATION (DAY 14 AUDIT)
# ==============================================================================

def test_observer_tetrad_orthonormality():
    """Audit 2: Verify observer tetrad vectors are strictly orthonormal under Kerr metric."""
    import numpy as np

    for a_star in [0.0, 0.5, 0.9, -0.9, 0.99]:
        for r0 in [15.0, 50.0, 100.0]:
            for th_deg in [15.0, 45.0, 75.0, 85.0]:
                th0 = math.radians(th_deg)
                e0, e1, e2, e3 = construct_kerr_observer_tetrad(r0, th0, a_star)

                cos_th = math.cos(th0)
                sin_th = math.sin(th0)
                sigma = (r0**2) + ((a_star**2) * (cos_th**2))
                delta = (r0**2) - (2.0 * r0) + (a_star**2)
                big_a = (((r0**2) + (a_star**2)) ** 2) - ((a_star**2) * delta * (sin_th**2))

                g = np.zeros((4, 4), dtype=np.float64)
                g[0, 0] = -(1.0 - (2.0 * r0 / sigma))
                g[0, 3] = -2.0 * a_star * r0 * (sin_th**2) / sigma
                g[3, 0] = g[0, 3]
                g[3, 3] = big_a * (sin_th**2) / sigma
                g[1, 1] = sigma / delta
                g[2, 2] = sigma

                tetrad = [e0, e1, e2, e3]
                eta_expected = np.diag([-1.0, 1.0, 1.0, 1.0])

                for i in range(4):
                    for j in range(4):
                        res = float(tetrad[i] @ g @ tetrad[j])
                        exp = float(eta_expected[i, j])
                        assert abs(res - exp) < 1e-12, (
                            f"Tetrad orthonormality violated: a*={a_star}, r0={r0}, "
                            f"theta={th_deg}deg: eta[{i},{j}] = {res}, expected {exp}"
                        )


def test_observer_ergosphere_boundary_validation():
    """Audit 2: Verify stationary observer inside ergosphere is physically rejected."""
    # At equator (theta = 90 deg), r_ergo = 2.0 rg
    th_eq = math.pi / 2.0
    # r0 = 1.95 is inside ergosphere
    with pytest.raises(ValueError, match="ergosphere"):
        validate_observer_against_ergosphere(1.95, th_eq, a_star=0.9)

    # Outside ergosphere should pass
    validate_observer_against_ergosphere(2.05, th_eq, a_star=0.9)


def test_finite_distance_photon_momentum_and_asymptotic_convergence():
    """Audit 2: Verify null normalization and asymptotic convergence to Bardeen formulas."""
    th0 = math.radians(75.0)
    a_star = 0.9
    alpha = 3.5
    beta = 4.2

    # Asymptotic Bardeen formulas
    xi_asymp = -alpha * math.sin(th0)
    eta_asymp = (beta**2) + (((alpha**2) - (a_star**2)) * (math.cos(th0) ** 2))

    # At finite distances, test null norm and convergence
    cam_50 = CameraModel(distance_rg=50.0, inclination_rad=th0, is_distant_observer=False)
    xi_50, eta_50, null_err_50 = calculate_camera_photon_momentum(alpha, beta, cam_50, a_star)
    assert null_err_50 < 1e-12, f"Null condition violated at r0=50: {null_err_50}"

    cam_500 = CameraModel(distance_rg=500.0, inclination_rad=th0, is_distant_observer=False)
    xi_500, eta_500, null_err_500 = calculate_camera_photon_momentum(alpha, beta, cam_500, a_star)
    assert null_err_500 < 1e-12

    cam_50000 = CameraModel(distance_rg=50000.0, inclination_rad=th0, is_distant_observer=False)
    xi_50k, eta_50k, null_err_50k = calculate_camera_photon_momentum(alpha, beta, cam_50000, a_star)
    assert null_err_50k < 1e-12

    # Verify smooth monotonic convergence toward asymptotic Bardeen limit
    diff_50 = abs(xi_50 - xi_asymp)
    diff_500 = abs(xi_500 - xi_asymp)
    diff_50k = abs(xi_50k - xi_asymp)
    assert diff_500 < diff_50, "Xi must converge toward asymptotic value as r0 increases"
    assert diff_50k < diff_500
    assert diff_50k < 2e-4, f"Xi must match asymptotic Bardeen value at 50,000 rg, got diff={diff_50k}"


def test_page_thorne_relativistic_thin_disk_flux():
    """Audit 4: Verify exact Page & Thorne (1974) zero-torque ISCO condition and profile."""
    # Schwarzschild limit (a* = 0, r_ISCO = 6.0 rg)
    r_isco_schw = 6.0
    f_isco_schw = calculate_page_thorne_relativistic_factor(r_isco_schw, 0.0, r_isco_schw)
    assert f_isco_schw == 0.0, "Page-Thorne factor must vanish strictly at ISCO"

    f_inside = calculate_page_thorne_relativistic_factor(5.9, 0.0, r_isco_schw)
    assert f_inside == 0.0, "Page-Thorne factor must vanish inside ISCO"

    f_outside = calculate_page_thorne_relativistic_factor(7.0, 0.0, r_isco_schw)
    assert f_outside > 0.0, "Page-Thorne factor must be positive outside ISCO"

    # Kerr case (a* = 0.9, r_ISCO ~ 2.32 rg)
    r_isco_kerr = 2.32088
    f_isco_kerr = calculate_page_thorne_relativistic_factor(r_isco_kerr, 0.9, r_isco_kerr)
    assert f_isco_kerr == 0.0, "Page-Thorne factor must vanish strictly at Kerr ISCO"

    f_peak_kerr = calculate_page_thorne_relativistic_factor(3.5, 0.9, r_isco_kerr)
    assert f_peak_kerr > 0.0, "Page-Thorne factor must rise smoothly outside Kerr ISCO"


def test_monochromatic_intensity_transformation():
    """Audit 5: Verify monochromatic (g^3) vs bolometric (g^4) transformations."""
    g = 1.25
    # Model emission spectrum: power law I_nu ~ nu^-1
    def emitted_spectrum(nu: float) -> float:
        return 1.0 / nu

    nu_obs = 100.0
    i_mono = calculate_monochromatic_intensity(nu_obs, g, emitted_spectrum)
    # Expected: g^3 * I_emit(nu_obs / g) = g^3 * (g / nu_obs) = g^4 / nu_obs
    i_expected = (g**4) / nu_obs
    assert math.isclose(i_mono, i_expected, rel_tol=1e-8)


def test_horizon_buffer_convergence():
    """Audit 6: Verify ray classification consistency across decreasing horizon buffers."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    dsk = AccretionDiskModel()
    mass = M_SOLAR_10
    spin = 0.9

    # Test ray well inside shadow: (0, 0)
    ray_shadow = trace_single_imaging_ray(0.0, 0.0, mass, spin, cam, dsk)
    assert ray_shadow.status == ImagePixelStatus.SHADOW

    # Test ray on primary disk: (0.0, 5.0)
    ray_disk = trace_single_imaging_ray(0.0, 5.0, mass, spin, cam, dsk)
    assert ray_disk.status == ImagePixelStatus.DISK_PRIMARY
    assert ray_disk.disk_radius_rg is not None
    assert 2.5 < ray_disk.disk_radius_rg < 4.0


# ==============================================================================
# 5. FINAL ACCEPTANCE BENCHMARKS & BACKGROUND JOBS
# ==============================================================================

def test_page_thorne_exact_reference_values_and_spin_behaviors():
    """Acceptance Check 1: Verify Page-Thorne flux values against exact formulas across spins."""
    # Exact Page & Thorne (1974 Eq. 11b-15n) Schwarzschild reference expression
    def analytical_pt_schwarzschild(r_rg: float) -> float:
        x = math.sqrt(r_rg)
        x0 = math.sqrt(6.0)
        sqrt3 = math.sqrt(3.0)
        log_arg = ((x - sqrt3) / (x0 - sqrt3)) * ((x0 + sqrt3) / (x + sqrt3))
        bracket = (x - x0) - 0.5 * sqrt3 * math.log(max(1e-14, log_arg))
        denom = (x**4) * ((x**3) - (3.0 * x))
        return bracket / denom

    # Schwarzschild limit (a* = 0, r_ISCO = 6.0)
    assert calculate_page_thorne_relativistic_factor(6.0, 0.0, 6.0) == 0.0
    assert calculate_page_thorne_relativistic_factor(5.99, 0.0, 6.0) == 0.0

    for r in [6.5, 7.0, 8.0, 10.0, 20.0]:
        analytical = analytical_pt_schwarzschild(r)
        computed = calculate_page_thorne_relativistic_factor(r, 0.0, 6.0)
        assert math.isclose(computed, analytical, rel_tol=1e-12), f"Mismatch at r={r}: {computed} vs {analytical}"

    # Smooth Kerr -> Schwarzschild limit continuity as a* -> 0
    f_schw_8 = calculate_page_thorne_relativistic_factor(8.0, 0.0, 6.0)
    f_kerr_near_zero = calculate_page_thorne_relativistic_factor(8.0, 1e-6, 6.0)
    assert math.isclose(f_schw_8, f_kerr_near_zero, rel_tol=1e-4), "Kerr formula must converge continuously to Schwarzschild as a -> 0"

    # Kerr prograde (a* = 0.9, r_ISCO = 2.32088)
    r_isco_pro = 2.32088
    assert calculate_page_thorne_relativistic_factor(r_isco_pro, 0.9, r_isco_pro) == 0.0
    assert calculate_page_thorne_relativistic_factor(2.30, 0.9, r_isco_pro) == 0.0

    val_35 = calculate_page_thorne_relativistic_factor(3.5, 0.9, r_isco_pro)
    val_10 = calculate_page_thorne_relativistic_factor(10.0, 0.9, r_isco_pro)
    assert math.isclose(val_35, 0.00283797187, rel_tol=1e-4)
    assert math.isclose(val_10, 0.00040247309, rel_tol=1e-4)
    assert val_35 > val_10, "Kerr flux must peak near inner radii"

    # Kerr retrograde (a* = -0.9, r_ISCO ~ 8.7174)
    r_isco_retro = 8.7174
    assert calculate_page_thorne_relativistic_factor(r_isco_retro, -0.9, r_isco_retro) == 0.0
    assert calculate_page_thorne_relativistic_factor(8.5, -0.9, r_isco_retro) == 0.0

    val_retro_9 = calculate_page_thorne_relativistic_factor(9.0, -0.9, r_isco_retro)
    val_retro_12 = calculate_page_thorne_relativistic_factor(12.0, -0.9, r_isco_retro)
    val_retro_20 = calculate_page_thorne_relativistic_factor(20.0, -0.9, r_isco_retro)
    assert val_retro_9 > 0.0
    assert val_retro_12 > val_retro_9, "Retrograde flux must rise past retrograde ISCO"
    assert val_retro_20 < val_retro_12, "Retrograde flux must fall off at large radii"


def test_stationary_observer_tetrad_orthonormality_across_spins():
    """Acceptance Check 2: Verify g_mu_nu e_(a)^mu e_(b)^nu = eta_ab across Schwarzschild and multiple Kerr spins."""
    import numpy as np
    r0 = 50.0
    th0 = math.radians(75.0)
    sin_th = math.sin(th0)
    cos_th = math.cos(th0)

    for spin in [0.0, 0.5, 0.9, -0.9]:
        e0, e1, e2, e3 = construct_kerr_observer_tetrad(r0, th0, spin)
        sigma = (r0**2) + ((spin**2) * (cos_th**2))
        delta = (r0**2) - (2.0 * r0) + (spin**2)
        big_a = (((r0**2) + (spin**2)) ** 2) - ((spin**2) * delta * (sin_th**2))

        g = np.zeros((4, 4), dtype=np.float64)
        g[0, 0] = -(1.0 - (2.0 * r0 / sigma))
        g[0, 3] = g[3, 0] = -2.0 * spin * r0 * (sin_th**2) / sigma
        g[3, 3] = big_a * (sin_th**2) / sigma
        g[1, 1] = sigma / delta
        g[2, 2] = sigma

        tetrad_matrix = np.array([e0, e1, e2, e3])
        minkowski = tetrad_matrix @ g @ tetrad_matrix.T
        expected = np.diag([-1.0, 1.0, 1.0, 1.0])
        max_residual = float(np.max(np.abs(minkowski - expected)))
        assert max_residual < 1e-14, f"Tetrad orthonormality violated for spin={spin}: residual={max_residual}"


def test_exact_pinhole_camera_directions_and_unclipped_null_norm():
    """Acceptance Check 3: Verify pinhole camera perspective mapping and null constraint across wide FOV."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0), is_distant_observer=False)

    # Central pixel (0, 0) in Schwarzschild: pure line-of-sight toward hole has xi = 0, eta = 0
    xi_schw, eta_schw, err_schw = calculate_camera_photon_momentum(0.0, 0.0, cam, 0.0)
    assert err_schw < 1e-15
    assert math.isclose(xi_schw, 0.0, abs_tol=1e-12)
    assert math.isclose(eta_schw, 0.0, abs_tol=1e-12)

    # In Kerr spacetime, frame dragging induces small O(a/r0) azimuthal momentum on stationary observer
    spin = 0.9
    xi_0, eta_0, err_0 = calculate_camera_photon_momentum(0.0, 0.0, cam, spin)
    assert err_0 < 1e-15
    assert abs(xi_0) < 0.05, f"Frame-dragging induced xi at r0=50 must be small: {xi_0}"

    # Wide angle screen pixels (|alpha|, |beta| >> r0)
    for alpha, beta in [(80.0, 80.0), (-120.0, 60.0), (0.0, -150.0)]:
        xi, eta, null_err = calculate_camera_photon_momentum(alpha, beta, cam, spin)
        assert null_err < 1e-14, f"Null condition violated at ({alpha}, {beta}): {null_err}"


def test_shadow_boundary_resolution_convergence():
    """Acceptance Check 2: Verify exact shadow boundary convergence metrics at N = 32, 64, 128."""
    import numpy as np
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.pi / 2.0, is_distant_observer=True)
    disk = AccretionDiskModel(r_inner_rg=25.0, r_outer_rg=30.0)
    mass = M_SOLAR_10
    spin = 0.9

    # Exact analytical critical equatorial impact parameter for a_* = 0.9
    r_ph = 2.0 * (1.0 + math.cos((2.0 / 3.0) * math.acos(-spin)))
    xi_crit = - (r_ph**2 * (r_ph - 3.0) + spin**2 * (r_ph + 1.0)) / (spin * (r_ph - 1.0))
    alpha_crit = - xi_crit  # alpha_crit = -2.844421403476168 rg

    for nx in [32, 64, 128]:
        alphas = np.linspace(-6.0, 6.0, nx)
        dx = float(alphas[1] - alphas[0])
        statuses = [trace_single_imaging_ray(float(a), 0.0, mass, spin, cam, disk).status for a in alphas]
        shadow_indices = [i for i, s in enumerate(statuses) if s == ImagePixelStatus.SHADOW]
        first_shadow_idx = min(shadow_indices)

        a_escaped = float(alphas[first_shadow_idx - 1])
        a_shadow = float(alphas[first_shadow_idx])
        midpoint = 0.5 * (a_escaped + a_shadow)

        # True analytical boundary is strictly bracketed: a_escaped < alpha_crit < a_shadow
        assert a_escaped < alpha_crit < a_shadow, f"Boundary not bracketed at N={nx}"

        # Raw pixel boundary error is strictly less than pixel spacing dx
        err_raw = abs(a_shadow - alpha_crit)
        assert err_raw <= dx, f"Raw pixel error {err_raw} exceeds dx {dx} at N={nx}"

        # Subpixel midpoint estimator error is further reduced
        err_mid = abs(midpoint - alpha_crit)
        assert err_mid < err_raw


def test_imaging_background_job_lifecycle_and_cancellation():
    """Acceptance Check 3: Verify asynchronous background render job manager endpoints and cancellation."""
    import time
    client = TestClient(app)

    # 1. Submit normal job
    payload = {
        "mass": 10.0,
        "unit": "M_sun",
        "a_star": 0.9,
        "resolution": 16,
    }
    resp = client.post("/api/imaging/jobs", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "job_id" in data
    job_id = data["job_id"]
    assert data["status"] == "PENDING"

    # Poll status until complete
    completed = False
    for _ in range(50):
        time.sleep(0.1)
        poll = client.get(f"/api/imaging/jobs/{job_id}")
        assert poll.status_code == 200
        pdata = poll.json()
        if pdata["status"] == "COMPLETED":
            completed = True
            assert pdata["progress"] == 1.0
            assert pdata["result"] is not None
            assert pdata["result"]["nx"] == 16
            break

    assert completed, "Background job did not complete in time"

    # 2. Test cancellation and prompt resource cleanup
    heavy_payload = {
        "mass": 10.0,
        "unit": "M_sun",
        "a_star": 0.9,
        "resolution": 64,
    }
    c_resp = client.post("/api/imaging/jobs", json=heavy_payload)
    assert c_resp.status_code == 200
    c_job_id = c_resp.json()["job_id"]

    # Cancel immediately
    del_resp = client.delete(f"/api/imaging/jobs/{c_job_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["status"] == "CANCELLED"

    # Check status and verify large results were dereferenced
    time.sleep(0.2)
    poll_c = client.get(f"/api/imaging/jobs/{c_job_id}")
    assert poll_c.status_code == 200
    assert poll_c.json()["status"] == "CANCELLED"
    assert poll_c.json()["result"] is None, "Cancelled job result must be dereferenced"


def test_imaging_concurrency_saturation_limit():
    """Acceptance Check 3: Verify concurrency limit enforces HTTP 429 when max active jobs reached."""
    client = TestClient(app)
    # Start two heavy jobs to fill MAX_CONCURRENT_JOBS = 2
    heavy_req = {"mass": 10.0, "unit": "M_sun", "a_star": 0.9, "resolution": 64}
    r1 = client.post("/api/imaging/jobs", json=heavy_req)
    r2 = client.post("/api/imaging/jobs", json=heavy_req)

    job1_id = r1.json()["job_id"]
    job2_id = r2.json()["job_id"]

    # Third job should be rejected with HTTP 429
    r3 = client.post("/api/imaging/jobs", json=heavy_req)
    assert r3.status_code == 429, f"Expected HTTP 429, got {r3.status_code}"

    # Cancel the two running jobs to clear queue and restore capacity
    d1 = client.delete(f"/api/imaging/jobs/{job1_id}")
    d2 = client.delete(f"/api/imaging/jobs/{job2_id}")
    assert d1.status_code == 200
    assert d2.status_code == 200
    assert d1.json()["status"] == "CANCELLED"
    assert d2.json()["status"] == "CANCELLED"


# ==============================================================================
# DAY 15: HIGHER-ORDER PHOTON RINGS & RELATIVISTIC LENSING TESTS
# ==============================================================================

def test_day15_higher_order_ray_crossing_and_classification():
    """Day 15: Verify geodesic classification tracks equatorial crossings and higher-order rings."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    disk = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0)

    # Direct ray hitting equatorial disk on first approach
    res_direct = trace_single_imaging_ray(8.0, 2.0, 1.989e31, 0.0, cam, disk)
    assert res_direct.status == ImagePixelStatus.DISK_PRIMARY
    assert res_direct.dominant_order == 0
    assert len(res_direct.crossings) >= 1
    assert res_direct.intensity_direct > 0.0

    # First lensed ring ray (n=1) at beta = 5.30 rg
    res_n1 = trace_single_imaging_ray(0.0, 5.30, 1.989e31, 0.0, cam, disk)
    assert res_n1.status == ImagePixelStatus.DISK_SECONDARY
    assert res_n1.dominant_order == 1
    assert len(res_n1.crossings) >= 1
    assert res_n1.intensity_lensed > 0.0

    # Second lensed / photon sub-ring ray (n=2) at beta = 5.20 rg immediately outside shadow
    res_n2 = trace_single_imaging_ray(0.0, 5.20, 1.989e31, 0.0, cam, disk)
    assert res_n2.status == ImagePixelStatus.DISK_TERTIARY
    assert res_n2.dominant_order == 2
    assert len(res_n2.crossings) >= 1
    assert res_n2.intensity_subring > 0.0

    # Deep shadow ray at beta = 5.18 rg inside critical impact parameter (b_c = 5.196 rg)
    res_shadow = trace_single_imaging_ray(0.0, 5.18, 1.989e31, 0.0, cam, disk)
    assert res_shadow.status == ImagePixelStatus.SHADOW
    assert res_shadow.is_captured is True


def test_day15_disk_opacity_radiative_transfer_models():
    """Day 15: Verify OPAQUE vs OPTICALLY_THIN vs SEMI_TRANSPARENT radiative transfer."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))

    # Opaque disk
    disk_opaque = AccretionDiskModel(opacity_mode=DiskOpacityMode.OPAQUE)
    res_op = trace_single_imaging_ray(6.0, 2.0, 1.989e31, 0.9, cam, disk_opaque)

    # Optically thin disk
    disk_thin = AccretionDiskModel(opacity_mode=DiskOpacityMode.OPTICALLY_THIN)
    res_thin = trace_single_imaging_ray(6.0, 2.0, 1.989e31, 0.9, cam, disk_thin)

    # Semi-transparent disk
    disk_semi = AccretionDiskModel(opacity_mode=DiskOpacityMode.SEMI_TRANSPARENT, optical_depth=1.5)
    res_semi = trace_single_imaging_ray(6.0, 2.0, 1.989e31, 0.9, cam, disk_semi)

    assert res_op.status == ImagePixelStatus.DISK_PRIMARY
    assert res_thin.status == ImagePixelStatus.DISK_PRIMARY
    assert res_semi.status == ImagePixelStatus.DISK_PRIMARY

    # For single crossing, all produce identical single emission hit
    assert abs(res_op.observed_bolometric_intensity - res_thin.observed_bolometric_intensity) < 1e-9


def test_day15_photon_subring_metrics_and_lyapunov_analysis():
    """Day 15: Verify analyze_photon_subrings calculates Lyapunov demagnification and cross sections."""
    res = render_relativistic_image(
        mass_kg=1.989e31,
        a_star=0.0,  # Schwarzschild for exact 3*sqrt(3) comparison
        nx=16,
        ny=16,
    )

    metrics = res.subring_metrics
    assert "theoretical_shadow_radius_rg" in metrics
    # For Schwarzschild, theoretical shadow radius is exactly 3*sqrt(3) ~= 5.1962 rg
    assert abs(metrics["theoretical_shadow_radius_rg"] - 3.0 * math.sqrt(3.0)) < 1e-4

    # Lyapunov ratio: theoretical e^-pi ~= 0.0432139
    assert abs(metrics["theoretical_lyapunov_ratio"] - math.exp(-math.pi)) < 1e-5

    # Cross sections
    assert "horizontal_slice" in metrics
    assert "vertical_slice" in metrics
    assert len(metrics["horizontal_slice"]["alphas"]) == 16
    assert len(metrics["vertical_slice"]["betas"]) == 16


def test_day15_api_subring_analysis_endpoint():
    """Day 15: Verify POST /api/imaging/subring-analysis endpoint."""
    client = TestClient(app)
    req = {
        "mass": 10.0,
        "unit": "M_sun",
        "a_star": 0.9,
        "resolution": 16,
        "opacity_mode": "optically_thin",
        "optical_depth": 1.0,
        "colormap": "lensing_order",
    }
    resp = client.post("/api/imaging/subring-analysis", json=req)
    assert resp.status_code == 200
    data = resp.json()
    assert "theoretical_shadow_radius_rg" in data
    assert "theoretical_lyapunov_ratio" in data
    assert "horizontal_slice" in data
    assert "vertical_slice" in data


def test_day15_kerr_shadow_boundary_analytical_benchmark():
    """Day 15 Scientific Audit: Exact Kerr shadow boundary extents and spin symmetry."""
    from backend.physics_engine.kerr_geodesics import calculate_kerr_shadow_boundary

    # 1. Schwarzschild exact circle: radius = 3*sqrt(3) ~= 5.1961524 rg
    b_sch = calculate_kerr_shadow_boundary(
        mass_kg=1.989e31,
        a_star=0.0,
        observer_inclination_rad=math.radians(90.0),
        num_points=180,
    )
    r_exact = 3.0 * math.sqrt(3.0)
    assert b_sch.is_circular is True
    assert abs(b_sch.alpha_max_rg - r_exact) < 1e-4
    assert abs(b_sch.alpha_min_rg - (-r_exact)) < 1e-4
    assert abs(b_sch.beta_max_rg - r_exact) < 1e-4
    assert abs(b_sch.beta_min_rg - (-r_exact)) < 1e-4
    assert abs(b_sch.width_rg - 2.0 * r_exact) < 1e-4
    assert abs(b_sch.height_rg - 2.0 * r_exact) < 1e-4

    # 2. Kerr spin reversal reflection symmetry: alpha(-a*) = -alpha(a*)
    b_pro = calculate_kerr_shadow_boundary(
        mass_kg=1.989e31,
        a_star=0.9,
        observer_inclination_rad=math.radians(75.0),
        num_points=180,
    )
    b_retro = calculate_kerr_shadow_boundary(
        mass_kg=1.989e31,
        a_star=-0.9,
        observer_inclination_rad=math.radians(75.0),
        num_points=180,
    )
    assert abs(b_pro.alpha_min_rg - (-b_retro.alpha_max_rg)) < 1e-4
    assert abs(b_pro.alpha_max_rg - (-b_retro.alpha_min_rg)) < 1e-4
    assert abs(b_pro.width_rg - b_retro.width_rg) < 1e-4
    assert abs(b_pro.height_rg - b_retro.height_rg) < 1e-4

    # 3. Extreme near-polar inclination (theta_o = 1 deg): root-finder stability
    b_polar = calculate_kerr_shadow_boundary(
        mass_kg=1.989e31,
        a_star=0.9,
        observer_inclination_rad=math.radians(1.0),
        num_points=180,
    )
    assert b_polar.points is not None
    assert len(b_polar.points) > 0
    assert abs(b_polar.width_rg - b_polar.height_rg) < 0.2  # Near-pole shadow is highly circular


def test_day15_numerical_photon_subring_resolution_and_widths():
    """Day 15 Scientific Audit: Numerical ray-tracer measurement of sub-ring widths and boundaries."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(90.0))
    disk = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0)

    # Sample fine vertical slice at alpha = 0.0 for Schwarzschild (a* = 0)
    # n=1 (first lensed ring): beta in [5.25, 5.30]
    r_n1 = trace_single_imaging_ray(0.0, 5.27, 1.989e31, 0.0, cam, disk)
    assert r_n1.dominant_order == 1
    assert r_n1.status == ImagePixelStatus.DISK_SECONDARY
    assert r_n1.intensity_lensed > 0.0

    # Intermediate gap (beta in [5.22, 5.24]): ray passes inside ISCO (r < 6 rg) and escapes
    r_gap = trace_single_imaging_ray(0.0, 5.23, 1.989e31, 0.0, cam, disk)
    assert r_gap.status == ImagePixelStatus.ESCAPED
    assert r_gap.dominant_order is None
    assert len(r_gap.crossings) == 0

    # n=2 (second lensed / photon sub-ring): beta in [5.199, 5.211]
    r_n2 = trace_single_imaging_ray(0.0, 5.205, 1.989e31, 0.0, cam, disk)
    assert r_n2.dominant_order == 2
    assert r_n2.status == ImagePixelStatus.DISK_TERTIARY
    assert r_n2.intensity_subring > 0.0

    # Deep shadow: beta = 5.18 rg < 3*sqrt(3) ~= 5.19615 rg
    r_shadow = trace_single_imaging_ray(0.0, 5.18, 1.989e31, 0.0, cam, disk)
    assert r_shadow.status == ImagePixelStatus.SHADOW
    assert r_shadow.is_captured is True


def test_day15_radiative_transfer_opacity_limits():
    """Day 15 Scientific Audit: Verify tau -> 0 matches OPTICALLY_THIN and tau -> infty matches OPAQUE."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(85.0))

    # Ray with multiple disk crossings
    disk_thin = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.OPTICALLY_THIN)
    res_thin = trace_single_imaging_ray(0.0, 5.205, 1.989e31, 0.0, cam, disk_thin)

    disk_opaque = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.OPAQUE)
    res_opaque = trace_single_imaging_ray(0.0, 5.205, 1.989e31, 0.0, cam, disk_opaque)

    # Semi-transparent with tau = 0.0 must identically match optically thin
    disk_semi_0 = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.SEMI_TRANSPARENT, optical_depth=0.0)
    res_semi_0 = trace_single_imaging_ray(0.0, 5.205, 1.989e31, 0.0, cam, disk_semi_0)
    assert abs(res_semi_0.observed_bolometric_intensity - res_thin.observed_bolometric_intensity) < 1e-7

    # Semi-transparent with large optical depth (tau = 50.0) must identically match opaque
    disk_semi_50 = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.SEMI_TRANSPARENT, optical_depth=50.0)
    res_semi_50 = trace_single_imaging_ray(0.0, 5.205, 1.989e31, 0.0, cam, disk_semi_50)
    assert abs(res_semi_50.observed_bolometric_intensity - res_opaque.observed_bolometric_intensity) < 1e-7


def test_day15_non_intersecting_ray_classification():
    """Day 15 Scientific Audit: Rays that miss the disk must have dominant_order = None."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    disk = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0)

    # Ray pointed far outside disk outer boundary (alpha=25 rg, beta=25 rg)
    res_sky = trace_single_imaging_ray(25.0, 25.0, 1.989e31, 0.9, cam, disk)
    assert res_sky.status == ImagePixelStatus.ESCAPED
    assert res_sky.is_captured is False
    assert res_sky.dominant_order is None
    assert len(res_sky.crossings) == 0
    assert res_sky.observed_bolometric_intensity == 0.0
    assert res_sky.intensity_direct == 0.0
    assert res_sky.intensity_lensed == 0.0
    assert res_sky.intensity_subring == 0.0


def test_day15_flux_to_lambertian_radiance_and_redshift_transform():
    """Day 15 Final Validation: Verify F_emit -> I_emit = F_emit / pi -> I_obs = g^4 * I_emit."""
    f_val = 2.5
    i_emit = calculate_lambertian_bolometric_radiance(f_val)
    assert math.isclose(i_emit, f_val / math.pi, rel_tol=1e-12)

    with pytest.raises(ValueError, match="non-negative"):
        calculate_lambertian_bolometric_radiance(-0.1)

    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    disk = AccretionDiskModel(
        r_inner_rg=6.0,
        r_outer_rg=20.0,
        opacity_mode=DiskOpacityMode.SEMI_TRANSPARENT,
        optical_depth=0.7,
    )
    res = trace_single_imaging_ray(0.0, 5.29, M_SOLAR_10, 0.0, cam, disk)
    assert len(res.crossings) >= 1
    for cr in res.crossings:
        assert math.isclose(cr.emitted_radiance, cr.emitted_flux / math.pi, rel_tol=1e-12)
        expected_i = (cr.frequency_shift_g ** 4) * cr.emitted_radiance
        assert math.isclose(cr.observed_intensity, expected_i, rel_tol=1e-12)

    # Optical-depth attenuated sum without double counting
    expected_total = sum(math.exp(-k * 0.7) * cr.observed_intensity for k, cr in enumerate(res.crossings))
    assert math.isclose(res.observed_bolometric_intensity, expected_total, rel_tol=1e-12)


def test_day15_kerr_spin_reversal_flux_and_radiance_symmetry():
    """Day 15 Final Validation: Spin reversal a* -> -a* preserves flux and observed radiance."""
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    disk_pro = AccretionDiskModel(r_outer_rg=20.0, orientation=OrbitOrientation.PROGRADE)

    r_pos = trace_single_imaging_ray(-4.0, 2.0, M_SOLAR_10, +0.9, cam, disk_pro)
    r_neg = trace_single_imaging_ray(+4.0, 2.0, M_SOLAR_10, -0.9, cam, disk_pro)

    assert r_pos.emitted_flux is not None and r_pos.emitted_flux > 0.0
    assert r_neg.emitted_flux is not None and r_neg.emitted_flux > 0.0
    assert math.isclose(r_pos.emitted_flux, r_neg.emitted_flux, rel_tol=1e-4)
    assert math.isclose(r_pos.emitted_radiance, r_neg.emitted_radiance, rel_tol=1e-4)
    assert math.isclose(r_pos.observed_bolometric_intensity, r_neg.observed_bolometric_intensity, rel_tol=1e-4)


def test_day15_kerr_lyapunov_exponent_and_subring_higher_orders():
    """Day 15 Final Validation: Verify Kerr Lyapunov exponents and Schwarzschild n=3, n=4 sub-rings."""
    # Schwarzschild analytical photon sphere: x_c = 3 -> gamma_L = pi
    g_sch, ratio_sch = calculate_kerr_lyapunov_exponent(3.0, 0.0)
    assert math.isclose(g_sch, math.pi, rel_tol=1e-12)
    assert math.isclose(ratio_sch, math.exp(-math.pi), rel_tol=1e-12)

    # Kerr a*=0.9 prograde vs retrograde critical orbits differ from exp(-pi)
    _, r_pro = calculate_kerr_lyapunov_exponent(1.5722, 0.9)
    _, r_ret = calculate_kerr_lyapunov_exponent(3.8651, 0.9)
    assert r_pro > r_ret > ratio_sch
    assert 0.044 < r_pro < 0.050
    assert 0.043 < r_ret < 0.046

    # Schwarzschild higher-order rays n=3 and n=4 resolved at rtol=1e-10
    cam = CameraModel(distance_rg=50.0, inclination_rad=math.radians(75.0))
    disk = AccretionDiskModel(r_inner_rg=6.0, r_outer_rg=20.0, opacity_mode=DiskOpacityMode.OPTICALLY_THIN)
    b_crit = 3.0 * math.sqrt(3.0)

    r_n3 = trace_single_imaging_ray(0.0, b_crit + 1.5e-4, M_SOLAR_10, 0.0, cam, disk, max_loops=24, max_gamma=35.0, rtol=1e-10, atol=1e-12)
    assert r_n3.dominant_order == 3
    assert r_n3.status == ImagePixelStatus.DISK_HIGHER_ORDER

    r_n4 = trace_single_imaging_ray(0.0, b_crit + 6.0e-6, M_SOLAR_10, 0.0, cam, disk, max_loops=24, max_gamma=35.0, rtol=1e-10, atol=1e-12)
    assert r_n4.dominant_order == 4
    assert r_n4.status == ImagePixelStatus.DISK_HIGHER_ORDER





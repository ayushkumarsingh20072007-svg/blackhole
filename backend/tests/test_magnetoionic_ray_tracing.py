"""Scientific validation tests for Day 20: Full Schwarzschild Magnetoionic Ray Tracing."""

import math
import numpy as np
import pytest

from backend.physics_engine import (
    COLD_PLASMA_THETA_E_LIMIT,
    SOLAR_MASS,
    SPEED_OF_LIGHT,
    ColdPlasmaDensityProfile,
    ColdPlasmaProfileType,
    LightTrajectoryType,
    MagnetoionicRayMode,
    MagnetoionicTerminationReason,
    SchwarzschildMagneticFieldModel,
    SchwarzschildMagneticFieldType,
    calculate_kerr_gravitational_radius,
    calculate_plasma_frequency_hz,
    calculate_schwarzschild_radius,
    evaluate_magnetoionic_mode_and_derivs,
    evaluate_schwarzschild_local_magnetoionic_point,
    simulate_photon_trajectory,
    simulate_schwarzschild_magnetoionic_ray,
    simulate_schwarzschild_plasma_ray,
)
from backend.physics_engine.magnetoionic_ray_tracing import _evaluate_hamiltonian_and_rhs

M_10_SUN = 10.0 * SOLAR_MASS


def test_A_vacuum_limit_matches_day6_schwarzschild():
    """A. B = 0 and n_e = 0 must reproduce vacuum Schwarzschild null geodesics."""
    rs = calculate_schwarzschild_radius(M_10_SUN)
    b = 3.4 * rs
    r0 = 25.0 * rs

    vac_day6 = simulate_photon_trajectory(M_10_SUN, b, r0)
    vac_prof = ColdPlasmaDensityProfile(ColdPlasmaProfileType.VACUUM, 0.0)
    b_zero = SchwarzschildMagneticFieldModel(SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL, b0_gauss=0.0)

    r_o = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, b, r0, 1.0e9, MagnetoionicRayMode.O_MODE, vac_prof, b_zero)
    r_x = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, b, r0, 1.0e9, MagnetoionicRayMode.X_MODE, vac_prof, b_zero)

    for res in (r_o, r_x):
        assert res.trajectory_type == vac_day6.trajectory_type == LightTrajectoryType.SCATTERED
        assert res.termination_reason == MagnetoionicTerminationReason.ESCAPED_TO_BOUNDARY
        assert math.isclose(res.closest_approach_rg, vac_day6.closest_approach_radius_m / (0.5 * rs), rel_tol=1e-8)
        assert math.isclose(res.total_in_plane_deflection_rad, vac_day6.total_deflection_rad, rel_tol=1e-8)
        assert res.max_hamiltonian_residual < 1e-10
        assert res.max_out_of_plane_rad == 0.0
        assert res.max_walkoff_rad == 0.0


def test_B_unmagnetized_limit_matches_day19_isotropic_plasma():
    """B. B = 0 must recover Day 19 cold isotropic plasma ray trajectory for both O and X."""
    rs = calculate_schwarzschild_radius(M_10_SUN)
    b = 3.5 * rs
    r0 = 25.0 * rs
    prof = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 8.0e9, 4.0, 2.0, 45.0)
    b_zero = SchwarzschildMagneticFieldModel(SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL, b0_gauss=0.0)

    iso = simulate_schwarzschild_plasma_ray(M_10_SUN, b, r0, 1.5e9, prof)
    r_o = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, b, r0, 1.5e9, MagnetoionicRayMode.O_MODE, prof, b_zero)
    r_x = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, b, r0, 1.5e9, MagnetoionicRayMode.X_MODE, prof, b_zero)

    for res in (r_o, r_x):
        assert res.trajectory_type == iso.trajectory_type == LightTrajectoryType.SCATTERED
        assert math.isclose(res.closest_approach_rg, iso.closest_approach_rg, rel_tol=1e-9)
        assert math.isclose(res.total_in_plane_deflection_rad, iso.total_deflection_rad, rel_tol=1e-9)
        assert res.max_walkoff_rad == 0.0


def test_C_weak_magnetic_field_convergence_and_ox_splitting():
    """C & G. Weak B approaches Day 19 isotropic limit while strong B produces genuine O vs X ray splitting."""
    rs = calculate_schwarzschild_radius(M_10_SUN)
    b = 3.4 * rs
    r0 = 25.0 * rs
    freq = 6.0e7  # 60 MHz radio regime so Y ~ 0.05..0.5 with modest field/density
    prof = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 1.5e7, 4.0, 2.0, 45.0)

    iso = simulate_schwarzschild_plasma_ray(M_10_SUN, b, r0, freq, prof)

    b_weak = SchwarzschildMagneticFieldModel(
        SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL, b0_gauss=0.01, reference_radius_rg=4.0, azimuthal_pitch_deg=45.0
    )
    r_o_weak = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, b, r0, freq, MagnetoionicRayMode.O_MODE, prof, b_weak)
    r_x_weak = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, b, r0, freq, MagnetoionicRayMode.X_MODE, prof, b_weak)
    assert math.isclose(r_o_weak.total_in_plane_deflection_rad, iso.total_deflection_rad, rel_tol=1e-4)
    assert math.isclose(r_x_weak.total_in_plane_deflection_rad, iso.total_deflection_rad, rel_tol=1e-4)

    # Strong magnetic field: distinct O vs X deflections, closest approaches, and nonzero walkoff!
    b_strong = SchwarzschildMagneticFieldModel(
        SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL, b0_gauss=8.0, reference_radius_rg=4.0, azimuthal_pitch_deg=45.0
    )
    r_o_strong = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, b, r0, freq, MagnetoionicRayMode.O_MODE, prof, b_strong)
    r_x_strong = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, b, r0, freq, MagnetoionicRayMode.X_MODE, prof, b_strong)

    assert r_o_strong.trajectory_type == LightTrajectoryType.SCATTERED
    assert r_x_strong.trajectory_type == LightTrajectoryType.SCATTERED
    assert abs(r_o_strong.total_in_plane_deflection_rad - r_x_strong.total_in_plane_deflection_rad) > 1e-4
    assert abs(r_o_strong.closest_approach_rg - r_x_strong.closest_approach_rg) > 1e-4
    assert r_o_strong.max_walkoff_rad > 1e-3
    assert r_x_strong.max_walkoff_rad > 1e-3


def test_D_E_F_parallel_perpendicular_and_b_reversal_symmetry():
    """D, E, F. Parallel circular L/R, perpendicular O/X, and B -> -B invariance of trajectory/n^2 vs handedness flip."""
    rs = calculate_schwarzschild_radius(M_10_SUN)
    rg = 0.5 * rs
    freq = 6.0e7
    prof = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 1.5e7, 4.0, 2.0, 45.0)

    # 1. Parallel local evaluation (theta_B = 0): circular L and R modes
    b_par = SchwarzschildMagneticFieldModel(SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL, b0_gauss=5.0, azimuthal_pitch_deg=0.0)
    st_o_par, _, _, _, _, _, _ = evaluate_schwarzschild_local_magnetoionic_point(
        M_10_SUN, 6.0 * rg, freq, MagnetoionicRayMode.O_MODE, prof, b_par, 0.0
    )
    st_x_par, _, _, _, _, _, _ = evaluate_schwarzschild_local_magnetoionic_point(
        M_10_SUN, 6.0 * rg, freq, MagnetoionicRayMode.X_MODE, prof, b_par, 0.0
    )
    assert "L-mode" in st_o_par.branch_label and "LCP" in st_o_par.polarization_sense
    assert "R-mode" in st_x_par.branch_label and "RCP" in st_x_par.polarization_sense
    assert math.isclose(st_o_par.n_squared, 1.0 - st_o_par.x_ratio / (1.0 + st_o_par.y_ratio), rel_tol=1e-12)
    assert math.isclose(st_x_par.n_squared, 1.0 - st_x_par.x_ratio / (1.0 - st_x_par.y_ratio), rel_tol=1e-12)

    # 2. Perpendicular vertical dipole (theta_B == 90 deg identically in equatorial plane):
    # O-mode n_O^2 = 1 - X must remain identical to unmagnetized Day 19 isotropic ray, while X-mode differs!
    b_dip = SchwarzschildMagneticFieldModel(SchwarzschildMagneticFieldType.VERTICAL_DIPOLE, b0_gauss=10.0, reference_radius_rg=4.0)
    iso = simulate_schwarzschild_plasma_ray(M_10_SUN, 3.4 * rs, 25.0 * rs, freq, prof)
    o_perp = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, 3.4 * rs, 25.0 * rs, freq, MagnetoionicRayMode.O_MODE, prof, b_dip)
    x_perp = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, 3.4 * rs, 25.0 * rs, freq, MagnetoionicRayMode.X_MODE, prof, b_dip)

    assert math.isclose(o_perp.total_in_plane_deflection_rad, iso.total_deflection_rad, rel_tol=1e-9)
    assert abs(x_perp.total_in_plane_deflection_rad - o_perp.total_in_plane_deflection_rad) > 1e-4
    assert all(abs(tb - 90.0) < 1e-9 for tb in o_perp.theta_b_deg)

    # 3. Magnetic-field reversal B -> -B: trajectory, deflection, and n^2 are strictly invariant, while LCP/RCP flips
    b_pos = SchwarzschildMagneticFieldModel(SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL, b0_gauss=8.0, azimuthal_pitch_deg=45.0)
    b_neg = SchwarzschildMagneticFieldModel(SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL, b0_gauss=-8.0, azimuthal_pitch_deg=45.0)

    r_pos = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, 3.4 * rs, 25.0 * rs, freq, MagnetoionicRayMode.X_MODE, prof, b_pos)
    r_neg = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, 3.4 * rs, 25.0 * rs, freq, MagnetoionicRayMode.X_MODE, prof, b_neg)
    assert math.isclose(r_pos.total_in_plane_deflection_rad, r_neg.total_in_plane_deflection_rad, rel_tol=1e-12)
    assert math.isclose(r_pos.closest_approach_rg, r_neg.closest_approach_rg, rel_tol=1e-12)
    assert abs(r_pos.local_b_gauss[0] + r_neg.local_b_gauss[0]) < 1e-12
    mid_idx = len(r_pos.polarization_sense_samples) // 2
    assert r_pos.polarization_sense_samples[mid_idx] != r_neg.polarization_sense_samples[mid_idx]


def test_G_H_hamiltonian_derivatives_group_velocity_and_walkoff_independent():
    """G & H. Verify analytical Hamiltonian RHS, group velocity, and walkoff against independent numerical derivatives."""
    prof = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 2.0e7, 4.0, 2.0, 45.0)
    b_mod = SchwarzschildMagneticFieldModel(
        SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL, b0_gauss=10.0, reference_radius_rg=4.0, azimuthal_pitch_deg=35.0, polar_tilt_deg=20.0
    )
    freq = 6.0e7

    # 1. Verify full 6D analytical Hamilton ODE RHS [dq/dlam, dp/dlam] against central finite differences of H_s!
    s_test = np.array([6.5, 1.45, 0.3, -0.75, 0.2, 5.2], dtype=float)
    rhs, _, _, _, _, _, _ = _evaluate_hamiltonian_and_rhs(s_test, freq, MagnetoionicRayMode.X_MODE, prof, b_mod)

    def _eval_H(vec: np.ndarray) -> float:
        _, two_h, _, _, _, _, _ = _evaluate_hamiltonian_and_rhs(vec, freq, MagnetoionicRayMode.X_MODE, prof, b_mod)
        return 0.5 * two_h

    eps = 1e-6
    for idx in range(3):
        # dq_idx / dlam == +dH / dp_idx
        vp = s_test.copy()
        vm = s_test.copy()
        vp[idx + 3] += eps
        vm[idx + 3] -= eps
        num_dH_dpi = (_eval_H(vp) - _eval_H(vm)) / (2.0 * eps)
        assert math.isclose(rhs[idx], num_dH_dpi, rel_tol=1e-6, abs_tol=1e-8)

        # dp_idx / dlam == -dH / dq_idx
        qp = s_test.copy()
        qm = s_test.copy()
        qp[idx] += eps
        qm[idx] -= eps
        num_neg_dH_dqi = -(_eval_H(qp) - _eval_H(qm)) / (2.0 * eps)
        assert math.isclose(rhs[idx + 3], num_neg_dH_dqi, rel_tol=1e-6, abs_tol=1e-8)

    # 2. Verify group_index, group_speed_parallel_c, and walkoff directly against frequency/angle FD of D(w, k, th) = 0
    x_r, y_r, th_deg = 0.22, 0.35, 42.0
    mu0 = math.cos(math.radians(th_deg))
    br = evaluate_magnetoionic_mode_and_derivs(MagnetoionicRayMode.X_MODE, x_r, y_r, mu0)

    dw_frac = 1e-5
    # Under omega -> omega*(1 + dw_frac): X -> X / (1+dw)^2, Y -> Y / (1+dw)
    br_wp = evaluate_magnetoionic_mode_and_derivs(MagnetoionicRayMode.X_MODE, x_r / ((1.0 + dw_frac) ** 2), y_r / (1.0 + dw_frac), mu0)
    br_wm = evaluate_magnetoionic_mode_and_derivs(MagnetoionicRayMode.X_MODE, x_r / ((1.0 - dw_frac) ** 2), y_r / (1.0 - dw_frac), mu0)
    ng_fd = br.refractive_index + (br_wp.refractive_index - br_wm.refractive_index) / (2.0 * dw_frac)
    assert math.isclose(br.group_index, ng_fd, rel_tol=1e-6)
    assert math.isclose(br.group_speed_parallel_c, 1.0 / ng_fd, rel_tol=1e-6)

    dth = 1e-5
    br_tp = evaluate_magnetoionic_mode_and_derivs(MagnetoionicRayMode.X_MODE, x_r, y_r, math.cos(math.radians(th_deg) + dth))
    br_tm = evaluate_magnetoionic_mode_and_derivs(MagnetoionicRayMode.X_MODE, x_r, y_r, math.cos(math.radians(th_deg) - dth))
    walk_fd = math.atan(-((br_tp.refractive_index - br_tm.refractive_index) / (2.0 * dth)) / br.refractive_index)
    assert math.isclose(br.walkoff_angle_rad, walk_fd, rel_tol=1e-7)


def test_I_cutoffs_resonances_and_3d_out_of_plane_refraction():
    """I. Rays must halt cleanly at mode-specific cutoffs (X=1-Y vs X=1), resonances, and track 3D bending when B_theta != 0."""
    rs = calculate_schwarzschild_radius(M_10_SUN)
    rg = 0.5 * rs

    # 1. Mode-specific cutoff splitting: between X = 1 - Y and X = 1, O-mode still propagates while X-mode is ALREADY cut off!
    # Choose frequency 50 MHz, B = 6.0 G (Y ~ 0.336) so X-mode cutoff is X >= 0.664 while O-mode cutoff is X >= 1.0!
    freq = 5.0e7
    ne_between = 2.4e7  # nu_p ~ 43.99 MHz -> X_inf ~ 0.774 -> at r0 = 25 r_s (50 rg): X_loc ~ 0.743 > 1 - Y, < 1!
    prof_uni = ColdPlasmaDensityProfile(ColdPlasmaProfileType.UNIFORM_MEDIUM, ne_between)
    b_mod = SchwarzschildMagneticFieldModel(SchwarzschildMagneticFieldType.VERTICAL_DIPOLE, b0_gauss=6.0, reference_radius_rg=50.0, power_index=0.0)

    # X-mode rejects at launch (in non-propagating R-cutoff stopband!), while O-mode propagates cleanly!
    with pytest.raises(ValueError, match="X-mode plasma cutoff"):
        simulate_schwarzschild_magnetoionic_ray(M_10_SUN, 0.0, 25.0 * rs, freq, MagnetoionicRayMode.X_MODE, prof_uni, b_mod)
    r_o_ok = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, 0.0, 25.0 * rs, freq, MagnetoionicRayMode.O_MODE, prof_uni, b_mod)
    assert r_o_ok.termination_reason == MagnetoionicTerminationReason.HORIZON_APPROACH

    # 2. Radial head-on ray plunging into an increasing density core halts cleanly at MODE_CUTOFF_REACHED without entering n^2 <= 0
    prof_core = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 1.0e8, 4.0, 2.0, 45.0)
    b_spiral = SchwarzschildMagneticFieldModel(SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL, b0_gauss=10.0, azimuthal_pitch_deg=45.0)
    r_cut = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, 0.0, 25.0 * rs, 5.0e7, MagnetoionicRayMode.O_MODE, prof_core, b_spiral)
    assert r_cut.termination_reason == MagnetoionicTerminationReason.MODE_CUTOFF_REACHED
    assert all(n > 0.0 for n in r_cut.phase_refractive_index)

    # 3. 3D off-equatorial refraction when B has polar tilt (0 < chi_B < 90 deg)
    b_tilted = SchwarzschildMagneticFieldModel(
        SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL, b0_gauss=8.0, azimuthal_pitch_deg=35.0, polar_tilt_deg=35.0
    )
    prof_3d = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 1.5e7, 4.0, 2.0, 45.0)
    r_3d = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, 3.4 * rs, 25.0 * rs, 6.0e7, MagnetoionicRayMode.X_MODE, prof_3d, b_tilted)
    assert r_3d.max_out_of_plane_rad > 1e-4


def test_J_numerical_convergence_and_thermal_screening():
    """J. Tightening ODE tolerances reduces Hamiltonian residual |2H| and converges trajectories."""
    rs = calculate_schwarzschild_radius(M_10_SUN)
    prof = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 1.5e7, 4.0, 2.0, 45.0)
    b_mod = SchwarzschildMagneticFieldModel(SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL, b0_gauss=6.0, azimuthal_pitch_deg=40.0)

    r_c = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, 3.4 * rs, 25.0 * rs, 6.0e7, MagnetoionicRayMode.X_MODE, prof, b_mod, rtol=1e-6, atol=1e-8)
    r_m = simulate_schwarzschild_magnetoionic_ray(M_10_SUN, 3.4 * rs, 25.0 * rs, 6.0e7, MagnetoionicRayMode.X_MODE, prof, b_mod, rtol=1e-9, atol=1e-11)
    r_f = simulate_schwarzschild_magnetoionic_ray(
        M_10_SUN, 3.4 * rs, 25.0 * rs, 6.0e7, MagnetoionicRayMode.X_MODE, prof, b_mod, electron_temperature_k=1.0e10, rtol=1e-12, atol=1e-14
    )

    assert r_m.max_hamiltonian_residual < r_c.max_hamiltonian_residual
    assert r_f.max_hamiltonian_residual < r_m.max_hamiltonian_residual
    assert r_f.max_hamiltonian_residual < 5e-11
    assert math.isclose(r_m.total_in_plane_deflection_rad, r_f.total_in_plane_deflection_rad, rel_tol=1e-7)
    assert r_f.cold_plasma_valid is False and r_f.electron_theta_e > COLD_PLASMA_THETA_E_LIMIT


def test_K_api_magnetoionic_ray_endpoints():
    """K. Verify Day 20 FastAPI endpoints (/dispersion, /ray, /bundle) and validation errors."""
    from fastapi.testclient import TestClient
    from backend.api import app

    client = TestClient(app)

    # 1. Local dispersion endpoint
    r_disp = client.post(
        "/api/magnetoionic-ray/dispersion",
        json={
            "mass_solar": 10.0,
            "radius_rg": 6.0,
            "asymptotic_freq_hz": 6.0e7,
            "propagation_angle_deg": 45.0,
            "electron_density_cm3": 1.5e7,
            "b0_gauss": 8.0,
        },
    )
    assert r_disp.status_code == 200
    d = r_disp.json()
    assert d["o_mode"]["propagating"] is True and d["x_mode"]["propagating"] is True
    assert abs(d["o_mode"]["walkoff_angle_rad"]) > 1e-4

    # 2. Primary + complementary ray comparison endpoint
    r_ray = client.post(
        "/api/magnetoionic-ray/ray",
        json={
            "mass_solar": 10.0,
            "mode": "O",
            "impact_parameter_rs": 3.4,
            "starting_radius_rs": 25.0,
            "asymptotic_freq_hz": 6.0e7,
            "electron_density_cm3": 1.5e7,
            "field_type": "monopole_spiral",
            "b0_gauss": 8.0,
            "azimuthal_pitch_deg": 45.0,
            "compare_complementary_mode": True,
            "compare_isotropic": True,
        },
    )
    assert r_ray.status_code == 200
    rr = r_ray.json()
    assert rr["primary_ray"]["mode"] == "O"
    assert rr["complementary_ray"]["mode"] == "X"
    assert abs(rr["ox_deflection_split_rad"]) > 1e-4
    assert rr["isotropic_ray"] is not None

    # 3. Cutoff mode request returns HTTP 400 while valid field errors also reject cleanly
    r_cut = client.post(
        "/api/magnetoionic-ray/ray",
        json={
            "mass_solar": 10.0,
            "mode": "X",
            "impact_parameter_rs": 0.0,
            "starting_radius_rs": 25.0,
            "asymptotic_freq_hz": 5.0e7,
            "profile_type": "uniform_medium",
            "outer_taper_rg": None,
            "electron_density_cm3": 2.4e7,
            "field_type": "vertical_dipole",
            "b0_gauss": 6.0,
            "field_reference_radius_rg": 50.0,
            "field_power_index": 0.0,
        },
    )
    assert r_cut.status_code == 400
    assert (
        client.post(
            "/api/magnetoionic-ray/ray",
            json={"mode": "Z"},
        ).status_code
        == 400
    )

    # 4. Bundle endpoint
    r_bun = client.post(
        "/api/magnetoionic-ray/bundle",
        json={
            "mass_solar": 10.0,
            "impact_parameters_rs": [2.8, 3.4, 4.2],
            "starting_radius_rs": 25.0,
            "asymptotic_freq_hz": 6.0e7,
            "electron_density_cm3": 1.5e7,
            "b0_gauss": 8.0,
        },
    )
    assert r_bun.status_code == 200
    bd = r_bun.json()
    assert len(bd["o_rays"]) == 3 and len(bd["x_rays"]) == 3


def test_L_audit_outward_roots_3d_vg_symmetry_and_resonance():
    """Audit regression: full 3D tetrad v_g vs grad_k(w), outward roots, p_phi conservation/breaking, and resonance pole."""
    from scipy.optimize import brentq
    from backend.physics_engine.magnetoionic_ray_tracing import evaluate_magnetic_field_local

    m = M_10_SUN
    rs = calculate_schwarzschild_radius(m)
    prof = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 2.5e7, 4.0, 2.0, 45.0)
    b_asym = SchwarzschildMagneticFieldModel(
        SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL,
        b0_gauss=14.0,
        reference_radius_rg=4.0,
        azimuthal_pitch_deg=37.0,
        polar_tilt_deg=28.0,
        azimuthal_mod_amp=0.25,
    )
    freq = 6.5e7

    # 1. Generic off-equatorial non-axisymmetric 6D derivative check (all 6 canonical components)
    s_pt = np.array([5.3, 1.12, 0.7, -0.68, 0.37, 4.4], dtype=float)
    rhs, _, br_st, _, _, _, _ = _evaluate_hamiltonian_and_rhs(s_pt, freq, MagnetoionicRayMode.X_MODE, prof, b_asym)

    def _eval_h(vec: np.ndarray) -> float:
        return 0.5 * _evaluate_hamiltonian_and_rhs(vec, freq, MagnetoionicRayMode.X_MODE, prof, b_asym)[1]

    eps = 1e-7
    for idx in range(6):
        vp, vm = s_pt.copy(), s_pt.copy()
        j = (idx + 3) if idx < 3 else (idx - 3)
        sgn = 1.0 if idx < 3 else -1.0
        vp[j] += eps
        vm[j] -= eps
        fd = sgn * (_eval_h(vp) - _eval_h(vm)) / (2.0 * eps)
        assert abs(rhs[idx] - fd) < 1e-8

    # 2. Full 3D tetrad transformation of (dx/dl, dtheta/dl, dphi/dl) vs independent 3D grad_k(omega)/c
    x, th = s_pt[0], s_pt[1]
    f = 1.0 - (2.0 / x)
    sf = math.sqrt(f)
    kvec = np.array([sf * s_pt[3], s_pt[4] / x, s_pt[5] / (x * math.sin(th))])
    s_on = s_pt.copy()
    s_on[3:] *= (br_st.refractive_index / sf) / float(np.linalg.norm(kvec))
    rhs_on, two_h_on, br_on, f_loc, nup, nub, _ = _evaluate_hamiltonian_and_rhs(
        s_on, freq, MagnetoionicRayMode.X_MODE, prof, b_asym
    )
    assert abs(two_h_on) < 1e-12
    denom = (br_on.refractive_index * br_on.group_index) / sf
    vg_ham = np.array([rhs_on[0] / sf, x * rhs_on[1], x * math.sin(th) * rhs_on[2]]) / denom

    kvec0 = np.array([sf * s_on[3], s_on[4] / x, s_on[5] / (x * math.sin(th))])
    _, _, _, _, b_hat = evaluate_magnetic_field_local(x, th, b_asym)
    b_hat_arr = np.array(b_hat)
    w0 = 2.0 * math.pi * f_loc
    wp = 2.0 * math.pi * nup
    wb = 2.0 * math.pi * nub
    k_si0 = kvec0 * (2.0 * math.pi * freq / SPEED_OF_LIGHT)

    def _solve_w(k_si: np.ndarray) -> float:
        km = float(np.linalg.norm(k_si))
        mu = float(np.dot(k_si, b_hat_arr) / km)

        def _rw(w: float) -> float:
            xr = (wp / w) ** 2
            yr = wb / w
            u = 1.0 - xr
            yt2 = (yr ** 2) * (1.0 - (mu ** 2))
            yl2 = (yr ** 2) * (mu ** 2)
            den = u - 0.5 * yt2 - math.sqrt(max(0.0, 0.25 * (yt2 ** 2) + (u ** 2) * yl2))
            return ((SPEED_OF_LIGHT * km / w) ** 2) - (1.0 - (xr * u / den))

        return float(brentq(_rw, 0.85 * w0, 1.15 * w0, xtol=1e-12))

    vg_ind = np.zeros(3)
    dk = float(np.linalg.norm(k_si0)) * 1e-6
    for c_i in range(3):
        kp, km = k_si0.copy(), k_si0.copy()
        kp[c_i] += dk
        km[c_i] -= dk
        vg_ind[c_i] = ((_solve_w(kp) - _solve_w(km)) / (2.0 * dk)) / SPEED_OF_LIGHT
    assert float(np.linalg.norm(vg_ham - vg_ind)) < 1e-9

    # 3. Axisymmetric Killing & p_phi conservation vs symmetry-broken p_phi non-conservation
    b_axi = SchwarzschildMagneticFieldModel(SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL, b0_gauss=12.0, azimuthal_pitch_deg=35.0)
    r_axi = simulate_schwarzschild_magnetoionic_ray(m, 3.4 * rs, 25.0 * rs, 6.0e7, MagnetoionicRayMode.X_MODE, prof, b_axi)
    r_nas = simulate_schwarzschild_magnetoionic_ray(m, 3.4 * rs, 25.0 * rs, 6.0e7, MagnetoionicRayMode.X_MODE, prof, b_asym)
    assert r_axi.max_angular_momentum_drift < 1e-13
    assert r_nas.max_angular_momentum_drift > 1e-3
    assert r_nas.max_hamiltonian_residual < 1e-9
    freq_drifts = [abs(fl * math.sqrt(1.0 - (2.0 / rr)) - 6.0e7) / 6.0e7 for fl, rr in zip(r_axi.local_freq_hz, r_axi.radius_rg)]
    assert max(freq_drifts) < 1e-14

    # 4. Outward initial ray (inward=False) and Budden high-B -> low-B resonance capture (MODE_RESONANCE_HIT)
    r_out = simulate_schwarzschild_magnetoionic_ray(
        m, 3.4 * rs, 10.0 * rs, 6.0e7, MagnetoionicRayMode.X_MODE, prof, b_axi, inward=False, escape_radius_m=30.0 * rs
    )
    assert r_out.initial_dx_dlambda > 0.0
    assert r_out.termination_reason == MagnetoionicTerminationReason.ESCAPED_TO_BOUNDARY
    assert math.isclose(r_out.radius_rg[-1], 60.0, rel_tol=1e-7)

    b_res = SchwarzschildMagneticFieldModel(SchwarzschildMagneticFieldType.VERTICAL_DIPOLE, b0_gauss=35.0, reference_radius_rg=4.0, power_index=2.0)
    prof_low = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 2.0e6, 4.0, 2.0, 45.0)
    r_res = simulate_schwarzschild_magnetoionic_ray(m, 0.0, 2.0 * rs, 6.0e7, MagnetoionicRayMode.X_MODE, prof_low, b_res, inward=False)
    assert r_res.termination_reason == MagnetoionicTerminationReason.MODE_RESONANCE_HIT
    assert r_res.phase_refractive_index[-1] > 5.0



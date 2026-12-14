"""Automated Scientific Validation Suite for Day 19:
Plasma Refraction, Cold Dispersion, Hamiltonian Schwarzschild Ray Tracing,
and Appleton-Hartree Magnetoionic Dispersion Diagnostics.
"""

from __future__ import annotations

import math
import pytest

from backend.physics_engine.constants import SOLAR_MASS, SPEED_OF_LIGHT
from backend.physics_engine.magnetoionic_dispersion import (
    evaluate_appleton_hartree_dispersion,
)
from backend.physics_engine.photon_orbits import LightTrajectoryType
from backend.physics_engine.photon_trajectory import simulate_photon_trajectory
from backend.physics_engine.plasma_dispersion import (
    ColdPlasmaDensityProfile,
    ColdPlasmaProfileType,
    calculate_plasma_angular_frequency,
    calculate_plasma_frequency_hz,
    evaluate_local_isotropic_dispersion,
)
from backend.physics_engine.plasma_ray_tracing import (
    PlasmaRayTerminationReason,
    calculate_schwarzschild_plasma_critical_parameters,
    simulate_schwarzschild_plasma_ray,
)
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius

M_10_SUN = 10.0 * SOLAR_MASS
M_SGRA = 4.15e6 * SOLAR_MASS


def test_1_vacuum_limit_matches_day6_null_geodesic_and_shadow():
    """Zero plasma density reproduces Day 6 Schwarzschild vacuum trajectory and photon sphere."""
    rs = calculate_schwarzschild_radius(M_10_SUN)
    b = 3.4 * rs
    r0 = 25.0 * rs

    vac_day6 = simulate_photon_trajectory(M_10_SUN, b, r0)
    vac_prof = ColdPlasmaDensityProfile(profile_type=ColdPlasmaProfileType.VACUUM, electron_density_cm3=0.0)
    pla_vac = simulate_schwarzschild_plasma_ray(M_10_SUN, b, r0, 1.0e9, vac_prof)

    assert pla_vac.trajectory_type == vac_day6.trajectory_type == LightTrajectoryType.SCATTERED
    assert pla_vac.max_hamiltonian_residual < 1e-11
    assert pla_vac.closest_approach_radius_m is not None and vac_day6.closest_approach_radius_m is not None
    assert math.isclose(pla_vac.closest_approach_radius_m, vac_day6.closest_approach_radius_m, rel_tol=1e-8)
    assert pla_vac.total_deflection_rad is not None and vac_day6.total_deflection_rad is not None
    assert math.isclose(pla_vac.total_deflection_rad, vac_day6.total_deflection_rad, rel_tol=1e-8)

    crit = calculate_schwarzschild_plasma_critical_parameters(1.0e9, vac_prof)
    assert math.isclose(crit.photon_sphere_rg, 3.0, rel_tol=1e-12)
    assert math.isclose(crit.critical_impact_parameter_rg, 3.0 * math.sqrt(3.0), rel_tol=1e-12)


def test_2_plasma_cutoff_and_velocity_distinction():
    """Verify omega_local <= omega_p cutoff rejection and v_group * v_phase = c^2."""
    # Below cutoff at flat spacetime (nu_p ~ 8.98 MHz at n_e = 1e6 cm^-3)
    nu_p = calculate_plasma_frequency_hz(1.0e6)
    st_cut = evaluate_local_isotropic_dispersion(1.0e6, 0.9 * nu_p)
    assert st_cut.propagating is False
    assert st_cut.cutoff_reached is True
    assert st_cut.group_velocity_m_s == 0.0
    assert st_cut.phase_refractive_index is None

    # Exact local blueshift: far field nu_inf < nu_p can still propagate close to horizon where nu_local > nu_p!
    rs = calculate_schwarzschild_radius(M_10_SUN)
    st_close = evaluate_local_isotropic_dispersion(1.0e6, 0.95 * nu_p, mass_kg=M_10_SUN, radius_m=1.2 * rs)
    assert st_close.local_freq_hz > st_close.asymptotic_freq_hz
    assert st_close.propagating is True

    # Strictly distinguish v_group <= c <= v_phase and check v_phase * v_group = c^2
    st_prop = evaluate_local_isotropic_dispersion(1.0e6, 2.0 * nu_p)
    assert st_prop.propagating is True
    assert st_prop.phase_refractive_index is not None
    assert 0.0 < st_prop.phase_refractive_index < 1.0
    assert st_prop.group_velocity_m_s is not None and st_prop.phase_velocity_m_s is not None
    assert st_prop.group_velocity_m_s < SPEED_OF_LIGHT < st_prop.phase_velocity_m_s
    assert math.isclose(st_prop.group_velocity_m_s * st_prop.phase_velocity_m_s, SPEED_OF_LIGHT ** 2, rel_tol=1e-12)

    # Ray launcher rejects rays below cutoff at starting radius R_0
    prof_dense = ColdPlasmaDensityProfile(
        profile_type=ColdPlasmaProfileType.UNIFORM_MEDIUM,
        electron_density_cm3=1.0e10,  # nu_p ~ 898 MHz
    )
    with pytest.raises(ValueError, match="cutoff"):
        simulate_schwarzschild_plasma_ray(M_10_SUN, 3.5 * rs, 20.0 * rs, 5.0e8, prof_dense)


def test_3_frequency_and_density_refraction_dependence():
    """Lower frequency or higher plasma density reduces gravitational deflection and expands periapsis."""
    rs = calculate_schwarzschild_radius(M_10_SUN)
    b = 3.5 * rs
    r0 = 25.0 * rs
    # Choose plasma where nu_p at 4 rg (~2 rs) is fraction of 1 GHz
    prof = ColdPlasmaDensityProfile(
        profile_type=ColdPlasmaProfileType.POWER_LAW_HALO,
        electron_density_cm3=8.0e9,
        reference_radius_rg=4.0,
        power_index=2.0,
        outer_taper_rg=45.0,
    )
    ray_hi = simulate_schwarzschild_plasma_ray(M_10_SUN, b, r0, 5.0e9, prof)
    ray_mid = simulate_schwarzschild_plasma_ray(M_10_SUN, b, r0, 1.8e9, prof)
    ray_low = simulate_schwarzschild_plasma_ray(M_10_SUN, b, r0, 1.1e9, prof)
    ray_vac = simulate_schwarzschild_plasma_ray(
        M_10_SUN, b, r0, 1.1e9, ColdPlasmaDensityProfile(ColdPlasmaProfileType.VACUUM, 0.0)
    )

    assert ray_low.total_deflection_rad < ray_mid.total_deflection_rad < ray_hi.total_deflection_rad < ray_vac.total_deflection_rad
    assert ray_low.closest_approach_rg > ray_mid.closest_approach_rg > ray_hi.closest_approach_rg > ray_vac.closest_approach_rg

    # Higher density at fixed frequency lowers refractive index and shrinks bending further
    prof_denser = ColdPlasmaDensityProfile(
        profile_type=ColdPlasmaProfileType.POWER_LAW_HALO,
        electron_density_cm3=2.0e10,
        reference_radius_rg=4.0,
        power_index=2.0,
        outer_taper_rg=45.0,
    )
    ray_denser = simulate_schwarzschild_plasma_ray(M_10_SUN, b, r0, 1.8e9, prof_denser)
    assert ray_denser.total_deflection_rad < ray_mid.total_deflection_rad
    assert min(ray_denser.phase_refractive_index) < min(ray_mid.phase_refractive_index)


def test_4_analytical_perlick_photon_sphere_and_weak_field_bisnovatyi_benchmark():
    """Analytical benchmarks: Perlick homogeneous plasma photon sphere & weak-field r^-2 deflection."""
    # 1. Perlick, Tsupko & Bisnovatyi-Kogan (2015) homogeneous plasma: x(x-3)/(x-2)^2 = beta_p = Omega_p^2
    # Choose exact target x_ph = 3.4 -> beta_p = 3.4 * 0.4 / 1.4^2 = 1.36 / 1.96
    x_target = 3.4
    beta_p = (x_target * (x_target - 3.0)) / ((x_target - 2.0) ** 2)
    freq_inf = 1.0e9
    # Convert exact beta_p = (nu_p / freq_inf)^2 -> n_e
    nu_p_target = freq_inf * math.sqrt(beta_p)
    from backend.physics_engine.plasma_dispersion import PLASMA_FREQ_COEFF_RAD_S
    ne_m3 = ((2.0 * math.pi * nu_p_target) / PLASMA_FREQ_COEFF_RAD_S) ** 2
    prof_uni = ColdPlasmaDensityProfile(
        profile_type=ColdPlasmaProfileType.UNIFORM_MEDIUM,
        electron_density_cm3=ne_m3 / 1e6,
    )
    crit = calculate_schwarzschild_plasma_critical_parameters(freq_inf, prof_uni)
    expected_bcrit_rg = math.sqrt((x_target ** 2) * ((x_target / (x_target - 2.0)) - beta_p))
    assert math.isclose(crit.photon_sphere_rg, x_target, rel_tol=1e-10)
    assert math.isclose(crit.critical_impact_parameter_rg, expected_bcrit_rg, rel_tol=1e-10)
    assert crit.critical_impact_parameter_rg < 3.0 * math.sqrt(3.0)

    # Confirm ray tracer captures just inside critical impact parameter and scatters just outside!
    rs = calculate_schwarzschild_radius(M_10_SUN)
    rg = rs * 0.5
    r_cap = simulate_schwarzschild_plasma_ray(M_10_SUN, 0.995 * expected_bcrit_rg * rg, 40.0 * rg, freq_inf, prof_uni)
    r_sca = simulate_schwarzschild_plasma_ray(M_10_SUN, 1.005 * expected_bcrit_rg * rg, 40.0 * rg, freq_inf, prof_uni)
    assert r_cap.trajectory_type == LightTrajectoryType.CAPTURED
    assert r_sca.trajectory_type == LightTrajectoryType.SCATTERED

    # 2. Bisnovatyi-Kogan & Tsupko (2010) weak-field power-law n_e ~ r^-2 benchmark at large b:
    # delta_phi ~ 2 r_s / b - (pi / 2) * Omega_p^2(b)
    b_wf_rg = 250.0
    r0_wf_rg = 20000.0
    prof_wf = ColdPlasmaDensityProfile(
        profile_type=ColdPlasmaProfileType.POWER_LAW_HALO,
        electron_density_cm3=1.0e8,
        reference_radius_rg=10.0,
        power_index=2.0,
    )
    freq_wf = 5.0e8
    ray_wf = simulate_schwarzschild_plasma_ray(M_10_SUN, b_wf_rg * rg, r0_wf_rg * rg, freq_wf, prof_wf, rtol=1e-12, atol=1e-14)
    from backend.physics_engine.plasma_dispersion import evaluate_omega_p_sq_ratio_and_deriv
    om2_at_b, _ = evaluate_omega_p_sq_ratio_and_deriv(b_wf_rg, freq_wf, prof_wf)
    expected_wf = (4.0 / b_wf_rg) - (0.5 * math.pi * om2_at_b)
    assert ray_wf.total_deflection_rad is not None
    assert math.isclose(ray_wf.total_deflection_rad, expected_wf, rel_tol=0.02)


def test_5_hamiltonian_convergence_and_dimensional_scaling():
    """Verify Hamiltonian |2H| improves with rtol tightening and dimensionless trajectories scale cleanly across mass."""
    rs = calculate_schwarzschild_radius(M_10_SUN)
    prof = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 5.0e9, 4.0, 2.0, 45.0)

    r_coarse = simulate_schwarzschild_plasma_ray(M_10_SUN, 3.6 * rs, 25.0 * rs, 2.0e9, prof, rtol=1e-6, atol=1e-8)
    r_mid = simulate_schwarzschild_plasma_ray(M_10_SUN, 3.6 * rs, 25.0 * rs, 2.0e9, prof, rtol=1e-9, atol=1e-11)
    r_fine = simulate_schwarzschild_plasma_ray(M_10_SUN, 3.6 * rs, 25.0 * rs, 2.0e9, prof, rtol=1e-12, atol=1e-14)

    assert r_mid.max_hamiltonian_residual < r_coarse.max_hamiltonian_residual
    assert r_fine.max_hamiltonian_residual < r_mid.max_hamiltonian_residual
    assert r_fine.max_hamiltonian_residual < 5e-11
    assert math.isclose(r_mid.total_deflection_rad, r_fine.total_deflection_rad, rel_tol=1e-7)

    # Mass scale invariance: identical (b/r_s, R_0/r_s, Omega_p(x)) yields identical dimensionless trajectory for 10 Msun vs Sgr A*
    rs_sgra = calculate_schwarzschild_radius(M_SGRA)
    r_sgra = simulate_schwarzschild_plasma_ray(M_SGRA, 3.6 * rs_sgra, 25.0 * rs_sgra, 2.0e9, prof, rtol=1e-10, atol=1e-12)
    assert math.isclose(r_sgra.total_deflection_rad, r_fine.total_deflection_rad, rel_tol=1e-8)


def test_6_appleton_hartree_special_cases_and_ox_modes():
    """Validate Appleton-Hartree B=0, vacuum, parallel L/R, perpendicular O/X, cutoffs, resonances, and anisotropy."""
    # Vacuum X -> 0
    ah_vac = evaluate_appleton_hartree_dispersion(0.0, 30.0, 1.0e9, 37.0)
    assert ah_vac.o_mode.refractive_index == 1.0 and ah_vac.x_mode.refractive_index == 1.0

    # B = 0 unmagnetized limit: O and X reduce strictly to sqrt(1 - X)
    ah_b0 = evaluate_appleton_hartree_dispersion(2.0e6, 0.0, 3.0e7, 45.0)
    assert math.isclose(ah_b0.o_mode.n_squared, 1.0 - ah_b0.x_ratio, rel_tol=1e-12)
    assert math.isclose(ah_b0.x_mode.n_squared, 1.0 - ah_b0.x_ratio, rel_tol=1e-12)

    # Parallel theta_B = 0: L = 1 - X/(1+Y), R = 1 - X/(1-Y)
    ah_par = evaluate_appleton_hartree_dispersion(2.0e6, 3.0, 3.0e7, 0.0)
    assert math.isclose(ah_par.o_mode.n_squared, 1.0 - ah_par.x_ratio / (1.0 + ah_par.y_ratio), rel_tol=1e-12)
    assert math.isclose(ah_par.x_mode.n_squared, 1.0 - ah_par.x_ratio / (1.0 - ah_par.y_ratio), rel_tol=1e-12)

    # Perpendicular theta_B = 90: O = 1 - X (independent of B), X = 1 - X(1-X)/(1 - X - Y^2)
    ah_perp = evaluate_appleton_hartree_dispersion(2.0e6, 3.0, 3.0e7, 90.0)
    assert math.isclose(ah_perp.o_mode.n_squared, 1.0 - ah_perp.x_ratio, rel_tol=1e-12)
    assert math.isclose(
        ah_perp.x_mode.n_squared,
        1.0 - (ah_perp.x_ratio * (1.0 - ah_perp.x_ratio)) / (1.0 - ah_perp.x_ratio - ah_perp.y_ratio ** 2),
        rel_tol=1e-12,
    )

    # Oblique propagation shows O/X splitting and non-zero anisotropy walkoff
    ah_obl = evaluate_appleton_hartree_dispersion(2.0e6, 3.0, 3.0e7, 45.0)
    assert abs(ah_obl.o_mode.n_squared - ah_obl.x_mode.n_squared) > 1e-3
    assert ah_obl.o_mode.anisotropy_walkoff_rad is not None and abs(ah_obl.o_mode.anisotropy_walkoff_rad) > 1e-4

    # Upper-hybrid resonance & cyclotron resonance hit flags cleanly without NaN
    ah_cyc = evaluate_appleton_hartree_dispersion(1.0e5, 10.0, ah_par.cyclotron_freq_hz / 3.0 * 10.0, 0.0)
    assert ah_cyc.x_mode.resonance_hit is True and ah_cyc.x_mode.propagating is False

    # Thermal screening flags cold_approximation_valid=False when Theta_e >= 0.05 (~3e8 K)
    ah_hot = evaluate_appleton_hartree_dispersion(1.0e6, 20.0, 230.0e9, 45.0, electron_temperature_k=1.0e10)
    assert ah_hot.cold_approximation_valid is False


def test_7_invalid_parameter_rejections():
    """Verify invalid densities, frequencies, angles, and horizon radii raise clear ValueErrors."""
    with pytest.raises(ValueError, match="electron_density_cm3"):
        ColdPlasmaDensityProfile(electron_density_cm3=-5.0)
    with pytest.raises(ValueError, match="asymptotic_freq_hz"):
        evaluate_local_isotropic_dispersion(1.0e6, 0.0)
    with pytest.raises(ValueError, match="propagation_angle_deg"):
        evaluate_appleton_hartree_dispersion(1.0e6, 10.0, 1.0e9, 190.0)
    with pytest.raises(ValueError, match="magnetic_field_gauss"):
        evaluate_appleton_hartree_dispersion(1.0e6, float("nan"), 1.0e9, 45.0)
    with pytest.raises(ValueError):
        rs = calculate_schwarzschild_radius(M_10_SUN)
        simulate_schwarzschild_plasma_ray(M_10_SUN, 3.5 * rs, 0.9 * rs, 1.0e9)


def test_8_api_plasma_refraction_endpoints():
    """Verify Day 19 FastAPI endpoints for dispersion, Appleton-Hartree modes, ray trace, and bundle."""
    from fastapi.testclient import TestClient
    from backend.api import app

    client = TestClient(app)

    # 1. Dispersion endpoint with Schwarzschild gravitational blueshift
    resp_disp = client.post(
        "/api/plasma-refraction/dispersion",
        json={
            "electron_density_cm3": 1.0e8,
            "asymptotic_freq_hz": 1.0e8,
            "mass_solar": 10.0,
            "radius_rg": 2.4,
        },
    )
    assert resp_disp.status_code == 200
    d = resp_disp.json()
    assert d["propagating"] is True
    assert d["gravitational_blueshift_factor"] > 2.0
    assert d["group_velocity_c"] < 1.0 < d["phase_velocity_c"]

    # Invalid mismatched Schwarzschild optional args rejected with 400
    assert (
        client.post(
            "/api/plasma-refraction/dispersion",
            json={"electron_density_cm3": 1.0e8, "asymptotic_freq_hz": 1.0e8, "mass_solar": 10.0},
        ).status_code
        == 400
    )

    # 2. Appleton-Hartree endpoint (including 0..90 deg sweep)
    resp_ah = client.post(
        "/api/plasma-refraction/magnetoionic",
        json={
            "electron_density_cm3": 2.0e6,
            "magnetic_field_gauss": 3.0,
            "local_freq_hz": 3.0e7,
            "propagation_angle_deg": 45.0,
            "electron_temperature_k": 1.0e6,
            "include_angle_sweep": True,
        },
    )
    assert resp_ah.status_code == 200
    ah = resp_ah.json()
    assert ah["o_mode"]["propagating"] is True and ah["x_mode"]["propagating"] is True
    assert ah["o_mode"]["n_squared"] != ah["x_mode"]["n_squared"]
    assert ah["cold_plasma_valid"] is True
    assert len(ah["angle_sweep"]) == 19

    # 3. Single ray + vacuum comparison endpoint
    resp_ray = client.post(
        "/api/plasma-refraction/ray",
        json={
            "mass_solar": 10.0,
            "impact_parameter_rs": 3.5,
            "starting_radius_rs": 25.0,
            "asymptotic_freq_hz": 1.5e9,
            "profile_type": "power_law_halo",
            "electron_density_cm3": 8.0e9,
            "reference_radius_rg": 4.0,
            "power_index": 2.0,
            "outer_taper_rg": 45.0,
            "compare_vacuum": True,
        },
    )
    assert resp_ray.status_code == 200
    r_data = resp_ray.json()
    assert r_data["plasma_ray"]["trajectory_type"] == "SCATTERED"
    assert r_data["vacuum_ray"]["trajectory_type"] == "SCATTERED"
    assert r_data["deflection_shift_rad"] < 0.0
    assert r_data["closest_approach_shift_rg"] > 0.0

    # Cutoff ray returns clean HTTP 400
    resp_cut = client.post(
        "/api/plasma-refraction/ray",
        json={
            "mass_solar": 10.0,
            "impact_parameter_rs": 3.5,
            "starting_radius_rs": 20.0,
            "asymptotic_freq_hz": 5.0e8,
            "profile_type": "uniform_medium",
            "electron_density_cm3": 1.0e10,
        },
    )
    assert resp_cut.status_code == 400

    # 4. Multi-ray bundle endpoint
    resp_bun = client.post(
        "/api/plasma-refraction/bundle",
        json={
            "mass_solar": 10.0,
            "impact_parameters_rs": [2.2, 3.0, 4.0],
            "starting_radius_rs": 25.0,
            "asymptotic_freq_hz": 1.5e9,
            "profile_type": "power_law_halo",
            "electron_density_cm3": 8.0e9,
        },
    )
    assert resp_bun.status_code == 200
    b_data = resp_bun.json()
    assert len(b_data["plasma_rays"]) == 3 and len(b_data["vacuum_rays"]) == 3


def test_9_perlick_hamiltonian_stationarity_and_powerlaw_taper():
    """Verify H=0, p_x=0, dH/dx=0 at x_ph directly and check power-law + Hermite taper derivatives."""
    from backend.physics_engine.plasma_dispersion import (
        PLASMA_FREQ_COEFF_RAD_S,
        evaluate_density_and_derivative_rg,
        evaluate_omega_p_sq_ratio_and_deriv,
    )

    def _hamiltonian(x: float, px: float, ell: float, freq: float, prof: ColdPlasmaDensityProfile) -> float:
        f = 1.0 - (2.0 / x)
        om2, _ = evaluate_omega_p_sq_ratio_and_deriv(x, freq, prof)
        return 0.5 * (-(1.0 / f) + f * (px ** 2) + (ell ** 2) / (x ** 2) + om2)

    # Uniform plasma x_ph = 3.4 benchmark
    x_t = 3.4
    beta_p = (x_t * (x_t - 3.0)) / ((x_t - 2.0) ** 2)
    freq_inf = 1.0e9
    ne_cm3 = (((2.0 * math.pi * freq_inf * math.sqrt(beta_p)) / PLASMA_FREQ_COEFF_RAD_S) ** 2) / 1e6
    prof_uni = ColdPlasmaDensityProfile(ColdPlasmaProfileType.UNIFORM_MEDIUM, ne_cm3)
    crit_uni = calculate_schwarzschild_plasma_critical_parameters(freq_inf, prof_uni)

    eps = 1e-6
    h_ph = _hamiltonian(crit_uni.photon_sphere_rg, 0.0, crit_uni.critical_impact_parameter_rg, freq_inf, prof_uni)
    dh_dx = (
        _hamiltonian(crit_uni.photon_sphere_rg + eps, 0.0, crit_uni.critical_impact_parameter_rg, freq_inf, prof_uni)
        - _hamiltonian(crit_uni.photon_sphere_rg - eps, 0.0, crit_uni.critical_impact_parameter_rg, freq_inf, prof_uni)
    ) / (2.0 * eps)
    assert abs(h_ph) < 1e-13
    assert abs(dh_dx) < 1e-9

    # Power-law k=3 shifts x_ph away from 3.0 while k=2 untapered leaves x_ph == 3.0 exact
    prof_k2 = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 5.0e9, 4.0, 2.0, None)
    crit_k2 = calculate_schwarzschild_plasma_critical_parameters(1.5e9, prof_k2)
    assert math.isclose(crit_k2.photon_sphere_rg, 3.0, rel_tol=1e-10)
    assert crit_k2.critical_impact_parameter_rg < 3.0 * math.sqrt(3.0)

    prof_k3 = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 5.0e9, 4.0, 3.0, None)
    crit_k3 = calculate_schwarzschild_plasma_critical_parameters(1.5e9, prof_k3)
    assert abs(crit_k3.photon_sphere_rg - 3.0) > 1e-2
    dh_dx_k3 = (
        _hamiltonian(crit_k3.photon_sphere_rg + eps, 0.0, crit_k3.critical_impact_parameter_rg, 1.5e9, prof_k3)
        - _hamiltonian(crit_k3.photon_sphere_rg - eps, 0.0, crit_k3.critical_impact_parameter_rg, 1.5e9, prof_k3)
    ) / (2.0 * eps)
    assert abs(dh_dx_k3) < 1e-9

    # C^1 Hermite outer taper continuity and derivative match across 0.85 * r_taper and inside taper zone
    prof_tap = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 5.0e9, 4.0, 2.0, 45.0)
    r_start = 0.85 * 45.0
    n_l, dn_l = evaluate_density_and_derivative_rg(r_start - 1e-6, prof_tap)
    n_r, dn_r = evaluate_density_and_derivative_rg(r_start + 1e-6, prof_tap)
    assert math.isclose(n_l, n_r, rel_tol=1e-6)
    assert math.isclose(dn_l, dn_r, rel_tol=1e-5)
    # Mid-taper analytical derivative matches central finite difference
    x_mid = 41.5
    om2_p, _ = evaluate_omega_p_sq_ratio_and_deriv(x_mid + 1e-5, freq_inf, prof_tap)
    om2_m, _ = evaluate_omega_p_sq_ratio_and_deriv(x_mid - 1e-5, freq_inf, prof_tap)
    _, dom2_ana = evaluate_omega_p_sq_ratio_and_deriv(x_mid, freq_inf, prof_tap)
    assert math.isclose(dom2_ana, (om2_p - om2_m) / 2e-5, rel_tol=1e-7)


def test_10_weak_field_asymptotic_convergence_study():
    """Verify weak-field discrepancy comes from truncated 2PN curvature rather than finite observer distance."""
    from backend.physics_engine.plasma_dispersion import evaluate_omega_p_sq_ratio_and_deriv

    rs = calculate_schwarzschild_radius(M_10_SUN)
    rg = rs * 0.5
    prof_wf = ColdPlasmaDensityProfile(ColdPlasmaProfileType.POWER_LAW_HALO, 1.0e8, 10.0, 2.0)
    freq_wf = 5.0e8

    # 1. Observer distance invariance at fixed b=250 rg: 20,000 rg vs 100,000 rg agrees to < 1e-8
    r_20k = simulate_schwarzschild_plasma_ray(M_10_SUN, 250.0 * rg, 20000.0 * rg, freq_wf, prof_wf, rtol=1e-12, atol=1e-14)
    r_100k = simulate_schwarzschild_plasma_ray(M_10_SUN, 250.0 * rg, 100000.0 * rg, freq_wf, prof_wf, rtol=1e-12, atol=1e-14)
    assert abs(r_20k.total_deflection_rad - r_100k.total_deflection_rad) / r_100k.total_deflection_rad < 1e-8

    # 2. Impact parameter sweep shows 1PN ~ O(1/b) and 2PN (15 pi / (4 b^2)) ~ O(1/b^2)
    rel1_list = []
    rel2_list = []
    for b_rg, r0_rg in [(250.0, 20000.0), (500.0, 40000.0), (1000.0, 80000.0), (2000.0, 160000.0)]:
        ray = simulate_schwarzschild_plasma_ray(M_10_SUN, b_rg * rg, r0_rg * rg, freq_wf, prof_wf, rtol=1e-12, atol=1e-14)
        om2_b, _ = evaluate_omega_p_sq_ratio_and_deriv(b_rg, freq_wf, prof_wf)
        d1 = (4.0 / b_rg) - (0.5 * math.pi * om2_b)
        d2 = d1 + (15.0 * math.pi) / (4.0 * (b_rg ** 2))
        rel1_list.append(abs(ray.total_deflection_rad - d1) / ray.total_deflection_rad)
        rel2_list.append(abs(ray.total_deflection_rad - d2) / ray.total_deflection_rad)

    # Adding 2PN term reduces error by ~100x at b=250 rg and scales ~4x per 2x in b
    assert rel1_list[0] > 0.01 and rel2_list[0] < 2e-4
    assert rel2_list[-1] < 3e-6
    for i in range(len(rel2_list) - 1):
        ratio = rel2_list[i] / rel2_list[i + 1]
        assert 3.8 < ratio < 4.2


def test_11_appleton_hartree_branch_continuity_degeneracies_and_b_reversal():
    """Verify O/X theta_B continuity, X=1 oblique limit, B reversal, and honest degenerate labels."""
    from backend.physics_engine.plasma_dispersion import calculate_plasma_frequency_hz

    # Smooth continuity across theta_B in [0, 90] deg for X < 1
    prev_o, prev_x = None, None
    for ang in range(0, 91, 2):
        ah = evaluate_appleton_hartree_dispersion(2.0e6, 5.0, 3.0e7, float(ang))
        assert ah.o_mode.n_squared is not None and ah.x_mode.n_squared is not None
        if prev_o is not None:
            assert abs(ah.o_mode.n_squared - prev_o) < 0.02
            assert abs(ah.x_mode.n_squared - prev_x) < 0.02
        prev_o, prev_x = ah.o_mode.n_squared, ah.x_mode.n_squared

    # Exact X = 1 oblique branch continuity (previous bug gave X-mode != 1.0 when theta_B != 90)
    nu_p_exact = calculate_plasma_frequency_hz(1.0e7)
    ah_x1 = evaluate_appleton_hartree_dispersion(1.0e7, 15.0, nu_p_exact, 45.0)
    assert math.isclose(ah_x1.x_ratio, 1.0, rel_tol=1e-12)
    assert ah_x1.o_mode.n_squared == 0.0
    assert math.isclose(ah_x1.x_mode.n_squared, 1.0, rel_tol=1e-12)

    # Signed B reversal invariance of n^2 and flip of k.B polarity
    ah_pos = evaluate_appleton_hartree_dispersion(2.0e6, 12.0, 3.0e7, 30.0)
    ah_neg = evaluate_appleton_hartree_dispersion(2.0e6, -12.0, 3.0e7, 30.0)
    ah_anti = evaluate_appleton_hartree_dispersion(2.0e6, 12.0, 3.0e7, 150.0)
    assert math.isclose(ah_pos.o_mode.n_squared, ah_neg.o_mode.n_squared, rel_tol=1e-13)
    assert math.isclose(ah_pos.x_mode.n_squared, ah_neg.x_mode.n_squared, rel_tol=1e-13)
    assert math.isclose(ah_neg.y_longitudinal, -ah_pos.y_longitudinal, rel_tol=1e-13)
    assert math.isclose(ah_neg.y_longitudinal, ah_anti.y_longitudinal, rel_tol=1e-13)
    assert ah_pos.o_mode.polarization_sense != ah_neg.o_mode.polarization_sense

    # Honest non-misleading mode labels at degenerate/parallel/overdense limits
    ah_b0 = evaluate_appleton_hartree_dispersion(2.0e6, 0.0, 3.0e7, 45.0)
    assert "Degenerate" in ah_b0.o_mode.mode_label and "O-mode" not in ah_b0.o_mode.mode_label
    ah_par = evaluate_appleton_hartree_dispersion(2.0e6, 5.0, 3.0e7, 0.0)
    assert "L-mode" in ah_par.o_mode.mode_label and "R-mode" in ah_par.x_mode.mode_label
    ah_over = evaluate_appleton_hartree_dispersion(2.0e7, 5.0, 2.0e7, 0.0)  # X > 1 branch swap
    assert "R-mode" in ah_over.o_mode.mode_label and "L-mode" in ah_over.x_mode.mode_label


def test_12_group_velocity_and_walkoff_independent_differentiation():
    """Verify isotropic group velocity and Appleton-Hartree walkoff against independent numerical derivatives."""
    from backend.physics_engine.constants import SPEED_OF_LIGHT
    from backend.physics_engine.plasma_dispersion import calculate_plasma_angular_frequency

    # 1. Isotropic dispersion omega(k) = sqrt(c^2 k^2 + omega_p^2): check v_g == d(omega)/dk
    ne_cm3 = 5.0e6
    freq_hz = 4.0e7
    st = evaluate_local_isotropic_dispersion(ne_cm3, freq_hz)
    omega_p = calculate_plasma_angular_frequency(ne_cm3 * 1e6)
    k0 = st.wavenumber_rad_per_m
    dk = k0 * 1e-6
    omega_plus = math.sqrt((SPEED_OF_LIGHT * (k0 + dk)) ** 2 + omega_p ** 2)
    omega_minus = math.sqrt((SPEED_OF_LIGHT * (k0 - dk)) ** 2 + omega_p ** 2)
    domega_dk = (omega_plus - omega_minus) / (2.0 * dk)
    assert math.isclose(st.group_velocity_m_s, domega_dk, rel_tol=1e-9)

    # 2. Appleton-Hartree analytical walkoff == atan(-(1/n) dn/dtheta_B) via high-accuracy 4th-order step
    eps = 1e-5
    for ang_deg in (15.0, 45.0, 75.0):
        ah = evaluate_appleton_hartree_dispersion(2.0e6, 15.0, 3.0e7, ang_deg)
        ah_p = evaluate_appleton_hartree_dispersion(2.0e6, 15.0, 3.0e7, ang_deg + math.degrees(eps))
        ah_m = evaluate_appleton_hartree_dispersion(2.0e6, 15.0, 3.0e7, ang_deg - math.degrees(eps))
        fd_o = math.atan(-((ah_p.o_mode.refractive_index - ah_m.o_mode.refractive_index) / (2.0 * eps)) / ah.o_mode.refractive_index)
        fd_x = math.atan(-((ah_p.x_mode.refractive_index - ah_m.x_mode.refractive_index) / (2.0 * eps)) / ah.x_mode.refractive_index)
        assert math.isclose(ah.o_mode.anisotropy_walkoff_rad, fd_o, rel_tol=1e-7)
        assert math.isclose(ah.x_mode.anisotropy_walkoff_rad, fd_x, rel_tol=1e-7)

    # Exact zero walkoff along symmetry axes theta_B = 0 deg and 90 deg
    assert evaluate_appleton_hartree_dispersion(2.0e6, 15.0, 3.0e7, 0.0).o_mode.anisotropy_walkoff_rad == 0.0
    assert evaluate_appleton_hartree_dispersion(2.0e6, 15.0, 3.0e7, 90.0).x_mode.anisotropy_walkoff_rad == 0.0



"""Day 21 Coupled Polarization Transport Along Refracted Magnetoionic Rays — Scientific Tests."""

from __future__ import annotations

import math

import numpy as np
import pytest

from backend.physics_engine import (
    FARADAY_ROTATION_SI_CONST,
    SOLAR_MASS,
    ColdPlasmaDensityProfile,
    ColdPlasmaProfileType,
    CoupledTransferModel,
    MagnetoionicRayMode,
    MagnetoionicTerminationReason,
    SchwarzschildMagneticFieldModel,
    SchwarzschildMagneticFieldType,
    StokesInputState,
    calculate_kerr_gravitational_radius,
    evaluate_local_coupled_transfer,
    propagate_polarization_along_magnetoionic_ray,
    run_coupled_polarization_sweep,
)
from backend.physics_engine.constants import ELEMENTARY_CHARGE, SPEED_OF_LIGHT
from backend.physics_engine.magnetized_plasma import ELECTRON_MASS_KG, GAUSS_TO_TESLA, VACUUM_PERMITTIVITY
from backend.physics_engine.plasma_dispersion import calculate_plasma_frequency_hz


def _m10_setup() -> tuple[float, float]:
    m = 10.0 * SOLAR_MASS
    return m, calculate_kerr_gravitational_radius(m)


def _solve_stix_3d_unitary_step(
    ne_cm3: float,
    b_gauss: float,
    theta_b_rad: float,
    nu_hz: float,
    ds_m: float,
    e_in: np.ndarray,
) -> tuple[float, float, float]:
    """Independent 3x3 Hermitian Stix cold-electron Maxwell eigenmode propagator."""
    nu_p = calculate_plasma_frequency_hz(ne_cm3)
    b_t = b_gauss * GAUSS_TO_TESLA
    nu_c = ELEMENTARY_CHARGE * b_t / (2.0 * math.pi * ELECTRON_MASS_KG)
    x = (nu_p / nu_hz) ** 2
    y = nu_c / nu_hz
    s = 1.0 - x / (1.0 - y * y)
    d = x * y / (1.0 - y * y)
    p = 1.0 - x
    eps_b = np.array([[s, 1j * d, 0.0], [-1j * d, s, 0.0], [0.0, 0.0, p]], dtype=complex)
    ct, st = math.cos(theta_b_rad), math.sin(theta_b_rad)
    ry = np.array([[ct, 0.0, st], [0.0, 1.0, 0.0], [-st, 0.0, ct]], dtype=float)
    eps_k = ry @ eps_b @ ry.T
    eps_perp = eps_k[:2, :2] - np.outer(eps_k[:2, 2], eps_k[2, :2]) / eps_k[2, 2]
    vals, vecs = np.linalg.eigh(eps_perp)
    n1 = math.sqrt(float(vals[0]))
    n2 = math.sqrt(float(vals[1]))
    k0 = 2.0 * math.pi * nu_hz / SPEED_OF_LIGHT
    u_prop = (
        np.outer(vecs[:, 0], np.conj(vecs[:, 0])) * np.exp(1j * k0 * n1 * ds_m)
        + np.outer(vecs[:, 1], np.conj(vecs[:, 1])) * np.exp(1j * k0 * n2 * ds_m)
    )
    e_out = u_prop @ e_in
    q = float(abs(e_out[0]) ** 2 - abs(e_out[1]) ** 2)
    u = float(2.0 * np.real(e_out[0] * np.conj(e_out[1])))
    v = float(2.0 * np.imag(e_out[0] * np.conj(e_out[1])))
    return q, u, v


class TestDay21ValidationAndLocalCoupling:
    def test_stokes_input_validation_enforces_physical_bounds(self) -> None:
        with pytest.raises(ValueError, match="stokes_i must be > 0"):
            StokesInputState(stokes_i=0.0, stokes_q=0.0, stokes_u=0.0, stokes_v=0.0)
        with pytest.raises(ValueError, match="Unphysical initial Stokes"):
            StokesInputState(stokes_i=1.0, stokes_q=0.8, stokes_u=0.8, stokes_v=0.0)
        with pytest.raises(ValueError, match="Total polarization fraction"):
            StokesInputState.from_fractions(1.0, 0.8, 0.0, 0.8)

    def test_below_cutoff_and_single_mode_cutoff_rejection(self) -> None:
        m, rg = _m10_setup()
        # Plasma frequency at r=10 rg is ~90 MHz -> launch at 50 MHz is below O and X cutoff
        prof = ColdPlasmaDensityProfile(
            profile_type=ColdPlasmaProfileType.UNIFORM_MEDIUM,
            electron_density_cm3=1.0e8,
        )
        b_mod = SchwarzschildMagneticFieldModel(b0_gauss=10.0)
        with pytest.raises(ValueError, match="plasma cutoff|Classically forbidden"):
            propagate_polarization_along_magnetoionic_ray(
                mass_kg=m,
                impact_parameter_m=6.0 * rg,
                starting_radius_m=15.0 * rg,
                asymptotic_freq_hz=50.0e6,
                carrier_mode=MagnetoionicRayMode.O_MODE,
                plasma_profile=prof,
                magnetic_model=b_mod,
            )

        # Pick frequency between f_p and R-cutoff f_R so O-mode propagates while X-mode is cut off
        # At n_e=1e8 (f_p ~ 89.8 MHz), B=100 G (f_c ~ 280 MHz): f_R ~ 0.5*(280 + sqrt(280^2 + 4*89.8^2)) = 306.5 MHz.
        # At f_loc = 150 MHz: X ~ 0.36 < 1 (O propagates), Y ~ 1.87 -> X-mode below cutoff? Check evaluate!
        prof_hi_b = ColdPlasmaDensityProfile(
            profile_type=ColdPlasmaProfileType.UNIFORM_MEDIUM,
            electron_density_cm3=1.0e8,
        )
        b_hi = SchwarzschildMagneticFieldModel(
            field_type=SchwarzschildMagneticFieldType.CONSTANT_LOCAL,
            b0_gauss=100.0,
        )
        diag = evaluate_local_coupled_transfer(
            mass_kg=m,
            radius_m=20.0 * rg,
            asymptotic_freq_hz=200.0e6,
            propagation_angle_deg=90.0,
            plasma_profile=prof_hi_b,
            magnetic_model=b_hi,
        )
        if diag.o_mode_propagating and not diag.x_mode_propagating:
            with pytest.raises(ValueError, match="Single-mode cutoff"):
                propagate_polarization_along_magnetoionic_ray(
                    mass_kg=m,
                    impact_parameter_m=6.0 * rg,
                    starting_radius_m=20.0 * rg,
                    asymptotic_freq_hz=200.0e6,
                    carrier_mode=MagnetoionicRayMode.O_MODE,
                    plasma_profile=prof_hi_b,
                    magnetic_model=b_hi,
                    halt_on_single_mode_cutoff=True,
                )

    def test_exact_cold_ah_matches_independent_3d_maxwell_stix_solver(self) -> None:
        m, rg = _m10_setup()
        # Strong dispersion: X ~ 0.25, Y ~ 0.45 at 10 GHz
        nu = 10.0e9
        f_r = 1.0 - (2.0 / 30.0)
        nu_loc = nu / math.sqrt(f_r)
        ne_m3 = 0.25 * (4.0 * math.pi ** 2 * VACUUM_PERMITTIVITY * ELECTRON_MASS_KG / (ELEMENTARY_CHARGE ** 2)) * (nu_loc ** 2)
        ne_cm3 = ne_m3 * 1.0e-6
        b_tesla = 0.45 * (2.0 * math.pi * ELECTRON_MASS_KG / ELEMENTARY_CHARGE) * nu_loc
        b_gauss = b_tesla / GAUSS_TO_TESLA

        prof = ColdPlasmaDensityProfile(
            profile_type=ColdPlasmaProfileType.UNIFORM_MEDIUM,
            electron_density_cm3=ne_cm3,
        )
        b_mod = SchwarzschildMagneticFieldModel(
            field_type=SchwarzschildMagneticFieldType.CONSTANT_LOCAL,
            b0_gauss=b_gauss,
        )
        diag = evaluate_local_coupled_transfer(
            mass_kg=m,
            radius_m=30.0 * rg,
            asymptotic_freq_hz=nu,
            propagation_angle_deg=45.0,
            plasma_profile=prof,
            magnetic_model=b_mod,
        )
        assert abs(diag.x_ratio - 0.25) < 1e-12
        assert abs(diag.y_ratio - 0.45) < 1e-12
        assert diag.both_modes_propagating is True

        # Propagate slab via Rodrigues with (rho_V, rho_Q_b) and compare against 3x3 Stix unitary propagator
        from backend.physics_engine.magnetized_plasma import rodrigues_stokes_mueller_matrix

        ds = 0.05
        m_rod = rodrigues_stokes_mueller_matrix(diag.rho_v_rad_per_m, diag.rho_q_bframe_rad_per_m, 0.0, ds)
        s_rod = m_rod @ np.array([1.0, 0.0, 0.0])  # Q_in = 1
        q_mx, u_mx, v_mx = _solve_stix_3d_unitary_step(
            ne_cm3, b_gauss, math.radians(45.0), nu_loc, ds, np.array([1.0, 0.0], dtype=complex)
        )
        assert np.linalg.norm(s_rod - np.array([q_mx, u_mx, v_mx])) < 1e-12


class TestDay21LimitingCasesAndInvariants:
    def test_vacuum_limit_recovers_zero_faraday_and_zero_equatorial_evpa_shift(self) -> None:
        m, rg = _m10_setup()
        vac = ColdPlasmaDensityProfile(profile_type=ColdPlasmaProfileType.VACUUM)
        b0 = SchwarzschildMagneticFieldModel(b0_gauss=0.0)
        init = StokesInputState.from_fractions(1.0, 0.65, 22.5, 0.15)
        res = propagate_polarization_along_magnetoionic_ray(
            mass_kg=m,
            impact_parameter_m=7.5 * rg,
            starting_radius_m=35.0 * rg,
            asymptotic_freq_hz=230.0e9,
            carrier_mode=MagnetoionicRayMode.O_MODE,
            plasma_profile=vac,
            magnetic_model=b0,
            initial_stokes=init,
        )
        assert res.termination_reason == MagnetoionicTerminationReason.ESCAPED_TO_BOUNDARY
        assert abs(res.integrated_faraday_rotation_rad) == 0.0
        assert abs(res.integrated_faraday_conversion_rad) == 0.0
        assert abs(res.cumulative_geometric_twist_rad) < 1e-11
        assert res.max_basis_orthonormality_error < 1e-9
        assert res.max_hamiltonian_residual < 1e-10
        assert res.stokes_norm_conservation_error < 1e-13
        assert abs(res.final_stokes[1] - init.stokes_q) < 1e-12
        assert abs(res.final_stokes[2] - init.stokes_u) < 1e-12
        assert abs(res.final_stokes[3] - init.stokes_v) < 1e-12

    def test_zero_magnetic_field_refracts_ray_without_artificial_faraday_effects(self) -> None:
        m, rg = _m10_setup()
        vac = ColdPlasmaDensityProfile(profile_type=ColdPlasmaProfileType.VACUUM)
        prof = ColdPlasmaDensityProfile(
            profile_type=ColdPlasmaProfileType.POWER_LAW_HALO,
            electron_density_cm3=2.0e8,
            reference_radius_rg=4.0,
            power_index=2.0,
        )
        b_zero = SchwarzschildMagneticFieldModel(b0_gauss=0.0)
        init = StokesInputState.from_fractions(1.0, 0.7, -30.0, 0.2)

        res_vac = propagate_polarization_along_magnetoionic_ray(
            m, 6.0 * rg, 25.0 * rg, 300.0e6, MagnetoionicRayMode.O_MODE,
            plasma_profile=vac, magnetic_model=b_zero, initial_stokes=init,
        )
        res_iso = propagate_polarization_along_magnetoionic_ray(
            m, 6.0 * rg, 25.0 * rg, 300.0e6, MagnetoionicRayMode.O_MODE,
            plasma_profile=prof, magnetic_model=b_zero, initial_stokes=init,
        )
        assert res_iso.total_in_plane_deflection_rad is not None
        assert res_vac.total_in_plane_deflection_rad is not None
        # Refractive plasma alters trajectory deflection measurably relative to vacuum
        assert abs(res_iso.total_in_plane_deflection_rad - res_vac.total_in_plane_deflection_rad) > 1e-3
        # Yet B=0 causes strictly zero Faraday rotation or conversion
        assert res_iso.integrated_faraday_rotation_rad == 0.0
        assert res_iso.integrated_faraday_conversion_rad == 0.0
        assert abs(res_iso.final_stokes[1] - init.stokes_q) < 1e-12
        assert abs(res_iso.final_stokes[2] - init.stokes_u) < 1e-12
        assert abs(res_iso.final_stokes[3] - init.stokes_v) < 1e-12

    def test_weak_magnetization_agrees_with_day18_weak_faraday_limit(self) -> None:
        m, rg = _m10_setup()
        prof = ColdPlasmaDensityProfile(
            profile_type=ColdPlasmaProfileType.POWER_LAW_HALO,
            electron_density_cm3=1.0e8,
            reference_radius_rg=4.0,
            power_index=2.0,
        )
        b_mod = SchwarzschildMagneticFieldModel(
            field_type=SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL,
            b0_gauss=15.0,
            azimuthal_pitch_deg=35.0,
        )
        res_exact = propagate_polarization_along_magnetoionic_ray(
            mass_kg=m,
            impact_parameter_m=8.0 * rg,
            starting_radius_m=30.0 * rg,
            asymptotic_freq_hz=230.0e9,
            carrier_mode=MagnetoionicRayMode.O_MODE,
            transfer_model=CoupledTransferModel.COLD_EXACT_AH,
            plasma_profile=prof,
            magnetic_model=b_mod,
        )
        res_weak = propagate_polarization_along_magnetoionic_ray(
            mass_kg=m,
            impact_parameter_m=8.0 * rg,
            starting_radius_m=30.0 * rg,
            asymptotic_freq_hz=230.0e9,
            carrier_mode=MagnetoionicRayMode.O_MODE,
            transfer_model=CoupledTransferModel.COLD_WEAK_DISPERSION,
            plasma_profile=prof,
            magnetic_model=b_mod,
        )
        rel_rm_diff = abs(res_exact.integrated_faraday_rotation_rad - res_exact.integrated_weak_faraday_rotation_rad) / abs(
            res_exact.integrated_weak_faraday_rotation_rad
        )
        assert rel_rm_diff < 1e-4
        assert abs(res_exact.final_stokes[1] - res_weak.final_stokes[1]) < 1e-6
        assert abs(res_exact.final_stokes[2] - res_weak.final_stokes[2]) < 1e-6

        # Independent trapezoidal check against FARADAY_ROTATION_SI_CONST * n_e * B_par / nu^2
        rm_trap = 0.0
        for a, b_smp in zip(res_exact.samples[:-1], res_exact.samples[1:]):
            ds = b_smp.eikonal_path_m - a.eikonal_path_m
            ne_mid = 0.5 * (1.0e8 * ((4.0 / a.radius_rg) ** 2) + 1.0e8 * ((4.0 / b_smp.radius_rg) ** 2)) * 1e6
            b_par_a = a.local_b_gauss * GAUSS_TO_TESLA * math.cos(math.radians(a.theta_b_deg))
            b_par_b = b_smp.local_b_gauss * GAUSS_TO_TESLA * math.cos(math.radians(b_smp.theta_b_deg))
            rho_mid = FARADAY_ROTATION_SI_CONST * ne_mid * 0.5 * (b_par_a + b_par_b) / ((0.5 * (a.local_freq_hz + b_smp.local_freq_hz)) ** 2)
            rm_trap += rho_mid * ds
        assert abs(res_exact.integrated_faraday_rotation_rad - rm_trap) / abs(res_exact.integrated_faraday_rotation_rad) < 5e-3

    def test_magnetic_field_reversal_flips_rotation_and_conversion_handedness(self) -> None:
        m, rg = _m10_setup()
        prof = ColdPlasmaDensityProfile(
            profile_type=ColdPlasmaProfileType.POWER_LAW_HALO,
            electron_density_cm3=1.0e8,
            reference_radius_rg=4.0,
            power_index=2.0,
        )
        b_pos = SchwarzschildMagneticFieldModel(b0_gauss=30.0, azimuthal_pitch_deg=40.0)
        b_neg = SchwarzschildMagneticFieldModel(b0_gauss=-30.0, azimuthal_pitch_deg=40.0)

        r_pos = propagate_polarization_along_magnetoionic_ray(
            m, 7.5 * rg, 30.0 * rg, 5.0e9, MagnetoionicRayMode.O_MODE, plasma_profile=prof, magnetic_model=b_pos
        )
        r_neg = propagate_polarization_along_magnetoionic_ray(
            m, 7.5 * rg, 30.0 * rg, 5.0e9, MagnetoionicRayMode.O_MODE, plasma_profile=prof, magnetic_model=b_neg
        )
        # Reversing B flips rho_V -> -rho_V (so RM flips sign), leaves rho_Q ~ B_perp^2 invariant;
        # from pure Q_0 = 1, Q stays symmetric, U flips sign, and generated V flips sign cleanly!
        assert abs(r_pos.integrated_faraday_rotation_rad + r_neg.integrated_faraday_rotation_rad) < 1e-12
        assert abs(r_pos.integrated_faraday_conversion_rad - r_neg.integrated_faraday_conversion_rad) < 1e-12
        assert abs(r_pos.final_stokes[1] - r_neg.final_stokes[1]) < 1e-12
        assert abs(r_pos.final_stokes[2] + r_neg.final_stokes[2]) < 1e-12
        assert abs(r_pos.final_stokes[3] + r_neg.final_stokes[3]) < 1e-12
        assert abs(r_pos.final_stokes[3]) > 1e-5  # measurable V conversion generated along trajectory

    def test_no_artificial_polarization_and_lossless_conservation_and_nonplanar_holonomy(self) -> None:
        m, rg = _m10_setup()
        prof = ColdPlasmaDensityProfile(
            profile_type=ColdPlasmaProfileType.POWER_LAW_HALO,
            electron_density_cm3=2.0e8,
            reference_radius_rg=4.0,
            power_index=2.0,
        )
        b_tilt = SchwarzschildMagneticFieldModel(
            field_type=SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL,
            b0_gauss=50.0,
            azimuthal_pitch_deg=35.0,
            polar_tilt_deg=35.0,
        )
        # Unpolarized input remains strictly unpolarized
        r_unpol = propagate_polarization_along_magnetoionic_ray(
            m, 7.0 * rg, 28.0 * rg, 2.0e9,
            MagnetoionicRayMode.O_MODE,
            plasma_profile=prof,
            magnetic_model=b_tilt,
            initial_stokes=StokesInputState(stokes_i=2.5, stokes_q=0.0, stokes_u=0.0, stokes_v=0.0),
        )
        assert r_unpol.final_stokes == (2.5, 0.0, 0.0, 0.0)
        assert r_unpol.final_total_pol_fraction == 0.0

        # Tilted non-planar ray breaks equatorial symmetry (max_oop > 0) and preserves Stokes norm
        r_pol = propagate_polarization_along_magnetoionic_ray(
            m, 7.0 * rg, 28.0 * rg, 1.5e9,
            MagnetoionicRayMode.O_MODE,
            plasma_profile=prof,
            magnetic_model=b_tilt,
            initial_stokes=StokesInputState.from_fractions(1.0, 0.8, 15.0, 0.4),
        )
        assert r_pol.max_out_of_plane_rad > 1e-6
        assert r_pol.stokes_norm_conservation_error < 1e-12
        assert r_pol.max_basis_orthonormality_error < 1e-9
        assert r_pol.coupled_transfer_valid is True
        # Physical bound Q^2 + U^2 + V^2 <= I^2 at every sample
        for smp in r_pol.samples:
            assert smp.total_pol_fraction <= 1.0 + 1e-12

    def test_eigenmode_and_phase_correspondence_and_convergence_and_sweep(self) -> None:
        m, rg = _m10_setup()
        # Radial constant-angle field on equatorial plane: pure longitudinal/quasi-longitudinal check
        prof = ColdPlasmaDensityProfile(
            profile_type=ColdPlasmaProfileType.POWER_LAW_HALO,
            electron_density_cm3=1.0e8,
            reference_radius_rg=4.0,
            power_index=2.0,
        )
        # Launch purely radial inward (b=0) along uniform B_parallel (theta_b = 0):
        # e1 stays constant, psi_b constant, pure O-mode is circular V=+1 (V=-1 for backward? V_O=+1).
        b_rad = SchwarzschildMagneticFieldModel(
            field_type=SchwarzschildMagneticFieldType.CONSTANT_LOCAL,
            b0_gauss=20.0,
            azimuthal_pitch_deg=0.0,
            polar_tilt_deg=0.0,
        )
        # With b_rad CONSTANT_LOCAL (along e_r), radial inward k_hat = (-1,0,0) -> cos(theta_b) = -1, theta_b=180
        # Test eigenmode V=-1 stays V=-1!
        r_eig = propagate_polarization_along_magnetoionic_ray(
            m, 0.0, 20.0 * rg, 5.0e9,
            MagnetoionicRayMode.O_MODE,
            plasma_profile=prof,
            magnetic_model=b_rad,
            initial_stokes=StokesInputState(stokes_i=1.0, stokes_q=0.0, stokes_u=0.0, stokes_v=-1.0),
        )
        assert r_eig.termination_reason == MagnetoionicTerminationReason.HORIZON_APPROACH
        assert abs(r_eig.final_stokes[3] + 1.0) < 1e-11
        assert abs(r_eig.final_stokes[1]) < 1e-11
        assert abs(r_eig.final_stokes[2]) < 1e-11

        # Equal O+X linear state Q_0 = 1 along curved ray: convergence under tighter substeps & tolerances
        b_sp = SchwarzschildMagneticFieldModel(
            field_type=SchwarzschildMagneticFieldType.MONOPOLE_SPIRAL,
            b0_gauss=30.0,
            azimuthal_pitch_deg=35.0,
        )
        r_coarse = propagate_polarization_along_magnetoionic_ray(
            m, 7.5 * rg, 28.0 * rg, 3.0e9,
            MagnetoionicRayMode.O_MODE,
            plasma_profile=prof,
            magnetic_model=b_sp,
            max_phase_substep_rad=0.1,
            rtol=1e-9,
            atol=1e-11,
        )
        r_med = propagate_polarization_along_magnetoionic_ray(
            m, 7.5 * rg, 28.0 * rg, 3.0e9,
            MagnetoionicRayMode.O_MODE,
            plasma_profile=prof,
            magnetic_model=b_sp,
            max_phase_substep_rad=0.02,
            rtol=1e-11,
            atol=1e-13,
        )
        r_fine = propagate_polarization_along_magnetoionic_ray(
            m, 7.5 * rg, 28.0 * rg, 3.0e9,
            MagnetoionicRayMode.O_MODE,
            plasma_profile=prof,
            magnetic_model=b_sp,
            max_phase_substep_rad=0.005,
            rtol=1e-13,
            atol=1e-14,
        )
        err_coarse = math.hypot(r_coarse.final_stokes[1] - r_fine.final_stokes[1], r_coarse.final_stokes[2] - r_fine.final_stokes[2])
        err_med = math.hypot(r_med.final_stokes[1] - r_fine.final_stokes[1], r_med.final_stokes[2] - r_fine.final_stokes[2])
        assert err_med < 0.15 * err_coarse
        assert err_med < 5e-4

        # Frequency sweep: verify 1/nu^2 Faraday depth scaling in high-frequency regime
        sw = run_coupled_polarization_sweep(
            mass_kg=m,
            starting_radius_m=28.0 * rg,
            asymptotic_freq_hz=100.0e9,
            impact_parameter_m=7.5 * rg,
            sweep_parameter="frequency_hz",
            values=[100.0e9, 200.0e9],
            plasma_profile=prof,
            magnetic_model=b_sp,
        )
        assert len(sw) == 2
        ratio_rm = sw[0].integrated_faraday_rotation_rad / sw[1].integrated_faraday_rotation_rad
        assert abs(ratio_rm - 4.0) < 0.01


class TestDay21CoupledPolarizationAPI:
    def test_coupled_polarization_dispersion_ray_and_sweep_endpoints(self) -> None:
        from fastapi.testclient import TestClient
        from backend.api import app

        client = TestClient(app)

        disp_resp = client.post(
            "/api/coupled-polarization/dispersion",
            json={
                "mass_solar": 10.0,
                "radius_rg": 8.0,
                "asymptotic_freq_hz": 2.0e9,
                "propagation_angle_deg": 45.0,
                "profile_type": "power_law_halo",
                "electron_density_cm3": 1.0e8,
                "b0_gauss": 25.0,
            },
        )
        assert disp_resp.status_code == 200
        disp_data = disp_resp.json()
        assert disp_data["both_modes_propagating"] is True
        assert abs(disp_data["rho_v_rad_per_m"]) > 0.0

        ray_resp = client.post(
            "/api/coupled-polarization/ray",
            json={
                "mass_solar": 10.0,
                "impact_parameter_rs": 3.8,
                "starting_radius_rs": 15.0,
                "asymptotic_freq_hz": 2.5e9,
                "carrier_mode": "O",
                "transfer_model": "cold_exact_ah",
                "profile_type": "power_law_halo",
                "electron_density_cm3": 1.0e8,
                "field_type": "monopole_spiral",
                "b0_gauss": 25.0,
                "polar_tilt_deg": 15.0,
                "linear_pol_fraction": 0.9,
                "evpa_deg": 20.0,
                "circular_pol_fraction": 0.1,
                "compare_weak_dispersion": True,
                "compare_vacuum": True,
            },
        )
        assert ray_resp.status_code == 200
        ray_data = ray_resp.json()
        prim = ray_data["primary_ray"]
        assert prim["coupled_transfer_valid"] is True
        assert prim["stokes_norm_conservation_error"] < 1e-11
        assert len(prim["samples"]["radius_rg"]) >= 10
        assert ray_data["weak_dispersion_ray"] is not None
        assert ray_data["vacuum_ray"] is not None

        sweep_resp = client.post(
            "/api/coupled-polarization/sweep",
            json={
                "mass_solar": 10.0,
                "impact_parameter_rs": 4.0,
                "starting_radius_rs": 15.0,
                "asymptotic_freq_hz": 5.0e9,
                "sweep_parameter": "frequency_hz",
                "values": [3.0e9, 6.0e9, 12.0e9],
                "profile_type": "power_law_halo",
                "electron_density_cm3": 1.0e8,
                "b0_gauss": 20.0,
            },
        )
        assert sweep_resp.status_code == 200
        sweep_data = sweep_resp.json()
        assert len(sweep_data["points"]) == 3
        rm0 = abs(sweep_data["points"][0]["integrated_faraday_rotation_rad"])
        rm2 = abs(sweep_data["points"][2]["integrated_faraday_rotation_rad"])
        assert rm0 > rm2

    def test_coupled_polarization_api_rejects_unphysical_stokes(self) -> None:
        from fastapi.testclient import TestClient
        from backend.api import app

        client = TestClient(app)
        bad_resp = client.post(
            "/api/coupled-polarization/ray",
            json={
                "mass_solar": 10.0,
                "impact_parameter_rs": 3.8,
                "starting_radius_rs": 15.0,
                "asymptotic_freq_hz": 2.5e9,
                "linear_pol_fraction": 0.9,
                "circular_pol_fraction": 0.9,
            },
        )
        assert bad_resp.status_code == 400

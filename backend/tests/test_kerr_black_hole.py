"""Comprehensive test suite for Kerr Black Holes, Rotating Spacetime & Frame Dragging.

Phase 1, Week 2, Day 10: Tests for spin parameters, Boyer-Lindquist coordinate functions,
outer and inner horizons, ergosphere and static limit, Kerr metric tensor, frame dragging (ZAMOs),
prograde/retrograde ISCO, equatorial circular photon orbits, and Schwarzschild reductions.
"""

from __future__ import annotations

import math
import pytest

from backend.physics_engine.constants import (
    G,
    GRAVITATIONAL_CONSTANT,
    SOLAR_MASS,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.kerr import (
    FrameDraggingProperties,
    KerrBlackHoleProperties,
    KerrErgosphereProperties,
    KerrHorizonRadii,
    KerrISCOProperties,
    KerrMetricComponents,
    KerrPhotonOrbitProperties,
    OrbitOrientation,
    calculate_frame_dragging_angular_velocity,
    calculate_frame_dragging_frequency_hz,
    calculate_frame_dragging_from_metric_components,
    calculate_frame_dragging_period,
    calculate_frame_dragging_properties,
    calculate_kerr_angular_momentum,
    calculate_kerr_black_hole_properties,
    calculate_kerr_circular_orbit_angular_velocity,
    calculate_kerr_delta,
    calculate_kerr_ergosphere_properties,
    calculate_kerr_ergosphere_thickness,
    calculate_kerr_gravitational_radius,
    calculate_kerr_horizon_radii,
    calculate_kerr_inner_horizon_radius,
    calculate_kerr_isco_properties,
    calculate_kerr_isco_radius,
    calculate_kerr_metric_components,
    calculate_kerr_metric_tensor,
    calculate_kerr_outer_horizon_radius,
    calculate_kerr_photon_orbit_properties,
    calculate_kerr_photon_orbit_radius,
    calculate_kerr_sigma,
    calculate_kerr_spacetime_interval,
    calculate_kerr_specific_angular_momentum,
    calculate_kerr_spin_parameter,
    calculate_kerr_static_limit_radius,
    is_inside_kerr_ergosphere,
    validate_kerr_parameters,
)
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius
from backend.physics_engine.schwarzschild_metric import calculate_schwarzschild_metric_tensor
from backend.physics_engine.units import validate_kerr_spin


# Canonical test mass: 10 Solar Masses
M_TEN_SOLAR = 10.0 * SOLAR_MASS
RG_TEN_SOLAR = (GRAVITATIONAL_CONSTANT * M_TEN_SOLAR) / (SPEED_OF_LIGHT**2)
RS_TEN_SOLAR = 2.0 * RG_TEN_SOLAR


# ==============================================================================
# A. SPIN PARAMETERS & VALIDATION TESTS
# ==============================================================================

class TestKerrSpinParameters:
    """Tests for dimensionless spin, angular momentum, and parameter domain enforcement."""

    def test_schwarzschild_zero_spin(self) -> None:
        """Verify zero spin parameters yield consistent zero angular momentum."""
        m = M_TEN_SOLAR
        j = calculate_kerr_angular_momentum(0.0, m)
        assert j == 0.0
        assert calculate_kerr_specific_angular_momentum(0.0, m) == 0.0
        assert calculate_kerr_spin_parameter(0.0, m) == 0.0

    def test_positive_and_negative_spin_consistency(self) -> None:
        """Verify signed spin in [-1, 1] maps bijectively to signed angular momentum."""
        m = M_TEN_SOLAR
        for spin in [0.25, -0.25, 0.7, -0.7, 0.998, -0.998]:
            j = calculate_kerr_angular_momentum(spin, m)
            computed_spin = calculate_kerr_spin_parameter(j, m)
            assert computed_spin == pytest.approx(spin, rel=1e-12)

            a_m = calculate_kerr_specific_angular_momentum(j, m)
            expected_a = spin * RG_TEN_SOLAR
            assert a_m == pytest.approx(expected_a, rel=1e-12)

    def test_extremal_spin_limits(self) -> None:
        """Verify extremal spin |a_*| = 1.0 is accepted."""
        assert validate_kerr_spin(1.0) == 1.0
        assert validate_kerr_spin(-1.0) == -1.0
        j_ext = calculate_kerr_angular_momentum(1.0, M_TEN_SOLAR)
        assert calculate_kerr_spin_parameter(j_ext, M_TEN_SOLAR) == pytest.approx(1.0, rel=1e-12)

    def test_super_extremal_spin_rejected(self) -> None:
        """Verify super-extremal spin |a_*| > 1.0 raises ValueError (naked singularity rejection)."""
        with pytest.raises(ValueError, match="Super-extremal Kerr spin"):
            validate_kerr_spin(1.0001)
        with pytest.raises(ValueError, match="Super-extremal Kerr spin"):
            validate_kerr_spin(-1.05)
        with pytest.raises(ValueError, match="Super-extremal Kerr spin"):
            validate_kerr_spin(2.5)

    def test_invalid_spin_types_and_nans(self) -> None:
        """Verify NaN, inf, or non-numeric spin raises appropriate errors."""
        with pytest.raises(ValueError, match="NaN"):
            validate_kerr_spin(float("nan"))
        with pytest.raises(ValueError, match="infinite"):
            validate_kerr_spin(float("inf"))
        with pytest.raises(TypeError):
            validate_kerr_spin("0.9")  # type: ignore[arg-type]

    def test_invalid_mass_rejected(self) -> None:
        """Verify non-positive mass raises ValueError or TypeError."""
        with pytest.raises(ValueError, match="must be strictly positive"):
            validate_kerr_parameters(0.0, 0.5)
        with pytest.raises(ValueError, match="must be strictly positive"):
            validate_kerr_parameters(-10.0, 0.5)
        with pytest.raises(TypeError):
            validate_kerr_parameters("10.0", 0.5)  # type: ignore[arg-type]


# ==============================================================================
# B. HORIZONS & COORDINATE FUNCTIONS TESTS
# ==============================================================================

class TestKerrHorizons:
    """Tests for Boyer-Lindquist Delta, Sigma, and outer/inner horizon radii."""

    def test_schwarzschild_horizon_reduction(self) -> None:
        """Verify that for a_* = 0, outer horizon is r_s and inner horizon is 0."""
        rp = calculate_kerr_outer_horizon_radius(M_TEN_SOLAR, 0.0)
        rm = calculate_kerr_inner_horizon_radius(M_TEN_SOLAR, 0.0)
        assert rp == pytest.approx(RS_TEN_SOLAR, rel=1e-12)
        assert rm == pytest.approx(0.0, abs=1e-15)

    def test_extremal_horizon_coincidence(self) -> None:
        """Verify that for extremal spin (|a_*| = 1), r_+ == r_- == r_g."""
        rp = calculate_kerr_outer_horizon_radius(M_TEN_SOLAR, 1.0)
        rm = calculate_kerr_inner_horizon_radius(M_TEN_SOLAR, 1.0)
        assert rp == pytest.approx(RG_TEN_SOLAR, rel=1e-12)
        assert rm == pytest.approx(RG_TEN_SOLAR, rel=1e-12)

    def test_horizon_ordering_and_monotonicity(self) -> None:
        """Verify r_- <= r_+ for all spins, with r_+ monotonically decreasing with spin."""
        m = M_TEN_SOLAR
        spins = [0.0, 0.3, 0.6, 0.9, 0.998, 1.0]
        prev_rp = float("inf")
        prev_rm = -1.0

        for s in spins:
            rp = calculate_kerr_outer_horizon_radius(m, s)
            rm = calculate_kerr_inner_horizon_radius(m, s)
            assert rm <= rp
            assert rp <= prev_rp
            assert rm >= prev_rm
            prev_rp = rp
            prev_rm = rm

    def test_delta_roots_at_horizons(self) -> None:
        """Verify that Delta(r_+) == 0 and Delta(r_-) == 0."""
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        for spin in [0.0, 0.5, 0.8, 0.998, 1.0]:
            rp = calculate_kerr_outer_horizon_radius(m, spin)
            rm = calculate_kerr_inner_horizon_radius(m, spin)
            delta_p = calculate_kerr_delta(rp, m, spin)
            delta_m = calculate_kerr_delta(rm, m, spin)
            # Normalized by r_g^2 for unitless machine-precision check
            assert (delta_p / (rg**2)) == pytest.approx(0.0, abs=1e-12)
            assert (delta_m / (rg**2)) == pytest.approx(0.0, abs=1e-12)

    def test_sigma_positivity_outside_singularity(self) -> None:
        """Verify Sigma(r, theta) > 0 for all r > 0."""
        m = M_TEN_SOLAR
        for spin in [0.0, 0.7, 1.0]:
            for th in [0.0, math.pi / 4.0, math.pi / 2.0, math.pi]:
                sigma = calculate_kerr_sigma(RG_TEN_SOLAR, th, m, spin)
                assert sigma > 0.0


# ==============================================================================
# C. ERGOSPHERE & STATIC LIMIT TESTS
# ==============================================================================

class TestKerrErgosphere:
    """Tests for the static limit surface, ergosphere geometry, and thickness."""

    def test_equatorial_static_limit_constant(self) -> None:
        """Verify that at the equator (theta = pi/2), r_static is strictly 2*r_g for all spins."""
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        for spin in [0.0, 0.4, 0.8, 0.998, 1.0]:
            r_static_eq = calculate_kerr_static_limit_radius(m, spin, math.pi / 2.0)
            assert r_static_eq == pytest.approx(2.0 * rg, rel=1e-12)

    def test_polar_static_limit_meets_horizon(self) -> None:
        """Verify that at the poles (theta = 0, pi), r_static coincides exactly with r_+."""
        m = M_TEN_SOLAR
        for spin in [0.0, 0.5, 0.9, 1.0]:
            rp = calculate_kerr_outer_horizon_radius(m, spin)
            r_static_north = calculate_kerr_static_limit_radius(m, spin, 0.0)
            r_static_south = calculate_kerr_static_limit_radius(m, spin, math.pi)
            assert r_static_north == pytest.approx(rp, rel=1e-12)
            assert r_static_south == pytest.approx(rp, rel=1e-12)

            thickness_north = calculate_kerr_ergosphere_thickness(m, spin, 0.0)
            thickness_south = calculate_kerr_ergosphere_thickness(m, spin, math.pi)
            assert thickness_north == pytest.approx(0.0, abs=1e-12)
            assert thickness_south == pytest.approx(0.0, abs=1e-12)

    def test_zero_spin_ergosphere_disappears(self) -> None:
        """Verify that for a_* = 0, the ergosphere disappears everywhere (r_static == r_+ == 2*r_g)."""
        m = M_TEN_SOLAR
        for th in [0.0, math.pi / 6.0, math.pi / 4.0, math.pi / 2.0, math.pi]:
            thickness = calculate_kerr_ergosphere_thickness(m, 0.0, th)
            assert thickness == pytest.approx(0.0, abs=1e-12)
            assert not is_inside_kerr_ergosphere(1.9 * RG_TEN_SOLAR, th, m, 0.0)
            assert not is_inside_kerr_ergosphere(2.1 * RG_TEN_SOLAR, th, m, 0.0)

    def test_positive_ergosphere_thickness_for_rotating_black_hole(self) -> None:
        """Verify ergosphere thickness is strictly positive away from poles for a_* > 0."""
        m = M_TEN_SOLAR
        spin = 0.9
        rp = calculate_kerr_outer_horizon_radius(m, spin)
        thickness_eq = calculate_kerr_ergosphere_thickness(m, spin, math.pi / 2.0)
        assert thickness_eq > 0.0
        # Check midpoint inside ergosphere
        r_mid = rp + 0.5 * thickness_eq
        assert is_inside_kerr_ergosphere(r_mid, math.pi / 2.0, m, spin)
        # Check point outside ergosphere
        r_out = rp + 1.1 * thickness_eq
        assert not is_inside_kerr_ergosphere(r_out, math.pi / 2.0, m, spin)


# ==============================================================================
# D. KERR METRIC TENSOR TESTS
# ==============================================================================

class TestKerrMetric:
    """Tests for the 4x4 Kerr metric tensor in Boyer-Lindquist coordinates."""

    def test_metric_symmetry(self) -> None:
        """Verify the 4x4 metric tensor is symmetric (g_mu_nu == g_nu_mu)."""
        m = M_TEN_SOLAR
        spin = 0.7
        r = 3.0 * RG_TEN_SOLAR
        th = math.pi / 3.0
        tensor = calculate_kerr_metric_tensor(m, spin, r, th)

        for i in range(4):
            for j in range(4):
                assert tensor[i][j] == pytest.approx(tensor[j][i], rel=1e-12)

    def test_schwarzschild_metric_reduction(self) -> None:
        """Verify Kerr metric identically reproduces Schwarzschild metric tensor when a_* = 0."""
        m = M_TEN_SOLAR
        r = 4.0 * RG_TEN_SOLAR
        th = math.pi / 3.0

        kerr_tensor = calculate_kerr_metric_tensor(m, 0.0, r, th)
        sch_tensor = calculate_schwarzschild_metric_tensor(m, r, th)

        for i in range(4):
            for j in range(4):
                assert kerr_tensor[i][j] == pytest.approx(sch_tensor[i][j], rel=1e-12)

    def test_cross_term_behavior(self) -> None:
        """Verify g_t_phi is zero for a_* = 0 or at poles, and non-zero elsewhere."""
        m = M_TEN_SOLAR
        r = 3.5 * RG_TEN_SOLAR

        # Zero spin => cross term zero
        c_zero = calculate_kerr_metric_components(m, 0.0, r, math.pi / 2.0)
        assert c_zero.g_t_phi == pytest.approx(0.0, abs=1e-15)

        # Non-zero spin at pole (sin(theta) = 0) => cross term zero
        c_pole = calculate_kerr_metric_components(m, 0.8, r, 0.0)
        assert c_pole.g_t_phi == pytest.approx(0.0, abs=1e-15)

        # Non-zero spin at equator => cross term non-zero
        c_eq = calculate_kerr_metric_components(m, 0.8, r, math.pi / 2.0)
        assert c_eq.g_t_phi != 0.0
        assert c_eq.g_t_phi < 0.0  # By convention g_t_phi = - (2 rg a r sin^2 th / Sigma) * c

    def test_invalid_radius_at_or_inside_horizon_rejected(self) -> None:
        """Verify evaluating metric components at or inside r_+ raises ValueError."""
        m = M_TEN_SOLAR
        spin = 0.6
        rp = calculate_kerr_outer_horizon_radius(m, spin)

        with pytest.raises(ValueError, match="at or inside the Kerr outer event horizon"):
            calculate_kerr_metric_components(m, spin, rp, math.pi / 2.0)
        with pytest.raises(ValueError, match="at or inside the Kerr outer event horizon"):
            calculate_kerr_metric_components(m, spin, 0.5 * rp, math.pi / 2.0)

    def test_spacetime_interval_timelike(self) -> None:
        """Verify purely temporal displacement dt > 0 far from black hole yields ds^2 < 0."""
        m = M_TEN_SOLAR
        ds2 = calculate_kerr_spacetime_interval(
            m, 0.7, 10.0 * RG_TEN_SOLAR, math.pi / 2.0, dt_s=1.0, dr_m=0.0, dtheta_rad=0.0, dphi_rad=0.0
        )
        assert ds2 < 0.0


# ==============================================================================
# E. FRAME DRAGGING (LENSE-THIRRING & ZAMOs) TESTS
# ==============================================================================

class TestFrameDragging:
    """Tests for ZAMO angular velocity omega, frequency, period, and asymptotic decay."""

    def test_zero_spin_frame_dragging_vanishes(self) -> None:
        """Verify omega = 0, f = 0, period = inf for non-rotating black hole."""
        m = M_TEN_SOLAR
        omega = calculate_frame_dragging_angular_velocity(m, 0.0, 3.0 * RG_TEN_SOLAR, math.pi / 2.0)
        f = calculate_frame_dragging_frequency_hz(m, 0.0, 3.0 * RG_TEN_SOLAR, math.pi / 2.0)
        period = calculate_frame_dragging_period(m, 0.0, 3.0 * RG_TEN_SOLAR, math.pi / 2.0)

        assert omega == 0.0
        assert f == 0.0
        assert math.isinf(period)

    def test_spin_sign_reversal(self) -> None:
        """Verify omega(-a_*) == -omega(a_*)."""
        m = M_TEN_SOLAR
        r = 4.0 * RG_TEN_SOLAR
        th = math.pi / 3.0
        omega_pos = calculate_frame_dragging_angular_velocity(m, 0.75, r, th)
        omega_neg = calculate_frame_dragging_angular_velocity(m, -0.75, r, th)
        assert omega_neg == pytest.approx(-omega_pos, rel=1e-12)

    def test_far_field_cubic_falloff(self) -> None:
        """Verify omega falls off asymptotically as 1/r^3 at large distances."""
        m = M_TEN_SOLAR
        spin = 0.8
        th = math.pi / 2.0
        r1 = 100.0 * RG_TEN_SOLAR
        r2 = 200.0 * RG_TEN_SOLAR

        omega1 = calculate_frame_dragging_angular_velocity(m, spin, r1, th)
        omega2 = calculate_frame_dragging_angular_velocity(m, spin, r2, th)

        # Ratio should be approximately (200 / 100)^3 = 8
        ratio = omega1 / omega2
        assert ratio == pytest.approx(8.0, rel=1e-2)

    def test_rigid_horizon_rotation(self) -> None:
        """Verify that approaching r -> r_+, omega approaches Omega_H = a*c / (r_+^2 + a^2)."""
        m = M_TEN_SOLAR
        spin = 0.9
        rg = RG_TEN_SOLAR
        a = spin * rg
        c = SPEED_OF_LIGHT
        rp = calculate_kerr_outer_horizon_radius(m, spin)

        expected_omega_h = (a * c) / (rp**2 + a**2)

        # Evaluate at r = rp * (1 + 1e-6)
        r_near = rp * (1.0 + 1e-6)
        omega_near = calculate_frame_dragging_angular_velocity(m, spin, r_near, math.pi / 2.0)
        assert omega_near == pytest.approx(expected_omega_h, rel=1e-4)


# ==============================================================================
# F. KERR ISCO (EQUATORIAL TIMELIKE CIRCULAR ORBITS) TESTS
# ==============================================================================

class TestKerrISCO:
    """Tests for Innermost Stable Circular Orbit (ISCO) radius, orbital frequency, and efficiency."""

    def test_schwarzschild_isco_six_rg(self) -> None:
        """Verify that for a_* = 0, both prograde and retrograde ISCO equal 6*r_g = 3*r_s."""
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        r_pro = calculate_kerr_isco_radius(m, 0.0, OrbitOrientation.PROGRADE)
        r_retro = calculate_kerr_isco_radius(m, 0.0, OrbitOrientation.RETROGRADE)

        assert r_pro == pytest.approx(6.0 * rg, rel=1e-12)
        assert r_retro == pytest.approx(6.0 * rg, rel=1e-12)

    def test_extremal_prograde_isco_one_rg(self) -> None:
        """Verify that for extremal spin (|a_*| = 1), prograde ISCO equals 1*r_g."""
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        r_pro = calculate_kerr_isco_radius(m, 1.0, OrbitOrientation.PROGRADE)
        assert r_pro == pytest.approx(1.0 * rg, rel=1e-12)

    def test_extremal_retrograde_isco_nine_rg(self) -> None:
        """Verify that for extremal spin (|a_*| = 1), retrograde ISCO equals 9*r_g."""
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        r_retro = calculate_kerr_isco_radius(m, 1.0, OrbitOrientation.RETROGRADE)
        assert r_retro == pytest.approx(9.0 * rg, rel=1e-12)

    def test_isco_radius_ordering(self) -> None:
        """Verify r_+ <= r_ISCO_pro < 6*r_g < r_ISCO_retro <= 9*r_g for non-zero spin."""
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        for spin in [0.2, 0.5, 0.9, 0.998]:
            rp = calculate_kerr_outer_horizon_radius(m, spin)
            r_pro = calculate_kerr_isco_radius(m, spin, OrbitOrientation.PROGRADE)
            r_retro = calculate_kerr_isco_radius(m, spin, OrbitOrientation.RETROGRADE)

            assert rp <= r_pro
            assert r_pro < 6.0 * rg
            assert r_retro > 6.0 * rg
            assert r_retro <= 9.0 * rg

    def test_radiative_efficiency_benchmarks(self) -> None:
        """Verify radiative efficiency eta = 1 - E/mc^2 matches canonical values:

        Schwarzschild: ~5.72%
        Thorne (a_* = 0.998): ~32.4%
        Extremal (a_* = 1.0): 1 - 1/sqrt(3) ~ 42.26%
        """
        m = M_TEN_SOLAR
        p_zero = calculate_kerr_isco_properties(m, 0.0, OrbitOrientation.PROGRADE)
        assert p_zero.binding_energy_fraction == pytest.approx(0.057191, abs=1e-4)

        p_ext = calculate_kerr_isco_properties(m, 1.0, OrbitOrientation.PROGRADE)
        expected_ext = 1.0 - (1.0 / math.sqrt(3.0))
        assert p_ext.binding_energy_fraction == pytest.approx(expected_ext, rel=1e-6)


# ==============================================================================
# G. KERR PHOTON ORBITS (EQUATORIAL CIRCULAR NULL GEODESICS) TESTS
# ==============================================================================

class TestKerrPhotonOrbits:
    """Tests for equatorial circular photon orbit radii and critical impact parameters."""

    def test_schwarzschild_photon_orbit_three_rg(self) -> None:
        """Verify that for a_* = 0, both prograde and retrograde photon orbits equal 3*r_g = 1.5*r_s."""
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        r_pro = calculate_kerr_photon_orbit_radius(m, 0.0, OrbitOrientation.PROGRADE)
        r_retro = calculate_kerr_photon_orbit_radius(m, 0.0, OrbitOrientation.RETROGRADE)

        assert r_pro == pytest.approx(3.0 * rg, rel=1e-12)
        assert r_retro == pytest.approx(3.0 * rg, rel=1e-12)

    def test_extremal_photon_orbit_limits(self) -> None:
        """Verify extremal spin photon orbit limits: prograde = 1*r_g, retrograde = 4*r_g."""
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        r_pro = calculate_kerr_photon_orbit_radius(m, 1.0, OrbitOrientation.PROGRADE)
        r_retro = calculate_kerr_photon_orbit_radius(m, 1.0, OrbitOrientation.RETROGRADE)

        assert r_pro == pytest.approx(1.0 * rg, rel=1e-12)
        assert r_retro == pytest.approx(4.0 * rg, rel=1e-12)

    def test_photon_orbit_ordering(self) -> None:
        """Verify r_+ <= r_ph_pro < 3*r_g < r_ph_retro <= 4*r_g."""
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        for spin in [0.1, 0.5, 0.9, 0.998]:
            rp = calculate_kerr_outer_horizon_radius(m, spin)
            r_pro = calculate_kerr_photon_orbit_radius(m, spin, OrbitOrientation.PROGRADE)
            r_retro = calculate_kerr_photon_orbit_radius(m, spin, OrbitOrientation.RETROGRADE)

            assert rp <= r_pro
            assert r_pro < 3.0 * rg
            assert r_retro > 3.0 * rg
            assert r_retro <= 4.0 * rg

    def test_photon_orbit_impact_parameter_schwarzschild(self) -> None:
        """Verify critical impact parameter for a_* = 0 matches b_critical = 3*sqrt(3)*r_g."""
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        b_crit = 3.0 * math.sqrt(3.0) * rg

        p_pro = calculate_kerr_photon_orbit_properties(m, 0.0, OrbitOrientation.PROGRADE)
        p_retro = calculate_kerr_photon_orbit_properties(m, 0.0, OrbitOrientation.RETROGRADE)

        assert p_pro.impact_parameter_m == pytest.approx(b_crit, rel=1e-12)
        assert p_retro.impact_parameter_m == pytest.approx(-b_crit, rel=1e-12)


# ==============================================================================
# H. COMPREHENSIVE DATACLASS & REGRESSION TESTS
# ==============================================================================

class TestKerrComprehensiveProperties:
    """Tests for the aggregated KerrBlackHoleProperties dataclass."""

    def test_comprehensive_properties_immutability(self) -> None:
        """Verify all fields are populated and dataclasses are immutable."""
        props = calculate_kerr_black_hole_properties(M_TEN_SOLAR, 0.9)
        assert props.mass_solar == pytest.approx(10.0, rel=1e-6)
        assert props.dimensionless_spin == 0.9
        assert props.horizons.r_outer_m > props.horizons.r_inner_m
        assert props.ergosphere_equator.thickness_m > 0.0
        assert props.ergosphere_pole.thickness_m == pytest.approx(0.0, abs=1e-12)
        assert props.isco_prograde.radius_m < props.isco_retrograde.radius_m
        assert props.horizon_angular_velocity_rad_s > 0.0

        with pytest.raises(Exception):
            props.dimensionless_spin = 0.5  # type: ignore[misc]


# ==============================================================================
# I. METRIC CONVENTION & FRAME-DRAGGING SCIENTIFIC AUDIT TESTS
# ==============================================================================

class TestMetricCoordinateConventionAndFrameDraggingAudit:
    """Rigorous scientific audit tests for Kerr metric coordinate convention and frame dragging consistency."""

    def test_coordinate_convention_and_component_units(self) -> None:
        """Verify the metric components adhere to Convention A: (t, r, theta, phi) where t is in seconds."""
        m = M_TEN_SOLAR
        spin = 0.6
        rg = RG_TEN_SOLAR
        r = 1000.0 * rg  # Far field
        th = math.pi / 2.0
        c = SPEED_OF_LIGHT

        comps = calculate_kerr_metric_components(m, spin, r, th)

        # In Convention A: g_tt -> -c^2 as r -> inf
        assert comps.g_tt == pytest.approx(-(c**2), rel=1e-2)
        # g_rr -> +1 as r -> inf
        assert comps.g_rr == pytest.approx(1.0, rel=1e-2)
        # g_theta_theta = Sigma = r^2 + a^2 cos^2(th) = r^2
        assert comps.g_theta_theta == pytest.approx(r**2, rel=1e-6)
        # g_phi_phi -> r^2 sin^2(th) = r^2
        assert comps.g_phi_phi == pytest.approx(r**2, rel=1e-2)
        # g_t_phi has units of m^2 / (s * rad) and decays as 1/r
        expected_g_t_phi = - (2.0 * rg * (spin * rg) * r * c * (math.sin(th)**2)) / (r**2)
        assert comps.g_t_phi == pytest.approx(expected_g_t_phi, rel=1e-4)

    def test_frame_dragging_metric_ratio_matches_closed_form(self) -> None:
        """Verify omega = -g_t_phi / g_phi_phi matches the closed-form expression across multiple spins and radii.

        Tests:
        - 4 distinct spin values: a_* in {0.25, 0.6, 0.9, 0.998}
        - 3 exterior radial positions: r in {2.5*r_g, 5.0*r_g, 15.0*r_g}
        - 3 polar angles: theta in {pi/6, pi/4, pi/2}
        """
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        spins = [0.25, 0.6, 0.9, 0.998]
        radii = [2.5 * rg, 5.0 * rg, 15.0 * rg]
        thetas = [math.pi / 6.0, math.pi / 4.0, math.pi / 2.0]

        for s in spins:
            for r in radii:
                for th in thetas:
                    comps = calculate_kerr_metric_components(m, s, r, th)

                    # 1. Independent evaluation from metric components (Convention A)
                    omega_ratio = - comps.g_t_phi / comps.g_phi_phi
                    # 2. Evaluation via helper
                    omega_from_comps = calculate_frame_dragging_from_metric_components(comps)
                    # 3. Independent closed-form formula
                    omega_closed = calculate_frame_dragging_angular_velocity(m, s, r, th)

                    assert omega_ratio == pytest.approx(omega_closed, rel=1e-12)
                    assert omega_from_comps == pytest.approx(omega_closed, rel=1e-12)

    def test_alternative_ct_convention_relation(self) -> None:
        """Verify that under Convention B (x^0 = ct), omega = -c * (g_0_phi / g_phi_phi) gives the exact same result."""
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        c = SPEED_OF_LIGHT
        s = 0.85
        r = 4.0 * rg
        th = math.pi / 3.0

        comps = calculate_kerr_metric_components(m, s, r, th)

        # In Convention B, g_0_phi = g_t_phi / c
        g_0_phi = comps.g_t_phi / c
        omega_conv_b = - c * (g_0_phi / comps.g_phi_phi)

        omega_closed = calculate_frame_dragging_angular_velocity(m, s, r, th)
        assert omega_conv_b == pytest.approx(omega_closed, rel=1e-12)

    def test_schwarzschild_limit_metric_ratio_zero(self) -> None:
        """Verify that in the Schwarzschild limit (a_* = 0), g_t_phi is zero and omega = 0."""
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        r = 3.0 * rg
        th = math.pi / 2.0

        comps = calculate_kerr_metric_components(m, 0.0, r, th)
        assert comps.g_t_phi == 0.0
        assert calculate_frame_dragging_from_metric_components(comps) == 0.0
        assert calculate_frame_dragging_angular_velocity(m, 0.0, r, th) == 0.0

    def test_polar_axis_singularity_handling(self) -> None:
        """Verify that on the polar axis (sin(theta) = 0), the metric ratio raises ZeroDivisionError

        while the closed-form regularized angular velocity yields the exact finite physical rate.
        """
        m = M_TEN_SOLAR
        rg = RG_TEN_SOLAR
        spin = 0.7
        r = 3.0 * rg

        comps_pole = calculate_kerr_metric_components(m, spin, r, 0.0)
        assert comps_pole.g_phi_phi == 0.0
        assert comps_pole.g_t_phi == 0.0

        with pytest.raises(ZeroDivisionError, match="polar coordinate axis"):
            calculate_frame_dragging_from_metric_components(comps_pole)

        # Closed form yields finite regularized frame dragging along axis of rotation
        omega_axis = calculate_frame_dragging_angular_velocity(m, spin, r, 0.0)
        a = spin * rg
        expected_axis_omega = (2.0 * rg * a * r * SPEED_OF_LIGHT) / ((r**2 + a**2)**2)
        assert omega_axis == pytest.approx(expected_axis_omega, rel=1e-12)
        assert omega_axis > 0.0


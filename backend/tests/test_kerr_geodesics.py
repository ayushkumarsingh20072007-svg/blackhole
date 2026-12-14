"""Comprehensive test suite for Kerr Null Geodesics, Carter Constant & Black Hole Shadow.

Phase 1, Week 2, Day 11: Tests for conserved quantities (E, L_z, Q), dimensionless impact
parameters (xi_bar, eta_bar), radial and polar potentials, spherical photon orbit analytical
conditions (R(x) = 0, dR/dx = 0), instability (d^2R/dx^2 > 0), equatorial endpoints,
celestial shadow coordinates, circular limits (Schwarzschild and polar observer),
frame-dragging shadow distortion, and spin-reversal symmetry.
"""

from __future__ import annotations

import math
import pytest

from backend.physics_engine.constants import (
    GRAVITATIONAL_CONSTANT,
    M_SUN,
    SOLAR_MASS,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.kerr import (
    calculate_kerr_gravitational_radius,
    calculate_kerr_photon_orbit_radius,
    OrbitOrientation,
)
from backend.physics_engine.kerr_geodesics import (
    SCHWARZSCHILD_SHADOW_RADIUS_RG,
    KerrPhotonConstants,
    KerrShadowBoundary,
    KerrShadowPoint,
    KerrSphericalPhotonOrbit,
    calculate_kerr_photon_constants,
    calculate_kerr_photon_constants_from_orbit,
    calculate_kerr_polar_potential,
    calculate_kerr_polar_shadow_radius,
    calculate_kerr_radial_potential,
    calculate_kerr_radial_potential_derivative,
    calculate_kerr_radial_potential_second_derivative,
    calculate_kerr_shadow_boundary,
    calculate_kerr_shadow_coordinates,
    calculate_kerr_spherical_photon_orbit,
    calculate_kerr_spherical_photon_orbit_range,
    calculate_spherical_photon_orbit_parameters,
    validate_spherical_photon_orbit_conditions,
)


# ==============================================================================
# 1. RADIAL AND POLAR POTENTIALS TESTS
# ==============================================================================

class TestKerrPotentials:
    """Test the separated Kerr radial and polar geodesic potentials and their derivatives."""

    def test_radial_potential_schwarzschild_limit(self) -> None:
        """For a_* = 0, R(x) reduces to x^4 - (x^2 - 2x)(eta_bar + xi_bar^2)."""
        x = 3.0
        a_star = 0.0
        # For critical impact parameter b = sqrt(27), xi_bar^2 + eta_bar = 27
        xi_bar = 0.0
        eta_bar = 27.0
        r_pot = calculate_kerr_radial_potential(x, a_star, xi_bar, eta_bar)
        dr_pot = calculate_kerr_radial_potential_derivative(x, a_star, xi_bar, eta_bar)

        # At x = 3 with b^2 = 27: R(3) = 3^4 - (9 - 6)*27 = 81 - 3*27 = 0
        assert math.isclose(r_pot, 0.0, abs_tol=1e-12)
        # dR/dx at x = 3: 4*x^3 - (2*x - 2)*27 = 4*27 - 4*27 = 0
        assert math.isclose(dr_pot, 0.0, abs_tol=1e-12)

    def test_radial_potential_derivatives_finite_difference(self) -> None:
        """Verify analytical derivatives dR/dx and d2R/dx2 against finite differences."""
        x = 2.85
        a_star = 0.75
        xi_bar = 1.2
        eta_bar = 15.4

        # Analytical
        r_val = calculate_kerr_radial_potential(x, a_star, xi_bar, eta_bar)
        dr_ana = calculate_kerr_radial_potential_derivative(x, a_star, xi_bar, eta_bar)
        d2r_ana = calculate_kerr_radial_potential_second_derivative(x, a_star, xi_bar, eta_bar)

        # Central finite difference for 1st derivative
        h = 1e-6
        r_plus = calculate_kerr_radial_potential(x + h, a_star, xi_bar, eta_bar)
        r_minus = calculate_kerr_radial_potential(x - h, a_star, xi_bar, eta_bar)
        dr_num = (r_plus - r_minus) / (2.0 * h)
        assert math.isclose(dr_ana, dr_num, rel_tol=1e-7, abs_tol=1e-7)

        # Central finite difference for 2nd derivative
        d2r_num = (r_plus - 2.0 * r_val + r_minus) / (h * h)
        assert math.isclose(d2r_ana, d2r_num, rel_tol=1e-5, abs_tol=1e-5)

    def test_polar_potential_equatorial(self) -> None:
        """At theta = pi/2, cos(theta) = 0 and cot(theta) = 0, so Theta(pi/2) = eta_bar."""
        theta = math.pi / 2.0
        a_star = 0.9
        xi_bar = 2.5
        eta_bar = 12.0
        theta_pot = calculate_kerr_polar_potential(theta, a_star, xi_bar, eta_bar)
        assert math.isclose(theta_pot, eta_bar, abs_tol=1e-12)

    def test_polar_potential_polar_axis(self) -> None:
        """At polar axis (theta = 0 or pi), if xi_bar == 0, Theta = eta_bar + a_*^2."""
        a_star = 0.8
        eta_bar = 20.0
        xi_bar = 0.0
        theta_pot_0 = calculate_kerr_polar_potential(0.0, a_star, xi_bar, eta_bar)
        theta_pot_pi = calculate_kerr_polar_potential(math.pi, a_star, xi_bar, eta_bar)
        expected = eta_bar + a_star**2
        assert math.isclose(theta_pot_0, expected, abs_tol=1e-12)
        assert math.isclose(theta_pot_pi, expected, abs_tol=1e-12)

    def test_polar_potential_polar_axis_nonzero_xi_infinite(self) -> None:
        """If xi_bar != 0, polar potential diverges to -inf at theta = 0 or pi (centrifugal barrier)."""
        theta_pot_0 = calculate_kerr_polar_potential(0.0, 0.5, 1.0, 10.0)
        theta_pot_pi = calculate_kerr_polar_potential(math.pi, 0.5, 1.0, 10.0)
        assert theta_pot_0 == -math.inf
        assert theta_pot_pi == -math.inf

    def test_potential_input_validation(self) -> None:
        """Radial and polar potentials must validate domain and type constraints."""
        # Non-positive or non-finite x
        with pytest.raises(ValueError, match="Dimensionless radius x must be finite and strictly positive"):
            calculate_kerr_radial_potential(-1.0, 0.5, 0.0, 10.0)
        with pytest.raises(ValueError, match="Dimensionless radius x must be finite and strictly positive"):
            calculate_kerr_radial_potential(0.0, 0.5, 0.0, 10.0)
        with pytest.raises(ValueError, match="Dimensionless radius x must be finite and strictly positive"):
            calculate_kerr_radial_potential(float("nan"), 0.5, 0.0, 10.0)

        # Invalid spin
        with pytest.raises(ValueError, match="Super-extremal Kerr spin"):
            calculate_kerr_radial_potential(3.0, 1.2, 0.0, 10.0)

        # Out-of-bounds theta
        with pytest.raises(ValueError, match="Invalid theta"):
            calculate_kerr_polar_potential(-0.1, 0.5, 0.0, 10.0)
        with pytest.raises(ValueError, match="Invalid theta"):
            calculate_kerr_polar_potential(3.2, 0.5, 0.0, 10.0)


# ==============================================================================
# 2. SPHERICAL PHOTON ORBIT TESTS
# ==============================================================================

class TestKerrSphericalPhotonOrbits:
    """Test spherical photon orbit ranges, impact parameters, and analytical conditions."""

    def test_spherical_orbit_range_schwarzschild(self) -> None:
        """For a_* = 0, prograde and retrograde photon spheres coincide at x = 3.0."""
        r_pro, r_retro = calculate_kerr_spherical_photon_orbit_range(0.0)
        assert math.isclose(r_pro, 3.0, abs_tol=1e-12)
        assert math.isclose(r_retro, 3.0, abs_tol=1e-12)

    def test_spherical_orbit_range_extremal_kerr(self) -> None:
        """For a_* = 1.0, x_pro = 1.0 and x_retro = 4.0."""
        r_pro, r_retro = calculate_kerr_spherical_photon_orbit_range(1.0)
        assert math.isclose(r_pro, 1.0, abs_tol=1e-12)
        assert math.isclose(r_retro, 4.0, abs_tol=1e-12)

    def test_spherical_orbit_range_matches_day10_kerr_module(self) -> None:
        """Verify consistency with Day 10 calculate_kerr_photon_orbit_radius."""
        mass = 10.0 * SOLAR_MASS
        for spin in [0.0, 0.3, 0.7, 0.998, 1.0]:
            r_pro, r_retro = calculate_kerr_spherical_photon_orbit_range(spin)
            r_pro_day10 = calculate_kerr_photon_orbit_radius(mass, spin, OrbitOrientation.PROGRADE)
            r_retro_day10 = calculate_kerr_photon_orbit_radius(mass, spin, OrbitOrientation.RETROGRADE)
            r_g = calculate_kerr_gravitational_radius(mass)

            assert math.isclose(r_pro * r_g, r_pro_day10, rel_tol=1e-12)
            assert math.isclose(r_retro * r_g, r_retro_day10, rel_tol=1e-12)

    def test_spherical_orbit_parameters_equatorial_endpoints(self) -> None:
        """At equatorial prograde and retrograde radii, Carter constant eta_bar must vanish."""
        for spin in [0.2, 0.6, 0.9, 0.99]:
            r_pro, r_retro = calculate_kerr_spherical_photon_orbit_range(spin)

            # Prograde endpoint
            xi_pro, eta_pro = calculate_spherical_photon_orbit_parameters(r_pro, spin)
            assert math.isclose(eta_pro, 0.0, abs_tol=1e-8)
            assert xi_pro > 0.0  # Corotating photon has positive angular momentum

            # Retrograde endpoint
            xi_retro, eta_retro = calculate_spherical_photon_orbit_parameters(r_retro, spin)
            assert math.isclose(eta_retro, 0.0, abs_tol=1e-8)
            assert xi_retro < 0.0  # Counter-rotating photon has negative angular momentum

    def test_spherical_orbit_parameters_intermediate_eta_positive(self) -> None:
        """For non-equatorial spherical orbits (r_pro < r < r_retro), eta_bar must be strictly positive."""
        spin = 0.9
        r_pro, r_retro = calculate_kerr_spherical_photon_orbit_range(spin)
        radii = [r_pro + (r_retro - r_pro) * fraction for fraction in [0.1, 0.3, 0.5, 0.7, 0.9]]

        for r_val in radii:
            xi_bar, eta_bar = calculate_spherical_photon_orbit_parameters(r_val, spin)
            assert eta_bar > 0.0

    def test_spherical_orbit_conditions_residual_zero(self) -> None:
        """Analytical (xi_bar, eta_bar) must satisfy R(x) = 0 and dR/dx = 0 to machine precision."""
        spins = [0.1, 0.5, 0.85, 0.95, 0.999]
        for spin in spins:
            r_pro, r_retro = calculate_kerr_spherical_photon_orbit_range(spin)
            sample_radii = [r_pro + (r_retro - r_pro) * f for f in [0.05, 0.25, 0.5, 0.75, 0.95]]
            for r_val in sample_radii:
                is_valid, res_r, res_dr = validate_spherical_photon_orbit_conditions(r_val, spin)
                assert is_valid
                assert abs(res_r) < 1e-10, f"R(x) residual {res_r} too large at x={r_val}, a={spin}"
                assert abs(res_dr) < 1e-10, f"dR/dx residual {res_dr} too large at x={r_val}, a={spin}"

    def test_spherical_orbit_instability(self) -> None:
        """All physical exterior spherical photon orbits must have d2R/dx2 > 0 (radial instability)."""
        spins = [0.2, 0.7, 0.95, 0.999]
        for spin in spins:
            r_pro, r_retro = calculate_kerr_spherical_photon_orbit_range(spin)
            for f in [0.05, 0.5, 0.95]:
                r_val = r_pro + (r_retro - r_pro) * f
                xi_bar, eta_bar = calculate_spherical_photon_orbit_parameters(r_val, spin)
                d2r = calculate_kerr_radial_potential_second_derivative(r_val, spin, xi_bar, eta_bar)
                assert d2r > 0.0, f"Orbit at x={r_val}, a={spin} was expected to be unstable (d2R/dx2 > 0), got {d2r}"

    def test_spherical_photon_orbit_dataclass(self) -> None:
        """Test complete calculate_kerr_spherical_photon_orbit dataclass construction."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.8
        r_rg = 2.5
        orbit = calculate_kerr_spherical_photon_orbit(mass, spin, r_rg)

        r_g = calculate_kerr_gravitational_radius(mass)
        assert math.isclose(orbit.mass_kg, mass)
        assert math.isclose(orbit.a_star, spin)
        assert math.isclose(orbit.radius_rg, r_rg)
        assert math.isclose(orbit.radius_m, r_rg * r_g)
        assert math.isclose(orbit.xi_m, orbit.xi_bar * r_g)
        assert math.isclose(orbit.eta_m2, orbit.eta_bar * (r_g**2))
        assert orbit.radial_potential_residual < 1e-10
        assert orbit.radial_derivative_residual < 1e-10
        assert not orbit.is_equatorial
        assert not orbit.is_stable  # Unstable spherical orbit

        # Frozen dataclass check
        with pytest.raises(Exception):
            orbit.mass_kg = 5.0  # type: ignore


# ==============================================================================
# 3. CELESTIAL SHADOW COORDINATES TESTS
# ==============================================================================

class TestKerrShadowCoordinates:
    """Test the celestial coordinate projection (alpha, beta) for distant observers."""

    def test_equatorial_observer_coordinates(self) -> None:
        """For theta_o = pi/2: alpha = -xi_bar * r_g, beta = sqrt(eta_bar) * r_g."""
        xi_bar = 2.0
        eta_bar = 9.0
        theta_o = math.pi / 2.0
        a_star = 0.5

        alpha_rg, beta_rg = calculate_kerr_shadow_coordinates(
            xi_bar=xi_bar, eta_bar=eta_bar, a_star=a_star, theta_o_rad=theta_o
        )

        assert math.isclose(alpha_rg, -2.0, abs_tol=1e-12)
        assert math.isclose(beta_rg, 3.0, abs_tol=1e-12)

    def test_negative_polar_potential_raises(self) -> None:
        """If Theta(theta_o) < 0, shadow coordinates cannot be real (orbit inaccessible to observer)."""
        # High xi_bar and low eta_bar at inclined angle creates negative Theta
        with pytest.raises(ValueError, match="is negative"):
            calculate_kerr_shadow_coordinates(xi_bar=10.0, eta_bar=0.0, a_star=0.9, theta_o_rad=math.radians(30.0))


# ==============================================================================
# 4. BLACK HOLE SHADOW BOUNDARY BENCHMARKS
# ==============================================================================

class TestKerrShadowBoundary:
    """Comprehensive benchmarks and invariants for the complete Kerr shadow boundary."""

    def test_schwarzschild_shadow_is_exact_circle_all_angles(self) -> None:
        """Schwarzschild shadow (a_* = 0) must be a circle of radius sqrt(27) * r_g for any inclination."""
        mass = 10.0 * SOLAR_MASS
        r_g = calculate_kerr_gravitational_radius(mass)
        expected_radius_rg = math.sqrt(27.0)
        expected_radius_m = expected_radius_rg * r_g

        for incl_deg in [10.0, 45.0, 90.0, 135.0, 170.0]:
            boundary = calculate_kerr_shadow_boundary(
                mass_kg=mass, a_star=0.0, observer_inclination_rad=math.radians(incl_deg), num_points=120
            )

            assert boundary.is_circular
            assert math.isclose(boundary.width_rg, 2.0 * expected_radius_rg, rel_tol=1e-4)
            assert math.isclose(boundary.height_rg, 2.0 * expected_radius_rg, rel_tol=1e-4)
            assert math.isclose(boundary.alpha_min_rg, -expected_radius_rg, rel_tol=1e-4)
            assert math.isclose(boundary.alpha_max_rg, expected_radius_rg, rel_tol=1e-4)

            # Check every sampled point is at radius sqrt(27) * r_g from center
            for pt in boundary.points:
                rad_m = math.hypot(pt.alpha_m, pt.beta_m)
                assert math.isclose(rad_m, expected_radius_m, rel_tol=1e-4)

    def test_polar_observer_shadow_is_exact_circle(self) -> None:
        """For an on-axis polar observer (theta_o = 0 or pi), the shadow is an exact circle."""
        mass = 10.0 * SOLAR_MASS

        for spin in [0.0, 0.5, 0.9, 0.998, 1.0]:
            expected_radius_rg = calculate_kerr_polar_shadow_radius(spin)

            boundary = calculate_kerr_shadow_boundary(
                mass_kg=mass, a_star=spin, observer_inclination_rad=0.0, num_points=120
            )

            assert boundary.is_circular
            assert math.isclose(boundary.width_rg, 2.0 * expected_radius_rg, rel_tol=1e-4)
            assert math.isclose(boundary.height_rg, 2.0 * expected_radius_rg, rel_tol=1e-4)

            # Every sampled point lies on the circle
            for pt in boundary.points:
                rad_rg = math.hypot(pt.alpha_rg, pt.beta_rg)
                assert math.isclose(rad_rg, expected_radius_rg, rel_tol=1e-4)

    def test_polar_shadow_radius_extremal_analytical_value(self) -> None:
        """For a_* = 1.0, polar radius is exact 2*(1 + sqrt(2)) approx 4.828427 r_g."""
        r_polar_rg = calculate_kerr_polar_shadow_radius(1.0)
        expected_r_polar = 2.0 * (1.0 + math.sqrt(2.0))
        assert math.isclose(r_polar_rg, expected_r_polar, rel_tol=1e-12)

    def test_equatorial_shadow_asymmetry_and_d_shape(self) -> None:
        """At theta_o = 90 deg, frame dragging shifts the shadow center and flattens the prograde edge."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.998  # Thorne limit
        boundary = calculate_kerr_shadow_boundary(
            mass_kg=mass, a_star=spin, observer_inclination_rad=math.radians(90.0), num_points=240
        )

        assert not boundary.is_circular
        # Prograde (positive spin): corotating photons (alpha < 0) are pulled inward,
        # counter-rotating photons (alpha > 0) are pushed outward.
        # Thus |alpha_min| < alpha_max.
        assert boundary.alpha_min_rg < 0.0
        assert boundary.alpha_max_rg > 0.0
        assert abs(boundary.alpha_min_rg) < boundary.alpha_max_rg
        center_shift = 0.5 * (boundary.alpha_min_rg + boundary.alpha_max_rg)
        assert center_shift > 0.0  # Center is shifted retrograde

        # Up-down symmetry across beta = 0: beta_min = -beta_max
        assert math.isclose(boundary.beta_min_rg, -boundary.beta_max_rg, abs_tol=1e-12)

    def test_spin_reversal_horizontal_reflection(self) -> None:
        """Reversing the spin sign (a_* -> -a_*) reflects the shadow horizontally: alpha -> -alpha."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.8
        incl = math.radians(60.0)

        b_pos = calculate_kerr_shadow_boundary(mass_kg=mass, a_star=spin, observer_inclination_rad=incl, num_points=100)
        b_neg = calculate_kerr_shadow_boundary(mass_kg=mass, a_star=-spin, observer_inclination_rad=incl, num_points=100)

        # Extrema should be exact opposites
        assert math.isclose(b_pos.alpha_min_rg, -b_neg.alpha_max_rg, rel_tol=1e-4)
        assert math.isclose(b_pos.alpha_max_rg, -b_neg.alpha_min_rg, rel_tol=1e-4)
        assert math.isclose(b_pos.width_rg, b_neg.width_rg, rel_tol=1e-4)
        assert math.isclose(b_pos.height_rg, b_neg.height_rg, rel_tol=1e-4)

    def test_shadow_boundary_closed_loop_continuity(self) -> None:
        """Verify that adjacent points around the cyclic perimeter have continuous step sizes."""
        boundary = calculate_kerr_shadow_boundary(
            mass_kg=10.0 * SOLAR_MASS, a_star=0.7, observer_inclination_rad=math.radians(45.0), num_points=120
        )
        pts = boundary.points
        n = len(pts)
        for i in range(n):
            p1 = pts[i]
            p2 = pts[(i + 1) % n]  # Connect back around the loop
            step = math.hypot(p2.alpha_rg - p1.alpha_rg, p2.beta_rg - p1.beta_rg)
            assert step < 1.5, f"Discontinuity at vertex {i}: step = {step} r_g"

    def test_shadow_boundary_frozen_dataclass(self) -> None:
        """Verify immutability of KerrShadowBoundary and KerrShadowPoint."""
        boundary = calculate_kerr_shadow_boundary(
            mass_kg=10.0 * SOLAR_MASS, a_star=0.5, observer_inclination_rad=math.radians(90.0), num_points=40
        )
        with pytest.raises(Exception):
            boundary.width_rg = 10.0  # type: ignore

        point = boundary.points[0]
        with pytest.raises(Exception):
            point.alpha_rg = 1.0  # type: ignore


# ==============================================================================
# 5. BENCHMARK TABLE VERIFICATION FOR 10 SOLAR MASSES
# ==============================================================================

class TestKerrShadowBenchmarks10SolarMasses:
    """Rigorous physical benchmark tests for M = 10 M_sun across spins and inclinations."""

    @pytest.mark.parametrize("spin", [0.0, 0.5, 0.9, 0.998, 1.0])
    @pytest.mark.parametrize("incl_deg", [30.0, 60.0, 90.0])
    def test_shadow_properties_well_behaved(self, spin: float, incl_deg: float) -> None:
        """All shadow boundaries must produce non-zero finite bounds with positive dimensions."""
        mass = 10.0 * SOLAR_MASS
        boundary = calculate_kerr_shadow_boundary(
            mass_kg=mass, a_star=spin, observer_inclination_rad=math.radians(incl_deg), num_points=80
        )

        assert boundary.num_points >= 70
        assert boundary.width_rg > 0.0
        assert boundary.height_rg > 0.0
        assert math.isfinite(boundary.width_rg)
        assert math.isfinite(boundary.height_rg)
        assert boundary.alpha_min_rg < boundary.alpha_max_rg
        assert boundary.beta_min_rg < boundary.beta_max_rg

        # Shadow diameter is always between 8 r_g and 11.5 r_g for all Kerr black holes
        assert 8.0 < boundary.width_rg < 11.5
        assert 8.0 < boundary.height_rg < 11.5


# ==============================================================================
# 6. SI NORMALIZATION, IMPACT PARAMETER CONVERSIONS & CONSTANTS OF MOTION
# ==============================================================================

class TestKerrSINormalizationAndImpactParameters:
    """Rigorous audit of physical SI units (J, J*s, J^2*s^2) vs length impact parameters (m, m^2)."""

    def test_si_impact_parameter_dimensions_and_conversion(self) -> None:
        """Verify that xi_m = c * L_z / E [m] and eta_m2 = c^2 * Q / E^2 [m^2]."""
        mass = 10.0 * SOLAR_MASS
        r_g = calculate_kerr_gravitational_radius(mass)

        # 1 keV photon: E = 1.602176634e-16 J
        energy_j = 1.602176634e-16
        # Chosen angular momentum such that xi_m = 2.0 * r_g
        # L_z = E * xi_m / c = E * (2 * r_g) / c
        target_xi_m = 2.0 * r_g
        lz_js = (energy_j * target_xi_m) / SPEED_OF_LIGHT

        # Chosen Carter constant such that eta_m2 = 16.0 * (r_g^2)
        # Q = E^2 * eta_m2 / c^2
        target_eta_m2 = 16.0 * (r_g**2)
        q_j2s2 = ((energy_j**2) * target_eta_m2) / (SPEED_OF_LIGHT**2)

        consts = calculate_kerr_photon_constants(
            energy_j=energy_j,
            axial_angular_momentum_j_s=lz_js,
            carter_constant_j2_s2=q_j2s2,
            mass_kg=mass,
        )

        # Check physical impact parameters in meters and square meters
        assert math.isclose(consts.xi_m, target_xi_m, rel_tol=1e-12)
        assert math.isclose(consts.eta_m2, target_eta_m2, rel_tol=1e-12)

        # Check dimensionless impact parameters
        assert math.isclose(consts.xi_bar, 2.0, rel_tol=1e-12)
        assert math.isclose(consts.eta_bar, 16.0, rel_tol=1e-12)

        # Verify units consistency: xi_m / r_g == xi_bar
        assert math.isclose(consts.xi_m / r_g, consts.xi_bar, rel_tol=1e-12)
        assert math.isclose(consts.eta_m2 / (r_g**2), consts.eta_bar, rel_tol=1e-12)

    def test_photon_energy_scale_invariance(self) -> None:
        """Multiplying photon energy by factor k and scaling L_z by k and Q by k^2 preserves xi and eta."""
        mass = 5.0 * SOLAR_MASS
        e1 = 1.0e-15  # J
        lz1 = 2.5e-20  # J * s
        q1 = 4.0e-40   # J^2 * s^2

        c1 = calculate_kerr_photon_constants(e1, lz1, q1, mass)

        # Scale by k = 7.3
        k = 7.3
        c2 = calculate_kerr_photon_constants(e1 * k, lz1 * k, q1 * (k**2), mass)

        assert math.isclose(c1.xi_m, c2.xi_m, rel_tol=1e-12)
        assert math.isclose(c1.eta_m2, c2.eta_m2, rel_tol=1e-12)
        assert math.isclose(c1.xi_bar, c2.xi_bar, rel_tol=1e-12)
        assert math.isclose(c1.eta_bar, c2.eta_bar, rel_tol=1e-12)

    def test_spherical_orbit_to_photon_constants_bidirectional(self) -> None:
        """Verify bidirectional mapping between KerrSphericalPhotonOrbit and KerrPhotonConstants."""
        mass = 10.0 * SOLAR_MASS
        spin = 0.85
        r_rg = 2.7
        orbit = calculate_kerr_spherical_photon_orbit(mass, spin, r_rg)

        # Convert to physical photon constants for reference 1.0 Joule photon
        consts = calculate_kerr_photon_constants_from_orbit(orbit, energy_j=1.0)

        assert math.isclose(consts.xi_m, orbit.xi_m, rel_tol=1e-12)
        assert math.isclose(consts.eta_m2, orbit.eta_m2, rel_tol=1e-12)
        assert math.isclose(consts.xi_bar, orbit.xi_bar, rel_tol=1e-12)
        assert math.isclose(consts.eta_bar, orbit.eta_bar, rel_tol=1e-12)

        # Convert back using calculate_kerr_photon_constants
        reconstructed = calculate_kerr_photon_constants(
            energy_j=consts.energy,
            axial_angular_momentum_j_s=consts.axial_angular_momentum_j_s,
            carter_constant_j2_s2=consts.carter_constant_j2_s2,
            mass_kg=mass,
        )

        assert math.isclose(reconstructed.xi_m, orbit.xi_m, rel_tol=1e-12)
        assert math.isclose(reconstructed.eta_m2, orbit.eta_m2, rel_tol=1e-12)
        assert math.isclose(reconstructed.xi_bar, orbit.xi_bar, rel_tol=1e-12)
        assert math.isclose(reconstructed.eta_bar, orbit.eta_bar, rel_tol=1e-12)

    def test_photon_constants_input_validation(self) -> None:
        """calculate_kerr_photon_constants must reject non-positive energies, negative mass, and non-finites."""
        mass = 10.0 * SOLAR_MASS

        # Zero and negative energy
        with pytest.raises(ValueError, match="strictly positive"):
            calculate_kerr_photon_constants(0.0, 1.0, 1.0, mass)
        with pytest.raises(ValueError, match="strictly positive"):
            calculate_kerr_photon_constants(-5.0, 1.0, 1.0, mass)

        # Non-finite energy
        with pytest.raises(ValueError, match="finite"):
            calculate_kerr_photon_constants(float("nan"), 1.0, 1.0, mass)
        with pytest.raises(ValueError, match="finite"):
            calculate_kerr_photon_constants(float("inf"), 1.0, 1.0, mass)

        # Non-finite angular momentum and Carter constant
        with pytest.raises(ValueError, match="Axial angular momentum"):
            calculate_kerr_photon_constants(1.0, float("nan"), 1.0, mass)
        with pytest.raises(ValueError, match="Carter constant"):
            calculate_kerr_photon_constants(1.0, 1.0, float("inf"), mass)

        # Invalid mass
        with pytest.raises(ValueError, match="Invalid mass"):
            calculate_kerr_photon_constants(1.0, 1.0, 1.0, -10.0)

        # Type errors
        with pytest.raises(TypeError):
            calculate_kerr_photon_constants("1.0", 1.0, 1.0, mass)  # type: ignore

    def test_exact_polar_shadow_radii_benchmark_values(self) -> None:
        """Verify exact independent polar shadow radii values against analytical roots."""
        # a_* = 0.5: x_0 solves x^3 - 3*x^2 + 0.25*x + 0.25 = 0 -> x_0 approx 2.883218
        # eta_0 approx 25.969840 -> R_polar = sqrt(eta_0 + 0.25) approx 5.120531
        r_pol_05 = calculate_kerr_polar_shadow_radius(0.5)
        assert math.isclose(r_pol_05, 5.1205311916, rel_tol=1e-8)

        # a_* = 0.9: x_0 solves x^3 - 3*x^2 + 0.81*x + 0.81 = 0 -> x_0 approx 2.559997
        # eta_0 approx 23.357679 -> R_polar = sqrt(eta_0 + 0.81) approx 4.916063
        r_pol_09 = calculate_kerr_polar_shadow_radius(0.9)
        assert math.isclose(r_pol_09, 4.9160633802, rel_tol=1e-8)

        # a_* = 1.0: exact 2 * (1 + sqrt(2)) approx 4.8284271247
        r_pol_10 = calculate_kerr_polar_shadow_radius(1.0)
        assert math.isclose(r_pol_10, 2.0 * (1.0 + math.sqrt(2.0)), rel_tol=1e-12)


"""Coupled Polarization Transport Along Refracted Schwarzschild Magnetoionic Rays.

Phase 1, Week 4, Day 21: First-Principles Coupled Stokes (I, Q, U, V) Radiative
Transfer and Fermi-Walker Transverse Basis Transport on Day 20 Refracted Rays.

Scientific Foundation:
----------------------
1. Carrier Ray & Curved-Space Fermi-Walker Transverse Basis Transport:
   Along a static Schwarzschild magnetoionic characteristic ray q(lambda) = (x, theta, phi)
   with conjugate momenta (p_x, p_theta, p_phi) solving Day 20's Hamiltonian
       H_s = 1/2 * [ |p_loc|^2 - n_s^2(X, Y, mu) / f(x) ] = 0,
   the normalized local wavevector direction is kappa_hat = p_loc / |p_loc|, while the
   group ray velocity u_ray = dx_loc / (r_g dlambda) includes anisotropic magnetic walkoff
   (alpha_walkoff != 0 in general). Importantly, since d(mu)/d(p_loc) is perpendicular to
   kappa_hat, the projection satisfies u_ray . kappa_hat = |p_loc| = n_s / sqrt(f) identically.
   The differential eikonal phase path along kappa_hat is therefore:
       ds_kappa = r_g * (u_ray . kappa_hat) * dlambda = r_g * (n_s / sqrt(f)) * dlambda = cos(alpha) * ds_ray.

   In the static Schwarzschild spatial 3-metric gamma_ij with spin-connection vector
       Omega_sp = (cos(theta) * phi', -sqrt(f) * sin(theta) * phi', sqrt(f) * theta'),
   an orthonormal polarization frame (e_1, e_2) perpendicular to kappa_hat undergoes
   curved-space Fermi-Walker (Rytov-Vladimirskii) parallel transport:
       de_a / dlambda = -Omega_sp x e_a - (e_a . D_gamma kappa_hat / dlambda) * kappa_hat,
   preserving e_a . kappa_hat = 0, e_a . e_b = delta_ab, and vanishing instantaneous
   twist (e_1 . D_gamma e_2 / dlambda = 0). This cleanly separates curved-ray geometric
   basis holonomy from physical magnetized-plasma Faraday mode coupling.

2. Exact Cold-Plasma Appleton-Hartree Coupled Stokes Transfer Vector:
   In the local orthonormal frame with kappa_hat along +3 and B_perp along +1
   (angle psi_B = atan2(B . e_2, B . e_1) relative to Fermi-Walker axis e_1), the
   exact 2x2 cold electron Hermitian transverse dielectric tensor eps_perp gives
   characteristic phase beat wavenumber (for O and X modes both propagating, X < 1):
       Delta k = (2 * pi * nu_loc / c) * (n_O - n_X)   [rad / m]
   and exact O-mode unit Stokes vector (IAU convention V = +2 Im(E_1 E_2*)):
       q_O^(B) = (0.5 * Y * sin^2 theta_B) / D_eig,
       u_O^(B) = 0,
       v_O^(B) = ((1 - X) * cos theta_B) / D_eig,
       D_eig   = sqrt((0.5 * Y * sin^2 theta_B)^2 + ((1 - X) * cos theta_B)^2).
   In the transported Fermi-Walker transverse frame (e_1, e_2), the lossless coupled
   Stokes ODE is dS_vec / ds_kappa = Omega_fw x S_vec, with:
       rho_V    = Delta k * v_O^(B),
       rho_Q_fw = Delta k * q_O^(B) * cos(2 * psi_B),
       rho_U_fw = Delta k * q_O^(B) * sin(2 * psi_B).
   As X, Y -> 0, (rho_V, rho_Q^(B)) smoothly recover Day 18's analytical weak-dispersion
   cold-plasma Faraday rotation and conversion rates. Exact SO(3) Rodrigues stepping over
   fine eikonal phase substeps preserves Q^2 + U^2 + V^2 <= I^2 to machine precision.

3. Scope & Physical Limitations:
   - Static Schwarzschild spacetime (a_* = 0); Day 17 vacuum Kerr parallel transport is
     unaffected.
   - Common-carrier eikonal WKB coupled-mode transfer along the chosen Day 20 branch
     trajectory (O or X): physical when ray separation between O and X packets across
     the plasma region is small compared to beam/scale width, and both branches remain
     propagating (X < 1, above both cutoffs and off resonances).
   - No collisional absorption, synchrotron self-absorption/emissivity, or non-WKB Budden
     tunneling across critical cutoffs/resonances is modeled.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Any, Final, Sequence

import numpy as np
from scipy.integrate import solve_ivp

from backend.physics_engine.constants import (
    ELEMENTARY_CHARGE,
    SPEED_OF_LIGHT,
)
from backend.physics_engine.kerr import calculate_kerr_gravitational_radius
from backend.physics_engine.magnetized_plasma import (
    BOLTZMANN_CONSTANT,
    ELECTRON_MASS_KG,
    GAUSS_TO_TESLA,
    PlasmaApproximation,
    compute_faraday_coefficients_si,
    compute_full_stokes_metrics,
    rodrigues_stokes_mueller_matrix,
)
from backend.physics_engine.magnetoionic_ray_tracing import (
    COLD_PLASMA_THETA_E_LIMIT,
    DEFAULT_MAGNETOIONIC_ATOL,
    DEFAULT_MAGNETOIONIC_HORIZON_BUFFER,
    DEFAULT_MAGNETOIONIC_RTOL,
    MagnetoionicRayMode,
    MagnetoionicTerminationReason,
    SchwarzschildMagneticFieldModel,
    _evaluate_hamiltonian_and_rhs,
    _evaluate_magnetic_field_6d,
    _solve_initial_radial_momentum,
    evaluate_magnetoionic_mode_and_derivs,
)
from backend.physics_engine.photon_trajectory import LightTrajectoryType
from backend.physics_engine.plasma_dispersion import (
    ColdPlasmaDensityProfile,
    calculate_plasma_angular_frequency,
    evaluate_density_and_derivative_rg,
)
from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius
from backend.physics_engine.units import validate_finite_positive, validate_mass, validate_stationary_radius

DEFAULT_MAX_PHASE_SUBSTEP_RAD: Final[float] = 0.05
MAX_SUBSTEPS_PER_INTERVAL: Final[int] = 512
DEFAULT_SWEEP_MAX_POINTS: Final[int] = 48


class CoupledTransferModel(str, Enum):
    """Coupled Stokes radiative-transfer coefficient prescription along the ray."""

    COLD_EXACT_AH = "cold_exact_ah"
    COLD_WEAK_DISPERSION = "cold_weak_dispersion"
    THERMAL_HIGH_FREQ_APPROX = "thermal_high_freq_approx"


@dataclass(frozen=True)
class StokesInputState:
    """Initial normalized or calibrated Stokes state (I, Q, U, V) in the launch basis (e_1, e_2)."""

    stokes_i: float = 1.0
    stokes_q: float = 1.0
    stokes_u: float = 0.0
    stokes_v: float = 0.0

    def __post_init__(self) -> None:
        si = float(self.stokes_i)
        sq = float(self.stokes_q)
        su = float(self.stokes_u)
        sv = float(self.stokes_v)
        for name, val in (("stokes_i", si), ("stokes_q", sq), ("stokes_u", su), ("stokes_v", sv)):
            if not math.isfinite(val):
                raise ValueError(f"{name} must be finite, got {val}.")
        if si <= 0.0:
            raise ValueError(f"stokes_i must be > 0, got {si}.")
        pol_mag = math.sqrt((sq * sq) + (su * su) + (sv * sv))
        if pol_mag > si * (1.0 + 1e-12):
            raise ValueError(
                f"Unphysical initial Stokes vector: sqrt(Q^2+U^2+V^2)={pol_mag:.6g} > I={si:.6g}."
            )

    @classmethod
    def from_fractions(
        cls,
        stokes_i: float = 1.0,
        linear_pol_fraction: float = 1.0,
        evpa_deg: float = 0.0,
        circular_pol_fraction: float = 0.0,
    ) -> StokesInputState:
        """Construct a physically valid Stokes state from I, P_L, EVPA (deg), and P_V."""
        si = validate_finite_positive(stokes_i, "stokes_i", "intensity")
        pl = float(linear_pol_fraction)
        pv = float(circular_pol_fraction)
        chi = math.radians(float(evpa_deg))
        if not (math.isfinite(pl) and 0.0 <= pl <= 1.0):
            raise ValueError(f"linear_pol_fraction must be in [0, 1], got {pl}.")
        if not (math.isfinite(pv) and -1.0 <= pv <= 1.0):
            raise ValueError(f"circular_pol_fraction must be in [-1, 1], got {pv}.")
        total_sq = (pl * pl) + (pv * pv)
        if total_sq > 1.0 + 1e-12:
            raise ValueError(
                f"Total polarization fraction sqrt(P_L^2 + P_V^2)={math.sqrt(total_sq):.6g} exceeds 1."
            )
        return cls(
            stokes_i=si,
            stokes_q=si * pl * math.cos(2.0 * chi),
            stokes_u=si * pl * math.sin(2.0 * chi),
            stokes_v=si * pv,
        )


@dataclass(frozen=True)
class LocalCoupledTransferDiagnostics:
    """Local magnetoionic eigenmode & coupled Stokes transfer diagnostics at radius r."""

    radius_m: float
    radius_rg: float
    local_freq_hz: float
    local_plasma_freq_hz: float
    local_cyclotron_freq_hz: float
    local_b_gauss: float
    x_ratio: float
    y_ratio: float
    theta_b_deg: float
    mu_cos_theta_b: float
    o_mode_n: float | None
    x_mode_n: float | None
    o_mode_propagating: bool
    x_mode_propagating: bool
    both_modes_propagating: bool
    delta_k_rad_per_m: float
    rho_v_rad_per_m: float
    rho_q_bframe_rad_per_m: float
    rho_v_weak_rad_per_m: float
    rho_q_weak_rad_per_m: float
    eigenmode_o_stokes_q_v: tuple[float, float]
    eigenmode_x_stokes_q_v: tuple[float, float]
    ellipticity_angle_rad: float
    conversion_to_rotation_ratio: float
    cold_plasma_valid: bool | None
    electron_theta_e: float | None
    transfer_model: CoupledTransferModel
    regime_note: str


@dataclass(frozen=True)
class CoupledPolarizationSample:
    """Sampled geometric and polarized-transfer state along a curved magnetoionic ray."""

    lambda_param: float
    x_rg: float
    y_rg: float
    z_rg: float
    radius_rg: float
    theta_rad: float
    phi_rad: float
    ray_arc_length_m: float
    eikonal_path_m: float
    local_freq_hz: float
    local_b_gauss: float
    theta_b_deg: float
    psi_b_rad: float
    walkoff_angle_rad: float
    both_modes_propagating: bool
    stokes_i: float
    stokes_q: float
    stokes_u: float
    stokes_v: float
    linear_pol_fraction: float
    circular_pol_fraction: float
    total_pol_fraction: float
    evpa_rad: float | None
    evpa_deg: float | None
    rho_v_rad_per_m: float
    rho_q_fw_rad_per_m: float
    rho_u_fw_rad_per_m: float
    delta_k_rad_per_m: float
    o_mode_weight: float
    adiabatic_parameter: float | None
    e1_loc: tuple[float, float, float]
    e2_loc: tuple[float, float, float]
    k_hat_loc: tuple[float, float, float]
    b_hat_loc: tuple[float, float, float]


@dataclass(frozen=True)
class CoupledPolarizationRayResult:
    """Complete result of coupled (I, Q, U, V) transport along a Schwarzschild magnetoionic ray."""

    carrier_mode: MagnetoionicRayMode
    transfer_model: CoupledTransferModel
    trajectory_type: LightTrajectoryType | None
    termination_reason: MagnetoionicTerminationReason
    integration_success: bool
    mass_kg: float
    schwarzschild_radius_m: float
    gravitational_radius_m: float
    impact_parameter_m: float
    impact_parameter_rg: float
    starting_radius_m: float
    starting_radius_rg: float
    asymptotic_freq_hz: float
    inward: bool
    initial_stokes: StokesInputState
    final_stokes: tuple[float, float, float, float]
    initial_evpa_deg: float | None
    final_evpa_deg: float | None
    evpa_change_deg: float | None
    final_linear_pol_fraction: float
    final_circular_pol_fraction: float
    final_total_pol_fraction: float
    total_ray_arc_length_m: float
    total_eikonal_path_m: float
    integrated_faraday_rotation_rad: float
    integrated_faraday_conversion_rad: float
    integrated_weak_faraday_rotation_rad: float
    cumulative_geometric_twist_rad: float
    stokes_norm_conservation_error: float
    max_basis_orthonormality_error: float
    max_hamiltonian_residual: float
    min_adiabatic_parameter: float | None
    single_mode_cutoff_encountered: bool
    coupled_transfer_valid: bool
    cold_plasma_valid: bool | None
    electron_theta_e: float | None
    closest_approach_rg: float | None
    total_in_plane_deflection_rad: float | None
    max_out_of_plane_rad: float
    samples: tuple[CoupledPolarizationSample, ...]
    solver_statistics: dict[str, Any]


@dataclass(frozen=True)
class CoupledPolarizationSweepPoint:
    """Single grid point of a parameter sweep over frequency, impact parameter, or B-field."""

    parameter_value: float
    carrier_mode: MagnetoionicRayMode
    termination_reason: MagnetoionicTerminationReason
    trajectory_type: LightTrajectoryType | None
    final_stokes_q: float
    final_stokes_u: float
    final_stokes_v: float
    linear_pol_fraction: float
    circular_pol_fraction: float
    evpa_change_deg: float | None
    integrated_faraday_rotation_rad: float
    integrated_faraday_conversion_rad: float
    total_eikonal_path_m: float
    min_adiabatic_parameter: float | None
    coupled_transfer_valid: bool


def _exact_ah_eigenmode_stokes(
    x_ratio: float,
    y_ratio: float,
    mu_cos_theta_b: float,
) -> tuple[float, float]:
    """Return exact cold-plasma O-mode unit Stokes (q_O, v_O) in the B_perp-aligned frame.

    Uses IAU time/Stokes convention (+e^{+ikz - iwt}, V = +2 Im(E_1 E_2*)):
        q_O = (0.5 * Y * sin^2 theta_B) / D_eig,
        v_O = ((1 - X) * cos theta_B) / D_eig,
        D_eig = hypot(0.5 * Y * sin^2 theta_B, (1 - X) * cos theta_B).

    Notice this closed-form ratio holds analytically across all X < 1 and Y >= 0
    (including both Y < 1 and Y > 1) and avoids numerical cancellation near Y -> 0 or theta_B -> 0, pi/2.
    """
    mu = max(-1.0, min(1.0, float(mu_cos_theta_b)))
    sin2 = max(0.0, 1.0 - (mu * mu))
    if y_ratio <= 0.0:
        # Unmagnetized limit: modes are degenerate (Delta k = 0); return neutral circular axis.
        return 0.0, (1.0 if mu >= 0.0 else -1.0)

    q_num = 0.5 * y_ratio * sin2
    v_num = (1.0 - x_ratio) * mu
    denom = math.hypot(q_num, v_num)
    if denom <= 1e-30:
        return 0.0, 1.0 if mu >= 0.0 else -1.0
    return float(q_num / denom), float(v_num / denom)


def _compute_local_transfer_rates(
    electron_density_m3: float,
    b_abs_gauss: float,
    mu_cos_theta_b: float,
    photon_freq_hz: float,
    electron_temperature_k: float | None,
    transfer_model: CoupledTransferModel,
) -> tuple[float, float, float, float, float, tuple[float, float], bool, bool, bool, float, float]:
    """Compute local coupled Faraday rotation rho_V and B_perp-frame rho_Q [rad/m].

    Returns:
        (rho_v, rho_q_bframe, rho_v_weak, rho_q_weak, delta_k, (q_o, v_o),
         o_prop, x_prop, both_prop, x_ratio, y_ratio)
    """
    ne_m3 = max(0.0, float(electron_density_m3))
    b_tesla = max(0.0, float(b_abs_gauss)) * GAUSS_TO_TESLA
    mu = max(-1.0, min(1.0, float(mu_cos_theta_b)))
    sin_tb = math.sqrt(max(0.0, 1.0 - (mu * mu)))

    omega_loc = 2.0 * math.pi * photon_freq_hz
    nu_p = calculate_plasma_angular_frequency(ne_m3) / (2.0 * math.pi) if ne_m3 > 0.0 else 0.0
    nu_b = ELEMENTARY_CHARGE * b_tesla / (2.0 * math.pi * ELECTRON_MASS_KG)
    x_ratio = (nu_p / photon_freq_hz) ** 2 if photon_freq_hz > 0.0 else 0.0
    y_ratio = nu_b / photon_freq_hz if photon_freq_hz > 0.0 else 0.0

    o_br = evaluate_magnetoionic_mode_and_derivs(MagnetoionicRayMode.O_MODE, x_ratio, y_ratio, mu, 1.0)
    x_br = evaluate_magnetoionic_mode_and_derivs(MagnetoionicRayMode.X_MODE, x_ratio, y_ratio, mu, 1.0)
    o_prop = bool(o_br.propagating and o_br.n_squared is not None and o_br.n_squared > 0.0)
    x_prop = bool(x_br.propagating and x_br.n_squared is not None and x_br.n_squared > 0.0)
    both_prop = o_prop and x_prop

    q_o, v_o = _exact_ah_eigenmode_stokes(x_ratio, y_ratio, mu)

    # Weak-dispersion analytical Day 18 reference (useful both for comparison and zero-cancellation tiny X, Y)
    b_par = b_tesla * mu
    b_perp = b_tesla * sin_tb
    te_eval = 1e6 if electron_temperature_k is None else float(electron_temperature_k)
    fc_weak_cold = compute_faraday_coefficients_si(
        electron_density_m3=ne_m3,
        b_parallel_tesla=b_par,
        b_perp_tesla=b_perp,
        electron_temperature_k=te_eval,
        photon_freq_hz=photon_freq_hz,
        approximation=PlasmaApproximation.COLD_PLASMA,
    )
    rho_v_weak = fc_weak_cold.rho_v_rad_per_m
    rho_q_weak = fc_weak_cold.rho_q_rad_per_m

    if ne_m3 <= 0.0 or b_tesla <= 0.0:
        return 0.0, 0.0, 0.0, 0.0, 0.0, (q_o, v_o), o_prop, x_prop, both_prop, x_ratio, y_ratio

    if both_prop:
        n_o = float(o_br.refractive_index)
        n_x = float(x_br.refractive_index)
        delta_k = (omega_loc / SPEED_OF_LIGHT) * (n_o - n_x)
        # Guard against catastrophic subtraction when X, Y are ultra-tiny (Delta n < 1e-13):
        if abs(n_o - n_x) < 1e-12 * max(1.0, abs(n_o)):
            rho_v_exact = rho_v_weak
            rho_q_exact = rho_q_weak
            delta_k = math.copysign(math.hypot(rho_v_weak, rho_q_weak), delta_k) if delta_k != 0.0 else math.hypot(rho_v_weak, rho_q_weak)
        else:
            rho_v_exact = delta_k * v_o
            rho_q_exact = delta_k * q_o
    else:
        delta_k = 0.0
        rho_v_exact = 0.0
        rho_q_exact = 0.0

    if transfer_model == CoupledTransferModel.COLD_EXACT_AH:
        return (
            rho_v_exact,
            rho_q_exact,
            rho_v_weak,
            rho_q_weak,
            delta_k,
            (q_o, v_o),
            o_prop,
            x_prop,
            both_prop,
            x_ratio,
            y_ratio,
        )
    if transfer_model == CoupledTransferModel.COLD_WEAK_DISPERSION:
        return (
            rho_v_weak,
            rho_q_weak,
            rho_v_weak,
            rho_q_weak,
            delta_k,
            (q_o, v_o),
            o_prop,
            x_prop,
            both_prop,
            x_ratio,
            y_ratio,
        )
    # CoupledTransferModel.THERMAL_HIGH_FREQ_APPROX: Day 18 Shcherbakov high-freq thermal scaling
    fc_therm = compute_faraday_coefficients_si(
        electron_density_m3=ne_m3,
        b_parallel_tesla=b_par,
        b_perp_tesla=b_perp,
        electron_temperature_k=te_eval,
        photon_freq_hz=photon_freq_hz,
        approximation=PlasmaApproximation.THERMAL_RELATIVISTIC,
    )
    return (
        fc_therm.rho_v_rad_per_m,
        fc_therm.rho_q_rad_per_m,
        rho_v_weak,
        rho_q_weak,
        delta_k,
        (q_o, v_o),
        o_prop,
        x_prop,
        both_prop,
        x_ratio,
        y_ratio,
    )


def evaluate_local_coupled_transfer(
    mass_kg: float,
    radius_m: float,
    asymptotic_freq_hz: float,
    propagation_angle_deg: float,
    plasma_profile: ColdPlasmaDensityProfile,
    magnetic_model: SchwarzschildMagneticFieldModel,
    theta_rad: float = 0.5 * math.pi,
    electron_temperature_k: float | None = None,
    transfer_model: CoupledTransferModel = CoupledTransferModel.COLD_EXACT_AH,
) -> LocalCoupledTransferDiagnostics:
    """Evaluate local coupled Appleton-Hartree eigenmodes and Stokes transfer rates at radius r."""
    m = validate_mass(mass_kg)
    rs = calculate_schwarzschild_radius(m)
    rg = calculate_kerr_gravitational_radius(m)
    r = validate_stationary_radius(radius_m, rs)
    freq_inf = validate_finite_positive(asymptotic_freq_hz, "asymptotic_freq_hz", "Hz")
    ang_deg = float(propagation_angle_deg)
    if not math.isfinite(ang_deg) or ang_deg < 0.0 or ang_deg > 180.0:
        raise ValueError(f"propagation_angle_deg must be in [0, 180], got {propagation_angle_deg}.")
    x_rg = r / rg
    f_x = 1.0 - (2.0 / x_rg)
    sqrt_f = math.sqrt(f_x)
    freq_loc = freq_inf / sqrt_f

    theta_e: float | None = None
    cold_valid: bool | None = None
    if electron_temperature_k is not None:
        te = float(electron_temperature_k)
        if not math.isfinite(te) or te < 0.0:
            raise ValueError(f"electron_temperature_k must be finite and >= 0, got {electron_temperature_k}.")
        theta_e = (BOLTZMANN_CONSTANT * te) / (ELECTRON_MASS_KG * (SPEED_OF_LIGHT ** 2))
        cold_valid = theta_e < COLD_PLASMA_THETA_E_LIMIT

    ne_m3, _ = evaluate_density_and_derivative_rg(x_rg, plasma_profile)
    b_abs_gauss, _, _, _, _, _ = _evaluate_magnetic_field_6d(x_rg, theta_rad, 0.0, magnetic_model)
    mu = math.cos(math.radians(ang_deg))

    (
        rho_v,
        rho_q_b,
        rho_v_w,
        rho_q_w,
        delta_k,
        (q_o, v_o),
        o_prop,
        x_prop,
        both_prop,
        x_ratio,
        y_ratio,
    ) = _compute_local_transfer_rates(
        electron_density_m3=ne_m3,
        b_abs_gauss=b_abs_gauss,
        mu_cos_theta_b=mu,
        photon_freq_hz=freq_loc,
        electron_temperature_k=electron_temperature_k,
        transfer_model=transfer_model,
    )

    o_br = evaluate_magnetoionic_mode_and_derivs(MagnetoionicRayMode.O_MODE, x_ratio, y_ratio, mu, 1.0)
    x_br = evaluate_magnetoionic_mode_and_derivs(MagnetoionicRayMode.X_MODE, x_ratio, y_ratio, mu, 1.0)
    ellipticity = 0.5 * math.asin(max(-1.0, min(1.0, v_o)))
    conv_ratio = (abs(rho_q_b) / abs(rho_v)) if abs(rho_v) > 1e-30 else (float("inf") if abs(rho_q_b) > 0.0 else 0.0)

    if not both_prop:
        note = "Non-coupled regime: at least one characteristic branch is below cutoff or at resonance."
    elif transfer_model == CoupledTransferModel.THERMAL_HIGH_FREQ_APPROX:
        note = "High-frequency Shcherbakov/Huang thermal plasma fitting approximation (weak dispersion)."
    elif max(x_ratio, y_ratio) >= 0.05:
        note = "Dispersive cold Appleton-Hartree coupled regime (exact phase beat exceeds weak-limit approx)."
    else:
        note = "Weakly dispersive cold Appleton-Hartree coupled regime (matches Day 18 Faraday limit)."

    return LocalCoupledTransferDiagnostics(
        radius_m=r,
        radius_rg=x_rg,
        local_freq_hz=freq_loc,
        local_plasma_freq_hz=freq_loc * math.sqrt(max(0.0, x_ratio)),
        local_cyclotron_freq_hz=freq_loc * y_ratio,
        local_b_gauss=b_abs_gauss,
        x_ratio=x_ratio,
        y_ratio=y_ratio,
        theta_b_deg=ang_deg,
        mu_cos_theta_b=mu,
        o_mode_n=o_br.refractive_index if o_prop else None,
        x_mode_n=x_br.refractive_index if x_prop else None,
        o_mode_propagating=o_prop,
        x_mode_propagating=x_prop,
        both_modes_propagating=both_prop,
        delta_k_rad_per_m=delta_k,
        rho_v_rad_per_m=rho_v,
        rho_q_bframe_rad_per_m=rho_q_b,
        rho_v_weak_rad_per_m=rho_v_w,
        rho_q_weak_rad_per_m=rho_q_w,
        eigenmode_o_stokes_q_v=(q_o, v_o),
        eigenmode_x_stokes_q_v=(-q_o, -v_o),
        ellipticity_angle_rad=ellipticity,
        conversion_to_rotation_ratio=conv_ratio,
        cold_plasma_valid=cold_valid,
        electron_theta_e=theta_e,
        transfer_model=transfer_model,
        regime_note=note,
    )


def _construct_initial_transverse_basis(k_hat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Construct right-handed initial orthonormal basis (e_1, e_2) perpendicular to k_hat.

    Convention in static Schwarzschild triad (e_r, e_theta, e_phi):
    Projects e_2 along North polar axis -e_theta = (0, -1, 0) (which remains strictly
    orthogonal to every equatorial ray through pericenter without turning-point flips)
    and sets e_1 = e_2 x k_hat so (e_1, e_2, k_hat) is right-handed. For inward radial
    launch k_hat = (-1, 0, 0), this gives e_1 = (0, 0, -1) = -e_phi (+alpha Right) and
    e_2 = (0, -1, 0) = -e_theta (+beta North).
    """
    ref_vert = np.array([0.0, -1.0, 0.0], dtype=float)
    e2 = ref_vert - float(np.dot(ref_vert, k_hat)) * k_hat
    norm2 = float(np.linalg.norm(e2))
    if norm2 < 1e-10:
        ref_alt = np.array([0.0, 0.0, 1.0], dtype=float)
        e2 = ref_alt - float(np.dot(ref_alt, k_hat)) * k_hat
        norm2 = float(np.linalg.norm(e2))
    e2 = e2 / max(1e-15, norm2)
    e1 = np.cross(e2, k_hat)
    e1 = e1 / max(1e-15, float(np.linalg.norm(e1)))
    return e1, e2


def _reorthonormalize_triad(e1: np.ndarray, e2: np.ndarray, k_hat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Re-orthogonalize (e1, e2) strictly against k_hat preserving right-handedness and zero twist."""
    u1 = e1 - float(np.dot(e1, k_hat)) * k_hat
    n1 = float(np.linalg.norm(u1))
    if n1 > 1e-14:
        u1 = u1 / n1
    u2 = e2 - float(np.dot(e2, k_hat)) * k_hat - float(np.dot(e2, u1)) * u1
    n2 = float(np.linalg.norm(u2))
    if n2 > 1e-14:
        u2 = u2 / n2
    else:
        u2 = np.cross(k_hat, u1)
        u2 = u2 / max(1e-15, float(np.linalg.norm(u2)))
    return u1, u2


def _local_state_kinematics(
    state: np.ndarray,
    asymptotic_freq_hz: float,
    carrier_mode: MagnetoionicRayMode,
    plasma_profile: ColdPlasmaDensityProfile,
    magnetic_model: SchwarzschildMagneticFieldModel,
) -> tuple[
    list[float],
    float,
    Any,
    float,
    float,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    float,
]:
    """Evaluate Hamiltonian RHS and orthonormal k_hat, b_hat, u_ray at 6D state."""
    grad, two_h, br_state, freq_loc, nu_p, nu_b, b_signed = _evaluate_hamiltonian_and_rhs(
        state, asymptotic_freq_hz, carrier_mode, plasma_profile, magnetic_model
    )
    x = float(state[0])
    th = float(state[1])
    phi = float(state[2])
    px, pth, pphi = float(state[3]), float(state[4]), float(state[5])
    fx = 1.0 - (2.0 / x)
    s_f = math.sqrt(max(1e-15, fx))
    st_th = math.sin(th)
    st_safe = (1.0 if st_th >= 0.0 else -1.0) * max(1e-10, abs(st_th))

    p_loc = np.array([s_f * px, pth / x, pphi / (x * st_safe)], dtype=float)
    p_mag = float(np.linalg.norm(p_loc))
    k_hat = p_loc / max(1e-30, p_mag)

    b_abs, _, _, _, _, b_vec_tuple = _evaluate_magnetic_field_6d(x, th, phi, magnetic_model)
    b_hat = np.asarray(b_vec_tuple, dtype=float)

    dx, dth, dph = float(grad[0]), float(grad[1]), float(grad[2])
    u_ray = np.array([dx / s_f, x * dth, x * st_safe * dph], dtype=float)

    return grad, float(two_h), br_state, float(freq_loc), float(b_abs), k_hat, b_hat, p_loc, u_ray, float(p_mag)


def _evaluate_fw_rhs_state(
    st_y: np.ndarray,
    asymptotic_freq_hz: float,
    carrier_mode: MagnetoionicRayMode,
    plasma_profile: ColdPlasmaDensityProfile,
    magnetic_model: SchwarzschildMagneticFieldModel,
) -> tuple[np.ndarray, float]:
    """Evaluate 12D ODE RHS for [x, theta, phi, px, ptheta, pphi, e1(3), e2(3)] and two_h."""
    st = st_y[:6]
    e1 = st_y[6:9]
    e2 = st_y[9:12]
    grad, two_h, *_ = _evaluate_hamiltonian_and_rhs(
        st, asymptotic_freq_hz, carrier_mode, plasma_profile, magnetic_model
    )
    dx, dth, dph = float(grad[0]), float(grad[1]), float(grad[2])
    dpx, dpth, dpph = float(grad[3]), float(grad[4]), float(grad[5])

    x = float(st[0])
    th = float(st[1])
    px, pth, pphi = float(st[3]), float(st[4]), float(st[5])
    fx = max(1e-15, 1.0 - (2.0 / x))
    s_f = math.sqrt(fx)
    st_th = math.sin(th)
    st_safe = (1.0 if st_th >= 0.0 else -1.0) * max(1e-10, abs(st_th))
    ct_th = math.cos(th)

    p_loc = np.array([s_f * px, pth / x, pphi / (x * st_safe)], dtype=float)
    p_mag = max(1e-30, float(np.linalg.norm(p_loc)))
    k_hat = p_loc / p_mag

    # Exact Schwarzschild spatial spin connection Omega_spatial
    om_sp = np.array([ct_th * dph, -s_f * st_safe * dph, s_f * dth], dtype=float)

    dp_loc = np.array(
        [
            s_f * dpx + (1.0 / (x * x * s_f)) * dx * px,
            dpth / x - (dx / (x * x)) * pth,
            dpph / (x * st_safe) - pphi * (dx / (x * x * st_safe) + (ct_th * dth) / (x * st_safe * st_safe)),
        ],
        dtype=float,
    )
    dk_hat = (dp_loc - float(np.dot(k_hat, dp_loc)) * k_hat) / p_mag
    d_cov_k_hat = dk_hat + np.cross(om_sp, k_hat)

    de1 = -np.cross(om_sp, e1) - float(np.dot(e1, d_cov_k_hat)) * k_hat
    de2 = -np.cross(om_sp, e2) - float(np.dot(e2, d_cov_k_hat)) * k_hat
    return np.concatenate([np.asarray(grad, dtype=float), de1, de2]), float(two_h)


def propagate_polarization_along_magnetoionic_ray(
    mass_kg: float,
    impact_parameter_m: float,
    starting_radius_m: float,
    asymptotic_freq_hz: float,
    carrier_mode: MagnetoionicRayMode = MagnetoionicRayMode.O_MODE,
    transfer_model: CoupledTransferModel = CoupledTransferModel.COLD_EXACT_AH,
    plasma_profile: ColdPlasmaDensityProfile | None = None,
    magnetic_model: SchwarzschildMagneticFieldModel | None = None,
    initial_stokes: StokesInputState | None = None,
    electron_temperature_k: float | None = None,
    inward: bool = True,
    escape_radius_m: float | None = None,
    max_phi_rad: float = 8.0 * math.pi,
    horizon_buffer: float = DEFAULT_MAGNETOIONIC_HORIZON_BUFFER,
    max_lambda: float | None = None,
    max_phase_substep_rad: float = DEFAULT_MAX_PHASE_SUBSTEP_RAD,
    halt_on_single_mode_cutoff: bool = False,
    rtol: float = DEFAULT_MAGNETOIONIC_RTOL,
    atol: float = DEFAULT_MAGNETOIONIC_ATOL,
) -> CoupledPolarizationRayResult:
    """Integrate coupled Stokes (I, Q, U, V) evolution along a refracted Day 20 Schwarzschild ray."""
    m = validate_mass(mass_kg)
    b = float(impact_parameter_m)
    if not math.isfinite(b) or b < 0.0:
        raise ValueError(f"impact_parameter_m must be finite and >= 0, got {impact_parameter_m}.")
    rs = calculate_schwarzschild_radius(m)
    rg = calculate_kerr_gravitational_radius(m)
    r0 = validate_stationary_radius(starting_radius_m, rs)
    freq_inf = validate_finite_positive(asymptotic_freq_hz, "asymptotic_freq_hz", "Hz")
    max_phi = validate_finite_positive(max_phi_rad, "max_phi_rad", "rad")
    buf = validate_finite_positive(horizon_buffer, "horizon_buffer", "fraction")
    if buf >= 1.0:
        raise ValueError(f"horizon_buffer must be < 1.0, got {buf}.")
    substep_rad = validate_finite_positive(max_phase_substep_rad, "max_phase_substep_rad", "rad")

    theta_e: float | None = None
    cold_valid: bool | None = None
    if electron_temperature_k is not None:
        te = float(electron_temperature_k)
        if not math.isfinite(te) or te < 0.0:
            raise ValueError(f"electron_temperature_k must be finite and >= 0, got {electron_temperature_k}.")
        theta_e = (BOLTZMANN_CONSTANT * te) / (ELECTRON_MASS_KG * (SPEED_OF_LIGHT ** 2))
        cold_valid = theta_e < COLD_PLASMA_THETA_E_LIMIT

    prof = plasma_profile if plasma_profile is not None else ColdPlasmaDensityProfile()
    b_mod = magnetic_model if magnetic_model is not None else SchwarzschildMagneticFieldModel()
    s_init = initial_stokes if initial_stokes is not None else StokesInputState()

    x0 = r0 / rg
    if escape_radius_m is not None:
        r_esc = validate_stationary_radius(escape_radius_m, rs)
        x_esc = r_esc / rg
    else:
        x_esc = x0 if inward else max(2.0 * x0, 60.0)
    ell = b / rg
    lam_budget = (
        validate_finite_positive(max_lambda, "max_lambda", "dimensionless")
        if max_lambda is not None
        else max(250.0, 4.5 * max(x0, x_esc) + 60.0)
    )

    px0, _ = _solve_initial_radial_momentum(x0, ell, freq_inf, carrier_mode, prof, b_mod, inward=inward)
    s0_geo = np.array([x0, 0.5 * math.pi, 0.0, px0, 0.0, ell], dtype=float)
    grad0, two_h0, br0, freq_loc0, b_abs0, k_hat0, b_hat0, _, _, _ = _local_state_kinematics(
        s0_geo, freq_inf, carrier_mode, prof, b_mod
    )
    e1_0, e2_0 = _construct_initial_transverse_basis(k_hat0)

    # Check companion mode at launch
    ne0_m3, _ = evaluate_density_and_derivative_rg(x0, prof)
    mu0 = float(np.dot(k_hat0, b_hat0))
    (_, _, _, _, _, _, _, _, both_prop0, _, _) = _compute_local_transfer_rates(
        ne0_m3, b_abs0, mu0, freq_loc0, electron_temperature_k, transfer_model
    )
    if halt_on_single_mode_cutoff and not both_prop0:
        raise ValueError(
            f"Single-mode cutoff at launch R_0={x0:.2f} r_g: coupled (O+X) mode propagation is invalid."
        )

    y0 = np.concatenate([s0_geo, e1_0, e2_0])
    x_stop = 2.0 * (1.0 + buf)
    denom_sign_init = -1.0 if br0.denom_value < 0.0 else 1.0

    def ode_rhs(_lam: float, y_vec: np.ndarray) -> np.ndarray:
        rhs_vec, _ = _evaluate_fw_rhs_state(y_vec, freq_inf, carrier_mode, prof, b_mod)
        return rhs_vec

    def ev_escape(_lam: float, y_vec: np.ndarray) -> float:
        rhs, _, _, _, _, _, _ = _evaluate_hamiltonian_and_rhs(y_vec[:6], freq_inf, carrier_mode, prof, b_mod)
        return (float(y_vec[0]) - x_esc) if rhs[0] > 0.0 else -1.0

    ev_escape.terminal = True
    ev_escape.direction = 1

    def ev_horizon(_lam: float, y_vec: np.ndarray) -> float:
        return float(y_vec[0]) - x_stop

    ev_horizon.terminal = True
    ev_horizon.direction = -1

    def ev_cutoff(_lam: float, y_vec: np.ndarray) -> float:
        _, _, br, _, _, _, _ = _evaluate_hamiltonian_and_rhs(y_vec[:6], freq_inf, carrier_mode, prof, b_mod)
        if br.n_squared is None or (abs(br.denom_value) <= 1e-3 and abs(br.x_ratio - 1.0) > 1e-3):
            return 1.0
        return float(br.n_squared) - 1e-6

    ev_cutoff.terminal = True
    ev_cutoff.direction = -1

    def ev_resonance(_lam: float, y_vec: np.ndarray) -> float:
        _, _, br, _, _, _, _ = _evaluate_hamiltonian_and_rhs(y_vec[:6], freq_inf, carrier_mode, prof, b_mod)
        if br.resonance_hit or br.n_squared is None:
            return -1e-4
        if abs(br.x_ratio - 1.0) <= 1e-3 or (0.0 <= br.n_squared <= 2.0):
            return 1.0
        return (denom_sign_init * br.denom_value) - 1e-4

    ev_resonance.terminal = True
    ev_resonance.direction = -1

    def ev_max_phi(_lam: float, y_vec: np.ndarray) -> float:
        return abs(float(y_vec[2])) - max_phi

    ev_max_phi.terminal = True
    ev_max_phi.direction = 1

    sol = solve_ivp(
        ode_rhs,
        t_span=(0.0, lam_budget),
        y0=y0,
        method="DOP853",
        events=[ev_escape, ev_horizon, ev_cutoff, ev_resonance, ev_max_phi],
        dense_output=True,
        rtol=rtol,
        atol=atol,
    )

    any_event = any(len(ev) > 0 for ev in sol.t_events)
    if (not sol.success and not any_event) or sol.y.shape[1] < 2:
        return CoupledPolarizationRayResult(
            carrier_mode=carrier_mode,
            transfer_model=transfer_model,
            trajectory_type=None,
            termination_reason=MagnetoionicTerminationReason.SOLVER_ERROR,
            integration_success=False,
            mass_kg=m,
            schwarzschild_radius_m=rs,
            gravitational_radius_m=rg,
            impact_parameter_m=b,
            impact_parameter_rg=ell,
            starting_radius_m=r0,
            starting_radius_rg=x0,
            asymptotic_freq_hz=freq_inf,
            inward=inward,
            initial_stokes=s_init,
            final_stokes=(s_init.stokes_i, s_init.stokes_q, s_init.stokes_u, s_init.stokes_v),
            initial_evpa_deg=None,
            final_evpa_deg=None,
            evpa_change_deg=None,
            final_linear_pol_fraction=0.0,
            final_circular_pol_fraction=0.0,
            final_total_pol_fraction=0.0,
            total_ray_arc_length_m=0.0,
            total_eikonal_path_m=0.0,
            integrated_faraday_rotation_rad=0.0,
            integrated_faraday_conversion_rad=0.0,
            integrated_weak_faraday_rotation_rad=0.0,
            cumulative_geometric_twist_rad=0.0,
            stokes_norm_conservation_error=0.0,
            max_basis_orthonormality_error=0.0,
            max_hamiltonian_residual=float("nan"),
            min_adiabatic_parameter=None,
            single_mode_cutoff_encountered=False,
            coupled_transfer_valid=False,
            cold_plasma_valid=cold_valid,
            electron_theta_e=theta_e,
            closest_approach_rg=None,
            total_in_plane_deflection_rad=None,
            max_out_of_plane_rad=0.0,
            samples=(),
            solver_statistics={"message": sol.message, "nfev": sol.nfev},
        )

    # Determine termination & trajectory type matching Day 20 conventions
    term_reason = MagnetoionicTerminationReason.MAX_PARAM_EXCEEDED
    traj_type: LightTrajectoryType | None = None
    if len(sol.t_events[0]) > 0:
        term_reason = MagnetoionicTerminationReason.ESCAPED_TO_BOUNDARY
        traj_type = LightTrajectoryType.SCATTERED
    elif len(sol.t_events[1]) > 0:
        term_reason = MagnetoionicTerminationReason.HORIZON_APPROACH
        traj_type = LightTrajectoryType.CAPTURED
    elif len(sol.t_events[2]) > 0:
        term_reason = MagnetoionicTerminationReason.MODE_CUTOFF_REACHED
        traj_type = None
    elif len(sol.t_events[3]) > 0:
        term_reason = MagnetoionicTerminationReason.MODE_RESONANCE_HIT
        traj_type = None
    elif len(sol.t_events[4]) > 0:
        term_reason = MagnetoionicTerminationReason.MAX_PHI_EXCEEDED
        traj_type = LightTrajectoryType.NEAR_CRITICAL

    # Helper to evaluate full local transfer point data at arbitrary lambda via dense interpolant
    def _eval_point(y_val: np.ndarray) -> dict[str, Any]:
        st = y_val[:6]
        e1_raw = y_val[6:9]
        e2_raw = y_val[9:12]
        grad, two_h, br, freq_loc, b_abs, k_hat, b_hat, _, u_ray, _ = _local_state_kinematics(
            st, freq_inf, carrier_mode, prof, b_mod
        )
        e1, e2 = _reorthonormalize_triad(e1_raw, e2_raw, k_hat)
        ortho_err = max(
            abs(float(np.linalg.norm(e1_raw)) - 1.0),
            abs(float(np.linalg.norm(e2_raw)) - 1.0),
            abs(float(np.dot(e1_raw, e2_raw))),
            abs(float(np.dot(e1_raw, k_hat))),
            abs(float(np.dot(e2_raw, k_hat))),
        )
        x_val, th_val, ph_val = float(st[0]), float(st[1]), float(st[2])
        f_val = max(1e-15, 1.0 - (2.0 / x_val))
        n_eff = float(br.refractive_index) if br.refractive_index is not None else 1.0
        u_ray_mag = float(np.linalg.norm(u_ray))
        ds_kappa_dlam = rg * (n_eff / math.sqrt(f_val))
        ds_ray_dlam = rg * u_ray_mag

        b1 = float(np.dot(b_hat, e1))
        b2 = float(np.dot(b_hat, e2))
        b_perp_unit = math.hypot(b1, b2)
        psi_b = math.atan2(b2, b1) if b_perp_unit > 1e-14 else 0.0
        mu_val = float(np.dot(k_hat, b_hat))
        ne_val, _ = evaluate_density_and_derivative_rg(x_val, prof)

        (
            rho_v,
            rho_q_b,
            rho_v_w,
            rho_q_w,
            delta_k,
            (q_o, v_o),
            _,
            _,
            both_prop,
            _,
            _,
        ) = _compute_local_transfer_rates(
            ne_val, b_abs, mu_val, freq_loc, electron_temperature_k, transfer_model
        )

        # Transform B_perp-frame (q_O, 0, v_O) into transported Fermi-Walker frame (e1, e2)
        c2p, s2p = math.cos(2.0 * psi_b), math.sin(2.0 * psi_b)
        rho_q_fw = rho_q_b * c2p
        rho_u_fw = rho_q_b * s2p
        s_o_fw = np.array([q_o * c2p, q_o * s2p, v_o], dtype=float)

        return {
            "x": x_val,
            "th": th_val,
            "ph": ph_val,
            "two_h": two_h,
            "ortho_err": ortho_err,
            "freq_loc": freq_loc,
            "b_abs": b_abs,
            "theta_b_deg": math.degrees(math.acos(max(-1.0, min(1.0, mu_val)))),
            "psi_b": psi_b,
            "walkoff": float(br.walkoff_angle_rad) if br.walkoff_angle_rad is not None else 0.0,
            "both_prop": both_prop,
            "rho_v": rho_v,
            "rho_q_b": rho_q_b,
            "rho_q_fw": rho_q_fw,
            "rho_u_fw": rho_u_fw,
            "rho_v_w": rho_v_w,
            "rho_q_w": rho_q_w,
            "delta_k": delta_k,
            "s_o_fw": s_o_fw,
            "ds_kappa_dlam": ds_kappa_dlam,
            "ds_ray_dlam": ds_ray_dlam,
            "e1": e1,
            "e2": e2,
            "k_hat": k_hat,
            "b_hat": b_hat,
        }

    # March along solver nodes with adaptive phase sub-stepping over dense interpolant sol.sol
    t_nodes = sol.t
    dense = sol.sol
    s_vec = np.array([s_init.stokes_q, s_init.stokes_u, s_init.stokes_v], dtype=float)
    p0_norm = float(np.linalg.norm(s_vec))

    s_ray_cum = 0.0
    s_kappa_cum = 0.0
    int_rho_v = 0.0
    int_rho_q_mag = 0.0
    int_rho_v_weak = 0.0
    cum_geom_twist = 0.0
    max_ham_err = 0.0
    max_ortho_err = 0.0
    min_adiabatic: float | None = None
    single_mode_seen = False

    node_evals: list[dict[str, Any]] = []
    pt0 = _eval_point(sol.y[:, 0])
    node_evals.append(pt0)
    max_ham_err = max(max_ham_err, abs(pt0["two_h"]))
    max_ortho_err = max(max_ortho_err, pt0["ortho_err"])
    if not pt0["both_prop"]:
        single_mode_seen = True

    samples: list[CoupledPolarizationSample] = []

    def _make_sample(lam: float, pt: dict[str, Any], s_cur: np.ndarray, ad_val: float | None) -> CoupledPolarizationSample:
        x_v, th_v, ph_v = pt["x"], pt["th"], pt["ph"]
        sin_t = math.sin(th_v)
        xc = x_v * sin_t * math.cos(ph_v)
        yc = x_v * sin_t * math.sin(ph_v)
        zc = x_v * math.cos(th_v)
        sq, su, sv = float(s_cur[0]), float(s_cur[1]), float(s_cur[2])
        si = s_init.stokes_i
        pl, pv, ptot, evpa_rad = compute_full_stokes_metrics(si, sq, su, sv)
        evpa_deg = math.degrees(evpa_rad) if evpa_rad is not None else None
        # Mode weight: fractional power along O-mode = 0.5 * (1 + (S/P) . s_O) when P > 0
        p_norm = float(np.linalg.norm(s_cur))
        o_wt = 0.5 * (1.0 + float(np.dot(s_cur / p_norm, pt["s_o_fw"]))) if p_norm > 1e-18 else 0.5
        return CoupledPolarizationSample(
            lambda_param=float(lam),
            x_rg=xc,
            y_rg=yc,
            z_rg=zc,
            radius_rg=x_v,
            theta_rad=th_v,
            phi_rad=ph_v,
            ray_arc_length_m=s_ray_cum,
            eikonal_path_m=s_kappa_cum,
            local_freq_hz=pt["freq_loc"],
            local_b_gauss=pt["b_abs"],
            theta_b_deg=pt["theta_b_deg"],
            psi_b_rad=pt["psi_b"],
            walkoff_angle_rad=pt["walkoff"],
            both_modes_propagating=pt["both_prop"],
            stokes_i=si,
            stokes_q=sq,
            stokes_u=su,
            stokes_v=sv,
            linear_pol_fraction=pl,
            circular_pol_fraction=pv,
            total_pol_fraction=ptot,
            evpa_rad=evpa_rad,
            evpa_deg=evpa_deg,
            rho_v_rad_per_m=pt["rho_v"],
            rho_q_fw_rad_per_m=pt["rho_q_fw"],
            rho_u_fw_rad_per_m=pt["rho_u_fw"],
            delta_k_rad_per_m=pt["delta_k"],
            o_mode_weight=max(0.0, min(1.0, o_wt)),
            adiabatic_parameter=ad_val,
            e1_loc=(float(pt["e1"][0]), float(pt["e1"][1]), float(pt["e1"][2])),
            e2_loc=(float(pt["e2"][0]), float(pt["e2"][1]), float(pt["e2"][2])),
            k_hat_loc=(float(pt["k_hat"][0]), float(pt["k_hat"][1]), float(pt["k_hat"][2])),
            b_hat_loc=(float(pt["b_hat"][0]), float(pt["b_hat"][1]), float(pt["b_hat"][2])),
        )

    samples.append(_make_sample(float(t_nodes[0]), pt0, s_vec, None))

    prev_pt = pt0
    for j in range(len(t_nodes) - 1):
        lam_a = float(t_nodes[j])
        lam_b = float(t_nodes[j + 1])
        dlam = lam_b - lam_a
        if dlam <= 0.0:
            continue

        pt_b = _eval_point(sol.y[:, j + 1])
        # Estimate phase advance across interval [lam_a, lam_b] for adaptive sub-stepping
        ds_k_est = 0.5 * (prev_pt["ds_kappa_dlam"] + pt_b["ds_kappa_dlam"]) * dlam
        om_a = math.sqrt((prev_pt["rho_v"] ** 2) + (prev_pt["rho_q_fw"] ** 2) + (prev_pt["rho_u_fw"] ** 2))
        om_b = math.sqrt((pt_b["rho_v"] ** 2) + (pt_b["rho_q_fw"] ** 2) + (pt_b["rho_u_fw"] ** 2))
        phase_est = max(om_a, om_b) * ds_k_est
        n_sub = max(2, min(MAX_SUBSTEPS_PER_INTERVAL, int(math.ceil(phase_est / substep_rad))))

        sub_lams = np.linspace(lam_a, lam_b, n_sub + 1)
        prev_sub_pt = prev_pt
        prev_sub_lam = lam_a
        for k in range(1, n_sub + 1):
            cur_lam = float(sub_lams[k])
            cur_y = sol.y[:, j + 1] if (k == n_sub) else dense(cur_lam)
            cur_pt = pt_b if (k == n_sub) else _eval_point(cur_y)
            mid_lam = 0.5 * (prev_sub_lam + cur_lam)
            mid_pt = _eval_point(dense(mid_lam))

            sub_dlam = cur_lam - prev_sub_lam
            ds_k = mid_pt["ds_kappa_dlam"] * sub_dlam
            ds_r = mid_pt["ds_ray_dlam"] * sub_dlam
            s_kappa_cum += ds_k
            s_ray_cum += ds_r

            if mid_pt["both_prop"]:
                m_rod = rodrigues_stokes_mueller_matrix(
                    rho_v=mid_pt["rho_v"],
                    rho_q_screen=mid_pt["rho_q_fw"],
                    rho_u_screen=mid_pt["rho_u_fw"],
                    ds_m=ds_k,
                )
                s_vec = m_rod @ s_vec
                int_rho_v += mid_pt["rho_v"] * ds_k
                int_rho_q_mag += abs(mid_pt["rho_q_b"]) * ds_k
                int_rho_v_weak += mid_pt["rho_v_w"] * ds_k
            else:
                single_mode_seen = True

            # Monitor eigenvector twist along Fermi-Walker frame for adiabatic coupling ratio
            ds_o_norm = float(np.linalg.norm(cur_pt["s_o_fw"] - prev_sub_pt["s_o_fw"]))
            if ds_k > 1e-30 and ds_o_norm > 1e-18 and abs(mid_pt["delta_k"]) > 0.0:
                rate_basis = ds_o_norm / ds_k
                ad_step = abs(mid_pt["delta_k"]) / rate_basis
                if min_adiabatic is None or ad_step < min_adiabatic:
                    min_adiabatic = ad_step
            else:
                ad_step = None

            # Geometric twist of screen e_1 relative to a fixed coordinate meridian -e_phi
            prev_sub_pt = cur_pt
            prev_sub_lam = cur_lam

        # Measure geometric screen-basis holonomy relative to instantaneous sky polar basis
        u1_coord, u2_coord = _construct_initial_transverse_basis(pt_b["k_hat"])
        cum_geom_twist = math.atan2(
            float(np.dot(pt_b["e1"], u2_coord)),
            float(np.dot(pt_b["e1"], u1_coord)),
        )
        max_ham_err = max(max_ham_err, abs(pt_b["two_h"]))
        max_ortho_err = max(max_ortho_err, pt_b["ortho_err"])
        if not pt_b["both_prop"]:
            single_mode_seen = True

        samples.append(_make_sample(lam_b, pt_b, s_vec, ad_step))
        prev_pt = pt_b

    # Enforce strict float rounding stability without breaking conservation checks
    p_fin_norm = float(np.linalg.norm(s_vec))
    norm_err = abs(p_fin_norm - p0_norm) / max(1e-15, p0_norm) if p0_norm > 1e-15 else abs(p_fin_norm)

    _, _, _, init_evpa_rad = compute_full_stokes_metrics(
        s_init.stokes_i, s_init.stokes_q, s_init.stokes_u, s_init.stokes_v
    )
    pl_f, pv_f, ptot_f, fin_evpa_rad = compute_full_stokes_metrics(
        s_init.stokes_i, float(s_vec[0]), float(s_vec[1]), float(s_vec[2])
    )
    init_evpa_deg = math.degrees(init_evpa_rad) if init_evpa_rad is not None else None
    fin_evpa_deg = math.degrees(fin_evpa_rad) if fin_evpa_rad is not None else None
    evpa_delta_deg: float | None = None
    if init_evpa_rad is not None and fin_evpa_rad is not None:
        # Wrap shortest angular difference in [-90, 90) modulo 180 deg
        raw_d = fin_evpa_rad - init_evpa_rad
        wrapped = math.atan2(math.sin(2.0 * raw_d), math.cos(2.0 * raw_d)) * 0.5
        evpa_delta_deg = math.degrees(wrapped)

    r_vals = [smp.radius_rg for smp in samples]
    th_vals = [smp.theta_rad for smp in samples]
    ph_vals = [smp.phi_rad for smp in samples]
    closest_rg = min(r_vals) if r_vals else None
    max_oop = max(abs(t - 0.5 * math.pi) for t in th_vals) if th_vals else 0.0
    deflection_rad: float | None = None
    if term_reason == MagnetoionicTerminationReason.ESCAPED_TO_BOUNDARY and ph_vals and inward:
        chord_arg = min(1.0, b / r0)
        deflection_rad = float(ph_vals[-1]) - (math.pi - 2.0 * math.asin(chord_arg))

    coupled_valid = (not single_mode_seen) and (norm_err < 1e-9) and (max_ortho_err < 1e-8)

    return CoupledPolarizationRayResult(
        carrier_mode=carrier_mode,
        transfer_model=transfer_model,
        trajectory_type=traj_type,
        termination_reason=term_reason,
        integration_success=True,
        mass_kg=m,
        schwarzschild_radius_m=rs,
        gravitational_radius_m=rg,
        impact_parameter_m=b,
        impact_parameter_rg=ell,
        starting_radius_m=r0,
        starting_radius_rg=x0,
        asymptotic_freq_hz=freq_inf,
        inward=inward,
        initial_stokes=s_init,
        final_stokes=(s_init.stokes_i, float(s_vec[0]), float(s_vec[1]), float(s_vec[2])),
        initial_evpa_deg=init_evpa_deg,
        final_evpa_deg=fin_evpa_deg,
        evpa_change_deg=evpa_delta_deg,
        final_linear_pol_fraction=pl_f,
        final_circular_pol_fraction=pv_f,
        final_total_pol_fraction=ptot_f,
        total_ray_arc_length_m=s_ray_cum,
        total_eikonal_path_m=s_kappa_cum,
        integrated_faraday_rotation_rad=int_rho_v,
        integrated_faraday_conversion_rad=int_rho_q_mag,
        integrated_weak_faraday_rotation_rad=int_rho_v_weak,
        cumulative_geometric_twist_rad=cum_geom_twist,
        stokes_norm_conservation_error=norm_err,
        max_basis_orthonormality_error=max_ortho_err,
        max_hamiltonian_residual=max_ham_err,
        min_adiabatic_parameter=min_adiabatic,
        single_mode_cutoff_encountered=single_mode_seen,
        coupled_transfer_valid=coupled_valid,
        cold_plasma_valid=cold_valid,
        electron_theta_e=theta_e,
        closest_approach_rg=closest_rg,
        total_in_plane_deflection_rad=deflection_rad,
        max_out_of_plane_rad=max_oop,
        samples=tuple(samples),
        solver_statistics={"nfev": sol.nfev, "steps": len(sol.t) - 1, "method": "DOP853"},
    )


def run_coupled_polarization_sweep(
    mass_kg: float,
    starting_radius_m: float,
    asymptotic_freq_hz: float,
    impact_parameter_m: float,
    sweep_parameter: str,
    values: Sequence[float],
    carrier_mode: MagnetoionicRayMode = MagnetoionicRayMode.O_MODE,
    transfer_model: CoupledTransferModel = CoupledTransferModel.COLD_EXACT_AH,
    plasma_profile: ColdPlasmaDensityProfile | None = None,
    magnetic_model: SchwarzschildMagneticFieldModel | None = None,
    initial_stokes: StokesInputState | None = None,
    electron_temperature_k: float | None = None,
    inward: bool = True,
) -> list[CoupledPolarizationSweepPoint]:
    """Run a bounded coupled-polarization sweep across frequency_hz, impact_parameter_rg, or b0_gauss."""
    if not values:
        raise ValueError("Sweep values must not be empty.")
    if len(values) > DEFAULT_SWEEP_MAX_POINTS:
        raise ValueError(f"Sweep length {len(values)} exceeds limit {DEFAULT_SWEEP_MAX_POINTS}.")
    if sweep_parameter not in {"frequency_hz", "impact_parameter_rg", "b0_gauss"}:
        raise ValueError(
            f"sweep_parameter must be 'frequency_hz', 'impact_parameter_rg', or 'b0_gauss', got '{sweep_parameter}'."
        )

    m = validate_mass(mass_kg)
    rg = calculate_kerr_gravitational_radius(m)
    prof = plasma_profile if plasma_profile is not None else ColdPlasmaDensityProfile()
    b_mod = magnetic_model if magnetic_model is not None else SchwarzschildMagneticFieldModel()
    results: list[CoupledPolarizationSweepPoint] = []

    for val_raw in values:
        val = float(val_raw)
        if not math.isfinite(val):
            raise ValueError(f"Sweep value must be finite, got {val_raw}.")
        freq_use = val if sweep_parameter == "frequency_hz" else asymptotic_freq_hz
        b_use_m = (val * rg) if sweep_parameter == "impact_parameter_rg" else impact_parameter_m
        if sweep_parameter == "b0_gauss":
            b_mod_use = SchwarzschildMagneticFieldModel(
                field_type=b_mod.field_type,
                b0_gauss=val,
                reference_radius_rg=b_mod.reference_radius_rg,
                azimuthal_pitch_deg=b_mod.azimuthal_pitch_deg,
                polar_tilt_deg=b_mod.polar_tilt_deg,
                power_index=b_mod.power_index,
                azimuthal_mod_amp=b_mod.azimuthal_mod_amp,
            )
        else:
            b_mod_use = b_mod

        res = propagate_polarization_along_magnetoionic_ray(
            mass_kg=m,
            impact_parameter_m=b_use_m,
            starting_radius_m=starting_radius_m,
            asymptotic_freq_hz=freq_use,
            carrier_mode=carrier_mode,
            transfer_model=transfer_model,
            plasma_profile=prof,
            magnetic_model=b_mod_use,
            initial_stokes=initial_stokes,
            electron_temperature_k=electron_temperature_k,
            inward=inward,
        )
        pl_f, pv_f, _, _ = compute_full_stokes_metrics(
            res.final_stokes[0], res.final_stokes[1], res.final_stokes[2], res.final_stokes[3]
        )
        results.append(
            CoupledPolarizationSweepPoint(
                parameter_value=val,
                carrier_mode=carrier_mode,
                termination_reason=res.termination_reason,
                trajectory_type=res.trajectory_type,
                final_stokes_q=res.final_stokes[1],
                final_stokes_u=res.final_stokes[2],
                final_stokes_v=res.final_stokes[3],
                linear_pol_fraction=pl_f,
                circular_pol_fraction=pv_f,
                evpa_change_deg=res.evpa_change_deg,
                integrated_faraday_rotation_rad=res.integrated_faraday_rotation_rad,
                integrated_faraday_conversion_rad=res.integrated_faraday_conversion_rad,
                total_eikonal_path_m=res.total_eikonal_path_m,
                min_adiabatic_parameter=res.min_adiabatic_parameter,
                coupled_transfer_valid=res.coupled_transfer_valid,
            )
        )
    return results

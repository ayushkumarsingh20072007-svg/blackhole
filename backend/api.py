"""FastAPI REST API bridging the Python physics engine to the Next.js frontend."""

from __future__ import annotations

import math
import threading
import time
import uuid
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.physics_engine import (
    REFERENCE_EXAMPLES,
    BlackHoleCalculator,
    MassUnit,
    compare_clock_rates,
    coordinate_time_interval,
    gravitational_time_dilation_factor,
    proper_time_interval,
    run_proper_time_experiment,
    run_time_dilation_experiment,
)

app = FastAPI(
    title="EVENT HORIZON API",
    description="General Relativistic Black Hole Simulation & Time Dilation Engine",
    version="1.0.0",
)

# Allow CORS for Next.js development server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CalculateRequest(BaseModel):
    mass: float = Field(..., gt=0, description="Mass value (must be strictly positive)")
    unit: str = Field("M_sun", description="Unit: 'M_sun', 'M_earth', or 'kg'")


class TimeDilationRequest(BaseModel):
    mass_kg: float = Field(..., gt=0, description="Black hole mass in kg")
    radius_multiple: float = Field(..., gt=1.0, description="Observer distance r as a multiple of r_s (must be > 1.0)")
    coordinate_time_s: float = Field(3600.0, ge=0, description="Reference coordinate time in seconds at infinity")


class ProperTimeRequest(BaseModel):
    mass_kg: float = Field(..., gt=0, description="Black hole mass in kg")
    radius_multiple: float = Field(..., gt=1.0, description="Observer distance r as a multiple of r_s (must be > 1.0)")
    proper_time_s: float = Field(3600.0, ge=0, description="Reference proper time in seconds on local wristwatch")


class ClockComparisonRequest(BaseModel):
    mass_kg: float = Field(..., gt=0, description="Black hole mass in kg")
    radius_1_multiple: float = Field(..., gt=1.0, description="Observer 1 distance as multiple of r_s")
    radius_2_multiple: float = Field(..., gt=1.0, description="Observer 2 distance as multiple of r_s")


@app.get("/api/health")
def health_check():
    return {"status": "online", "engine": "General Relativity Schwarzschild Engine"}


@app.get("/api/benchmarks")
def get_benchmarks():
    """Return canonical reference benchmark black holes."""
    return {
        key: {
            "input_mass": prop.input_mass,
            "input_unit": prop.input_unit,
            "mass_kg": prop.mass_kg,
            "schwarzschild_radius_m": prop.schwarzschild_radius_m,
            "schwarzschild_radius_km": prop.schwarzschild_radius_km,
            "photon_sphere_radius_km": prop.photon_sphere_radius_km,
            "event_horizon_diameter_km": prop.event_horizon_diameter_km,
        }
        for key, prop in REFERENCE_EXAMPLES.items()
    }


@app.post("/api/calculate")
def calculate_black_hole(req: CalculateRequest):
    """Calculate Schwarzschild scales from mass and unit."""
    try:
        props = BlackHoleCalculator.calculate(req.mass, unit=req.unit)
        return {
            "input_mass": props.input_mass,
            "input_unit": props.input_unit,
            "mass_kg": props.mass_kg,
            "schwarzschild_radius_m": props.schwarzschild_radius_m,
            "schwarzschild_radius_km": props.schwarzschild_radius_km,
            "photon_sphere_radius_km": props.photon_sphere_radius_km,
            "event_horizon_diameter_km": props.event_horizon_diameter_km,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/time-dilation")
def calculate_time_dilation(req: TimeDilationRequest):
    """Forward experiment: input is distant coordinate time dt; calculates proper time dtau."""
    try:
        exp = run_time_dilation_experiment(
            black_hole_mass_kg=req.mass_kg,
            radius_multiple=req.radius_multiple,
            coordinate_time_s=req.coordinate_time_s,
        )
        return {
            "black_hole_mass_kg": exp.black_hole_mass_kg,
            "schwarzschild_radius_m": exp.schwarzschild_radius_m,
            "observer_radius_m": exp.observer_radius_m,
            "radius_multiple_rs": exp.radius_multiple_rs,
            "dilation_factor": exp.dilation_factor,
            "proper_time_s": exp.proper_time_s,
            "coordinate_time_s": exp.coordinate_time_s,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/proper-time-experiment")
def calculate_from_proper_time(req: ProperTimeRequest):
    """Reverse experiment: input is local proper time dtau; calculates coordinate time dt."""
    try:
        exp = run_proper_time_experiment(
            black_hole_mass_kg=req.mass_kg,
            radius_multiple=req.radius_multiple,
            proper_time_s=req.proper_time_s,
        )
        return {
            "black_hole_mass_kg": exp.black_hole_mass_kg,
            "schwarzschild_radius_m": exp.schwarzschild_radius_m,
            "observer_radius_m": exp.observer_radius_m,
            "radius_multiple_rs": exp.radius_multiple_rs,
            "dilation_factor": exp.dilation_factor,
            "proper_time_s": exp.proper_time_s,
            "coordinate_time_s": exp.coordinate_time_s,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/compare-clocks")
def compare_clocks(req: ClockComparisonRequest):
    """Compare clock rates between two stationary observers outside the black hole."""
    try:
        from backend.physics_engine.schwarzschild import calculate_schwarzschild_radius

        rs = calculate_schwarzschild_radius(req.mass_kg)
        r1 = req.radius_1_multiple * rs
        r2 = req.radius_2_multiple * rs
        comp = compare_clock_rates(req.mass_kg, r1, r2)
        return {
            "radius_1_multiple": req.radius_1_multiple,
            "radius_2_multiple": req.radius_2_multiple,
            "factor_1": comp.factor_1,
            "factor_2": comp.factor_2,
            "relative_clock_rate": comp.relative_clock_rate,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






# ==============================================================================
# KERR BLACK HOLE & 3D RAY TRACING ENDPOINTS (Day 12 & Day 13)
# ==============================================================================

class KerrParametersRequest(BaseModel):
    mass: float = Field(10.0, gt=0, description="Mass value")
    unit: str = Field("M_sun", description="Mass unit: 'M_sun', 'M_earth', or 'kg'")
    a_star: float = Field(0.9, ge=-1.0, le=1.0, description="Dimensionless spin parameter a_* in [-1, 1]")


class KerrRayTraceRequest(BaseModel):
    mass_kg: float = Field(1.98847e31, gt=0, description="Black hole mass in kg")
    a_star: float = Field(0.9, ge=-1.0, le=1.0, description="Dimensionless spin parameter a_*")
    alpha_rg: float = Field(..., description="Screen impact parameter alpha / r_g")
    beta_rg: float = Field(..., description="Screen impact parameter beta / r_g")
    observer_inclination_rad: float = Field(math.pi / 2.0, ge=0.0, le=math.pi, description="Observer colatitude")
    starting_radius_rg: float = Field(
        35.0,
        ge=25.0,
        le=100.0,
        description="Observer starting radius in r_g (supported [25, 100] r_g)",
    )
    max_gamma: float = Field(100.0, gt=0.0, description="Max Mino time")


class KerrRayBundleRequest(BaseModel):
    mass_kg: float = Field(1.98847e31, gt=0, description="Black hole mass in kg")
    a_star: float = Field(0.9, ge=-1.0, le=1.0, description="Dimensionless spin parameter a_*")
    observer_inclination_rad: float = Field(math.pi / 2.0, ge=0.0, le=math.pi, description="Observer colatitude")
    bundle_preset: Optional[str] = Field("standard", description="Bundle preset name")


def _format_trajectory_response(res):
    """Format a KerrRayTrajectoryResult into JSON-serializable structure with 3D Cartesian coordinates.
    
    Coordinate Embedding (Audit 1):
        Uses the standard oblate-spheroidal spatial coordinate embedding of Boyer-Lindquist coordinates:
            X = sqrt(r^2 + a^2) * sin(theta) * cos(phi_BL)
            Z = sqrt(r^2 + a^2) * sin(theta) * sin(phi_BL)
            Y = r * cos(theta)
        In 3D graphics (Three.js convention): Y is UP (spin axis J), X and Z span the equatorial plane.
        Note: This is the quasi-Cartesian oblate-spheroidal spatial embedding of Boyer-Lindquist coordinates.
    """
    cartesian_samples = []
    a_sq = res.a_star ** 2
    for r_rg, th, ph in zip(res.radius_rg_samples, res.theta_rad_samples, res.phi_rad_samples):
        rho = math.sqrt(r_rg**2 + a_sq)
        sin_th = math.sin(th)
        x = float(rho * sin_th * math.cos(ph))
        z = float(rho * sin_th * math.sin(ph))
        y = float(r_rg * math.cos(th))
        cartesian_samples.append([round(x, 4), round(y, 4), round(z, 4)])

    return {
        "status": res.status.value,
        "termination_reason": res.termination_reason.value,
        "mass_kg": res.mass_kg,
        "a_star": res.a_star,
        "gravitational_radius_m": res.gravitational_radius_m,
        "outer_horizon_radius_rg": res.outer_horizon_radius_rg,
        "outer_horizon_radius_m": res.outer_horizon_radius_m,
        "xi_bar": res.xi_bar,
        "eta_bar": res.eta_bar,
        "closest_approach_rg": res.closest_approach_rg,
        "closest_approach_m": res.closest_approach_m,
        "total_phi_change_rad": res.total_phi_change_rad,
        "sample_count": len(res.radius_rg_samples),
        "radius_rg_samples": list(res.radius_rg_samples),
        "theta_rad_samples": list(res.theta_rad_samples),
        "phi_rad_samples": list(res.phi_rad_samples),
        "cartesian_rg_samples": cartesian_samples,
        "oblate_cartesian_samples": cartesian_samples,
        "coordinate_embedding": "oblate_spheroidal_boyer_lindquist",
    }


@app.get("/api/kerr/parameters")
def get_kerr_parameters(mass: float = 10.0, unit: str = "M_sun", a_star: float = 0.9):
    """Return exact physical and dimensionless boundaries for a Kerr black hole."""
    try:
        from backend.physics_engine import (
            BlackHoleCalculator,
            calculate_kerr_black_hole_properties,
            calculate_kerr_spherical_photon_orbit_range,
        )

        calc = BlackHoleCalculator.calculate(mass, unit=unit)
        mass_kg = calc.mass_kg
        bh_props = calculate_kerr_black_hole_properties(mass_kg, a_star)
        x_pro, x_retro = calculate_kerr_spherical_photon_orbit_range(a_star)

        rg = bh_props.r_g_m
        return {
            "mass_kg": mass_kg,
            "a_star": bh_props.dimensionless_spin,
            "gravitational_radius_m": rg,
            "schwarzschild_radius_m": bh_props.r_s_m,
            "outer_horizon_radius_m": bh_props.horizons.r_outer_m,
            "inner_horizon_radius_m": bh_props.horizons.r_inner_m,
            "outer_horizon_radius_rg": bh_props.horizons.r_outer_rg,
            "inner_horizon_radius_rg": bh_props.horizons.r_inner_rg,
            "ergosphere_equator_radius_m": bh_props.ergosphere_equator.r_static_m,
            "ergosphere_equator_radius_rg": bh_props.ergosphere_equator.r_static_rg,
            "ergosphere_pole_radius_m": bh_props.ergosphere_pole.r_static_m,
            "ergosphere_pole_radius_rg": bh_props.ergosphere_pole.r_static_rg,
            "isco_prograde_radius_m": bh_props.isco_prograde.radius_m,
            "isco_prograde_radius_rg": bh_props.isco_prograde.radius_rg,
            "isco_retrograde_radius_m": bh_props.isco_retrograde.radius_m,
            "isco_retrograde_radius_rg": bh_props.isco_retrograde.radius_rg,
            "photon_orbit_prograde_radius_m": bh_props.photon_orbit_prograde.radius_m,
            "photon_orbit_prograde_radius_rg": bh_props.photon_orbit_prograde.radius_rg,
            "photon_orbit_retrograde_radius_m": bh_props.photon_orbit_retrograde.radius_m,
            "photon_orbit_retrograde_radius_rg": bh_props.photon_orbit_retrograde.radius_rg,
            "spherical_photon_region_rg": [round(x_pro, 4), round(x_retro, 4)],
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/kerr/ray-trace")
def trace_kerr_ray(req: KerrRayTraceRequest):
    """Trace a single Kerr null geodesic using Day 12 Mino-time numerical ray-tracing engine."""
    try:
        from backend.physics_engine import ray_trace_kerr_screen_photon

        res = ray_trace_kerr_screen_photon(
            mass_kg=req.mass_kg,
            a_star=req.a_star,
            alpha_rg=req.alpha_rg,
            beta_rg=req.beta_rg,
            observer_inclination_rad=req.observer_inclination_rad,
            starting_radius_rg=req.starting_radius_rg,
            max_gamma=req.max_gamma,
        )
        return _format_trajectory_response(res)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/kerr/bundle")
def trace_kerr_ray_bundle(req: KerrRayBundleRequest):
    """Compute a bundle of representative photon trajectories spanning prograde, retrograde, and critical regimes."""
    try:
        from backend.physics_engine import (
            calculate_kerr_spherical_photon_orbit_range,
            ray_trace_kerr_screen_photon,
        )

        spin = req.a_star
        # Define physically illustrative screen rays:
        # Near equatorial observer: alpha positive = retrograde, alpha negative = prograde
        # Shadow boundary is asymmetric: smaller on prograde side, larger on retrograde side
        rays_config = [
            {"id": "prograde_grazing", "alpha": -2.7, "beta": 0.0, "label": "Prograde Deflected (b ~ -2.7 rg)"},
            {"id": "prograde_critical", "alpha": -2.3, "beta": 0.0, "label": "Prograde Critical Winding (b ~ -2.3 rg)"},
            {"id": "central_infall", "alpha": 0.0, "beta": 0.0, "label": "Direct Central Plunge (b = 0)"},
            {"id": "retrograde_critical", "alpha": 5.2, "beta": 0.0, "label": "Retrograde Critical Winding (b ~ 5.2 rg)"},
            {"id": "retrograde_grazing", "alpha": 6.5, "beta": 0.0, "label": "Retrograde Deflected (b ~ 6.5 rg)"},
            {"id": "polar_inclined", "alpha": 0.0, "beta": 3.8, "label": "Polar Inclined Deflected (beta = 3.8 rg)"},
            {"id": "weak_field", "alpha": -12.0, "beta": 0.0, "label": "Weak-field Grazing (alpha = -12 rg)"},
        ]

        trajectories = []
        for r_cfg in rays_config:
            try:
                res = ray_trace_kerr_screen_photon(
                    mass_kg=req.mass_kg,
                    a_star=spin,
                    alpha_rg=r_cfg["alpha"],
                    beta_rg=r_cfg["beta"],
                    observer_inclination_rad=req.observer_inclination_rad,
                    starting_radius_rg=35.0,
                    max_gamma=80.0,
                )
                formatted = _format_trajectory_response(res)
                formatted["id"] = r_cfg["id"]
                formatted["label"] = r_cfg["label"]
                formatted["alpha_rg"] = r_cfg["alpha"]
                formatted["beta_rg"] = r_cfg["beta"]
                trajectories.append(formatted)
            except Exception as ray_err:
                # Log or handle single ray failure gracefully
                continue

        return {
            "mass_kg": req.mass_kg,
            "a_star": spin,
            "observer_inclination_rad": req.observer_inclination_rad,
            "trajectories": trajectories,
            "bundle_count": len(trajectories),
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






# ==============================================================================
# DAY 14: RELATIVISTIC BLACK-HOLE IMAGING & ACCRETION-DISK RAY TRACING
# ==============================================================================

class ImagingRenderRequest(BaseModel):
    mass: float = Field(10.0, gt=0, description="Black hole mass value")
    unit: str = Field("M_sun", description="Mass unit: 'M_sun', 'M_earth', or 'kg'")
    a_star: float = Field(0.9, ge=-1.0, le=1.0, description="Dimensionless spin parameter in [-1.0, 1.0]")
    inclination_deg: float = Field(75.0, ge=0.0, le=180.0, description="Observer polar inclination in degrees [0, 180]")
    distance_rg: float = Field(
        50.0,
        ge=25.0,
        le=100.0,
        description="Observer radial distance in gravitational radii r_g (supported [25, 100] r_g)",
    )
    r_inner_rg: Optional[float] = Field(None, gt=0, description="Inner disk radius (None = automatically use Kerr ISCO)")
    r_outer_rg: float = Field(20.0, gt=1.0, description="Outer disk radius in r_g")
    disk_orientation: str = Field("prograde", description="'prograde' (co-rotating) or 'retrograde'")
    emission_model: str = Field("novikov_thorne", description="'novikov_thorne', 'power_law', or 'uniform'")
    power_law_index: float = Field(3.0, ge=0.5, le=8.0, description="Radial power-law index for power_law model")
    opacity_mode: str = Field("opaque", description="'opaque', 'optically_thin', or 'semi_transparent'")
    optical_depth: float = Field(1.0, ge=0.01, le=100.0, description="Optical depth tau for semi_transparent mode")
    colormap: str = Field("bolometric", description="'bolometric', 'frequency_shift', 'emission_radius', 'diagnostic_order', 'lensing_order', 'direct_only', 'lensed_only', or 'subring_only'")
    resolution: int = Field(48, ge=16, le=128, description="Image grid resolution (nx = ny = resolution)")
    fov_scale: float = Field(1.0, gt=0.1, le=4.0, description="Celestial field of view scale factor")


def _parse_imaging_inputs(req: ImagingRenderRequest):
    from backend.physics_engine import (
        AccretionDiskModel,
        BlackHoleCalculator,
        CameraModel,
        DiskEmissionModel,
        DiskOpacityMode,
        ImageColorMap,
        OrbitOrientation,
        validate_supported_observer_distance_rg,
    )

    validate_supported_observer_distance_rg(req.distance_rg)
    calc = BlackHoleCalculator.calculate(req.mass, unit=req.unit)
    mass_kg = calc.mass_kg

    orientation = (
        OrbitOrientation.RETROGRADE
        if req.disk_orientation.lower() == "retrograde"
        else OrbitOrientation.PROGRADE
    )

    em_model = DiskEmissionModel.NOVIKOV_THORNE
    if req.emission_model.lower() == "power_law":
        em_model = DiskEmissionModel.POWER_LAW
    elif req.emission_model.lower() == "uniform":
        em_model = DiskEmissionModel.UNIFORM

    op_mode = DiskOpacityMode.OPAQUE
    if req.opacity_mode.lower() == "optically_thin":
        op_mode = DiskOpacityMode.OPTICALLY_THIN
    elif req.opacity_mode.lower() == "semi_transparent":
        op_mode = DiskOpacityMode.SEMI_TRANSPARENT

    cmap = ImageColorMap.BOLOMETRIC
    c_lower = req.colormap.lower()
    if c_lower == "frequency_shift":
        cmap = ImageColorMap.FREQUENCY_SHIFT
    elif c_lower == "emission_radius":
        cmap = ImageColorMap.EMISSION_RADIUS
    elif c_lower == "diagnostic_order":
        cmap = ImageColorMap.DIAGNOSTIC_ORDER
    elif c_lower == "lensing_order":
        cmap = ImageColorMap.LENSING_ORDER
    elif c_lower == "direct_only":
        cmap = ImageColorMap.DIRECT_ONLY
    elif c_lower == "lensed_only":
        cmap = ImageColorMap.LENSED_ONLY
    elif c_lower == "subring_only":
        cmap = ImageColorMap.SUBRING_ONLY

    incl_rad = math.radians(req.inclination_deg)
    incl_rad = max(1e-4, min(math.pi - 1e-4, incl_rad))

    if req.fov_scale > 4.0:
        half_w = req.fov_scale
    else:
        half_w = 12.0 * req.fov_scale
    half_h = half_w * (10.0 / 12.0)

    camera = CameraModel(
        distance_rg=req.distance_rg,
        inclination_rad=incl_rad,
        alpha_min_rg=-half_w,
        alpha_max_rg=half_w,
        beta_min_rg=-half_h,
        beta_max_rg=half_h,
        is_distant_observer=req.distance_rg >= 30.0,
    )

    disk = AccretionDiskModel(
        r_inner_rg=req.r_inner_rg,
        r_outer_rg=req.r_outer_rg,
        orientation=orientation,
        emission_model=em_model,
        power_law_index=req.power_law_index,
        opacity_mode=op_mode,
        optical_depth=req.optical_depth,
    )
    return mass_kg, camera, disk, cmap


def _package_imaging_response(res, req: ImagingRenderRequest, disk) -> dict:
    return {
        "mass_kg": res.mass_kg,
        "a_star": res.a_star,
        "inclination_deg": req.inclination_deg,
        "nx": res.nx,
        "ny": res.ny,
        "alphas": res.alphas,
        "betas": res.betas,
        "intensity_matrix": res.intensity_matrix,
        "redshift_matrix": res.redshift_matrix,
        "disk_radius_matrix": res.disk_radius_matrix,
        "status_matrix": res.status_matrix,
        "order_matrix": res.order_matrix,
        "direct_intensity_matrix": res.direct_intensity_matrix,
        "lensed_intensity_matrix": res.lensed_intensity_matrix,
        "subring_intensity_matrix": res.subring_intensity_matrix,
        "subring_metrics": res.subring_metrics,
        "rgba_png_base64": res.rgba_png_base64,
        "shadow_pixel_fraction": res.shadow_pixel_fraction,
        "disk_pixel_fraction": res.disk_pixel_fraction,
        "min_frequency_shift": res.min_frequency_shift,
        "max_frequency_shift": res.max_frequency_shift,
        "render_time_seconds": res.render_time_seconds,
        "disk_inner_radius_rg": disk.r_inner_rg,
        "disk_outer_radius_rg": disk.r_outer_rg,
        "disk_orientation": disk.orientation.value,
        "opacity_mode": disk.opacity_mode.value,
        "optical_depth": disk.optical_depth,
    }


class ImagingRayRequest(BaseModel):
    mass: float = Field(10.0, gt=0, description="Black hole mass value")
    unit: str = Field("M_sun", description="Mass unit: 'M_sun', 'M_earth', or 'kg'")
    a_star: float = Field(0.9, ge=-1.0, le=1.0, description="Dimensionless spin parameter")
    alpha_rg: float = Field(..., description="Screen impact parameter alpha / r_g")
    beta_rg: float = Field(..., description="Screen impact parameter beta / r_g")
    inclination_deg: float = Field(75.0, ge=0.0, le=180.0, description="Observer inclination in degrees")
    distance_rg: float = Field(
        50.0,
        ge=25.0,
        le=100.0,
        description="Observer distance in r_g (supported [25, 100] r_g)",
    )
    r_inner_rg: Optional[float] = Field(None, description="Inner disk radius in r_g")
    r_outer_rg: float = Field(20.0, gt=1.0, description="Outer disk radius in r_g")
    disk_orientation: str = Field("prograde", description="'prograde' or 'retrograde'")


@app.post("/api/imaging/render")
def render_imaging(req: ImagingRenderRequest):
    """Render a 2D relativistic image of a Kerr black hole and accretion disk using backward ray tracing."""
    try:
        from backend.physics_engine import render_relativistic_image

        mass_kg, camera, disk, cmap = _parse_imaging_inputs(req)
        res = render_relativistic_image(
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            nx=req.resolution,
            ny=req.resolution,
            colormap=cmap,
            generate_png=True,
        )

        return _package_imaging_response(res, req, disk)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/imaging/subring-analysis")
def get_subring_analysis(req: ImagingRenderRequest):
    """Compute and return detailed photon sub-ring metrics and cross-sectional intensity profiles."""
    try:
        from backend.physics_engine import render_relativistic_image

        mass_kg, camera, disk, cmap = _parse_imaging_inputs(req)
        res = render_relativistic_image(
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            nx=req.resolution,
            ny=req.resolution,
            colormap=cmap,
            generate_png=False,
        )
        return res.subring_metrics
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/imaging/ray")
def inspect_imaging_ray(req: ImagingRayRequest):
    """Trace and return a comprehensive scientific breakdown for a single screen pixel ray."""
    try:
        from backend.physics_engine import (
            AccretionDiskModel,
            BlackHoleCalculator,
            CameraModel,
            OrbitOrientation,
            trace_single_imaging_ray,
            validate_supported_observer_distance_rg,
        )

        validate_supported_observer_distance_rg(req.distance_rg)
        calc = BlackHoleCalculator.calculate(req.mass, unit=req.unit)
        mass_kg = calc.mass_kg

        orientation = (
            OrbitOrientation.RETROGRADE
            if req.disk_orientation.lower() == "retrograde"
            else OrbitOrientation.PROGRADE
        )

        incl_rad = math.radians(req.inclination_deg)
        incl_rad = max(1e-4, min(math.pi - 1e-4, incl_rad))

        camera = CameraModel(
            distance_rg=req.distance_rg,
            inclination_rad=incl_rad,
            is_distant_observer=req.distance_rg >= 30.0,
        )
        disk = AccretionDiskModel(
            r_inner_rg=req.r_inner_rg,
            r_outer_rg=req.r_outer_rg,
            orientation=orientation,
        )

        res = trace_single_imaging_ray(
            alpha_rg=req.alpha_rg,
            beta_rg=req.beta_rg,
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
        )

        return {
            "screen_alpha_rg": res.screen_alpha_rg,
            "screen_beta_rg": res.screen_beta_rg,
            "status": res.status.value,
            "xi_bar": res.xi_bar,
            "eta_bar": res.eta_bar,
            "disk_radius_rg": res.disk_radius_rg,
            "disk_azimuth_rad": res.disk_azimuth_rad,
            "frequency_shift_g": res.frequency_shift_g,
            "gravitational_redshift": res.gravitational_redshift,
            "doppler_factor": res.doppler_factor,
            "emitted_flux": res.emitted_flux,
            "emitted_radiance": res.emitted_radiance,
            "observed_bolometric_intensity": res.observed_bolometric_intensity,
            "crossing_count": res.crossing_count,
            "steps": res.steps,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.get("/api/imaging/preview")
def get_imaging_preview(
    mass: float = 10.0,
    unit: str = "M_sun",
    a_star: float = 0.9,
    inclination_deg: float = 75.0,
    colormap: str = "bolometric",
    resolution: int = 36,
):
    """Fast synchronous preview for real-time frontend parameter adjustments."""
    return render_imaging(
        ImagingRenderRequest(
            mass=mass,
            unit=unit,
            a_star=a_star,
            inclination_deg=inclination_deg,
            colormap=colormap,
            resolution=min(48, max(24, resolution)),
        )
    )


# ==============================================================================
# BOUNDED BACKGROUND RENDERING JOB SYSTEM
# ==============================================================================

MAX_CONCURRENT_JOBS = 2
MAX_JOB_RESOLUTION = 128

JOBS_LOCK = threading.Lock()
RENDERING_JOBS: dict[str, dict] = {}


def _run_rendering_job(job_id: str, req: ImagingRenderRequest) -> None:
    try:
        with JOBS_LOCK:
            if job_id not in RENDERING_JOBS or RENDERING_JOBS[job_id]["status"] == "CANCELLED":
                return
            RENDERING_JOBS[job_id]["status"] = "RUNNING"
            cancel_token: threading.Event = RENDERING_JOBS[job_id]["cancel_token"]

        def progress_cb(fraction: float) -> None:
            with JOBS_LOCK:
                if job_id in RENDERING_JOBS and RENDERING_JOBS[job_id]["status"] != "CANCELLED":
                    RENDERING_JOBS[job_id]["progress"] = round(fraction, 3)

        from backend.physics_engine import render_relativistic_image

        mass_kg, camera, disk, cmap = _parse_imaging_inputs(req)

        res = render_relativistic_image(
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            nx=req.resolution,
            ny=req.resolution,
            colormap=cmap,
            generate_png=True,
            progress_callback=progress_cb,
            cancel_token=cancel_token,
        )

        payload = _package_imaging_response(res, req, disk)

        with JOBS_LOCK:
            if job_id in RENDERING_JOBS and RENDERING_JOBS[job_id]["status"] != "CANCELLED":
                RENDERING_JOBS[job_id]["status"] = "COMPLETED"
                RENDERING_JOBS[job_id]["progress"] = 1.0
                RENDERING_JOBS[job_id]["result"] = payload
    except InterruptedError:
        with JOBS_LOCK:
            if job_id in RENDERING_JOBS:
                RENDERING_JOBS[job_id]["status"] = "CANCELLED"
                RENDERING_JOBS[job_id]["result"] = None
                RENDERING_JOBS[job_id]["error"] = "Cancelled by user."
    except Exception as exc:
        with JOBS_LOCK:
            if job_id in RENDERING_JOBS:
                RENDERING_JOBS[job_id]["status"] = "FAILED"
                RENDERING_JOBS[job_id]["result"] = None
                RENDERING_JOBS[job_id]["error"] = str(exc)


@app.post("/api/imaging/jobs")
def create_imaging_job(req: ImagingRenderRequest):
    """Enqueue a bounded asynchronous ray-tracing render job with progress tracking."""
    if req.resolution > MAX_JOB_RESOLUTION:
        raise HTTPException(
            status_code=400,
            detail=f"Requested resolution {req.resolution} exceeds maximum allowed {MAX_JOB_RESOLUTION}."
        )

    with JOBS_LOCK:
        active_count = sum(
            1 for j in RENDERING_JOBS.values()
            if j["status"] in ("PENDING", "RUNNING")
        )
        if active_count >= MAX_CONCURRENT_JOBS:
            raise HTTPException(
                status_code=429,
                detail=f"Too many concurrent rendering jobs ({active_count}/{MAX_CONCURRENT_JOBS}). Please wait for current render to finish."
            )

        # Evict old completed/failed/cancelled jobs if dictionary grows to preserve memory
        if len(RENDERING_JOBS) > 15:
            finished = [k for k, v in RENDERING_JOBS.items() if v["status"] in ("COMPLETED", "FAILED", "CANCELLED")]
            for k in finished[:len(finished) - 5]:
                # Free result matrices before dropping
                RENDERING_JOBS[k]["result"] = None
                del RENDERING_JOBS[k]

        job_id = uuid.uuid4().hex[:12]
        cancel_token = threading.Event()
        RENDERING_JOBS[job_id] = {
            "job_id": job_id,
            "status": "PENDING",
            "progress": 0.0,
            "created_at": time.time(),
            "cancel_token": cancel_token,
            "result": None,
            "error": None,
        }

    thread = threading.Thread(
        target=_run_rendering_job,
        args=(job_id, req),
        daemon=True,
    )
    thread.start()

    return {"job_id": job_id, "status": "PENDING", "progress": 0.0}


@app.get("/api/imaging/jobs/{job_id}")
def get_imaging_job(job_id: str):
    """Query progress and result of an asynchronous ray-tracing job."""
    with JOBS_LOCK:
        job = RENDERING_JOBS.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found.")
        return {
            "job_id": job["job_id"],
            "status": job["status"],
            "progress": job["progress"],
            "result": job["result"],
            "error": job["error"],
        }


@app.delete("/api/imaging/jobs/{job_id}")
def cancel_imaging_job(job_id: str):
    """Cooperatively cancel and release resources for an asynchronous ray-tracing job."""
    with JOBS_LOCK:
        job = RENDERING_JOBS.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found.")
        # Trigger cooperative cancellation token
        if "cancel_token" in job:
            job["cancel_token"].set()
        job["status"] = "CANCELLED"
        # Immediately dereference large 2D matrices
        job["result"] = None
        job["error"] = "Cancelled by user."
        return {"job_id": job_id, "status": "CANCELLED"}


# ==============================================================================
# DAY 16: RELATIVISTIC SPECTRAL IMAGING & DOPPLER SPECTROSCOPY
# ==============================================================================

class SpectralRenderRequest(BaseModel):
    mass: float = Field(10.0, gt=0, description="Black hole mass value")
    unit: str = Field("M_sun", description="Mass unit: 'M_sun', 'M_earth', or 'kg'")
    a_star: float = Field(0.9, ge=-1.0, le=1.0, description="Dimensionless spin parameter in [-1.0, 1.0]")
    inclination_deg: float = Field(75.0, gt=0.0, lt=180.0, description="Observer inclination in degrees (0, 180)")
    distance_rg: float = Field(
        50.0,
        ge=25.0,
        le=100.0,
        description="Observer distance in gravitational radii r_g (supported [25, 100] r_g)",
    )
    r_inner_rg: Optional[float] = Field(None, gt=0, description="Inner disk radius in r_g (None = auto Kerr ISCO)")
    r_outer_rg: float = Field(20.0, gt=1.0, description="Outer disk radius in r_g")
    disk_orientation: str = Field("prograde", description="'prograde' or 'retrograde'")
    emission_model: str = Field("novikov_thorne", description="'novikov_thorne', 'power_law', or 'uniform'")
    power_law_index: float = Field(3.0, ge=0.5, le=8.0, description="Radial power-law index")
    opacity_mode: str = Field("opaque", description="'opaque', 'optically_thin', or 'semi_transparent'")
    optical_depth: float = Field(1.0, ge=0.0, le=100.0, description="Optical depth tau for semi_transparent mode")
    rest_energy_kev: float = Field(6.4, gt=0.0, description="Rest-frame line energy E_0 in keV (e.g. Fe K-alpha 6.4 keV)")
    line_width_kev: float = Field(0.08, gt=0.0, description="Gaussian line width sigma_E in keV (> 0)")
    line_amplitude: float = Field(1.0, ge=0.0, description="Line emission normalization weight")
    continuum_amplitude: float = Field(0.15, ge=0.0, description="Optional power-law continuum weight")
    continuum_index: float = Field(1.0, ge=-5.0, le=10.0, description="Power-law continuum index alpha_c")
    bolometric_consistent: bool = Field(True, description="Normalize line profile so integral matches Day 15 Lambertian radiance")
    energy_min_kev: float = Field(2.0, gt=0.0, description="Observed spectrum lower energy bound in keV")
    energy_max_kev: float = Field(9.0, gt=0.0, description="Observed spectrum upper energy bound in keV")
    active_energy_kev: Optional[float] = Field(None, gt=0.0, description="Active observed energy slice in keV")
    num_bins: int = Field(41, ge=5, le=81, description="Number of frequency bins in spectral cube [5, 81]")
    resolution: int = Field(32, ge=16, le=96, description="Spatial grid resolution nx=ny in [16, 96]")
    fov_scale: float = Field(1.0, gt=0.1, le=4.0, description="Field-of-view scale factor")


class SpectralRayRequest(SpectralRenderRequest):
    alpha_rg: float = Field(..., description="Screen impact parameter alpha / r_g")
    beta_rg: float = Field(..., description="Screen impact parameter beta / r_g")


def _parse_spectral_inputs(req: SpectralRenderRequest):
    from backend.physics_engine import (
        AccretionDiskModel,
        BlackHoleCalculator,
        CameraModel,
        DiskEmissionModel,
        DiskOpacityMode,
        OrbitOrientation,
        SpectralBandConfig,
        SpectralLineModel,
        energy_kev_to_frequency_hz,
        validate_observer_against_ergosphere,
        validate_supported_observer_distance_rg,
    )

    for fname in (
        "mass", "a_star", "inclination_deg", "distance_rg", "r_outer_rg",
        "power_law_index", "optical_depth", "rest_energy_kev", "line_width_kev",
        "line_amplitude", "continuum_amplitude", "continuum_index",
        "energy_min_kev", "energy_max_kev", "fov_scale",
    ):
        val = getattr(req, fname)
        if not math.isfinite(val):
            raise ValueError(f"{fname} must be finite, got {val}.")
    if req.r_inner_rg is not None and not math.isfinite(req.r_inner_rg):
        raise ValueError("r_inner_rg must be finite.")
    if req.active_energy_kev is not None and not math.isfinite(req.active_energy_kev):
        raise ValueError("active_energy_kev must be finite.")
    if req.energy_min_kev >= req.energy_max_kev:
        raise ValueError("energy_min_kev must be strictly less than energy_max_kev.")
    if req.line_amplitude + req.continuum_amplitude <= 0.0:
        raise ValueError("At least one of line_amplitude or continuum_amplitude must be > 0.")

    calc = BlackHoleCalculator.calculate(req.mass, unit=req.unit)
    mass_kg = calc.mass_kg

    incl_rad = math.radians(req.inclination_deg)
    validate_observer_against_ergosphere(req.distance_rg, incl_rad, req.a_star)
    validate_supported_observer_distance_rg(req.distance_rg)

    orientation = (
        OrbitOrientation.RETROGRADE
        if req.disk_orientation.lower() == "retrograde"
        else OrbitOrientation.PROGRADE
    )
    em_model = DiskEmissionModel.NOVIKOV_THORNE
    if req.emission_model.lower() == "power_law":
        em_model = DiskEmissionModel.POWER_LAW
    elif req.emission_model.lower() == "uniform":
        em_model = DiskEmissionModel.UNIFORM

    op_mode = DiskOpacityMode.OPAQUE
    if req.opacity_mode.lower() == "optically_thin":
        op_mode = DiskOpacityMode.OPTICALLY_THIN
    elif req.opacity_mode.lower() == "semi_transparent":
        op_mode = DiskOpacityMode.SEMI_TRANSPARENT

    half_w = 12.0 * req.fov_scale
    half_h = half_w * (10.0 / 12.0)

    camera = CameraModel(
        distance_rg=req.distance_rg,
        inclination_rad=incl_rad,
        alpha_min_rg=-half_w,
        alpha_max_rg=half_w,
        beta_min_rg=-half_h,
        beta_max_rg=half_h,
        is_distant_observer=req.distance_rg >= 30.0,
    )
    disk = AccretionDiskModel(
        r_inner_rg=req.r_inner_rg,
        r_outer_rg=req.r_outer_rg,
        orientation=orientation,
        emission_model=em_model,
        power_law_index=req.power_law_index,
        opacity_mode=op_mode,
        optical_depth=req.optical_depth,
    )
    line_model = SpectralLineModel(
        rest_frequency_hz=energy_kev_to_frequency_hz(req.rest_energy_kev),
        line_width_hz=energy_kev_to_frequency_hz(req.line_width_kev),
        line_amplitude=req.line_amplitude,
        continuum_amplitude=req.continuum_amplitude,
        continuum_index=req.continuum_index,
        bolometric_consistent=req.bolometric_consistent,
    )
    active_hz = (
        energy_kev_to_frequency_hz(req.active_energy_kev)
        if req.active_energy_kev is not None
        else None
    )
    band = SpectralBandConfig(
        freq_min_hz=energy_kev_to_frequency_hz(req.energy_min_kev),
        freq_max_hz=energy_kev_to_frequency_hz(req.energy_max_kev),
        num_bins=req.num_bins,
        active_frequency_hz=active_hz,
    )
    return mass_kg, camera, disk, line_model, band


def _package_spectral_response(res, include_cube: bool = True) -> dict:
    payload = {
        "mass_kg": res.mass_kg,
        "a_star": res.a_star,
        "inclination_deg": res.inclination_deg,
        "distance_rg": res.distance_rg,
        "nx": res.nx,
        "ny": res.ny,
        "num_bins": res.num_bins,
        "alphas": res.alphas,
        "betas": res.betas,
        "frequencies_hz": res.frequencies_hz,
        "energies_kev": res.energies_kev,
        "wavelengths_angstrom": res.wavelengths_angstrom,
        "active_bin_index": res.active_bin_index,
        "active_frequency_hz": res.active_frequency_hz,
        "active_energy_kev": res.active_energy_kev,
        "redshift_matrix": res.redshift_matrix,
        "disk_radius_matrix": res.disk_radius_matrix,
        "status_matrix": res.status_matrix,
        "order_matrix": res.order_matrix,
        "integrated_bolometric_matrix": res.integrated_bolometric_matrix,
        "bolometric_model_matrix": res.bolometric_model_matrix,
        "flux_density_spectrum": res.flux_density_spectrum,
        "screen_flux_spectrum": res.screen_flux_spectrum,
        "direct_flux_spectrum": res.direct_flux_spectrum,
        "lensed_flux_spectrum": res.lensed_flux_spectrum,
        "subring_flux_spectrum": res.subring_flux_spectrum,
        "integrated_observed_flux": res.integrated_observed_flux,
        "peak_observed_energy_kev": res.peak_observed_energy_kev,
        "min_frequency_shift": res.min_frequency_shift,
        "max_frequency_shift": res.max_frequency_shift,
        "red_wing_flux_fraction": res.red_wing_flux_fraction,
        "blue_wing_flux_fraction": res.blue_wing_flux_fraction,
        "shadow_pixel_fraction": res.shadow_pixel_fraction,
        "disk_pixel_fraction": res.disk_pixel_fraction,
        "solid_angle_pixel_sr": res.solid_angle_pixel_sr,
        "render_time_seconds": res.render_time_seconds,
        "active_slice_png_base64": res.active_slice_png_base64,
        "redshift_map_png_base64": res.redshift_map_png_base64,
        "line_model": {
            "line_name": res.line_model.line_name,
            "rest_frequency_hz": res.line_model.rest_frequency_hz,
            "line_width_hz": res.line_model.line_width_hz,
            "line_amplitude": res.line_model.line_amplitude,
            "continuum_amplitude": res.line_model.continuum_amplitude,
            "continuum_index": res.line_model.continuum_index,
            "bolometric_consistent": res.line_model.bolometric_consistent,
        },
    }
    if include_cube:
        payload["spectral_cube"] = res.spectral_cube
    return payload


@app.post("/api/spectral/render")
def render_spectral(req: SpectralRenderRequest):
    """Render a frequency-resolved 3D spectral cube and observer-frame spectrum."""
    try:
        from backend.physics_engine import render_spectral_cube

        mass_kg, camera, disk, line_model, band = _parse_spectral_inputs(req)
        res = render_spectral_cube(
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            line_model=line_model,
            band=band,
            nx=req.resolution,
            ny=req.resolution,
            generate_png=True,
        )
        return _package_spectral_response(res, include_cube=True)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/spectral/spectrum")
def compute_integrated_spectrum(req: SpectralRenderRequest):
    """Compute the solid-angle-integrated observer-frame spectrum without returning the 3D cube."""
    try:
        from backend.physics_engine import render_spectral_cube

        mass_kg, camera, disk, line_model, band = _parse_spectral_inputs(req)
        res = render_spectral_cube(
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            line_model=line_model,
            band=band,
            nx=req.resolution,
            ny=req.resolution,
            generate_png=False,
        )
        return _package_spectral_response(res, include_cube=False)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/spectral/ray")
def inspect_spectral_ray(req: SpectralRayRequest):
    """Inspect single-pixel relativistic spectrum, shifted peak energy, and Liouville invariant."""
    try:
        from backend.physics_engine import trace_spectral_ray

        if not (math.isfinite(req.alpha_rg) and math.isfinite(req.beta_rg)):
            raise ValueError("alpha_rg and beta_rg must be finite.")
        mass_kg, camera, disk, line_model, band = _parse_spectral_inputs(req)
        res = trace_spectral_ray(
            alpha_rg=req.alpha_rg,
            beta_rg=req.beta_rg,
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            line_model=line_model,
            band=band,
        )
        ray = res.ray_result
        return {
            "screen_alpha_rg": ray.screen_alpha_rg,
            "screen_beta_rg": ray.screen_beta_rg,
            "status": ray.status.value,
            "disk_radius_rg": ray.disk_radius_rg,
            "frequency_shift_g": ray.frequency_shift_g,
            "gravitational_redshift": ray.gravitational_redshift,
            "doppler_factor": ray.doppler_factor,
            "dominant_order": ray.dominant_order,
            "crossing_count": ray.crossing_count,
            "energies_kev": res.energies_kev,
            "wavelengths_angstrom": res.wavelengths_angstrom,
            "total_specific_intensity": res.total_specific_intensity,
            "direct_specific_intensity": res.direct_specific_intensity,
            "lensed_specific_intensity": res.lensed_specific_intensity,
            "subring_specific_intensity": res.subring_specific_intensity,
            "shifted_line_peak_hz": res.shifted_line_peak_hz,
            "shifted_line_peak_kev": res.shifted_line_peak_kev,
            "shifted_line_width_hz": res.shifted_line_width_hz,
            "integrated_bolometric_from_spectrum": res.integrated_bolometric_from_spectrum,
            "observed_bolometric_intensity": ray.observed_bolometric_intensity,
            "liouville_invariant_residual": res.liouville_invariant_residual,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






def _run_spectral_job(job_id: str, req: SpectralRenderRequest) -> None:
    try:
        with JOBS_LOCK:
            if job_id not in RENDERING_JOBS or RENDERING_JOBS[job_id]["status"] == "CANCELLED":
                return
            RENDERING_JOBS[job_id]["status"] = "RUNNING"
            cancel_token: threading.Event = RENDERING_JOBS[job_id]["cancel_token"]

        def progress_cb(fraction: float) -> None:
            with JOBS_LOCK:
                if job_id in RENDERING_JOBS and RENDERING_JOBS[job_id]["status"] != "CANCELLED":
                    RENDERING_JOBS[job_id]["progress"] = round(fraction, 3)

        from backend.physics_engine import render_spectral_cube

        mass_kg, camera, disk, line_model, band = _parse_spectral_inputs(req)
        res = render_spectral_cube(
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            line_model=line_model,
            band=band,
            nx=req.resolution,
            ny=req.resolution,
            generate_png=True,
            progress_callback=progress_cb,
            cancel_token=cancel_token,
        )
        payload = _package_spectral_response(res, include_cube=True)
        with JOBS_LOCK:
            if job_id in RENDERING_JOBS and RENDERING_JOBS[job_id]["status"] != "CANCELLED":
                RENDERING_JOBS[job_id]["status"] = "COMPLETED"
                RENDERING_JOBS[job_id]["progress"] = 1.0
                RENDERING_JOBS[job_id]["result"] = payload
    except InterruptedError:
        with JOBS_LOCK:
            if job_id in RENDERING_JOBS:
                RENDERING_JOBS[job_id]["status"] = "CANCELLED"
                RENDERING_JOBS[job_id]["result"] = None
                RENDERING_JOBS[job_id]["error"] = "Cancelled by user."
    except Exception as exc:
        with JOBS_LOCK:
            if job_id in RENDERING_JOBS:
                RENDERING_JOBS[job_id]["status"] = "FAILED"
                RENDERING_JOBS[job_id]["result"] = None
                RENDERING_JOBS[job_id]["error"] = str(exc)


@app.post("/api/spectral/jobs")
def create_spectral_job(req: SpectralRenderRequest):
    """Enqueue a bounded asynchronous Day 16 spectral cube ray-tracing job."""
    try:
        _parse_spectral_inputs(req)
        if req.resolution * req.resolution * req.num_bins > 400_000:
            raise ValueError("Requested resolution^2 * num_bins exceeds bounded voxel limit (400,000).")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))





    with JOBS_LOCK:
        active_count = sum(1 for j in RENDERING_JOBS.values() if j["status"] in ("PENDING", "RUNNING"))
        if active_count >= MAX_CONCURRENT_JOBS:
            raise HTTPException(
                status_code=429,
                detail=f"Too many concurrent rendering jobs ({active_count}/{MAX_CONCURRENT_JOBS}).",
            )
        job_id = uuid.uuid4().hex[:12]
        cancel_token = threading.Event()
        RENDERING_JOBS[job_id] = {
            "job_id": job_id,
            "status": "PENDING",
            "progress": 0.0,
            "created_at": time.time(),
            "cancel_token": cancel_token,
            "result": None,
            "error": None,
        }

    thread = threading.Thread(target=_run_spectral_job, args=(job_id, req), daemon=True)
    thread.start()
    return {"job_id": job_id, "status": "PENDING", "progress": 0.0}


@app.get("/api/spectral/jobs/{job_id}")
def get_spectral_job(job_id: str):
    """Query progress and result of an asynchronous Day 16 spectral job."""
    return get_imaging_job(job_id)


@app.delete("/api/spectral/jobs/{job_id}")
def cancel_spectral_job(job_id: str):
    """Cancel an asynchronous Day 16 spectral job and release memory."""
    return cancel_imaging_job(job_id)


# ==============================================================================
# DAY 17: POLARIZED RELATIVISTIC IMAGING & GRAVITATIONAL POLARIZATION TRANSPORT
# ==============================================================================

class PolarizationRenderRequest(BaseModel):
    mass: float = Field(10.0, gt=0, description="Black hole mass value")
    unit: str = Field("M_sun", description="Mass unit: 'M_sun', 'M_earth', or 'kg'")
    a_star: float = Field(0.9, ge=-1.0, le=1.0, description="Dimensionless spin parameter in [-1.0, 1.0]")
    inclination_deg: float = Field(75.0, gt=0.0, lt=180.0, description="Observer inclination in degrees (0, 180)")
    distance_rg: float = Field(
        50.0,
        ge=25.0,
        le=100.0,
        description="Observer radial distance in gravitational radii r_g (supported [25, 100] r_g)",
    )
    r_inner_rg: Optional[float] = Field(None, gt=0, description="Inner disk radius in r_g (None = auto Kerr ISCO)")
    r_outer_rg: float = Field(18.0, gt=1.0, description="Outer disk radius in r_g")
    disk_orientation: str = Field("prograde", description="'prograde' or 'retrograde'")
    emission_model: str = Field("novikov_thorne", description="'novikov_thorne', 'power_law', or 'uniform'")
    power_law_index: float = Field(3.0, ge=0.5, le=8.0, description="Radial power-law index")
    opacity_mode: str = Field("opaque", description="'opaque', 'optically_thin', or 'semi_transparent'")
    optical_depth: float = Field(1.0, ge=0.0, le=100.0, description="Optical depth tau for semi_transparent mode")
    polarization_geometry: str = Field("toroidal", description="'toroidal', 'radial', 'vertical', or 'scattering'")
    polarization_fraction: float = Field(0.5, ge=0.0, le=1.0, description="Local emitted linear polarization degree [0, 1]")
    evpa_offset_rad: float = Field(0.0, description="Local rest-frame EVPA rotation offset in radians")
    resolution: int = Field(24, ge=16, le=64, description="Polarized spatial grid resolution nx=ny in [16, 64]")
    fov_scale: float = Field(1.2, gt=0.1, le=4.0, description="Field-of-view scale factor")


class PolarizationRayRequest(PolarizationRenderRequest):
    alpha_rg: float = Field(..., description="Screen impact parameter alpha / r_g")
    beta_rg: float = Field(..., description="Screen impact parameter beta / r_g")


def _parse_polarization_inputs(req: PolarizationRenderRequest):
    from backend.physics_engine import (
        AccretionDiskModel,
        BlackHoleCalculator,
        CameraModel,
        DiskEmissionModel,
        DiskOpacityMode,
        OrbitOrientation,
        PolarizationEmissionGeometry,
        PolarizationEmissionModel,
        validate_observer_against_ergosphere,
        validate_supported_observer_distance_rg,
    )

    for fname in (
        "mass", "a_star", "inclination_deg", "distance_rg", "r_outer_rg",
        "power_law_index", "optical_depth", "polarization_fraction", "evpa_offset_rad", "fov_scale",
    ):
        val = getattr(req, fname)
        if not math.isfinite(val):
            raise ValueError(f"{fname} must be finite, got {val}.")
    if req.r_inner_rg is not None and not math.isfinite(req.r_inner_rg):
        raise ValueError("r_inner_rg must be finite.")

    calc = BlackHoleCalculator.calculate(req.mass, unit=req.unit)
    mass_kg = calc.mass_kg
    incl_rad = math.radians(req.inclination_deg)
    validate_observer_against_ergosphere(req.distance_rg, incl_rad, req.a_star)
    validate_supported_observer_distance_rg(req.distance_rg)

    orientation = (
        OrbitOrientation.RETROGRADE
        if req.disk_orientation.lower() == "retrograde"
        else OrbitOrientation.PROGRADE
    )
    em_model = DiskEmissionModel.NOVIKOV_THORNE
    if req.emission_model.lower() == "power_law":
        em_model = DiskEmissionModel.POWER_LAW
    elif req.emission_model.lower() == "uniform":
        em_model = DiskEmissionModel.UNIFORM

    op_mode = DiskOpacityMode.OPAQUE
    if req.opacity_mode.lower() == "optically_thin":
        op_mode = DiskOpacityMode.OPTICALLY_THIN
    elif req.opacity_mode.lower() == "semi_transparent":
        op_mode = DiskOpacityMode.SEMI_TRANSPARENT

    geom_map = {
        "toroidal": PolarizationEmissionGeometry.SYNCHROTRON_TOROIDAL,
        "radial": PolarizationEmissionGeometry.SYNCHROTRON_RADIAL,
        "vertical": PolarizationEmissionGeometry.SYNCHROTRON_VERTICAL,
        "scattering": PolarizationEmissionGeometry.CHANDRASEKHAR_SLAB,
    }
    geom_key = req.polarization_geometry.lower()
    if geom_key not in geom_map:
        raise ValueError(
            f"Unsupported polarization_geometry '{req.polarization_geometry}'. Must be one of {list(geom_map.keys())}."
        )

    half_w = 12.0 * req.fov_scale
    half_h = half_w * (10.0 / 12.0)

    camera = CameraModel(
        distance_rg=req.distance_rg,
        inclination_rad=incl_rad,
        alpha_min_rg=-half_w,
        alpha_max_rg=half_w,
        beta_min_rg=-half_h,
        beta_max_rg=half_h,
        is_distant_observer=req.distance_rg >= 30.0,
    )
    disk = AccretionDiskModel(
        r_inner_rg=req.r_inner_rg,
        r_outer_rg=req.r_outer_rg,
        orientation=orientation,
        emission_model=em_model,
        power_law_index=req.power_law_index,
        opacity_mode=op_mode,
        optical_depth=req.optical_depth,
    )
    emission_pol = PolarizationEmissionModel(
        geometry=geom_map[geom_key],
        polarization_fraction=req.polarization_fraction,
        evpa_offset_rad=req.evpa_offset_rad,
    )
    return mass_kg, camera, disk, emission_pol


def _package_polarized_response(res) -> dict:
    return {
        "mass_kg": res.mass_kg,
        "a_star": res.a_star,
        "inclination_deg": res.inclination_deg,
        "distance_rg": res.distance_rg,
        "nx": res.nx,
        "ny": res.ny,
        "alphas": res.alphas,
        "betas": res.betas,
        "stokes_i_matrix": res.stokes_i_matrix,
        "stokes_q_matrix": res.stokes_q_matrix,
        "stokes_u_matrix": res.stokes_u_matrix,
        "polarization_fraction_matrix": res.polarization_fraction_matrix,
        "evpa_rad_matrix": res.evpa_rad_matrix,
        "evpa_deg_matrix": res.evpa_deg_matrix,
        "redshift_matrix": res.redshift_matrix,
        "disk_radius_matrix": res.disk_radius_matrix,
        "status_matrix": res.status_matrix,
        "order_matrix": res.order_matrix,
        "integrated_stokes_i": res.integrated_stokes_i,
        "integrated_stokes_q": res.integrated_stokes_q,
        "integrated_stokes_u": res.integrated_stokes_u,
        "net_polarization_fraction": res.net_polarization_fraction,
        "net_evpa_deg": res.net_evpa_deg,
        "shadow_pixel_fraction": res.shadow_pixel_fraction,
        "disk_pixel_fraction": res.disk_pixel_fraction,
        "max_transport_orthogonality_error": res.max_transport_orthogonality_error,
        "max_transport_norm_error": res.max_transport_norm_error,
        "invalid_disk_transport_count": res.invalid_disk_transport_count,
        "render_time_seconds": res.render_time_seconds,
        "intensity_png_base64": res.intensity_png_base64,
        "pol_fraction_png_base64": res.pol_fraction_png_base64,
        "evpa_png_base64": res.evpa_png_base64,
        "emission_pol": {
            "geometry": res.emission_pol.geometry.value,
            "polarization_fraction": res.emission_pol.polarization_fraction,
            "evpa_offset_rad": res.emission_pol.evpa_offset_rad,
        },
    }


@app.post("/api/polarization/ray")
def inspect_polarized_ray(req: PolarizationRayRequest):
    """Trace a single null geodesic with covariant parallel transport of linear polarization."""
    try:
        from backend.physics_engine import trace_polarized_ray

        if not (math.isfinite(req.alpha_rg) and math.isfinite(req.beta_rg)):
            raise ValueError("alpha_rg and beta_rg must be finite.")
        mass_kg, camera, disk, emission_pol = _parse_polarization_inputs(req)
        res = trace_polarized_ray(
            alpha_rg=req.alpha_rg,
            beta_rg=req.beta_rg,
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            emission_pol=emission_pol,
        )
        return {
            "screen_alpha_rg": res.screen_alpha_rg,
            "screen_beta_rg": res.screen_beta_rg,
            "status": res.status.value,
            "disk_radius_rg": res.disk_radius_rg,
            "frequency_shift_g": res.frequency_shift_g,
            "dominant_order": res.dominant_order,
            "crossing_count": res.crossing_count,
            "stokes_i": res.stokes_i,
            "stokes_q": res.stokes_q,
            "stokes_u": res.stokes_u,
            "polarization_fraction": res.polarization_fraction,
            "evpa_rad": res.evpa_rad,
            "evpa_deg": res.evpa_deg,
            "max_orthogonality_error": res.max_orthogonality_error,
            "max_norm_error": res.max_norm_error,
            "walker_penrose_residual": res.walker_penrose_residual,
            "transport_valid": res.transport_valid,
            "steps": res.steps,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/polarization/render")
def render_polarized(req: PolarizationRenderRequest):
    """Synthesize a 2D Stokes (I, Q, U) relativistic polarization image."""
    try:
        from backend.physics_engine import render_polarized_image

        mass_kg, camera, disk, emission_pol = _parse_polarization_inputs(req)
        res = render_polarized_image(
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            emission_pol=emission_pol,
            nx=req.resolution,
            ny=req.resolution,
            generate_png=True,
        )
        return _package_polarized_response(res)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






def _run_polarization_job(job_id: str, req: PolarizationRenderRequest) -> None:
    try:
        with JOBS_LOCK:
            if job_id not in RENDERING_JOBS or RENDERING_JOBS[job_id]["status"] == "CANCELLED":
                return
            RENDERING_JOBS[job_id]["status"] = "RUNNING"
            cancel_token: threading.Event = RENDERING_JOBS[job_id]["cancel_token"]

        def progress_cb(fraction: float) -> None:
            with JOBS_LOCK:
                if job_id in RENDERING_JOBS and RENDERING_JOBS[job_id]["status"] != "CANCELLED":
                    RENDERING_JOBS[job_id]["progress"] = round(fraction, 3)

        from backend.physics_engine import render_polarized_image

        mass_kg, camera, disk, emission_pol = _parse_polarization_inputs(req)
        res = render_polarized_image(
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            emission_pol=emission_pol,
            nx=req.resolution,
            ny=req.resolution,
            generate_png=True,
            progress_callback=progress_cb,
            cancel_token=cancel_token,
        )
        payload = _package_polarized_response(res)
        with JOBS_LOCK:
            if job_id in RENDERING_JOBS and RENDERING_JOBS[job_id]["status"] != "CANCELLED":
                RENDERING_JOBS[job_id]["status"] = "COMPLETED"
                RENDERING_JOBS[job_id]["progress"] = 1.0
                RENDERING_JOBS[job_id]["result"] = payload
    except InterruptedError:
        with JOBS_LOCK:
            if job_id in RENDERING_JOBS:
                RENDERING_JOBS[job_id]["status"] = "CANCELLED"
                RENDERING_JOBS[job_id]["result"] = None
                RENDERING_JOBS[job_id]["error"] = "Cancelled by user."
    except Exception as exc:
        with JOBS_LOCK:
            if job_id in RENDERING_JOBS:
                RENDERING_JOBS[job_id]["status"] = "FAILED"
                RENDERING_JOBS[job_id]["result"] = None
                RENDERING_JOBS[job_id]["error"] = str(exc)


@app.post("/api/polarization/jobs")
def create_polarization_job(req: PolarizationRenderRequest):
    """Enqueue a bounded asynchronous Day 17 polarized imaging job."""
    try:
        _parse_polarization_inputs(req)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))





    with JOBS_LOCK:
        active_count = sum(1 for j in RENDERING_JOBS.values() if j["status"] in ("PENDING", "RUNNING"))
        if active_count >= MAX_CONCURRENT_JOBS:
            raise HTTPException(
                status_code=429,
                detail=f"Too many concurrent rendering jobs ({active_count}/{MAX_CONCURRENT_JOBS}).",
            )
        job_id = uuid.uuid4().hex[:12]
        cancel_token = threading.Event()
        RENDERING_JOBS[job_id] = {
            "job_id": job_id,
            "status": "PENDING",
            "progress": 0.0,
            "created_at": time.time(),
            "cancel_token": cancel_token,
            "result": None,
            "error": None,
        }

    thread = threading.Thread(target=_run_polarization_job, args=(job_id, req), daemon=True)
    thread.start()
    return {"job_id": job_id, "status": "PENDING", "progress": 0.0}


@app.get("/api/polarization/jobs/{job_id}")
def get_polarization_job(job_id: str):
    """Query progress and result of an asynchronous Day 17 polarized imaging job."""
    return get_imaging_job(job_id)


@app.delete("/api/polarization/jobs/{job_id}")
def cancel_polarization_job(job_id: str):
    """Cancel an asynchronous Day 17 polarized imaging job and release memory."""
    return cancel_imaging_job(job_id)


# ==============================================================================
# DAY 18: MAGNETIZED PLASMA, FARADAY ROTATION & CONVERSION ENDPOINTS
# ==============================================================================

class PlasmaRenderRequest(PolarizationRenderRequest):
    mass: float = Field(4.15e6, gt=0.0, description="Black hole mass (defaults to Sgr A* scale 4.15e6 M_sun)")
    electron_density_cm3: float = Field(5.0e5, ge=0.0, le=1.0e15, description="Reference electron density [cm^-3]")
    electron_temperature_k: float = Field(4.0e10, ge=0.0, le=1.0e13, description="Reference electron temperature [K]")
    magnetic_field_gauss: float = Field(25.0, ge=-1.0e8, le=1.0e8, description="Reference signed magnetic field [G]")
    magnetic_geometry: str = Field(
        "helical",
        description="'toroidal', 'radial', 'vertical', 'helical', or 'line_of_sight'",
    )
    helical_pitch_deg: float = Field(45.0, ge=-90.0, le=90.0, description="Helical field pitch angle [deg]")
    plasma_distribution: str = Field(
        "power_law_torus",
        description="'power_law_torus' or 'uniform_shell'",
    )
    plasma_approximation: str = Field(
        "thermal_relativistic",
        description="'thermal_relativistic' or 'cold_plasma'",
    )
    observing_frequency_ghz: float = Field(
        230.0,
        gt=1.0e-3,
        le=1.0e9,
        description="Observer-frame frequency [GHz] (must stay in weakly dispersive regime)",
    )
    enable_faraday_rotation: bool = Field(True, description="Enable Faraday rotation (rho_V)")
    enable_faraday_conversion: bool = Field(True, description="Enable Faraday conversion (rho_Q)")


class PlasmaRayRequest(PlasmaRenderRequest):
    alpha_rg: float = Field(..., description="Screen impact parameter alpha / r_g")
    beta_rg: float = Field(..., description="Screen impact parameter beta / r_g")


def _parse_plasma_inputs(req: PlasmaRenderRequest):
    from backend.physics_engine import (
        MagneticFieldGeometry,
        MagnetizedPlasmaModel,
        PlasmaApproximation,
        PlasmaDistributionProfile,
    )

    mass_kg, camera, disk, emission_pol = _parse_polarization_inputs(req)
    for fname in (
        "electron_density_cm3",
        "electron_temperature_k",
        "magnetic_field_gauss",
        "helical_pitch_deg",
        "observing_frequency_ghz",
    ):
        val = getattr(req, fname)
        if not math.isfinite(val):
            raise ValueError(f"{fname} must be finite, got {val}.")

    b_geom_map = {
        "toroidal": MagneticFieldGeometry.TOROIDAL,
        "radial": MagneticFieldGeometry.RADIAL,
        "vertical": MagneticFieldGeometry.VERTICAL,
        "helical": MagneticFieldGeometry.HELICAL,
        "line_of_sight": MagneticFieldGeometry.LINE_OF_SIGHT,
    }
    b_key = req.magnetic_geometry.lower()
    if b_key not in b_geom_map:
        raise ValueError(
            f"Unsupported magnetic_geometry '{req.magnetic_geometry}'. Must be one of {list(b_geom_map.keys())}."
        )

    dist_map = {
        "power_law_torus": PlasmaDistributionProfile.POWER_LAW_TORUS,
        "uniform_shell": PlasmaDistributionProfile.UNIFORM_SHELL,
    }
    d_key = req.plasma_distribution.lower()
    if d_key not in dist_map:
        raise ValueError(
            f"Unsupported plasma_distribution '{req.plasma_distribution}'. Must be one of {list(dist_map.keys())}."
        )

    approx_map = {
        "thermal_relativistic": PlasmaApproximation.THERMAL_RELATIVISTIC,
        "cold_plasma": PlasmaApproximation.COLD_PLASMA,
    }
    a_key = req.plasma_approximation.lower()
    if a_key not in approx_map:
        raise ValueError(
            f"Unsupported plasma_approximation '{req.plasma_approximation}'. Must be one of {list(approx_map.keys())}."
        )

    plasma = MagnetizedPlasmaModel(
        electron_density_cm3=req.electron_density_cm3,
        electron_temperature_k=req.electron_temperature_k,
        magnetic_field_gauss=req.magnetic_field_gauss,
        magnetic_geometry=b_geom_map[b_key],
        helical_pitch_deg=req.helical_pitch_deg,
        distribution=dist_map[d_key],
        approximation=approx_map[a_key],
        observing_frequency_hz=req.observing_frequency_ghz * 1.0e9,
        enable_faraday_rotation=req.enable_faraday_rotation,
        enable_faraday_conversion=req.enable_faraday_conversion,
    )
    return mass_kg, camera, disk, emission_pol, plasma


def _package_plasma_response(res) -> dict:
    return {
        "mass_kg": res.mass_kg,
        "a_star": res.a_star,
        "inclination_deg": res.inclination_deg,
        "distance_rg": res.distance_rg,
        "nx": res.nx,
        "ny": res.ny,
        "alphas": res.alphas,
        "betas": res.betas,
        "stokes_i_matrix": res.stokes_i_matrix,
        "stokes_q_vacuum_matrix": res.stokes_q_vacuum_matrix,
        "stokes_u_vacuum_matrix": res.stokes_u_vacuum_matrix,
        "stokes_q_plasma_matrix": res.stokes_q_plasma_matrix,
        "stokes_u_plasma_matrix": res.stokes_u_plasma_matrix,
        "stokes_v_plasma_matrix": res.stokes_v_plasma_matrix,
        "polarization_fraction_vacuum_matrix": res.polarization_fraction_vacuum_matrix,
        "polarization_fraction_plasma_matrix": res.polarization_fraction_plasma_matrix,
        "circular_polarization_fraction_matrix": res.circular_polarization_fraction_matrix,
        "evpa_vacuum_deg_matrix": res.evpa_vacuum_deg_matrix,
        "evpa_plasma_deg_matrix": res.evpa_plasma_deg_matrix,
        "faraday_rotation_delta_evpa_deg_matrix": res.faraday_rotation_delta_evpa_deg_matrix,
        "faraday_rotation_depth_matrix": res.faraday_rotation_depth_matrix,
        "faraday_conversion_depth_matrix": res.faraday_conversion_depth_matrix,
        "redshift_matrix": res.redshift_matrix,
        "disk_radius_matrix": res.disk_radius_matrix,
        "status_matrix": res.status_matrix,
        "integrated_stokes_i": res.integrated_stokes_i,
        "integrated_stokes_q_vacuum": res.integrated_stokes_q_vacuum,
        "integrated_stokes_u_vacuum": res.integrated_stokes_u_vacuum,
        "integrated_stokes_q_plasma": res.integrated_stokes_q_plasma,
        "integrated_stokes_u_plasma": res.integrated_stokes_u_plasma,
        "integrated_stokes_v_plasma": res.integrated_stokes_v_plasma,
        "net_polarization_fraction_vacuum": res.net_polarization_fraction_vacuum,
        "net_polarization_fraction_plasma": res.net_polarization_fraction_plasma,
        "net_circular_polarization_fraction": res.net_circular_polarization_fraction,
        "net_evpa_vacuum_deg": res.net_evpa_vacuum_deg,
        "net_evpa_plasma_deg": res.net_evpa_plasma_deg,
        "shadow_pixel_fraction": res.shadow_pixel_fraction,
        "disk_pixel_fraction": res.disk_pixel_fraction,
        "max_transport_orthogonality_error": res.max_transport_orthogonality_error,
        "max_transport_norm_error": res.max_transport_norm_error,
        "invalid_disk_transport_count": res.invalid_disk_transport_count,
        "geodesic_refraction_negligible": res.geodesic_refraction_negligible,
        "heuristic_frequency_margin_ok": res.heuristic_frequency_margin_ok,
        "heuristic_thermal_hf_screening_ok": res.heuristic_thermal_hf_screening_ok,
        "max_x_plasma_ratio": res.max_x_plasma_ratio,
        "max_y_cyclotron_ratio": res.max_y_cyclotron_ratio,
        "max_refractive_index_error": res.max_refractive_index_error,
        "max_plasma_freq_hz": res.max_plasma_freq_hz,
        "max_cyclotron_freq_hz": res.max_cyclotron_freq_hz,
        "render_time_seconds": res.render_time_seconds,
        "intensity_png_base64": res.intensity_png_base64,
        "pol_fraction_png_base64": res.pol_fraction_png_base64,
        "faraday_rotation_png_base64": res.faraday_rotation_png_base64,
        "stokes_v_png_base64": res.stokes_v_png_base64,
        "emission_pol": {
            "geometry": res.emission_pol.geometry.value,
            "polarization_fraction": res.emission_pol.polarization_fraction,
            "evpa_offset_rad": res.emission_pol.evpa_offset_rad,
        },
        "plasma": {
            "electron_density_cm3": res.plasma.electron_density_cm3,
            "electron_temperature_k": res.plasma.electron_temperature_k,
            "magnetic_field_gauss": res.plasma.magnetic_field_gauss,
            "magnetic_geometry": res.plasma.magnetic_geometry.value,
            "helical_pitch_deg": res.plasma.helical_pitch_deg,
            "distribution": res.plasma.distribution.value,
            "approximation": res.plasma.approximation.value,
            "observing_frequency_ghz": res.plasma.observing_frequency_hz / 1.0e9,
            "enable_faraday_rotation": res.plasma.enable_faraday_rotation,
            "enable_faraday_conversion": res.plasma.enable_faraday_conversion,
        },
    }


@app.post("/api/plasma/ray")
def inspect_plasma_ray(req: PlasmaRayRequest):
    """Trace a single null geodesic through magnetized plasma solving vacuum vs Faraday transfer."""
    try:
        from backend.physics_engine import trace_magnetized_plasma_ray

        if not (math.isfinite(req.alpha_rg) and math.isfinite(req.beta_rg)):
            raise ValueError("alpha_rg and beta_rg must be finite.")
        mass_kg, camera, disk, emission_pol, plasma = _parse_plasma_inputs(req)
        res = trace_magnetized_plasma_ray(
            alpha_rg=req.alpha_rg,
            beta_rg=req.beta_rg,
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            emission_pol=emission_pol,
            plasma=plasma,
        )
        return {
            "screen_alpha_rg": res.screen_alpha_rg,
            "screen_beta_rg": res.screen_beta_rg,
            "status": res.status.value,
            "disk_radius_rg": res.disk_radius_rg,
            "frequency_shift_g": res.frequency_shift_g,
            "dominant_order": res.dominant_order,
            "crossing_count": res.crossing_count,
            "stokes_i": res.stokes_i,
            "stokes_q_vacuum": res.stokes_q_vacuum,
            "stokes_u_vacuum": res.stokes_u_vacuum,
            "stokes_q_plasma": res.stokes_q_plasma,
            "stokes_u_plasma": res.stokes_u_plasma,
            "stokes_v_plasma": res.stokes_v_plasma,
            "polarization_fraction_vacuum": res.polarization_fraction_vacuum,
            "polarization_fraction_plasma": res.polarization_fraction_plasma,
            "circular_polarization_fraction": res.circular_polarization_fraction,
            "total_polarization_fraction": res.total_polarization_fraction,
            "evpa_vacuum_deg": res.evpa_vacuum_deg,
            "evpa_plasma_deg": res.evpa_plasma_deg,
            "faraday_rotation_delta_evpa_deg": res.faraday_rotation_delta_evpa_deg,
            "faraday_rotation_depth_rad": res.faraday_rotation_depth_rad,
            "faraday_conversion_depth_rad": res.faraday_conversion_depth_rad,
            "max_orthogonality_error": res.max_orthogonality_error,
            "max_norm_error": res.max_norm_error,
            "walker_penrose_residual": res.walker_penrose_residual,
            "transport_valid": res.transport_valid,
            "geodesic_refraction_negligible": res.geodesic_refraction_negligible,
            "heuristic_frequency_margin_ok": res.heuristic_frequency_margin_ok,
            "heuristic_thermal_hf_screening_ok": res.heuristic_thermal_hf_screening_ok,
            "max_x_plasma_ratio": res.max_x_plasma_ratio,
            "max_y_cyclotron_ratio": res.max_y_cyclotron_ratio,
            "max_refractive_index_error": res.max_refractive_index_error,
            "max_plasma_freq_hz": res.max_plasma_freq_hz,
            "max_cyclotron_freq_hz": res.max_cyclotron_freq_hz,
            "plasma": {
                "electron_density_cm3": plasma.electron_density_cm3,
                "electron_temperature_k": plasma.electron_temperature_k,
                "magnetic_field_gauss": plasma.magnetic_field_gauss,
                "magnetic_geometry": plasma.magnetic_geometry.value,
                "approximation": plasma.approximation.value,
                "observing_frequency_ghz": plasma.observing_frequency_hz / 1.0e9,
            },
            "steps": res.steps,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/plasma/render")
def render_plasma(req: PlasmaRenderRequest):
    """Synthesize a 2D vacuum vs magnetized-plasma Stokes (I, Q, U, V) image."""
    try:
        from backend.physics_engine import render_magnetized_plasma_image

        mass_kg, camera, disk, emission_pol, plasma = _parse_plasma_inputs(req)
        res = render_magnetized_plasma_image(
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            emission_pol=emission_pol,
            plasma=plasma,
            nx=req.resolution,
            ny=req.resolution,
            generate_png=True,
        )
        return _package_plasma_response(res)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






def _run_plasma_job(job_id: str, req: PlasmaRenderRequest) -> None:
    try:
        with JOBS_LOCK:
            if job_id not in RENDERING_JOBS or RENDERING_JOBS[job_id]["status"] == "CANCELLED":
                return
            RENDERING_JOBS[job_id]["status"] = "RUNNING"
            cancel_token: threading.Event = RENDERING_JOBS[job_id]["cancel_token"]

        def progress_cb(fraction: float) -> None:
            with JOBS_LOCK:
                if job_id in RENDERING_JOBS and RENDERING_JOBS[job_id]["status"] != "CANCELLED":
                    RENDERING_JOBS[job_id]["progress"] = round(fraction, 3)

        from backend.physics_engine import render_magnetized_plasma_image

        mass_kg, camera, disk, emission_pol, plasma = _parse_plasma_inputs(req)
        res = render_magnetized_plasma_image(
            mass_kg=mass_kg,
            a_star=req.a_star,
            camera=camera,
            disk=disk,
            emission_pol=emission_pol,
            plasma=plasma,
            nx=req.resolution,
            ny=req.resolution,
            generate_png=True,
            progress_callback=progress_cb,
            cancel_token=cancel_token,
        )
        payload = _package_plasma_response(res)
        with JOBS_LOCK:
            if job_id in RENDERING_JOBS and RENDERING_JOBS[job_id]["status"] != "CANCELLED":
                RENDERING_JOBS[job_id]["status"] = "COMPLETED"
                RENDERING_JOBS[job_id]["progress"] = 1.0
                RENDERING_JOBS[job_id]["result"] = payload
    except InterruptedError:
        with JOBS_LOCK:
            if job_id in RENDERING_JOBS:
                RENDERING_JOBS[job_id]["status"] = "CANCELLED"
                RENDERING_JOBS[job_id]["result"] = None
                RENDERING_JOBS[job_id]["error"] = "Cancelled by user."
    except Exception as exc:
        with JOBS_LOCK:
            if job_id in RENDERING_JOBS:
                RENDERING_JOBS[job_id]["status"] = "FAILED"
                RENDERING_JOBS[job_id]["result"] = None
                RENDERING_JOBS[job_id]["error"] = str(exc)


@app.post("/api/plasma/jobs")
def create_plasma_job(req: PlasmaRenderRequest):
    """Enqueue a bounded asynchronous Day 18 magnetized-plasma imaging job."""
    try:
        _parse_plasma_inputs(req)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))





    with JOBS_LOCK:
        active_count = sum(1 for j in RENDERING_JOBS.values() if j["status"] in ("PENDING", "RUNNING"))
        if active_count >= MAX_CONCURRENT_JOBS:
            raise HTTPException(
                status_code=429,
                detail=f"Too many concurrent rendering jobs ({active_count}/{MAX_CONCURRENT_JOBS}).",
            )
        job_id = uuid.uuid4().hex[:12]
        cancel_token = threading.Event()
        RENDERING_JOBS[job_id] = {
            "job_id": job_id,
            "status": "PENDING",
            "progress": 0.0,
            "created_at": time.time(),
            "cancel_token": cancel_token,
            "result": None,
            "error": None,
        }

    thread = threading.Thread(target=_run_plasma_job, args=(job_id, req), daemon=True)
    thread.start()
    return {"job_id": job_id, "status": "PENDING", "progress": 0.0}


@app.get("/api/plasma/jobs/{job_id}")
def get_plasma_job(job_id: str):
    """Query progress and result of an asynchronous Day 18 magnetized-plasma job."""
    return get_imaging_job(job_id)


@app.delete("/api/plasma/jobs/{job_id}")
def cancel_plasma_job(job_id: str):
    """Cancel an asynchronous Day 18 magnetized-plasma job and release memory."""
    return cancel_imaging_job(job_id)


# ==============================================================================
# Day 19 — Plasma Refraction & Magnetoionic Ray Tracing Endpoints
# ==============================================================================


class PlasmaDispersionRequest(BaseModel):
    electron_density_cm3: float = Field(1.0e8, ge=0.0, description="Electron number density n_e in cm^-3")
    asymptotic_freq_hz: float = Field(1.0e9, gt=0.0, description="Conserved asymptotic photon frequency nu_inf in Hz")
    mass_solar: Optional[float] = Field(None, gt=0.0, description="Schwarzschild black hole mass in M_sun (optional)")
    radius_rg: Optional[float] = Field(None, gt=2.0, description="Radial coordinate r / r_g > 2.0 (optional)")


class MagnetoionicRequest(BaseModel):
    electron_density_cm3: float = Field(1.0e7, ge=0.0, description="Electron number density n_e in cm^-3")
    magnetic_field_gauss: float = Field(10.0, ge=0.0, description="Local plasma-frame magnetic field |B| in Gauss")
    local_freq_hz: float = Field(1.0e8, gt=0.0, description="Local plasma-frame wave frequency nu_local in Hz")
    propagation_angle_deg: float = Field(
        45.0, ge=0.0, le=180.0, description="Wave-vector angle theta_B relative to B in degrees"
    )
    electron_temperature_k: Optional[float] = Field(
        None, gt=0.0, description="Optional electron temperature T_e in Kelvin for cold-plasma screening"
    )
    include_angle_sweep: bool = Field(
        True, description="Include 0..90 deg angular O/X mode dispersion sweep for polar/anisotropy analysis"
    )


class PlasmaRayRequestDay19(BaseModel):
    mass_solar: float = Field(10.0, gt=0.0, description="Schwarzschild black hole mass in M_sun")
    impact_parameter_rs: float = Field(3.5, ge=0.0, le=50.0, description="Impact parameter b in units of r_s")
    starting_radius_rs: float = Field(25.0, gt=1.05, le=200.0, description="Launch radius R_0 in units of r_s")
    asymptotic_freq_hz: float = Field(1.5e9, gt=0.0, description="Asymptotic wave frequency nu_inf in Hz")
    profile_type: str = Field(
        "power_law_halo", description="Density profile: 'vacuum', 'uniform_medium', or 'power_law_halo'"
    )
    electron_density_cm3: float = Field(8.0e9, ge=0.0, description="Reference or uniform density n_0 in cm^-3")
    reference_radius_rg: float = Field(4.0, gt=2.0, le=200.0, description="Power-law anchor radius r_ref / r_g")
    power_index: float = Field(2.0, gt=0.0, le=10.0, description="Power-law density exponent k")
    outer_taper_rg: Optional[float] = Field(45.0, gt=2.0, le=1000.0, description="Optional C^2 outer halo taper r_taper/r_g")
    compare_vacuum: bool = Field(True, description="Also solve exact zero-density vacuum limit for direct comparison")


class PlasmaBundleRequestDay19(BaseModel):
    mass_solar: float = Field(10.0, gt=0.0)
    impact_parameters_rs: list[float] = Field(
        default=[2.2, 2.7, 3.0, 3.3, 3.8, 4.5, 5.5],
        min_length=1,
        max_length=15,
    )
    starting_radius_rs: float = Field(25.0, gt=1.05, le=100.0)
    asymptotic_freq_hz: float = Field(1.5e9, gt=0.0)
    profile_type: str = Field("power_law_halo")
    electron_density_cm3: float = Field(8.0e9, ge=0.0)
    reference_radius_rg: float = Field(4.0, gt=2.0, le=200.0)
    power_index: float = Field(2.0, gt=0.0, le=10.0)
    outer_taper_rg: Optional[float] = Field(45.0, gt=2.0, le=1000.0)


def _build_day19_plasma_profile(
    profile_type: str,
    electron_density_cm3: float,
    reference_radius_rg: float,
    power_index: float,
    outer_taper_rg: Optional[float],
):
    from backend.physics_engine import ColdPlasmaDensityProfile, ColdPlasmaProfileType

    try:
        ptype = ColdPlasmaProfileType(profile_type)
    except ValueError as exc:
        raise ValueError(
            f"Unsupported profile_type '{profile_type}'. Choose 'vacuum', 'uniform_medium', or 'power_law_halo'."
        ) from exc

    return ColdPlasmaDensityProfile(
        profile_type=ptype,
        electron_density_cm3=electron_density_cm3,
        reference_radius_rg=reference_radius_rg,
        power_index=power_index,
        outer_taper_rg=outer_taper_rg,
    )


def _downsample_plasma_ray_payload(ray, crit) -> dict:
    n_pts = len(ray.phi_rad)
    step = max(1, math.ceil(n_pts / 240)) if n_pts > 240 else 1
    idxs = list(range(0, n_pts, step))
    if n_pts > 0 and idxs[-1] != n_pts - 1:
        idxs.append(n_pts - 1)

    return {
        "trajectory_type": ray.trajectory_type.value if ray.trajectory_type else None,
        "termination_reason": ray.termination_reason.value,
        "integration_success": ray.integration_success,
        "mass_kg": ray.mass_kg,
        "schwarzschild_radius_m": ray.schwarzschild_radius_m,
        "gravitational_radius_m": ray.gravitational_radius_m,
        "impact_parameter_m": ray.impact_parameter_m,
        "impact_parameter_rg": ray.impact_parameter_rg,
        "impact_parameter_rs": ray.impact_parameter_rg * 0.5,
        "starting_radius_rg": ray.starting_radius_rg,
        "starting_radius_rs": ray.starting_radius_rg * 0.5,
        "asymptotic_freq_hz": ray.asymptotic_freq_hz,
        "closest_approach_rg": ray.closest_approach_rg,
        "closest_approach_rs": (ray.closest_approach_rg * 0.5) if ray.closest_approach_rg is not None else None,
        "total_deflection_rad": ray.total_deflection_rad,
        "refraction_turn_count": ray.refraction_turn_count,
        "max_hamiltonian_residual": ray.max_hamiltonian_residual,
        "max_local_x_ratio": ray.max_local_x_ratio,
        "solver_statistics": ray.solver_statistics,
        "photon_sphere_rg": crit.photon_sphere_rg,
        "photon_sphere_rs": crit.photon_sphere_rs,
        "critical_impact_parameter_rg": crit.critical_impact_parameter_rg,
        "critical_impact_parameter_rs": crit.critical_impact_parameter_rs,
        "vacuum_photon_sphere_rg": crit.vacuum_photon_sphere_rg,
        "vacuum_critical_impact_rg": crit.vacuum_critical_impact_rg,
        "samples": {
            "phi_rad": [ray.phi_rad[i] for i in idxs],
            "radius_rg": [ray.radius_rg[i] for i in idxs],
            "radius_rs": [ray.radius_rg[i] * 0.5 for i in idxs],
            "local_freq_hz": [ray.local_freq_hz[i] for i in idxs] if ray.local_freq_hz else [],
            "local_plasma_freq_hz": [ray.local_plasma_freq_hz[i] for i in idxs] if ray.local_plasma_freq_hz else [],
            "phase_refractive_index": [ray.phase_refractive_index[i] for i in idxs] if ray.phase_refractive_index else [],
            "group_velocity_c": [ray.group_velocity_c[i] for i in idxs] if ray.group_velocity_c else [],
        },
    }


@app.post("/api/plasma-refraction/dispersion")
def evaluate_day19_plasma_dispersion(req: PlasmaDispersionRequest):
    """Evaluate local cold isotropic plasma dispersion with optional Schwarzschild blueshift."""
    try:
        from backend.physics_engine import (
            BlackHoleCalculator,
            calculate_kerr_gravitational_radius,
            evaluate_local_isotropic_dispersion,
        )

        if not (math.isfinite(req.electron_density_cm3) and math.isfinite(req.asymptotic_freq_hz)):
            raise ValueError("electron_density_cm3 and asymptotic_freq_hz must be finite.")
        if (req.mass_solar is None) != (req.radius_rg is None):
            raise ValueError("Provide both mass_solar and radius_rg together, or omit both for flat-space local evaluation.")

        mass_kg = None
        radius_m = None
        if req.mass_solar is not None and req.radius_rg is not None:
            if not (math.isfinite(req.mass_solar) and math.isfinite(req.radius_rg)):
                raise ValueError("mass_solar and radius_rg must be finite.")
            mass_kg = BlackHoleCalculator.calculate(req.mass_solar, unit="M_sun").mass_kg
            rg = calculate_kerr_gravitational_radius(mass_kg)
            radius_m = req.radius_rg * rg

        st = evaluate_local_isotropic_dispersion(
            electron_density_cm3=req.electron_density_cm3,
            asymptotic_freq_hz=req.asymptotic_freq_hz,
            mass_kg=mass_kg,
            radius_m=radius_m,
        )
        return {
            "electron_density_cm3": st.electron_density_cm3,
            "electron_density_m3": st.electron_density_m3,
            "asymptotic_freq_hz": st.asymptotic_freq_hz,
            "local_freq_hz": st.local_freq_hz,
            "plasma_freq_hz": st.plasma_freq_hz,
            "plasma_angular_freq_rad_s": st.plasma_angular_freq_rad_s,
            "x_ratio": st.dimensionless_x,
            "omega_p_over_omega_inf_sq": st.omega_p_over_omega_inf_sq,
            "phase_refractive_index": st.phase_refractive_index,
            "wavenumber_rad_per_m": st.wavenumber_rad_per_m,
            "phase_velocity_m_s": st.phase_velocity_m_s,
            "group_velocity_m_s": st.group_velocity_m_s,
            "phase_velocity_c": st.phase_velocity_c,
            "group_velocity_c": st.group_velocity_c,
            "propagating": st.propagating,
            "cutoff_reached": st.cutoff_reached,
            "gravitational_blueshift_factor": st.redshift_factor_local_over_inf,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/plasma-refraction/magnetoionic")
def evaluate_day19_magnetoionic_modes(req: MagnetoionicRequest):
    """Evaluate local-frame Appleton-Hartree O and X magnetoionic modes and validity flags."""
    try:
        from backend.physics_engine import evaluate_appleton_hartree_dispersion

        vals = [
            req.electron_density_cm3,
            req.magnetic_field_gauss,
            req.local_freq_hz,
            req.propagation_angle_deg,
        ]
        if req.electron_temperature_k is not None:
            vals.append(req.electron_temperature_k)
        if not all(math.isfinite(v) for v in vals):
            raise ValueError("All magnetoionic inputs must be finite.")

        res = evaluate_appleton_hartree_dispersion(
            electron_density_cm3=req.electron_density_cm3,
            magnetic_field_gauss=req.magnetic_field_gauss,
            local_freq_hz=req.local_freq_hz,
            propagation_angle_deg=req.propagation_angle_deg,
            electron_temperature_k=req.electron_temperature_k,
        )

        def _mode_dict(m):
            return {
                "mode_name": m.mode_label,
                "n_squared": m.n_squared,
                "refractive_index": m.refractive_index,
                "propagating": m.propagating,
                "at_resonance": m.resonance_hit,
                "cutoff_reached": m.cutoff_reached,
                "phase_velocity_c": m.phase_velocity_c,
                "polarization_sense": m.polarization_sense,
                "group_walkoff_rad": m.anisotropy_walkoff_rad,
            }

        angle_sweep = []
        if req.include_angle_sweep:
            for ang in range(0, 91, 5):
                sw = evaluate_appleton_hartree_dispersion(
                    electron_density_cm3=req.electron_density_cm3,
                    magnetic_field_gauss=req.magnetic_field_gauss,
                    local_freq_hz=req.local_freq_hz,
                    propagation_angle_deg=float(ang),
                    electron_temperature_k=req.electron_temperature_k,
                )
                angle_sweep.append(
                    {
                        "angle_deg": float(ang),
                        "o_n_squared": sw.o_mode.n_squared,
                        "o_refractive_index": sw.o_mode.refractive_index,
                        "x_n_squared": sw.x_mode.n_squared,
                        "x_refractive_index": sw.x_mode.refractive_index,
                        "o_walkoff_deg": (
                            math.degrees(sw.o_mode.anisotropy_walkoff_rad)
                            if sw.o_mode.anisotropy_walkoff_rad is not None
                            else None
                        ),
                        "x_walkoff_deg": (
                            math.degrees(sw.x_mode.anisotropy_walkoff_rad)
                            if sw.x_mode.anisotropy_walkoff_rad is not None
                            else None
                        ),
                    }
                )

        upper_hybrid_freq_hz = math.sqrt((res.plasma_freq_hz ** 2) + (res.cyclotron_freq_hz ** 2))
        anisotropy_ratio = abs((res.o_mode.n_squared or 0.0) - (res.x_mode.n_squared or 0.0))
        special_case = "oblique_magnetoionic"
        if res.y_ratio == 0.0:
            special_case = "unmagnetized_b0"
        elif res.x_ratio == 0.0:
            special_case = "vacuum_x0"
        elif abs(req.propagation_angle_deg) < 1e-6 or abs(req.propagation_angle_deg - 180.0) < 1e-6:
            special_case = "parallel_propagation"
        elif abs(req.propagation_angle_deg - 90.0) < 1e-6:
            special_case = "perpendicular_propagation"

        warning_msg = None
        if res.cold_approximation_valid is False:
            warning_msg = (
                f"Thermal electron parameter Theta_e={res.electron_theta_e:.3f} >= 0.05; "
                "cold-plasma approximation breaks down."
            )
        elif res.o_mode.resonance_hit or res.x_mode.resonance_hit:
            warning_msg = "Magnetoionic resonance hit (n^2 -> inf); cold collisionless limit breaks down."

        return {
            "electron_density_cm3": res.electron_density_cm3,
            "magnetic_field_gauss": res.magnetic_field_gauss,
            "local_freq_hz": res.local_freq_hz,
            "propagation_angle_deg": res.propagation_angle_deg,
            "plasma_freq_hz": res.plasma_freq_hz,
            "cyclotron_freq_hz": res.cyclotron_freq_hz,
            "upper_hybrid_freq_hz": upper_hybrid_freq_hz,
            "x_ratio": res.x_ratio,
            "y_ratio": res.y_ratio,
            "y_longitudinal": res.y_longitudinal,
            "y_transverse": res.y_transverse,
            "isotropic_n_squared": res.isotropic_n_squared,
            "cutoff_x_plus_y_reached": res.cutoff_x_plus_y_reached,
            "cutoff_x_minus_y_reached": res.cutoff_x_minus_y_reached,
            "cutoff_x_unity_reached": res.cutoff_x_unity_reached,
            "upper_hybrid_resonance_factor": res.upper_hybrid_resonance_factor,
            "special_case_limit": special_case,
            "anisotropy_ratio": anisotropy_ratio,
            "cold_plasma_valid": res.cold_approximation_valid,
            "theta_e": res.electron_theta_e,
            "warning": warning_msg,
            "o_mode": _mode_dict(res.o_mode),
            "x_mode": _mode_dict(res.x_mode),
            "angle_sweep": angle_sweep,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/plasma-refraction/ray")
def trace_day19_plasma_ray(req: PlasmaRayRequestDay19):
    """Integrate a curved-spacetime Schwarzschild cold isotropic plasma ray via Hamilton's equations."""
    try:
        from backend.physics_engine import (
            BlackHoleCalculator,
            ColdPlasmaDensityProfile,
            ColdPlasmaProfileType,
            calculate_schwarzschild_plasma_critical_parameters,
            calculate_schwarzschild_radius,
            simulate_schwarzschild_plasma_ray,
        )

        mass_kg = BlackHoleCalculator.calculate(req.mass_solar, unit="M_sun").mass_kg
        rs = calculate_schwarzschild_radius(mass_kg)
        prof = _build_day19_plasma_profile(
            req.profile_type,
            req.electron_density_cm3,
            req.reference_radius_rg,
            req.power_index,
            req.outer_taper_rg,
        )
        crit = calculate_schwarzschild_plasma_critical_parameters(req.asymptotic_freq_hz, prof)
        plasma_ray = simulate_schwarzschild_plasma_ray(
            mass_kg=mass_kg,
            impact_parameter_m=req.impact_parameter_rs * rs,
            starting_radius_m=req.starting_radius_rs * rs,
            asymptotic_freq_hz=req.asymptotic_freq_hz,
            profile=prof,
        )

        payload = {
            "scope_note": "Cold isotropic unmagnetized plasma Hamiltonian ray tracer in Schwarzschild spacetime.",
            "plasma_ray": _downsample_plasma_ray_payload(plasma_ray, crit),
            "vacuum_ray": None,
            "deflection_shift_rad": None,
            "closest_approach_shift_rg": None,
        }

        if req.compare_vacuum:
            vac_prof = ColdPlasmaDensityProfile(profile_type=ColdPlasmaProfileType.VACUUM, electron_density_cm3=0.0)
            vac_crit = calculate_schwarzschild_plasma_critical_parameters(req.asymptotic_freq_hz, vac_prof)
            vac_ray = simulate_schwarzschild_plasma_ray(
                mass_kg=mass_kg,
                impact_parameter_m=req.impact_parameter_rs * rs,
                starting_radius_m=req.starting_radius_rs * rs,
                asymptotic_freq_hz=req.asymptotic_freq_hz,
                profile=vac_prof,
            )
            payload["vacuum_ray"] = _downsample_plasma_ray_payload(vac_ray, vac_crit)
            if plasma_ray.total_deflection_rad is not None and vac_ray.total_deflection_rad is not None:
                payload["deflection_shift_rad"] = plasma_ray.total_deflection_rad - vac_ray.total_deflection_rad
            if plasma_ray.closest_approach_rg is not None and vac_ray.closest_approach_rg is not None:
                payload["closest_approach_shift_rg"] = plasma_ray.closest_approach_rg - vac_ray.closest_approach_rg

        return payload
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))






@app.post("/api/plasma-refraction/bundle")
def trace_day19_plasma_bundle(req: PlasmaBundleRequestDay19):
    """Integrate a multi-ray impact-parameter bundle comparing vacuum vs dispersive Schwarzschild plasma paths."""
    try:
        from backend.physics_engine import (
            BlackHoleCalculator,
            ColdPlasmaDensityProfile,
            ColdPlasmaProfileType,
            calculate_schwarzschild_plasma_critical_parameters,
            calculate_schwarzschild_radius,
            simulate_schwarzschild_plasma_ray,
        )

        mass_kg = BlackHoleCalculator.calculate(req.mass_solar, unit="M_sun").mass_kg
        rs = calculate_schwarzschild_radius(mass_kg)
        prof = _build_day19_plasma_profile(
            req.profile_type,
            req.electron_density_cm3,
            req.reference_radius_rg,
            req.power_index,
            req.outer_taper_rg,
        )
        vac_prof = ColdPlasmaDensityProfile(profile_type=ColdPlasmaProfileType.VACUUM, electron_density_cm3=0.0)
        crit = calculate_schwarzschild_plasma_critical_parameters(req.asymptotic_freq_hz, prof)
        vac_crit = calculate_schwarzschild_plasma_critical_parameters(req.asymptotic_freq_hz, vac_prof)

        plasma_rays = []
        vacuum_rays = []
        for b_rs in req.impact_parameters_rs:
            if not math.isfinite(b_rs) or b_rs < 0.0:
                raise ValueError(f"Each impact_parameter_rs must be finite >= 0, got {b_rs}.")
            p_res = simulate_schwarzschild_plasma_ray(
                mass_kg=mass_kg,
                impact_parameter_m=b_rs * rs,
                starting_radius_m=req.starting_radius_rs * rs,
                asymptotic_freq_hz=req.asymptotic_freq_hz,
                profile=prof,
            )
            v_res = simulate_schwarzschild_plasma_ray(
                mass_kg=mass_kg,
                impact_parameter_m=b_rs * rs,
                starting_radius_m=req.starting_radius_rs * rs,
                asymptotic_freq_hz=req.asymptotic_freq_hz,
                profile=vac_prof,
            )
            plasma_rays.append(_downsample_plasma_ray_payload(p_res, crit))
            vacuum_rays.append(_downsample_plasma_ray_payload(v_res, vac_crit))

        return {
            "scope_note": "Schwarzschild cold isotropic plasma ray bundle vs vacuum null geodesics.",
            "photon_sphere_rg": crit.photon_sphere_rg,
            "critical_impact_parameter_rg": crit.critical_impact_parameter_rg,
            "vacuum_photon_sphere_rg": vac_crit.vacuum_photon_sphere_rg,
            "vacuum_critical_impact_rg": vac_crit.vacuum_critical_impact_rg,
            "plasma_rays": plasma_rays,
            "vacuum_rays": vacuum_rays,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==============================================================================
# Day 20 — Full Magnetoionic Ray Tracing in Schwarzschild Spacetime
# ==============================================================================


class MagnetoionicDispersionDay20Request(BaseModel):
    mass_solar: float = Field(10.0, gt=0.0)
    radius_rg: float = Field(6.0, gt=2.0, le=500.0)
    asymptotic_freq_hz: float = Field(6.0e7, gt=0.0)
    propagation_angle_deg: float = Field(45.0, ge=0.0, le=180.0)
    profile_type: str = Field("power_law_halo")
    electron_density_cm3: float = Field(1.5e7, ge=0.0)
    reference_radius_rg: float = Field(4.0, gt=2.0, le=200.0)
    power_index: float = Field(2.0, ge=0.0, le=10.0)
    outer_taper_rg: Optional[float] = Field(45.0, gt=2.0, le=1000.0)
    field_type: str = Field("monopole_spiral")
    b0_gauss: float = Field(8.0)
    field_reference_radius_rg: float = Field(4.0, gt=2.0, le=200.0)
    azimuthal_pitch_deg: float = Field(45.0)
    polar_tilt_deg: float = Field(0.0, ge=-90.0, le=90.0)
    field_power_index: Optional[float] = Field(None, ge=0.0, le=10.0)
    electron_temperature_k: Optional[float] = Field(5.0e6, ge=0.0)


class MagnetoionicRayDay20Request(MagnetoionicDispersionDay20Request):
    mode: str = Field("O", description="Characteristic mode: 'O' or 'X'")
    impact_parameter_rs: float = Field(3.4, ge=0.0, le=50.0)
    starting_radius_rs: float = Field(25.0, gt=1.05, le=200.0)
    compare_complementary_mode: bool = Field(True)
    compare_isotropic: bool = Field(True)


class MagnetoionicBundleDay20Request(BaseModel):
    mass_solar: float = Field(10.0, gt=0.0)
    impact_parameters_rs: list[float] = Field(
        default=[2.4, 2.9, 3.4, 4.1, 5.0],
        min_length=1,
        max_length=10,
    )
    starting_radius_rs: float = Field(25.0, gt=1.05, le=100.0)
    asymptotic_freq_hz: float = Field(6.0e7, gt=0.0)
    profile_type: str = Field("power_law_halo")
    electron_density_cm3: float = Field(1.5e7, ge=0.0)
    reference_radius_rg: float = Field(4.0, gt=2.0, le=200.0)
    power_index: float = Field(2.0, ge=0.0, le=10.0)
    outer_taper_rg: Optional[float] = Field(45.0, gt=2.0, le=1000.0)
    field_type: str = Field("monopole_spiral")
    b0_gauss: float = Field(8.0)
    field_reference_radius_rg: float = Field(4.0, gt=2.0, le=200.0)
    azimuthal_pitch_deg: float = Field(45.0)
    polar_tilt_deg: float = Field(0.0, ge=-90.0, le=90.0)
    field_power_index: Optional[float] = Field(None, ge=0.0, le=10.0)


def _build_day20_models(req):
    from backend.physics_engine import (
        SchwarzschildMagneticFieldModel,
        SchwarzschildMagneticFieldType,
    )

    if not (
        math.isfinite(req.mass_solar)
        and math.isfinite(req.asymptotic_freq_hz)
        and math.isfinite(req.electron_density_cm3)
        and math.isfinite(req.b0_gauss)
        and math.isfinite(req.azimuthal_pitch_deg)
        and math.isfinite(req.polar_tilt_deg)
    ):
        raise ValueError("All numeric plasma and magnetic-field parameters must be finite.")

    prof = _build_day19_plasma_profile(
        req.profile_type,
        req.electron_density_cm3,
        req.reference_radius_rg,
        req.power_index,
        req.outer_taper_rg,
    )
    try:
        ftype = SchwarzschildMagneticFieldType(req.field_type)
    except ValueError as exc:
        raise ValueError(
            f"Unsupported field_type '{req.field_type}'. Choose 'monopole_spiral', 'vertical_dipole', or 'constant_local'."
        ) from exc

    b_mod = SchwarzschildMagneticFieldModel(
        field_type=ftype,
        b0_gauss=req.b0_gauss,
        reference_radius_rg=req.field_reference_radius_rg,
        azimuthal_pitch_deg=req.azimuthal_pitch_deg,
        polar_tilt_deg=req.polar_tilt_deg,
        power_index=req.field_power_index,
    )
    return prof, b_mod


def _serialize_day20_ray(ray) -> dict:
    n_pts = len(ray.radius_rg)
    step = max(1, math.ceil(n_pts / 240)) if n_pts > 240 else 1
    idxs = list(range(0, n_pts, step))
    if n_pts > 0 and idxs[-1] != n_pts - 1:
        idxs.append(n_pts - 1)

    return {
        "mode": ray.mode.value,
        "trajectory_type": ray.trajectory_type.value if ray.trajectory_type else None,
        "termination_reason": ray.termination_reason.value,
        "integration_success": ray.integration_success,
        "mass_kg": ray.mass_kg,
        "schwarzschild_radius_m": ray.schwarzschild_radius_m,
        "gravitational_radius_m": ray.gravitational_radius_m,
        "impact_parameter_rg": ray.impact_parameter_rg,
        "impact_parameter_rs": ray.impact_parameter_rg * 0.5,
        "starting_radius_rg": ray.starting_radius_rg,
        "starting_radius_rs": ray.starting_radius_rg * 0.5,
        "asymptotic_freq_hz": ray.asymptotic_freq_hz,
        "closest_approach_rg": ray.closest_approach_rg,
        "total_in_plane_deflection_rad": ray.total_in_plane_deflection_rad,
        "max_out_of_plane_rad": ray.max_out_of_plane_rad,
        "max_walkoff_rad": ray.max_walkoff_rad,
        "max_hamiltonian_residual": ray.max_hamiltonian_residual,
        "max_x_ratio": ray.max_x_ratio,
        "max_y_ratio": ray.max_y_ratio,
        "cold_plasma_valid": ray.cold_plasma_valid,
        "electron_theta_e": ray.electron_theta_e,
        "solver_statistics": ray.solver_statistics,
        "samples": {
            "x_rg": [ray.x_rg[i] for i in idxs],
            "y_rg": [ray.y_rg[i] for i in idxs],
            "z_rg": [ray.z_rg[i] for i in idxs],
            "radius_rg": [ray.radius_rg[i] for i in idxs],
            "phi_rad": [ray.phi_rad[i] for i in idxs],
            "local_freq_hz": [ray.local_freq_hz[i] for i in idxs],
            "local_plasma_freq_hz": [ray.local_plasma_freq_hz[i] for i in idxs],
            "local_cyclotron_freq_hz": [ray.local_cyclotron_freq_hz[i] for i in idxs],
            "local_b_gauss": [ray.local_b_gauss[i] for i in idxs],
            "theta_b_deg": [ray.theta_b_deg[i] for i in idxs],
            "phase_refractive_index": [ray.phase_refractive_index[i] for i in idxs],
            "group_speed_c": [ray.group_speed_c[i] for i in idxs],
            "walkoff_angle_rad": [ray.walkoff_angle_rad[i] for i in idxs],
            "polarization_sense": [ray.polarization_sense_samples[i] for i in idxs],
        },
    }


@app.post("/api/magnetoionic-ray/dispersion")
def evaluate_day20_magnetoionic_dispersion(req: MagnetoionicDispersionDay20Request):
    """Evaluate local curved-space O/X Appleton-Hartree observables, group speed, and walkoff."""
    try:
        from backend.physics_engine import (
            BlackHoleCalculator,
            MagnetoionicRayMode,
            calculate_kerr_gravitational_radius,
            evaluate_schwarzschild_local_magnetoionic_point,
        )

        if not (math.isfinite(req.radius_rg) and math.isfinite(req.propagation_angle_deg)):
            raise ValueError("radius_rg and propagation_angle_deg must be finite.")
        prof, b_mod = _build_day20_models(req)
        mass_kg = BlackHoleCalculator.calculate(req.mass_solar, unit="M_sun").mass_kg
        rg = calculate_kerr_gravitational_radius(mass_kg)
        r_m = req.radius_rg * rg

        out_modes = {}
        meta = {}
        for m_enum in (MagnetoionicRayMode.O_MODE, MagnetoionicRayMode.X_MODE):
            st, f_loc, nu_p, nu_b, b_signed, cold_ok, theta_e = evaluate_schwarzschild_local_magnetoionic_point(
                mass_kg=mass_kg,
                radius_m=r_m,
                asymptotic_freq_hz=req.asymptotic_freq_hz,
                mode=m_enum,
                plasma_profile=prof,
                magnetic_model=b_mod,
                propagation_angle_deg=req.propagation_angle_deg,
                electron_temperature_k=req.electron_temperature_k,
            )
            meta = {
                "radius_rg": req.radius_rg,
                "asymptotic_freq_hz": req.asymptotic_freq_hz,
                "local_freq_hz": f_loc,
                "local_plasma_freq_hz": nu_p,
                "local_cyclotron_freq_hz": nu_b,
                "local_b_gauss": b_signed,
                "x_ratio": st.x_ratio,
                "y_ratio": st.y_ratio,
                "cold_plasma_valid": cold_ok,
                "electron_theta_e": theta_e,
            }
            out_modes[m_enum.value] = {
                "mode": m_enum.value,
                "branch_label": st.branch_label,
                "polarization_sense": st.polarization_sense,
                "propagating": st.propagating,
                "cutoff_reached": st.cutoff_reached,
                "resonance_hit": st.resonance_hit,
                "n_squared": st.n_squared,
                "refractive_index": st.refractive_index,
                "group_index": st.group_index,
                "phase_velocity_c": st.phase_velocity_c,
                "group_speed_c": st.group_speed_c,
                "group_speed_parallel_c": st.group_speed_parallel_c,
                "walkoff_angle_rad": st.walkoff_angle_rad,
                "walkoff_angle_deg": (math.degrees(st.walkoff_angle_rad) if st.walkoff_angle_rad is not None else None),
            }
        return {**meta, "o_mode": out_modes["O"], "x_mode": out_modes["X"]}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/magnetoionic-ray/ray")
def trace_day20_magnetoionic_ray(req: MagnetoionicRayDay20Request):
    """Integrate an anisotropic Schwarzschild magnetoionic (O or X) trajectory and optional comparisons."""
    try:
        from backend.physics_engine import (
            BlackHoleCalculator,
            MagnetoionicRayMode,
            calculate_schwarzschild_plasma_critical_parameters,
            calculate_schwarzschild_radius,
            simulate_schwarzschild_magnetoionic_ray,
            simulate_schwarzschild_plasma_ray,
        )

        if not (math.isfinite(req.impact_parameter_rs) and math.isfinite(req.starting_radius_rs)):
            raise ValueError("impact_parameter_rs and starting_radius_rs must be finite.")
        try:
            mode_enum = MagnetoionicRayMode(req.mode.upper())
        except ValueError as exc:
            raise ValueError(f"Unsupported mode '{req.mode}'. Choose 'O' or 'X'.") from exc

        prof, b_mod = _build_day20_models(req)
        mass_kg = BlackHoleCalculator.calculate(req.mass_solar, unit="M_sun").mass_kg
        rs = calculate_schwarzschild_radius(mass_kg)

        primary = simulate_schwarzschild_magnetoionic_ray(
            mass_kg=mass_kg,
            impact_parameter_m=req.impact_parameter_rs * rs,
            starting_radius_m=req.starting_radius_rs * rs,
            asymptotic_freq_hz=req.asymptotic_freq_hz,
            mode=mode_enum,
            plasma_profile=prof,
            magnetic_model=b_mod,
            electron_temperature_k=req.electron_temperature_k,
        )

        payload: dict[str, Any] = {
            "scope_note": (
                "Anisotropic cold collisionless Appleton-Hartree Hamiltonian ray tracer in Schwarzschild spacetime "
                "(a* = 0 only; magnetized Kerr ray tracing is not claimed)."
            ),
            "primary_ray": _serialize_day20_ray(primary),
            "complementary_ray": None,
            "complementary_error": None,
            "isotropic_ray": None,
            "isotropic_error": None,
            "ox_deflection_split_rad": None,
            "ox_periapsis_split_rg": None,
        }

        if req.compare_complementary_mode:
            other_mode = MagnetoionicRayMode.X_MODE if mode_enum == MagnetoionicRayMode.O_MODE else MagnetoionicRayMode.O_MODE
            try:
                comp = simulate_schwarzschild_magnetoionic_ray(
                    mass_kg=mass_kg,
                    impact_parameter_m=req.impact_parameter_rs * rs,
                    starting_radius_m=req.starting_radius_rs * rs,
                    asymptotic_freq_hz=req.asymptotic_freq_hz,
                    mode=other_mode,
                    plasma_profile=prof,
                    magnetic_model=b_mod,
                    electron_temperature_k=req.electron_temperature_k,
                )
                payload["complementary_ray"] = _serialize_day20_ray(comp)
                if (
                    primary.total_in_plane_deflection_rad is not None
                    and comp.total_in_plane_deflection_rad is not None
                ):
                    o_def = primary.total_in_plane_deflection_rad if mode_enum == MagnetoionicRayMode.O_MODE else comp.total_in_plane_deflection_rad
                    x_def = comp.total_in_plane_deflection_rad if mode_enum == MagnetoionicRayMode.O_MODE else primary.total_in_plane_deflection_rad
                    payload["ox_deflection_split_rad"] = o_def - x_def
                if primary.closest_approach_rg is not None and comp.closest_approach_rg is not None:
                    o_rp = primary.closest_approach_rg if mode_enum == MagnetoionicRayMode.O_MODE else comp.closest_approach_rg
                    x_rp = comp.closest_approach_rg if mode_enum == MagnetoionicRayMode.O_MODE else primary.closest_approach_rg
                    payload["ox_periapsis_split_rg"] = o_rp - x_rp
            except Exception as comp_exc:
                payload["complementary_error"] = str(comp_exc)

        if req.compare_isotropic and req.impact_parameter_rs > 0.0:
            try:
                crit = calculate_schwarzschild_plasma_critical_parameters(req.asymptotic_freq_hz, prof)
                iso = simulate_schwarzschild_plasma_ray(
                    mass_kg=mass_kg,
                    impact_parameter_m=req.impact_parameter_rs * rs,
                    starting_radius_m=req.starting_radius_rs * rs,
                    asymptotic_freq_hz=req.asymptotic_freq_hz,
                    profile=prof,
                )
                payload["isotropic_ray"] = _downsample_plasma_ray_payload(iso, crit)
            except Exception as iso_exc:
                payload["isotropic_error"] = str(iso_exc)

        return payload
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/magnetoionic-ray/bundle")
def trace_day20_magnetoionic_bundle(req: MagnetoionicBundleDay20Request):
    """Integrate a multi-ray bundle comparing O-mode vs X-mode trajectories across impact parameters."""
    try:
        from backend.physics_engine import (
            BlackHoleCalculator,
            MagnetoionicRayMode,
            calculate_schwarzschild_radius,
            simulate_schwarzschild_magnetoionic_ray,
        )

        prof, b_mod = _build_day20_models(req)
        mass_kg = BlackHoleCalculator.calculate(req.mass_solar, unit="M_sun").mass_kg
        rs = calculate_schwarzschild_radius(mass_kg)

        o_rays = []
        x_rays = []
        o_errors = []
        x_errors = []
        for b_rs in req.impact_parameters_rs:
            if not math.isfinite(b_rs) or b_rs < 0.0:
                raise ValueError(f"Each impact_parameter_rs must be finite >= 0, got {b_rs}.")
            try:
                o_res = simulate_schwarzschild_magnetoionic_ray(
                    mass_kg=mass_kg,
                    impact_parameter_m=b_rs * rs,
                    starting_radius_m=req.starting_radius_rs * rs,
                    asymptotic_freq_hz=req.asymptotic_freq_hz,
                    mode=MagnetoionicRayMode.O_MODE,
                    plasma_profile=prof,
                    magnetic_model=b_mod,
                )
                o_rays.append(_serialize_day20_ray(o_res))
            except Exception as exc:
                o_errors.append({"impact_parameter_rs": b_rs, "error": str(exc)})
            try:
                x_res = simulate_schwarzschild_magnetoionic_ray(
                    mass_kg=mass_kg,
                    impact_parameter_m=b_rs * rs,
                    starting_radius_m=req.starting_radius_rs * rs,
                    asymptotic_freq_hz=req.asymptotic_freq_hz,
                    mode=MagnetoionicRayMode.X_MODE,
                    plasma_profile=prof,
                    magnetic_model=b_mod,
                )
                x_rays.append(_serialize_day20_ray(x_res))
            except Exception as exc:
                x_errors.append({"impact_parameter_rs": b_rs, "error": str(exc)})

        return {
            "scope_note": "Schwarzschild anisotropic cold magnetoionic O-mode vs X-mode ray bundle.",
            "o_rays": o_rays,
            "x_rays": x_rays,
            "o_errors": o_errors,
            "x_errors": x_errors,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==============================================================================
# Day 21 — Coupled Polarization Transport Along Magnetoionic Rays
# ==============================================================================


class CoupledPolarizationDispersionDay21Request(MagnetoionicDispersionDay20Request):
    transfer_model: str = Field("cold_exact_ah")


class CoupledPolarizationRayDay21Request(MagnetoionicDispersionDay20Request):
    carrier_mode: str = Field("O", description="Carrier ray branch: 'O' or 'X'")
    transfer_model: str = Field(
        "cold_exact_ah",
        description="'cold_exact_ah', 'cold_weak_dispersion', or 'thermal_high_freq_approx'",
    )
    impact_parameter_rs: float = Field(3.8, ge=0.0, le=50.0)
    starting_radius_rs: float = Field(15.0, gt=1.05, le=200.0)
    inward: bool = Field(True)
    stokes_i: float = Field(1.0, gt=0.0)
    linear_pol_fraction: float = Field(1.0, ge=0.0, le=1.0)
    evpa_deg: float = Field(0.0, ge=-180.0, le=180.0)
    circular_pol_fraction: float = Field(0.0, ge=-1.0, le=1.0)
    halt_on_single_mode_cutoff: bool = Field(False)
    compare_weak_dispersion: bool = Field(True)
    compare_vacuum: bool = Field(True)


class CoupledPolarizationSweepDay21Request(MagnetoionicDispersionDay20Request):
    carrier_mode: str = Field("O")
    transfer_model: str = Field("cold_exact_ah")
    impact_parameter_rs: float = Field(3.8, ge=0.0, le=50.0)
    starting_radius_rs: float = Field(15.0, gt=1.05, le=200.0)
    inward: bool = Field(True)
    sweep_parameter: str = Field("frequency_hz")
    values: list[float] = Field(
        default=[1.5e9, 2.5e9, 5.0e9, 10.0e9, 25.0e9],
        min_length=1,
        max_length=24,
    )
    linear_pol_fraction: float = Field(1.0, ge=0.0, le=1.0)
    evpa_deg: float = Field(0.0, ge=-180.0, le=180.0)
    circular_pol_fraction: float = Field(0.0, ge=-1.0, le=1.0)


def _serialize_day21_ray(res) -> dict[str, Any]:
    smps = res.samples
    n_pts = len(smps)
    step = max(1, math.ceil(n_pts / 200)) if n_pts > 200 else 1
    idxs = list(range(0, n_pts, step))
    if n_pts > 0 and idxs[-1] != n_pts - 1:
        idxs.append(n_pts - 1)

    return {
        "carrier_mode": res.carrier_mode.value,
        "transfer_model": res.transfer_model.value,
        "trajectory_type": res.trajectory_type.value if res.trajectory_type else None,
        "termination_reason": res.termination_reason.value,
        "integration_success": res.integration_success,
        "mass_kg": res.mass_kg,
        "schwarzschild_radius_m": res.schwarzschild_radius_m,
        "gravitational_radius_m": res.gravitational_radius_m,
        "impact_parameter_rg": res.impact_parameter_rg,
        "impact_parameter_rs": res.impact_parameter_rg * 0.5,
        "starting_radius_rg": res.starting_radius_rg,
        "starting_radius_rs": res.starting_radius_rg * 0.5,
        "asymptotic_freq_hz": res.asymptotic_freq_hz,
        "inward": res.inward,
        "initial_stokes": {
            "i": res.initial_stokes.stokes_i,
            "q": res.initial_stokes.stokes_q,
            "u": res.initial_stokes.stokes_u,
            "v": res.initial_stokes.stokes_v,
        },
        "final_stokes": {
            "i": res.final_stokes[0],
            "q": res.final_stokes[1],
            "u": res.final_stokes[2],
            "v": res.final_stokes[3],
        },
        "initial_evpa_deg": res.initial_evpa_deg,
        "final_evpa_deg": res.final_evpa_deg,
        "evpa_change_deg": res.evpa_change_deg,
        "final_linear_pol_fraction": res.final_linear_pol_fraction,
        "final_circular_pol_fraction": res.final_circular_pol_fraction,
        "final_total_pol_fraction": res.final_total_pol_fraction,
        "total_ray_arc_length_m": res.total_ray_arc_length_m,
        "total_eikonal_path_m": res.total_eikonal_path_m,
        "integrated_faraday_rotation_rad": res.integrated_faraday_rotation_rad,
        "integrated_faraday_conversion_rad": res.integrated_faraday_conversion_rad,
        "integrated_weak_faraday_rotation_rad": res.integrated_weak_faraday_rotation_rad,
        "cumulative_geometric_twist_rad": res.cumulative_geometric_twist_rad,
        "cumulative_geometric_twist_deg": math.degrees(res.cumulative_geometric_twist_rad),
        "stokes_norm_conservation_error": res.stokes_norm_conservation_error,
        "max_basis_orthonormality_error": res.max_basis_orthonormality_error,
        "max_hamiltonian_residual": res.max_hamiltonian_residual,
        "min_adiabatic_parameter": res.min_adiabatic_parameter,
        "single_mode_cutoff_encountered": res.single_mode_cutoff_encountered,
        "coupled_transfer_valid": res.coupled_transfer_valid,
        "cold_plasma_valid": res.cold_plasma_valid,
        "electron_theta_e": res.electron_theta_e,
        "closest_approach_rg": res.closest_approach_rg,
        "total_in_plane_deflection_rad": res.total_in_plane_deflection_rad,
        "max_out_of_plane_rad": res.max_out_of_plane_rad,
        "solver_statistics": res.solver_statistics,
        "samples": {
            "x_rg": [smps[i].x_rg for i in idxs],
            "y_rg": [smps[i].y_rg for i in idxs],
            "z_rg": [smps[i].z_rg for i in idxs],
            "radius_rg": [smps[i].radius_rg for i in idxs],
            "phi_rad": [smps[i].phi_rad for i in idxs],
            "eikonal_path_m": [smps[i].eikonal_path_m for i in idxs],
            "ray_arc_length_m": [smps[i].ray_arc_length_m for i in idxs],
            "local_freq_hz": [smps[i].local_freq_hz for i in idxs],
            "local_b_gauss": [smps[i].local_b_gauss for i in idxs],
            "theta_b_deg": [smps[i].theta_b_deg for i in idxs],
            "psi_b_deg": [math.degrees(smps[i].psi_b_rad) for i in idxs],
            "walkoff_angle_rad": [smps[i].walkoff_angle_rad for i in idxs],
            "stokes_q": [smps[i].stokes_q for i in idxs],
            "stokes_u": [smps[i].stokes_u for i in idxs],
            "stokes_v": [smps[i].stokes_v for i in idxs],
            "linear_pol_fraction": [smps[i].linear_pol_fraction for i in idxs],
            "circular_pol_fraction": [smps[i].circular_pol_fraction for i in idxs],
            "evpa_deg": [smps[i].evpa_deg for i in idxs],
            "rho_v_rad_per_m": [smps[i].rho_v_rad_per_m for i in idxs],
            "rho_q_fw_rad_per_m": [smps[i].rho_q_fw_rad_per_m for i in idxs],
            "delta_k_rad_per_m": [smps[i].delta_k_rad_per_m for i in idxs],
            "o_mode_weight": [smps[i].o_mode_weight for i in idxs],
            "adiabatic_parameter": [smps[i].adiabatic_parameter for i in idxs],
            "e1_loc": [list(smps[i].e1_loc) for i in idxs],
            "e2_loc": [list(smps[i].e2_loc) for i in idxs],
            "k_hat_loc": [list(smps[i].k_hat_loc) for i in idxs],
            "b_hat_loc": [list(smps[i].b_hat_loc) for i in idxs],
        },
    }


@app.post("/api/coupled-polarization/dispersion")
def evaluate_day21_coupled_dispersion(req: CoupledPolarizationDispersionDay21Request):
    """Evaluate local coupled Appleton-Hartree eigenmodes and Stokes transfer coefficients."""
    try:
        from backend.physics_engine import (
            BlackHoleCalculator,
            CoupledTransferModel,
            calculate_kerr_gravitational_radius,
            evaluate_local_coupled_transfer,
        )

        prof, b_mod = _build_day20_models(req)
        try:
            t_model = CoupledTransferModel(req.transfer_model)
        except ValueError as exc:
            raise ValueError(f"Unsupported transfer_model '{req.transfer_model}'.") from exc
        mass_kg = BlackHoleCalculator.calculate(req.mass_solar, unit="M_sun").mass_kg
        rg = calculate_kerr_gravitational_radius(mass_kg)
        diag = evaluate_local_coupled_transfer(
            mass_kg=mass_kg,
            radius_m=req.radius_rg * rg,
            asymptotic_freq_hz=req.asymptotic_freq_hz,
            propagation_angle_deg=req.propagation_angle_deg,
            plasma_profile=prof,
            magnetic_model=b_mod,
            electron_temperature_k=req.electron_temperature_k,
            transfer_model=t_model,
        )
        return {
            "radius_rg": diag.radius_rg,
            "local_freq_hz": diag.local_freq_hz,
            "local_plasma_freq_hz": diag.local_plasma_freq_hz,
            "local_cyclotron_freq_hz": diag.local_cyclotron_freq_hz,
            "local_b_gauss": diag.local_b_gauss,
            "x_ratio": diag.x_ratio,
            "y_ratio": diag.y_ratio,
            "theta_b_deg": diag.theta_b_deg,
            "o_mode_n": diag.o_mode_n,
            "x_mode_n": diag.x_mode_n,
            "o_mode_propagating": diag.o_mode_propagating,
            "x_mode_propagating": diag.x_mode_propagating,
            "both_modes_propagating": diag.both_modes_propagating,
            "delta_k_rad_per_m": diag.delta_k_rad_per_m,
            "rho_v_rad_per_m": diag.rho_v_rad_per_m,
            "rho_q_bframe_rad_per_m": diag.rho_q_bframe_rad_per_m,
            "rho_v_weak_rad_per_m": diag.rho_v_weak_rad_per_m,
            "rho_q_weak_rad_per_m": diag.rho_q_weak_rad_per_m,
            "eigenmode_o_stokes_q_v": list(diag.eigenmode_o_stokes_q_v),
            "eigenmode_x_stokes_q_v": list(diag.eigenmode_x_stokes_q_v),
            "ellipticity_angle_rad": diag.ellipticity_angle_rad,
            "conversion_to_rotation_ratio": (
                diag.conversion_to_rotation_ratio if math.isfinite(diag.conversion_to_rotation_ratio) else None
            ),
            "cold_plasma_valid": diag.cold_plasma_valid,
            "electron_theta_e": diag.electron_theta_e,
            "transfer_model": diag.transfer_model.value,
            "regime_note": diag.regime_note,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/coupled-polarization/ray")
def trace_day21_coupled_polarization_ray(req: CoupledPolarizationRayDay21Request):
    """Propagate coupled Stokes (I, Q, U, V) along a refracted Schwarzschild magnetoionic ray."""
    try:
        from backend.physics_engine import (
            BlackHoleCalculator,
            ColdPlasmaDensityProfile,
            ColdPlasmaProfileType,
            CoupledTransferModel,
            MagnetoionicRayMode,
            SchwarzschildMagneticFieldModel,
            StokesInputState,
            calculate_schwarzschild_radius,
            propagate_polarization_along_magnetoionic_ray,
        )

        if not (math.isfinite(req.impact_parameter_rs) and math.isfinite(req.starting_radius_rs)):
            raise ValueError("impact_parameter_rs and starting_radius_rs must be finite.")
        try:
            mode_enum = MagnetoionicRayMode(req.carrier_mode.upper())
        except ValueError as exc:
            raise ValueError(f"Unsupported carrier_mode '{req.carrier_mode}'. Choose 'O' or 'X'.") from exc
        try:
            t_model = CoupledTransferModel(req.transfer_model)
        except ValueError as exc:
            raise ValueError(f"Unsupported transfer_model '{req.transfer_model}'.") from exc

        prof, b_mod = _build_day20_models(req)
        init_stokes = StokesInputState.from_fractions(
            stokes_i=req.stokes_i,
            linear_pol_fraction=req.linear_pol_fraction,
            evpa_deg=req.evpa_deg,
            circular_pol_fraction=req.circular_pol_fraction,
        )
        mass_kg = BlackHoleCalculator.calculate(req.mass_solar, unit="M_sun").mass_kg
        rs = calculate_schwarzschild_radius(mass_kg)

        primary = propagate_polarization_along_magnetoionic_ray(
            mass_kg=mass_kg,
            impact_parameter_m=req.impact_parameter_rs * rs,
            starting_radius_m=req.starting_radius_rs * rs,
            asymptotic_freq_hz=req.asymptotic_freq_hz,
            carrier_mode=mode_enum,
            transfer_model=t_model,
            plasma_profile=prof,
            magnetic_model=b_mod,
            initial_stokes=init_stokes,
            electron_temperature_k=req.electron_temperature_k,
            inward=req.inward,
            halt_on_single_mode_cutoff=req.halt_on_single_mode_cutoff,
        )

        payload: dict[str, Any] = {
            "scope_note": (
                "Common-carrier cold Appleton-Hartree coupled Stokes (I, Q, U, V) transport along a refracted "
                "Schwarzschild Day 20 magnetoionic ray with curved-space Fermi-Walker basis parallel transport "
                "(a* = 0; WKB/eikonal approximation; no absorption or Budden linear mode conversion tunneling)."
            ),
            "primary_ray": _serialize_day21_ray(primary),
            "weak_dispersion_ray": None,
            "vacuum_ray": None,
        }

        if req.compare_weak_dispersion and t_model != CoupledTransferModel.COLD_WEAK_DISPERSION:
            weak_res = propagate_polarization_along_magnetoionic_ray(
                mass_kg=mass_kg,
                impact_parameter_m=req.impact_parameter_rs * rs,
                starting_radius_m=req.starting_radius_rs * rs,
                asymptotic_freq_hz=req.asymptotic_freq_hz,
                carrier_mode=mode_enum,
                transfer_model=CoupledTransferModel.COLD_WEAK_DISPERSION,
                plasma_profile=prof,
                magnetic_model=b_mod,
                initial_stokes=init_stokes,
                electron_temperature_k=req.electron_temperature_k,
                inward=req.inward,
            )
            payload["weak_dispersion_ray"] = _serialize_day21_ray(weak_res)

        if req.compare_vacuum:
            vac_prof = ColdPlasmaDensityProfile(profile_type=ColdPlasmaProfileType.VACUUM)
            b_zero = SchwarzschildMagneticFieldModel(b0_gauss=0.0)
            vac_res = propagate_polarization_along_magnetoionic_ray(
                mass_kg=mass_kg,
                impact_parameter_m=req.impact_parameter_rs * rs,
                starting_radius_m=req.starting_radius_rs * rs,
                asymptotic_freq_hz=req.asymptotic_freq_hz,
                carrier_mode=mode_enum,
                transfer_model=t_model,
                plasma_profile=vac_prof,
                magnetic_model=b_zero,
                initial_stokes=init_stokes,
                inward=req.inward,
            )
            payload["vacuum_ray"] = _serialize_day21_ray(vac_res)

        return payload
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/coupled-polarization/sweep")
def run_day21_coupled_polarization_sweep(req: CoupledPolarizationSweepDay21Request):
    """Run a parameter sweep over frequency, impact parameter, or magnetic field strength."""
    try:
        from backend.physics_engine import (
            BlackHoleCalculator,
            CoupledTransferModel,
            MagnetoionicRayMode,
            StokesInputState,
            calculate_schwarzschild_radius,
            run_coupled_polarization_sweep,
        )

        try:
            mode_enum = MagnetoionicRayMode(req.carrier_mode.upper())
        except ValueError as exc:
            raise ValueError(f"Unsupported carrier_mode '{req.carrier_mode}'.") from exc
        try:
            t_model = CoupledTransferModel(req.transfer_model)
        except ValueError as exc:
            raise ValueError(f"Unsupported transfer_model '{req.transfer_model}'.") from exc

        prof, b_mod = _build_day20_models(req)
        init_stokes = StokesInputState.from_fractions(
            stokes_i=1.0,
            linear_pol_fraction=req.linear_pol_fraction,
            evpa_deg=req.evpa_deg,
            circular_pol_fraction=req.circular_pol_fraction,
        )
        mass_kg = BlackHoleCalculator.calculate(req.mass_solar, unit="M_sun").mass_kg
        rs = calculate_schwarzschild_radius(mass_kg)

        pts = run_coupled_polarization_sweep(
            mass_kg=mass_kg,
            starting_radius_m=req.starting_radius_rs * rs,
            asymptotic_freq_hz=req.asymptotic_freq_hz,
            impact_parameter_m=req.impact_parameter_rs * rs,
            sweep_parameter=req.sweep_parameter,
            values=req.values,
            carrier_mode=mode_enum,
            transfer_model=t_model,
            plasma_profile=prof,
            magnetic_model=b_mod,
            initial_stokes=init_stokes,
            electron_temperature_k=req.electron_temperature_k,
            inward=req.inward,
        )
        return {
            "sweep_parameter": req.sweep_parameter,
            "carrier_mode": mode_enum.value,
            "transfer_model": t_model.value,
            "points": [
                {
                    "parameter_value": p.parameter_value,
                    "termination_reason": p.termination_reason.value,
                    "trajectory_type": p.trajectory_type.value if p.trajectory_type else None,
                    "final_stokes_q": p.final_stokes_q,
                    "final_stokes_u": p.final_stokes_u,
                    "final_stokes_v": p.final_stokes_v,
                    "linear_pol_fraction": p.linear_pol_fraction,
                    "circular_pol_fraction": p.circular_pol_fraction,
                    "evpa_change_deg": p.evpa_change_deg,
                    "integrated_faraday_rotation_rad": p.integrated_faraday_rotation_rad,
                    "integrated_faraday_conversion_rad": p.integrated_faraday_conversion_rad,
                    "total_eikonal_path_m": p.total_eikonal_path_m,
                    "min_adiabatic_parameter": p.min_adiabatic_parameter,
                    "coupled_transfer_valid": p.coupled_transfer_valid,
                }
                for p in pts
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))










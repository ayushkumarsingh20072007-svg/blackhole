"""Unit and integration tests for Kerr 3D Ray-Tracing API Endpoints (Day 13)."""

import math
from fastapi.testclient import TestClient
import pytest

from backend.api import app


client = TestClient(app)


def test_health_endpoint():
    """Verify API health endpoint responds online."""
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "online"


def test_kerr_parameters_endpoint_schwarzschild_limit():
    """Verify parameters endpoint reproduces Schwarzschild limits at a_* = 0."""
    res = client.get("/api/kerr/parameters?mass=10.0&unit=M_sun&a_star=0.0")
    assert res.status_code == 200
    data = res.json()
    assert math.isclose(data["a_star"], 0.0, abs_tol=1e-7)
    assert math.isclose(data["outer_horizon_radius_rg"], 2.0, abs_tol=1e-5)
    assert math.isclose(data["isco_prograde_radius_rg"], 6.0, abs_tol=1e-5)
    assert math.isclose(data["photon_orbit_prograde_radius_rg"], 3.0, abs_tol=1e-5)


def test_kerr_parameters_endpoint_rotating():
    """Verify parameters endpoint for Kerr black hole with spin a_* = 0.9."""
    res = client.get("/api/kerr/parameters?mass=10.0&unit=M_sun&a_star=0.9")
    assert res.status_code == 200
    data = res.json()
    assert math.isclose(data["a_star"], 0.9, abs_tol=1e-7)
    # r_+ = 1 + sqrt(1 - 0.81) = 1 + sqrt(0.19) ~ 1.43588989
    expected_r_plus = 1.0 + math.sqrt(0.19)
    assert math.isclose(data["outer_horizon_radius_rg"], expected_r_plus, abs_tol=1e-4)
    assert data["spherical_photon_region_rg"][0] < data["spherical_photon_region_rg"][1]


def test_kerr_parameters_invalid_spin_rejected():
    """Verify invalid spin parameter (|a_*| > 1) is rejected with 400 error."""
    res = client.get("/api/kerr/parameters?mass=10.0&unit=M_sun&a_star=1.5")
    assert res.status_code == 400


def test_kerr_ray_trace_endpoint():
    """Verify Kerr single ray trace endpoint returns valid 3D Cartesian trajectory samples."""
    req_body = {
        "mass_kg": 1.98847e31,
        "a_star": 0.9,
        "alpha_rg": -5.0,
        "beta_rg": 0.0,
        "observer_inclination_rad": math.pi / 2.0,
        "starting_radius_rg": 30.0,
        "max_gamma": 50.0,
    }
    res = client.post("/api/kerr/ray-trace", json=req_body)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] in ["CAPTURED", "ESCAPED", "NEAR_CRITICAL", "UNRESOLVED"]
    assert "cartesian_rg_samples" in data
    assert len(data["cartesian_rg_samples"]) > 0
    # Each Cartesian sample is a 3-element list [X, Y, Z]
    first_pt = data["cartesian_rg_samples"][0]
    assert len(first_pt) == 3
    assert all(isinstance(coord, (int, float)) for coord in first_pt)


def test_kerr_ray_bundle_endpoint():
    """Verify Kerr ray bundle endpoint computes multiple trajectories."""
    req_body = {
        "mass_kg": 1.98847e31,
        "a_star": 0.9,
        "observer_inclination_rad": math.pi / 2.0,
        "bundle_preset": "standard",
    }
    res = client.post("/api/kerr/bundle", json=req_body)
    assert res.status_code == 200
    data = res.json()
    assert "trajectories" in data
    assert data["bundle_count"] >= 3
    # Check that individual trajectories have valid status and coordinates
    for traj in data["trajectories"]:
        assert "status" in traj
        assert "cartesian_rg_samples" in traj
        assert len(traj["cartesian_rg_samples"]) > 0


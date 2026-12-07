"""TRL 5 gate: the relevant-environment campaign must clear fixed acceptance bars."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.campaign import run_pipeline
from app.decisions import recommendations
from app.process_model import hydrogen_for_mfi, steady_mfi


@pytest.fixture(scope="session")
def campaign():
    return run_pipeline(42)


@pytest.fixture(scope="session")
def client():
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def auth(client: TestClient):
    response = client.post("/api/login", json={"username": "engineer", "password": "engineer"})
    assert response.status_code == 200
    token = response.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_steady_state_roundtrip():
    hydrogen = hydrogen_for_mfi(12, 70, 1, 0)
    assert steady_mfi(hydrogen, 70, 1, 0) == pytest.approx(12, rel=1e-6)
    assert steady_mfi(hydrogen * 1.4, 70, 1, 0) > 12


def test_campaign_stays_physical(campaign):
    mfi = [row["mfi_true"] for row in campaign.samples[:24]]
    assert sum(mfi) / len(mfi) == pytest.approx(3.0, abs=0.6)
    assert max(row["temp_c"] for row in campaign.samples) < 85
    assert min(row["production_tph"] for row in campaign.samples) > 2


def test_faults_are_detected_and_repaired(campaign):
    assert any(row["q_h2"] == "bad" for row in campaign.samples)
    assert any(row["q_temp"] == "bad" for row in campaign.samples)
    assert any(row["q_density"] == "uncertain" for row in campaign.samples)
    assert any(event["kind"] == "frozen" for event in campaign.events)


def test_three_grade_changes(campaign):
    assert len(campaign.transitions) == 3
    assert [item["grade_to"] for item in campaign.transitions] == ["PP-H12", "PP-H25", "PP-H03"]


def test_trl5_acceptance(campaign):
    failed = [item for item in campaign.report["checks"] if not item["passed"]]
    assert campaign.report["accepted"], failed


def test_model_artifact_matches_stored_prediction(campaign):
    from app.modeling import design_matrix

    matrix = design_matrix(campaign.samples)
    predicted = float(10 ** campaign.bundle["mfi"].predict(matrix[200:201])[0])
    assert predicted == pytest.approx(campaign.samples[200]["mfi_pred"], rel=1e-5)


def test_hydrogen_recommendation_direction():
    high = _row(mfi=15)
    low = _row(mfi=9)
    high_h2 = next(item["suggested_h2_ppm"] for item in recommendations(high, 0) if item["id"] == "h2-trim")
    low_h2 = next(item["suggested_h2_ppm"] for item in recommendations(low, 0) if item["id"] == "h2-trim")
    assert high_h2 < 220
    assert low_h2 > 220


def test_transition_suppresses_hydrogen_trim():
    row = _row(mfi=15)
    row["phase"] = "transition"
    ids = [item["id"] for item in recommendations(row, 0)]
    assert "hold-ramp" in ids
    assert "h2-trim" not in ids


def test_api_requires_auth(client):
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/console").status_code == 401


def test_api_validation_gate(client, auth):
    response = client.get("/api/validation", headers=auth)
    assert response.status_code == 200
    report = response.json()["report"]
    assert report["trl"] == 5
    assert report["accepted"] is True


def test_scenario_is_not_a_writeback(client, auth):
    current = client.get("/api/console", headers=auth).json()["current"]
    raised = client.post(
        "/api/scenarios",
        headers=auth,
        json={
            "hydrogen_ppm": current["h2_ppm"] * 1.25,
            "temperature_c": min(73.5, current["temp_c"]),
            "donor_ratio": current["donor_ratio"],
        },
    )
    assert raised.status_code == 200
    body = raised.json()
    assert body["writeback"] is False
    assert body["scenario"]["mfi"] > body["baseline"]["mfi"]


def _row(mfi: float) -> dict:
    return {
        "mfi_pred": mfi,
        "mfi_target": 12.0,
        "mfi_min": 10.0,
        "mfi_max": 14.0,
        "h2_ppm": 220.0,
        "temp_c": 70.2,
        "donor_ratio": 1.0,
        "grade_code": "PP-H12",
        "phase": "steady",
        "fouling_index": 0.05,
        "activity_index": 1.0,
        "quality_coverage": 1.0,
    }

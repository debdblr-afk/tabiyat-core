from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.utils import hash_phone

IST = ZoneInfo("Asia/Kolkata")
settings = get_settings()
HEADERS = {"X-Api-Key": settings.internal_api_key}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_healthz_is_public(client: TestClient):
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["db"] == "up"
    assert body["model"] in {"up", "fallback", "stub"}


def test_auth_required(client: TestClient):
    response = client.post("/v1/triage", json={"text": "fever"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_validation_envelope(client: TestClient):
    response = client.post("/v1/triage", headers=HEADERS, json={"text": ""})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_emergency_triage_stops_clinic_cards(client: TestClient):
    response = client.post(
        "/v1/triage",
        headers=HEADERS,
        json={"text": "chest pain with sweating and pain going to my left arm"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["urgency"] == "emergency"
    assert body["specialty"] == "emergency_department"
    assert body["red_flags"]
    search = client.post(
        "/v1/clinics/search",
        headers=HEADERS,
        json={"triage_id": body["triage_id"], "area": "Marathahalli"},
    )
    assert search.status_code == 200
    assert search.json()["results"] == []
    assert "emergency" in search.json()["search_meta"]["notice"].lower()


def test_search_has_explainable_breakdown(client: TestClient):
    triage = client.post(
        "/v1/triage",
        headers=HEADERS,
        json={"text": "burning after meals for 6 weeks, worse at night"},
    ).json()
    response = client.post(
        "/v1/clinics/search",
        headers=HEADERS,
        json={"triage_id": triage["triage_id"], "area": "Marathahalli", "limit": 3},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["results"]
    first = body["results"][0]
    assert first["score"] >= 0.35
    assert set(first["score_breakdown"]) == {
        "specialty_fit",
        "review_relevance",
        "review_quality",
        "distance",
        "availability",
    }
    assert first["review_evidence"]["matched_reviews"] >= 0
    assert body["search_meta"]["radius_km_used"] in {6.0, 12.0}


def test_small_sample_is_visible(client: TestClient):
    triage = client.post(
        "/v1/triage",
        headers=HEADERS,
        json={"text": "itchy skin rash on both arms for two weeks"},
    ).json()
    response = client.post(
        "/v1/clinics/search",
        headers=HEADERS,
        json={"triage_id": triage["triage_id"], "area": "Indiranagar", "limit": 3},
    )
    body = response.json()
    clinic = next(r for r in body["results"] if r["clinic_id"] == "cl_002")
    assert clinic["review_evidence"]["matched_reviews"] == 2
    assert clinic["review_evidence"]["summary_bullets"][0].startswith("Only 2 reviews mention this")


def test_booking_note_consent_and_status(client: TestClient):
    triage = client.post(
        "/v1/triage",
        headers=HEADERS,
        json={"text": "burning after meals for 6 weeks"},
    ).json()
    slot = (datetime.now(IST) + timedelta(days=2)).replace(
        hour=18, minute=30, second=0, microsecond=0
    )
    response = client.post(
        "/v1/bookings",
        headers=HEADERS,
        json={
            "triage_id": triage["triage_id"],
            "clinic_id": "cl_001",
            "slot": slot.isoformat(),
            "channel": "web",
            "patient_name": "Test Patient",
            "phone_hash": hash_phone("+919000000001"),
            "consent": True,
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "requested"
    assert body["doctor_note"].startswith("TABIYAT PRE-VISIT NOTE")
    assert "consent given" in body["doctor_note"]
    assert len(body["doctor_note"]) <= 900
    booking_id = body["booking_id"]

    listed = client.get("/v1/bookings", headers=HEADERS, params={"clinic_id": "cl_001"})
    assert listed.status_code == 200
    assert any(row["booking_id"] == booking_id for row in listed.json()["bookings"])
    assert "+919000000001" not in listed.text

    patched = client.patch(
        f"/v1/bookings/{booking_id}",
        headers=HEADERS,
        json={"status": "confirmed"},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "confirmed"


def test_booking_requires_consent(client: TestClient):
    triage = client.post(
        "/v1/triage", headers=HEADERS, json={"text": "fever for 2 days"}
    ).json()
    response = client.post(
        "/v1/bookings",
        headers=HEADERS,
        json={
            "triage_id": triage["triage_id"],
            "clinic_id": "cl_003",
            "slot": (datetime.now(IST) + timedelta(days=2)).isoformat(),
            "channel": "web",
            "phone_hash": hash_phone("+919000000002"),
            "consent": False,
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_clinic_profile_has_no_phone(client: TestClient):
    response = client.get("/v1/clinics/cl_001", headers=HEADERS)
    assert response.status_code == 200
    body = response.json()
    assert body["is_demo"] is True
    assert "phone" not in body
    assert body["doctors"]
    assert body["recent_reviews"]

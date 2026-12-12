"""Contract-shaped stub for Tabiyat core.

Run this while the real service is being built:
    uvicorn stub.app:app --port 8080

Every endpoint in docs/contract.md is present. State is in memory and resets on
restart. Scenario is picked from the request text, the X-Demo-Scenario header,
or `?scenario=` on healthz for quick inspection.
"""
from __future__ import annotations

import json
import os
import secrets
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import Body, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse

ROOT = Path(__file__).parent
FIXTURES = {
    name: json.loads((ROOT / "fixtures" / f"{name}.json").read_text())
    for name in ("normal", "only_2_reviews", "no_clinics", "emergency")
}

API_KEY = os.getenv("INTERNAL_API_KEY", "dev-internal-key")
app = FastAPI(title="Tabiyat core (stub)", version="1.0.0")

TRIAGE_SCENARIO: dict[str, str] = {}
BOOKINGS: dict[str, dict[str, Any]] = {}


def _id(prefix: str) -> str:
    # ULID-shaped, no dependency.
    alphabet = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
    stamp = int(time.time() * 1000)
    body = "".join(secrets.choice(alphabet) for _ in range(10))
    return prefix + "".join(alphabet[(stamp >> (5 * i)) & 31] for i in range(8)) + body


def _scenario_from_text(text: str) -> str:
    t = text.lower()
    if any(x in t for x in ("chest pain", "saans", "breathless", "seizure", "bleeding", "suicide")):
        return "emergency"
    if any(x in t for x in ("rash", "skin", "itch")):
        return "only_2_reviews"
    if any(x in t for x in ("knee", "nowhere", "no clinic")):
        return "no_clinics"
    return "normal"


def _scenario(request: Request, text: str = "") -> str:
    hinted = request.headers.get("X-Demo-Scenario")
    if hinted in FIXTURES:
        return hinted
    return _scenario_from_text(text)


@app.middleware("http")
async def auth(request: Request, call_next):
    if request.url.path == "/healthz":
        return await call_next(request)
    if request.headers.get("X-Api-Key") != API_KEY:
        return JSONResponse(
            status_code=401,
            content={"error": {"code": "UNAUTHORIZED", "message": "Missing or invalid X-Api-Key."}},
        )
    return await call_next(request)


@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException):
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": "BAD_REQUEST", "message": str(exc.detail)}},
    )


def _triage(scenario: str) -> dict[str, Any]:
    out = dict(FIXTURES[scenario]["triage"])
    out["triage_id"] = _id("tr_")
    out["disclaimer"] = "Tabiyat helps you find care. It is not medical advice."
    return out


@app.post("/v1/triage")
async def triage(request: Request, payload: dict = Body(...)):
    text = str(payload.get("text", "")).strip()
    if not text:
        raise HTTPException(400, {"error": {"code": "INVALID_TEXT", "message": "text is required"}})
    scenario = _scenario(request, text)
    out = _triage(scenario)
    TRIAGE_SCENARIO[out["triage_id"]] = scenario
    return out


@app.post("/v1/clinics/search")
async def search(request: Request, payload: dict = Body(...)):
    triage_id = payload.get("triage_id")
    scenario = TRIAGE_SCENARIO.get(triage_id or "", _scenario(request))
    out = json.loads(json.dumps(FIXTURES[scenario]["search"]))
    limit = max(1, min(int(payload.get("limit", 3)), 3))
    out["results"] = out["results"][:limit]
    return out


@app.get("/v1/clinics/{clinic_id}")
async def clinic(clinic_id: str):
    result = FIXTURES["normal"]["search"]["results"][0]
    return {
        "clinic_id": clinic_id,
        "name": result["name"],
        "address": result["address"],
        "area": result["area"],
        "pincode": "560037",
        "fees_inr": result["fees_inr"],
        "hours": {"mon_sat": "10:00-13:00, 17:00-20:30", "sun": "closed"},
        "is_demo": True,
        "doctors": [result["doctor"]],
        "review_count": 11,
        "rating": 4.3,
        "disclaimer": "Demo clinic. Tabiyat helps you find care. It is not medical advice.",
    }


@app.post("/v1/clinics/{clinic_id}/reviews", status_code=201)
async def add_review(clinic_id: str, payload: dict = Body(...)):
    source = payload.get("source", "patient_submitted")
    if source not in {"patient_submitted", "clinic_onboarded", "partner_feed"}:
        raise HTTPException(400, {"error": {"code": "INVALID_SOURCE", "message": "Unknown review source."}})
    return {
        "review_id": _id("rv_"),
        "clinic_id": clinic_id,
        "source": source,
        "condition_tag": payload.get("condition_tag", "general"),
        "rating": payload.get("rating", 4),
        "verified": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/v1/reviews/summarize")
async def summarize(payload: dict = Body(...)):
    terms = payload.get("complaint_terms") or []
    return {
        "bullets": ["Only 2 reviews mention this: patients describe a quick consultation and clear instructions."],
        "matched_count": 2,
        "complaint_terms": terms,
    }


@app.post("/v1/bookings", status_code=201)
async def create_booking(payload: dict = Body(...)):
    if payload.get("consent") is not True:
        raise HTTPException(400, {"error": {"code": "CONSENT_REQUIRED", "message": "consent must be true"}})
    slot = payload.get("slot", (datetime.now(timezone.utc) + timedelta(days=1)).isoformat())
    booking_id = _id("bk_")
    note = (
        "TABIYAT PRE-VISIT NOTE\n"
        f"Ref: {booking_id}\n"
        f"Patient: {payload.get('patient_name') or 'not given'} · consent given {datetime.now(timezone.utc).isoformat()}\n"
        'Complaint (their words): "stomach burning after eating for 4 days"\n'
        "Duration: 4 days · Language: en · Channel: " + str(payload.get("channel", "web")) + "\n"
        "Summary: Four days of burning upper-abdominal pain after meals, without alarm features.\n"
        "Red flags: none reported\n"
        f"Requested: {slot}\n"
        "This is patient-selected specialist routing, not a diagnosis. Please confirm the slot."
    )
    booking = {
        "booking_id": booking_id,
        "clinic_id": payload.get("clinic_id"),
        "triage_id": payload.get("triage_id"),
        "slot": slot,
        "status": "requested",
        "channel": payload.get("channel", "web"),
        "patient_name": payload.get("patient_name"),
        "phone_hash": payload.get("phone_hash"),
        "doctor_note": note,
        "confirmation_eta": "usually within 2 hours",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    BOOKINGS[booking_id] = booking
    return booking


@app.get("/v1/bookings")
async def list_bookings(clinic_id: str = Query(...), status: str | None = None):
    rows = [b for b in BOOKINGS.values() if b["clinic_id"] == clinic_id]
    if status:
        rows = [b for b in rows if b["status"] == status]
    return {"bookings": rows}


@app.patch("/v1/bookings/{booking_id}")
async def patch_booking(booking_id: str, payload: dict = Body(...)):
    booking = BOOKINGS.get(booking_id)
    if not booking:
        # The stub is forgiving so client teams can demo a seeded booking.
        booking = {
            "booking_id": booking_id,
            "clinic_id": "cl_001",
            "triage_id": "tr_demo",
            "slot": "2026-12-12T18:30:00+05:30",
            "status": "requested",
            "channel": "web",
            "doctor_note": "TABIYAT PRE-VISIT NOTE",
            "confirmation_eta": "usually within 2 hours",
        }
    status = payload.get("status")
    if status not in {"confirmed", "declined", "rescheduled"}:
        raise HTTPException(400, {"error": {"code": "INVALID_STATUS", "message": "Unknown booking status."}})
    booking["status"] = status
    if payload.get("slot"):
        booking["slot"] = payload["slot"]
    booking["updated_at"] = datetime.now(timezone.utc).isoformat()
    BOOKINGS[booking_id] = booking
    return booking


@app.get("/healthz")
async def healthz():
    return {"ok": True, "db": "stub", "model": "stub"}

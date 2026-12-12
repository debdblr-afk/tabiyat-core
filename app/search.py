"""Clinic search: location, doctor fit, deterministic scores and review evidence."""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.constants import AREA_CENTRES, PINCODE_CENTRES
from app.errors import bad_request, not_found
from app.models import Clinic, Doctor, Review, TriageEvent
from app.ranking import (
    GLOBAL_MEAN_RATING,
    passes_threshold,
    score_clinic,
)
from app.reviews import summarize_clinic
from app.scheduling import next_slot
from app.schemas import (
    ClinicResult,
    DoctorOut,
    ReviewEvidence,
    ScoreBreakdown,
    SearchMeta,
    SearchRequest,
    SearchResponse,
)
from app.utils import haversine_km, utcnow

logger = logging.getLogger("tabiyat.search")


def _matching_tags(specialty: str) -> list[str]:
    if specialty == "general_physician":
        return ["general_physician", "general"]
    return [specialty]


def _origin(db: Session, request: SearchRequest) -> tuple[float, float]:
    if request.lat is not None and request.lng is not None:
        return request.lat, request.lng
    if request.pincode:
        centre = PINCODE_CENTRES.get(request.pincode)
        if centre:
            return centre
        row = db.execute(
            select(func.avg(Clinic.lat), func.avg(Clinic.lng)).where(Clinic.pincode == request.pincode)
        ).one()
        if row[0] is not None:
            return float(row[0]), float(row[1])
        raise not_found("UNKNOWN_PINCODE", "No demo clinics are mapped to that pincode.")
    if request.area:
        area_key = request.area.strip().lower()
        centre = AREA_CENTRES.get(area_key)
        if centre:
            return centre
        row = db.execute(
            select(func.avg(Clinic.lat), func.avg(Clinic.lng)).where(
                func.lower(Clinic.area) == area_key
            )
        ).one()
        if row[0] is not None:
            return float(row[0]), float(row[1])
        raise not_found(
            "UNKNOWN_AREA",
            "That area is not in the demo coverage. Try Marathahalli, Indiranagar, "
            "Koramangala, HSR, Whitefield or Jayanagar.",
        )
    raise bad_request("INVALID_LOCATION", "Provide area, pincode or lat/lng.")


def _doctor_for(clinic: Clinic, requested: str) -> tuple[Doctor | None, float]:
    exact = [d for d in clinic.doctors if d.specialty == requested]
    if exact:
        return max(exact, key=lambda d: d.years), 1.0
    if requested != "general_physician":
        gps = [d for d in clinic.doctors if d.specialty == "general_physician"]
        if gps:
            return max(gps, key=lambda d: d.years), 0.6
    return None, 0.0


def _rank_candidates(
    db: Session,
    triage: TriageEvent,
    origin: tuple[float, float],
    radius_km: float,
    now: datetime,
    global_mean: float,
) -> list[dict[str, Any]]:
    clinics = list(
        db.scalars(
            select(Clinic).options(
                selectinload(Clinic.doctors),
                selectinload(Clinic.reviews),
            )
        ).all()
    )
    tags = _matching_tags(triage.specialty)
    ranked: list[dict[str, Any]] = []
    for clinic in clinics:
        doctor, fit = _doctor_for(clinic, triage.specialty)
        if doctor is None or fit == 0:
            continue
        distance_km = haversine_km(origin[0], origin[1], clinic.lat, clinic.lng)
        if distance_km > radius_km:
            continue
        slot = next_slot(clinic.hours_json, now)
        if slot is None:
            continue
        reviews: list[Review] = list(clinic.reviews)
        matched = [r for r in reviews if r.condition_tag in tags]
        score, parts, small_sample = score_clinic(
            requested_specialty=triage.specialty,
            doctor_specialty=doctor.specialty,
            matched_dates=[r.created_at for r in matched],
            all_review_dates=[r.created_at for r in reviews],
            ratings=[r.rating for r in reviews],
            distance_km=distance_km,
            next_slot=slot,
            now=now,
            global_mean=global_mean,
        )
        if not passes_threshold(score):
            continue
        ranked.append(
            {
                "clinic": clinic,
                "doctor": doctor,
                "distance_km": distance_km,
                "slot": slot,
                "score": score,
                "parts": parts,
                "matched": matched,
                "small_sample": small_sample,
            }
        )
    ranked.sort(key=lambda row: (-row["score"], row["distance_km"]))
    return ranked


def search_clinics(db: Session, request: SearchRequest) -> SearchResponse:
    triage = db.get(TriageEvent, request.triage_id)
    if triage is None:
        raise not_found("TRIAGE_NOT_FOUND", "Unknown triage_id. Run /v1/triage first.")
    if triage.urgency == "emergency" or triage.red_flags:
        return SearchResponse(
            results=[],
            search_meta=SearchMeta(
                radius_km_requested=request.radius_km,
                radius_km_used=request.radius_km,
                widened=False,
                notice="Emergency red flag: call 108 or go to the nearest emergency department. "
                "No clinic cards are shown.",
            ),
        )

    origin = _origin(db, request)
    now = utcnow()
    global_mean = db.scalar(select(func.avg(Review.rating)))
    global_mean = float(global_mean) if global_mean is not None else GLOBAL_MEAN_RATING

    radius = request.radius_km
    ranked = _rank_candidates(db, triage, origin, radius, now, global_mean)
    widened = False
    if len(ranked) < request.limit and radius < 12:
        radius = 12.0
        widened = True
        ranked = _rank_candidates(db, triage, origin, radius, now, global_mean)

    results: list[ClinicResult] = []
    for row in ranked[: request.limit]:
        clinic: Clinic = row["clinic"]
        doctor: Doctor = row["doctor"]
        terms = _matching_tags(triage.specialty)
        bullets, matched_count, sources, demo_data = summarize_clinic(
            db,
            clinic,
            condition_tags=terms,
            complaint_terms=terms,
            matched_reviews=row["matched"],
        )
        if row["small_sample"] and 0 < matched_count < 3:
            prefix = f"Only {matched_count} reviews mention this"
            if not bullets or not bullets[0].lower().startswith(prefix.lower()):
                lead = bullets[0] if bullets else "the evidence is thin"
                bullets = [f"{prefix}: {lead}"][:1]
        results.append(
            ClinicResult(
                clinic_id=clinic.id,
                name=clinic.name,
                doctor=DoctorOut(
                    name=doctor.name,
                    specialty=doctor.specialty,
                    qualifications=doctor.qualifications,
                    years=doctor.years,
                ),
                address=clinic.address,
                area=clinic.area,
                distance_km=round(row["distance_km"], 1),
                fees_inr=clinic.fees_inr,
                next_slot=row["slot"],
                score=row["score"],
                score_breakdown=ScoreBreakdown(**row["parts"].as_dict()),
                review_evidence=ReviewEvidence(
                    matched_reviews=matched_count,
                    summary_bullets=bullets,
                    sources=sources,
                    demo_data=demo_data,
                ),
            )
        )

    if widened:
        if results:
            notice = (
                f"Fewer than {request.limit} matching clinics inside "
                f"{request.radius_km:g} km. The nearest additional options are further out "
                f"(searched {int(radius)} km)."
            )
        else:
            notice = "No matching clinics inside 12 km. The nearest options are further out."
    elif results:
        notice = None
    else:
        notice = "No clinic cleared the minimum score for this specialty in the searched radius."

    return SearchResponse(
        results=results,
        search_meta=SearchMeta(
            radius_km_requested=request.radius_km,
            radius_km_used=radius,
            widened=widened,
            notice=notice,
        ),
    )

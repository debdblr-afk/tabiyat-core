"""FastAPI routes. Contract paths and field names are frozen."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.bookings import (
    CONFIRMATION_ETA,
    create_booking,
    list_bookings,
    patch_booking,
)
from app.constants import BOOKING_STATUSES, DEMO_LABEL, DISCLAIMER
from app.db import get_db
from app.errors import bad_request, not_found
from app.models import Booking, Clinic, Doctor, Review, TriageEvent
from app.reviews import summarize_request
from app.schemas import (
    BookingCreate,
    BookingCreateResponse,
    BookingListResponse,
    BookingOut,
    BookingPatch,
    ClinicProfile,
    DoctorOut,
    ReviewCreate,
    ReviewOut,
    SearchRequest,
    SearchResponse,
    SummarizeRequest,
    SummarizeResponse,
    TriageRequest,
    TriageResponse,
)
from app.search import search_clinics
from app.triage import run_triage
from app.utils import iso_utc, new_id, utcnow

router = APIRouter(prefix="/v1")


@router.post("/triage", response_model=TriageResponse)
def triage(payload: TriageRequest, db: Session = Depends(get_db)) -> TriageResponse:
    return run_triage(db, payload)


@router.post("/clinics/search", response_model=SearchResponse)
def clinic_search(payload: SearchRequest, db: Session = Depends(get_db)) -> SearchResponse:
    return search_clinics(db, payload)


def _safe_booking(booking: Booking) -> BookingOut:
    return BookingOut(
        booking_id=booking.id,
        clinic_id=booking.clinic_id,
        doctor_id=booking.doctor_id,
        triage_id=booking.triage_id,
        slot=booking.slot,
        status=booking.status,
        channel=booking.channel,
        patient_name=booking.patient_name,
        doctor_note=booking.doctor_note,
        consent_ts=booking.consent_ts,
        created_at=booking.created_at,
        updated_at=booking.updated_at,
    )


@router.post("/bookings", status_code=status.HTTP_201_CREATED, response_model=BookingCreateResponse)
def book(payload: BookingCreate, db: Session = Depends(get_db)) -> BookingCreateResponse:
    triage_event = db.get(TriageEvent, payload.triage_id)
    if triage_event is None:
        raise not_found("TRIAGE_NOT_FOUND", "Unknown triage_id. Run /v1/triage first.")
    clinic = db.get(Clinic, payload.clinic_id)
    if clinic is None:
        raise not_found("CLINIC_NOT_FOUND", "Unknown clinic_id.")
    booking = create_booking(
        db,
        triage=triage_event,
        clinic=clinic,
        slot=payload.slot,
        channel=payload.channel,
        patient_name=payload.patient_name,
        phone_hash=payload.phone_hash,
        consent=payload.consent,
    )
    return BookingCreateResponse(
        booking_id=booking.id,
        status="requested",
        doctor_note=booking.doctor_note,
        confirmation_eta=CONFIRMATION_ETA,
    )


@router.get("/bookings", response_model=BookingListResponse)
def bookings(
    clinic_id: str = Query(..., min_length=1),
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> BookingListResponse:
    if status_filter and status_filter not in BOOKING_STATUSES:
        raise bad_request("INVALID_STATUS", "Unknown booking status.")
    rows = list_bookings(db, clinic_id, status_filter)
    return BookingListResponse(bookings=[_safe_booking(row) for row in rows])


@router.patch("/bookings/{booking_id}", response_model=BookingOut)
def update_booking(
    booking_id: str,
    payload: BookingPatch,
    db: Session = Depends(get_db),
) -> BookingOut:
    booking = patch_booking(db, booking_id, payload.status, payload.slot)
    return _safe_booking(booking)


@router.post("/clinics/{clinic_id}/reviews", status_code=status.HTTP_201_CREATED, response_model=ReviewOut)
def add_review(
    clinic_id: str,
    payload: ReviewCreate,
    db: Session = Depends(get_db),
) -> ReviewOut:
    clinic = db.get(Clinic, clinic_id)
    if clinic is None:
        raise not_found("CLINIC_NOT_FOUND", "Unknown clinic_id.")
    if payload.doctor_id:
        doctor = db.get(Doctor, payload.doctor_id)
        if doctor is None or doctor.clinic_id != clinic_id:
            raise bad_request("INVALID_DOCTOR", "doctor_id does not belong to this clinic.")
    review = Review(
        id=new_id("rv_"),
        clinic_id=clinic_id,
        doctor_id=payload.doctor_id,
        source=payload.source,
        condition_tag=payload.condition_tag,
        rating=payload.rating,
        wait_time_rating=payload.wait_time_rating,
        clarity_rating=payload.clarity_rating,
        text=payload.text.strip(),
        created_at=utcnow(),
        verified=False if payload.source == "patient_submitted" else payload.verified,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return ReviewOut(
        review_id=review.id,
        clinic_id=review.clinic_id,
        doctor_id=review.doctor_id,
        source=review.source,
        condition_tag=review.condition_tag,
        rating=review.rating,
        wait_time_rating=review.wait_time_rating,
        clarity_rating=review.clarity_rating,
        text=review.text,
        verified=review.verified,
        created_at=review.created_at,
    )


@router.post("/reviews/summarize", response_model=SummarizeResponse)
def summarize(payload: SummarizeRequest, db: Session = Depends(get_db)) -> SummarizeResponse:
    clinic = db.get(Clinic, payload.clinic_id)
    if clinic is None:
        raise not_found("CLINIC_NOT_FOUND", "Unknown clinic_id.")
    bullets, matched = summarize_request(db, clinic, payload.complaint_terms)
    return SummarizeResponse(bullets=bullets, matched_count=matched)


@router.get("/clinics/{clinic_id}", response_model=ClinicProfile)
def clinic_profile(clinic_id: str, db: Session = Depends(get_db)) -> ClinicProfile:
    clinic = db.get(Clinic, clinic_id)
    if clinic is None:
        raise not_found("CLINIC_NOT_FOUND", "Unknown clinic_id.")
    reviews = list(
        db.scalars(
            select(Review)
            .where(Review.clinic_id == clinic_id)
            .order_by(Review.created_at.desc())
            .limit(5)
        ).all()
    )
    rating = db.scalar(select(func.avg(Review.rating)).where(Review.clinic_id == clinic_id))
    review_count = db.scalar(select(func.count(Review.id)).where(Review.clinic_id == clinic_id)) or 0
    return ClinicProfile(
        clinic_id=clinic.id,
        name=clinic.name,
        address=clinic.address,
        area=clinic.area,
        pincode=clinic.pincode,
        fees_inr=clinic.fees_inr,
        hours=clinic.hours_json,
        is_demo=clinic.is_demo,
        doctors=[
            DoctorOut(
                name=doctor.name,
                specialty=doctor.specialty,
                qualifications=doctor.qualifications,
                years=doctor.years,
            )
            for doctor in clinic.doctors
        ],
        review_count=review_count,
        rating=round(float(rating), 2) if rating is not None else 0.0,
        recent_reviews=[
            {
                "review_id": review.id,
                "condition_tag": review.condition_tag,
                "rating": review.rating,
                "text": review.text,
                "source": review.source,
                "created_at": iso_utc(review.created_at),
            }
            for review in reviews
        ],
        disclaimer=DISCLAIMER,
        demo_notice=DEMO_LABEL if clinic.is_demo else None,
    )

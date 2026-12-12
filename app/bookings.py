"""Booking creation, status transitions and the pre-visit note."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.constants import BOOKING_STATUSES
from app.errors import bad_request, not_found, service_unavailable
from app.models import Booking, Clinic, Doctor, TriageEvent
from app.utils import extract_duration, iso_utc, new_id, utcnow

CONFIRMATION_ETA = "usually within 2 hours"
NOTE_LIMIT = 900


def _clean_inline(value: str, limit: int = 300) -> str:
    return " ".join(value.replace('"', "'").split())[:limit]


def build_doctor_note(
    *,
    booking_id: str,
    patient_name: str | None,
    consent_ts: datetime,
    raw_text: str,
    duration: str,
    language: str,
    channel: str,
    patient_summary: str,
    slot: str,
) -> str:
    note = (
        "TABIYAT PRE-VISIT NOTE\n"
        f"Ref: {booking_id}\n"
        f"Patient: {_clean_inline(patient_name, 120) if patient_name else 'not given'} · "
        f"consent given {iso_utc(consent_ts)}\n"
        f'Complaint (their words): "{_clean_inline(raw_text, 260)}"\n'
        f"Duration: {duration} · Language: {language} · Channel: {channel}\n"
        f"Summary: {_clean_inline(patient_summary, 260)}\n"
        "Red flags: none reported\n"
        f"Requested: {slot}\n"
        "This is patient-selected specialist routing, not a diagnosis. Please confirm the slot."
    )
    return note[:NOTE_LIMIT]


def _pick_doctor(clinic: Clinic, specialty: str) -> Doctor | None:
    exact = [d for d in clinic.doctors if d.specialty == specialty]
    if exact:
        return max(exact, key=lambda d: d.years)
    if specialty != "general_physician":
        gps = [d for d in clinic.doctors if d.specialty == "general_physician"]
        if gps:
            return max(gps, key=lambda d: d.years)
    return None


def create_booking(
    db: Session,
    *,
    triage: TriageEvent,
    clinic: Clinic,
    slot: datetime,
    channel: str,
    patient_name: str | None,
    phone_hash: str,
    consent: bool,
) -> Booking:
    if consent is not True:
        raise bad_request("CONSENT_REQUIRED", "consent must be true")
    if triage.urgency == "emergency" or triage.red_flags:
        raise bad_request(
            "EMERGENCY_BOOKING_NOT_ALLOWED",
            "Emergency symptoms must go to 108 or an emergency department, not a clinic booking.",
        )
    if slot.tzinfo is None:
        raise bad_request("INVALID_SLOT", "slot must include a timezone offset.")
    if slot < utcnow():
        raise bad_request("SLOT_IN_PAST", "slot must be in the future.")
    doctor = _pick_doctor(clinic, triage.specialty)
    if doctor is None:
        raise bad_request("SPECIALTY_NOT_AVAILABLE", "This clinic has no suitable doctor for the triage.")

    booking_id = new_id("bk_")
    consent_ts = utcnow()
    normalized = triage.normalized or {}
    duration = str(normalized.get("duration") or extract_duration(triage.text_raw))
    summary = str(normalized.get("patient_summary") or f"Patient reports {triage.text_raw}.")
    note = build_doctor_note(
        booking_id=booking_id,
        patient_name=patient_name,
        consent_ts=consent_ts,
        raw_text=triage.text_raw,
        duration=duration,
        language=triage.language,
        channel=channel,
        patient_summary=summary,
        slot=slot.isoformat(),
    )
    booking = Booking(
        id=booking_id,
        clinic_id=clinic.id,
        doctor_id=doctor.id,
        triage_id=triage.id,
        slot=slot,
        status="requested",
        channel=channel,
        patient_name=patient_name,
        phone_hash=phone_hash,
        doctor_note=note,
        consent_ts=consent_ts,
    )
    try:
        db.add(booking)
        db.commit()
        db.refresh(booking)
    except SQLAlchemyError:
        db.rollback()
        raise service_unavailable("DATABASE_UNAVAILABLE", "Could not create the booking.") from None
    return booking


def get_booking(db: Session, booking_id: str) -> Booking:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise not_found("BOOKING_NOT_FOUND", "Unknown booking id.")
    return booking


def list_bookings(db: Session, clinic_id: str, status: str | None) -> list[Booking]:
    if status and status not in BOOKING_STATUSES:
        raise bad_request("INVALID_STATUS", "Unknown booking status.")
    stmt = select(Booking).where(Booking.clinic_id == clinic_id)
    if status:
        stmt = stmt.where(Booking.status == status)
    return list(db.scalars(stmt.order_by(Booking.created_at.desc()).limit(100)).all())


def patch_booking(db: Session, booking_id: str, status: str, slot: datetime | None) -> Booking:
    booking = get_booking(db, booking_id)
    if status == "rescheduled":
        if slot is None:
            raise bad_request("INVALID_SLOT", "slot is required when status=rescheduled.")
        if slot.tzinfo is None:
            raise bad_request("INVALID_SLOT", "slot must include a timezone offset.")
        if slot < utcnow():
            raise bad_request("SLOT_IN_PAST", "slot must be in the future.")
        booking.slot = slot
    booking.status = status
    try:
        db.commit()
        db.refresh(booking)
    except SQLAlchemyError:
        db.rollback()
        raise service_unavailable("DATABASE_UNAVAILABLE", "Could not update the booking.") from None
    return booking

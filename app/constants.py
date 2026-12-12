"""Closed vocabularies and small location facts used by the service."""
from __future__ import annotations

SPECIALTIES: tuple[str, ...] = (
    "general_physician",
    "gastroenterologist",
    "dermatologist",
    "ent_specialist",
    "ophthalmologist",
    "orthopaedic",
    "neurologist",
    "cardiologist",
    "pulmonologist",
    "endocrinologist",
    "urologist",
    "gynaecologist",
    "paediatrician",
    "psychiatrist",
    "dentist",
    "nephrologist",
    "rheumatologist",
    "general_surgeon",
    "physiotherapist",
    "emergency_department",
)
SPECIALTY_SET = frozenset(SPECIALTIES)
URGENCIES = ("emergency", "urgent_24h", "soon_72h", "routine")
URGENCY_SET = frozenset(URGENCIES)
REVIEW_SOURCES = frozenset({"patient_submitted", "clinic_onboarded", "partner_feed"})
CHANNELS = frozenset({"imessage", "web", "asi_one"})
BOOKING_STATUSES = frozenset({"requested", "confirmed", "declined", "rescheduled"})
CONDITION_TAGS = SPECIALTY_SET | {"general"}

AREA_CENTRES: dict[str, tuple[float, float]] = {
    "marathahalli": (12.9569, 77.7011),
    "indiranagar": (12.9719, 77.6412),
    "koramangala": (12.9352, 77.6245),
    "hsr": (12.9121, 77.6446),
    "hsr layout": (12.9121, 77.6446),
    "whitefield": (12.9698, 77.7500),
    "jayanagar": (12.9250, 77.5838),
    "bellandur": (12.9304, 77.6784),
    "electronic city": (12.8452, 77.6602),
    "btm layout": (12.9166, 77.6101),
}

PINCODE_CENTRES: dict[str, tuple[float, float]] = {
    "560037": (12.9569, 77.7011),
    "560038": (12.9719, 77.6412),
    "560034": (12.9352, 77.6245),
    "560095": (12.9352, 77.6245),
    "560102": (12.9121, 77.6446),
    "560066": (12.9698, 77.7500),
    "560041": (12.9250, 77.5838),
    "560103": (12.9304, 77.6784),
    "560100": (12.8452, 77.6602),
    "560076": (12.9166, 77.6101),
}

DISCLAIMER = "Tabiyat helps you find care. It is not medical advice."
DEMO_LABEL = "Demo data: clinic and doctors are fictional."

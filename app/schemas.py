from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)

from app.constants import (
    BOOKING_STATUSES,
    CHANNELS,
    CONDITION_TAGS,
    DISCLAIMER,
    REVIEW_SOURCES,
    SPECIALTY_SET,
    URGENCY_SET,
)
from app.utils import iso_utc


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ErrorBody(ApiModel):
    code: str
    message: str


class ErrorResponse(ApiModel):
    error: ErrorBody


# ---------------------------------------------------------------- triage
class TriageRequest(ApiModel):
    text: str = Field(min_length=1, max_length=3000)
    language_hint: str = Field(default="auto", max_length=12)
    session_ref: str | None = Field(default=None, max_length=120)

    @field_validator("text")
    @classmethod
    def clean_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must not be blank")
        return value


class Alternate(ApiModel):
    specialty: str
    confidence: float = Field(ge=0, le=1)

    @field_validator("specialty")
    @classmethod
    def valid_specialty(cls, value: str) -> str:
        if value not in SPECIALTY_SET:
            raise ValueError(f"unknown specialty: {value}")
        return value


class TriageResponse(ApiModel):
    triage_id: str
    language_detected: str
    normalized_complaint: str
    specialty: str
    specialty_confidence: float = Field(ge=0, le=1)
    alternates: list[Alternate] = Field(default_factory=list, max_length=2)
    urgency: str
    red_flags: list[str] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list, max_length=2)
    patient_summary: str
    disclaimer: str = DISCLAIMER
    model: str
    latency_ms: int

    @field_validator("specialty")
    @classmethod
    def valid_specialty(cls, value: str) -> str:
        if value not in SPECIALTY_SET:
            raise ValueError(f"unknown specialty: {value}")
        return value

    @field_validator("urgency")
    @classmethod
    def valid_urgency(cls, value: str) -> str:
        if value not in URGENCY_SET:
            raise ValueError(f"unknown urgency: {value}")
        return value

    @model_validator(mode="after")
    def emergency_consistency(self):
        if self.red_flags and self.urgency != "emergency":
            raise ValueError("red_flags require urgency=emergency")
        if self.urgency == "emergency" and self.specialty != "emergency_department":
            raise ValueError("emergency urgency requires emergency_department")
        if len(self.follow_up_questions) > 2:
            raise ValueError("at most two follow-up questions")
        if len(self.alternates) > 2:
            raise ValueError("at most two alternates")
        return self


class ModelTriageOutput(ApiModel):
    """The subset the model is trusted to produce."""

    model_config = ConfigDict(extra="ignore")

    language_detected: str = "en"
    normalized_complaint: str = ""
    specialty: str = "general_physician"
    specialty_confidence: float = Field(default=0.3, ge=0, le=1)
    alternates: list[Alternate] = Field(default_factory=list)
    urgency: str = "routine"
    red_flag_candidates: list[str] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list)
    patient_summary: str = ""

    @field_validator("specialty")
    @classmethod
    def known_specialty(cls, value: str) -> str:
        return value if value in SPECIALTY_SET else "general_physician"

    @field_validator("urgency")
    @classmethod
    def known_urgency(cls, value: str) -> str:
        return value if value in URGENCY_SET else "routine"


# ---------------------------------------------------------------- search
class SearchRequest(ApiModel):
    triage_id: str = Field(min_length=1, max_length=30)
    area: str | None = Field(default=None, max_length=80)
    pincode: str | None = Field(default=None, pattern=r"^\d{6}$")
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    radius_km: float = Field(default=6, gt=0, le=25)
    limit: int = Field(default=3, ge=1, le=3)

    @model_validator(mode="after")
    def location_present(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("lat and lng must be supplied together")
        if self.lat is None and not self.area and not self.pincode:
            raise ValueError("area, pincode or lat/lng is required")
        return self


class DoctorOut(ApiModel):
    name: str
    specialty: str
    qualifications: str
    years: int


class ScoreBreakdown(ApiModel):
    specialty_fit: float
    review_relevance: float
    review_quality: float
    distance: float
    availability: float


class ReviewEvidence(ApiModel):
    matched_reviews: int
    summary_bullets: list[str]
    sources: list[str]
    demo_data: bool = False


class ClinicResult(ApiModel):
    clinic_id: str
    name: str
    doctor: DoctorOut
    address: str
    area: str
    distance_km: float
    fees_inr: int
    next_slot: datetime
    score: float
    score_breakdown: ScoreBreakdown
    review_evidence: ReviewEvidence


class SearchMeta(ApiModel):
    radius_km_requested: float
    radius_km_used: float
    widened: bool
    notice: str | None = None


class SearchResponse(ApiModel):
    results: list[ClinicResult]
    search_meta: SearchMeta | None = None


# ---------------------------------------------------------------- bookings
class BookingCreate(ApiModel):
    triage_id: str
    clinic_id: str
    slot: datetime
    channel: str
    patient_name: str | None = Field(default=None, max_length=120)
    phone_hash: str = Field(min_length=64, max_length=71)
    consent: bool

    @field_validator("channel")
    @classmethod
    def channel_ok(cls, value: str) -> str:
        if value not in CHANNELS:
            raise ValueError("channel must be imessage, web or asi_one")
        return value

    @field_validator("phone_hash")
    @classmethod
    def phone_hash_ok(cls, value: str) -> str:
        digest = value.removeprefix("sha256:")
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest.lower()):
            raise ValueError("phone_hash must be sha256 hex (optionally prefixed sha256:)")
        return value

    @model_validator(mode="after")
    def consent_true(self):
        if self.consent is not True:
            raise ValueError("consent must be true")
        return self


class BookingCreateResponse(ApiModel):
    booking_id: str
    status: Literal["requested"]
    doctor_note: str
    confirmation_eta: str


class BookingOut(ApiModel):
    booking_id: str
    clinic_id: str
    doctor_id: str
    triage_id: str
    slot: datetime
    status: str
    channel: str
    patient_name: str | None = None
    doctor_note: str
    consent_ts: datetime
    created_at: datetime
    updated_at: datetime | None = None

    @field_serializer("consent_ts", "created_at", "updated_at")
    def serialise_utc(self, value: datetime | None) -> str | None:
        return iso_utc(value) if value is not None else None


class BookingListResponse(ApiModel):
    bookings: list[BookingOut]


class BookingPatch(ApiModel):
    status: str
    slot: datetime | None = None

    @field_validator("status")
    @classmethod
    def status_ok(cls, value: str) -> str:
        if value not in {"confirmed", "declined", "rescheduled"}:
            raise ValueError("status must be confirmed, declined or rescheduled")
        return value

    @model_validator(mode="after")
    def reschedule_has_slot(self):
        if self.status == "rescheduled" and self.slot is None:
            raise ValueError("slot is required when status=rescheduled")
        return self


# ---------------------------------------------------------------- reviews
class ReviewCreate(ApiModel):
    source: str = "patient_submitted"
    condition_tag: str
    rating: int = Field(ge=1, le=5)
    wait_time_rating: int = Field(ge=1, le=5)
    clarity_rating: int = Field(ge=1, le=5)
    text: str = Field(min_length=1, max_length=1200)
    doctor_id: str | None = None
    verified: bool = False

    @field_validator("source")
    @classmethod
    def source_ok(cls, value: str) -> str:
        if value not in REVIEW_SOURCES:
            raise ValueError("invalid review source")
        return value

    @field_validator("condition_tag")
    @classmethod
    def tag_ok(cls, value: str) -> str:
        if value not in CONDITION_TAGS:
            raise ValueError("invalid condition_tag")
        return value


class ReviewOut(ApiModel):
    review_id: str
    clinic_id: str
    doctor_id: str | None
    source: str
    condition_tag: str
    rating: int
    wait_time_rating: int
    clarity_rating: int
    text: str
    verified: bool
    created_at: datetime

    @field_serializer("created_at")
    def serialise_utc(self, value: datetime) -> str:
        return iso_utc(value)


class SummarizeRequest(ApiModel):
    clinic_id: str
    complaint_terms: list[str] = Field(min_length=1, max_length=8)


class SummarizeResponse(ApiModel):
    bullets: list[str] = Field(max_length=2)
    matched_count: int


class HealthResponse(ApiModel):
    ok: bool
    db: str
    model: str


class ClinicProfile(ApiModel):
    clinic_id: str
    name: str
    address: str
    area: str
    pincode: str
    fees_inr: int
    hours: dict[str, Any]
    is_demo: bool
    doctors: list[DoctorOut]
    review_count: int
    rating: float
    recent_reviews: list[dict[str, Any]]
    disclaimer: str
    demo_notice: str | None = None


BOOKING_STATUS_SET = BOOKING_STATUSES

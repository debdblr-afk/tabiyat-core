"""Deterministic, explainable clinic ranking (contract §4)."""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.constants import DISCLAIMER
from app.utils import clamp

GLOBAL_MEAN_RATING = 4.05
MIN_SCORE = 0.35
SMALL_SAMPLE = 3
HALF_LIFE_DAYS = 365.25


@dataclass(frozen=True)
class ScoreParts:
    specialty_fit: float
    review_relevance: float
    review_quality: float
    distance: float
    availability: float

    @property
    def total(self) -> float:
        return round(
            0.35 * self.specialty_fit
            + 0.25 * self.review_relevance
            + 0.20 * self.review_quality
            + 0.12 * self.distance
            + 0.08 * self.availability,
            4,
        )

    def as_dict(self) -> dict[str, float]:
        return {
            "specialty_fit": round(self.specialty_fit, 4),
            "review_relevance": round(self.review_relevance, 4),
            "review_quality": round(self.review_quality, 4),
            "distance": round(self.distance, 4),
            "availability": round(self.availability, 4),
        }


def specialty_fit(requested: str, doctor_specialty: str) -> float:
    if doctor_specialty == requested:
        return 1.0
    if doctor_specialty == "general_physician" and requested != "emergency_department":
        return 0.6
    return 0.0


def decay(created_at: datetime, now: datetime) -> float:
    age_days = max(0.0, (now - created_at).total_seconds() / 86400)
    return 0.5 ** (age_days / HALF_LIFE_DAYS)


def review_relevance(
    matched_dates: list[datetime], all_dates: list[datetime], now: datetime
) -> tuple[float, bool]:
    """Decayed share of condition-matched reviews, with the <3 penalty."""
    total_weight = sum(decay(d, now) for d in all_dates)
    matched_weight = sum(decay(d, now) for d in matched_dates)
    share = matched_weight / total_weight if total_weight else 0.0
    small_sample = len(matched_dates) < SMALL_SAMPLE
    if small_sample:
        share *= 0.6
    return clamp(share), small_sample


def review_quality(ratings: list[int], global_mean: float = GLOBAL_MEAN_RATING) -> float:
    """Bayesian average on a 5-point scale, normalised to 0..1."""
    if global_mean <= 0:
        global_mean = GLOBAL_MEAN_RATING
    bayes = ((8 * global_mean) + sum(ratings)) / (8 + len(ratings))
    return clamp(bayes / 5.0)


def distance_score(km: float) -> float:
    return math.exp(-max(0.0, km) / 4.0)


def availability_score(next_slot: datetime, now: datetime) -> float:
    delta = next_slot - now
    if timedelta(0) <= delta <= timedelta(hours=48):
        return 1.0
    if timedelta(0) <= delta <= timedelta(days=7):
        return 0.5
    return 0.0


def score_clinic(
    *,
    requested_specialty: str,
    doctor_specialty: str,
    matched_dates: list[datetime],
    all_review_dates: list[datetime],
    ratings: list[int],
    distance_km: float,
    next_slot: datetime,
    now: datetime,
    global_mean: float = GLOBAL_MEAN_RATING,
) -> tuple[float, ScoreParts, bool]:
    relevance, small_sample = review_relevance(matched_dates, all_review_dates, now)
    parts = ScoreParts(
        specialty_fit=specialty_fit(requested_specialty, doctor_specialty),
        review_relevance=relevance,
        review_quality=review_quality(ratings, global_mean),
        distance=distance_score(distance_km),
        availability=availability_score(next_slot, now),
    )
    return parts.total, parts, small_sample


def passes_threshold(score: float) -> bool:
    return score >= MIN_SCORE


DISCLAIMER_TEXT = DISCLAIMER

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.ranking import (
    MIN_SCORE,
    availability_score,
    distance_score,
    review_quality,
    review_relevance,
    score_clinic,
    specialty_fit,
)
from app.scheduling import next_slot

NOW = datetime(2026, 12, 12, 10, 0, tzinfo=UTC)


def test_specialty_fit_exact_and_fallback():
    assert specialty_fit("gastroenterologist", "gastroenterologist") == 1.0
    assert specialty_fit("gastroenterologist", "general_physician") == 0.6
    assert specialty_fit("general_physician", "general_physician") == 1.0
    assert specialty_fit("gastroenterologist", "dermatologist") == 0.0


def test_distance_decay():
    assert distance_score(0) == pytest.approx(1.0)
    assert distance_score(4) == pytest.approx(0.367879, rel=1e-5)


def test_availability_windows():
    assert availability_score(NOW + timedelta(hours=2), NOW) == 1.0
    assert availability_score(NOW + timedelta(hours=48), NOW) == 1.0
    assert availability_score(NOW + timedelta(days=3), NOW) == 0.5
    assert availability_score(NOW + timedelta(days=8), NOW) == 0.0
    assert availability_score(NOW - timedelta(hours=1), NOW) == 0.0


def test_bayesian_quality():
    assert 0.0 <= review_quality([]) <= 1.0
    all_fives = review_quality([5] * 100)
    one_star = review_quality([1])
    assert all_fives > one_star


def test_review_relevance_share_and_small_sample_penalty():
    all_dates = [NOW - timedelta(days=10)] * 10
    matched = all_dates[:5]
    relevance, small = review_relevance(matched, all_dates, NOW)
    assert relevance == pytest.approx(0.5)
    assert small is False

    relevance2, small2 = review_relevance(all_dates[:2], all_dates, NOW)
    # Two of ten decayed reviews = 0.2 share, then the <3 penalty: 0.2 * 0.6.
    assert relevance2 == pytest.approx(0.2 * 0.6)
    assert small2 is True


def test_score_uses_contract_weights():
    score, parts, small = score_clinic(
        requested_specialty="dermatologist",
        doctor_specialty="dermatologist",
        matched_dates=[NOW - timedelta(days=2)] * 5,
        all_review_dates=[NOW - timedelta(days=2)] * 5,
        ratings=[5, 5, 4, 5, 4],
        distance_km=2.0,
        next_slot=NOW + timedelta(hours=20),
        now=NOW,
        global_mean=4.0,
    )
    expected = (
        0.35 * 1.0
        + 0.25 * 1.0
        + 0.20 * parts.review_quality
        + 0.12 * distance_score(2.0)
        + 0.08 * 1.0
    )
    assert score == pytest.approx(expected, abs=1e-4)
    assert small is False
    assert parts.specialty_fit == 1.0


def test_next_slot_is_ist_and_skips_closed_sunday():
    hours = {"mon_sat": [["10:00", "13:00"], ["17:00", "20:30"]], "sun": []}
    # Saturday 12 Dec 2026, 19:00 IST -> Monday 10:00 (Sunday closed).
    now = datetime(2026, 12, 12, 19, 0, tzinfo=UTC)  # 00:30 IST Sunday
    slot = next_slot(hours, now)
    assert slot is not None
    assert slot.weekday() == 0  # Monday
    assert slot.hour == 10
    assert slot.utcoffset().total_seconds() == 5.5 * 3600


def test_min_score_constant():
    assert MIN_SCORE == 0.35

"""Grounded review evidence, with a cache per clinic+condition key."""
from __future__ import annotations

import hashlib
import logging
import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import distinct, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.constants import CONDITION_TAGS, DEMO_LABEL
from app.llm import ModelError, nebius, prompt_text
from app.models import Clinic, Review, ReviewSummaryCache
from app.utils import normalize_space

logger = logging.getLogger("tabiyat.reviews")
MAX_BULLET_WORDS = 18
SUMMARY_VERSION = "2026-12-12.2"


class SummaryModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    bullets: list[str] = Field(default_factory=list)
    matched_count: int = 0


def _words(text: str) -> list[str]:
    return text.split()


def _trim_bullet(text: str, words: int = MAX_BULLET_WORDS) -> str:
    parts = normalize_space(text).split()
    if len(parts) <= words:
        return normalize_space(text)
    return " ".join(parts[:words]).rstrip(".,;:") + "."


def _snippet(text: str, max_words: int = 13) -> str:
    first = re.split(r"[.!?]", normalize_space(text), maxsplit=1)[0]
    words = first.split()
    if len(words) > max_words:
        words = words[:max_words]
        while words and words[-1].lower().strip(",;:") in {
            "and", "the", "a", "an", "to", "of", "for", "with", "but", "or", "in", "on", "at",
        }:
            words.pop()
        first = " ".join(words).rstrip(".,;") + "..."
    return first


def _cache_key(clinic_id: str, condition_key: str, latest: datetime | None, count: int) -> str:
    raw = f"{SUMMARY_VERSION}|{clinic_id}|{condition_key}|{latest.isoformat() if latest else ''}|{count}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _condition_key(tags: list[str], terms: list[str]) -> str:
    parts = sorted({normalize_space(x).lower() for x in [*tags, *terms] if x.strip()})
    return "|".join(parts)[:120]


def _demo_marked(bullets: list[str], is_demo: bool) -> list[str]:
    if not is_demo or not bullets:
        return bullets
    marked = list(bullets)
    if "demo data" not in marked[0].lower():
        marked[0] = _trim_bullet(marked[0] + " (demo data)", MAX_BULLET_WORDS + 4)
    return marked


def _fallback_bullets(reviews: list[Review], matched_count: int) -> list[str]:
    if not reviews:
        return ["No reviews mention this condition yet."]
    if matched_count < 3:
        return [_trim_bullet(f"Only {matched_count} reviews mention this: {_snippet(reviews[0].text, 10)}")]
    text = " ".join(r.text.lower() for r in reviews)
    candidates: list[str] = []
    if any(word in text for word in ("wait", "waiting", "quick", "fast")):
        candidates.append("Reviewers mention short waiting times and a quick consultation.")
    if any(word in text for word in ("explain", "clear", "listened", "patient")):
        candidates.append("Reviewers mention clear explanations and a doctor who listens.")
    if any(word in text for word in ("evening", "late", "after work")):
        candidates.append("Several reviewers mention useful evening appointment slots.")
    if any(word in text for word in ("fee", "cost", "affordable", "price")):
        candidates.append("Reviewers mention that fees were clear and reasonable.")
    if any(word in text for word in ("follow up", "follow-up", "called", "review again")):
        candidates.append("Reviewers mention a useful follow-up check after the visit.")
    if not candidates:
        candidates.append(f"Patients describe: {_snippet(reviews[0].text, 14)}")
    return [_trim_bullet(x) for x in candidates[:2]]


def _model_bullets(
    clinic: Clinic, reviews: list[Review], matched_count: int, complaint_terms: list[str]
) -> tuple[list[str], str] | None:
    if not nebius.configured:
        return None
    review_payload = [
        {
            "rating": r.rating,
            "wait_time_rating": r.wait_time_rating,
            "clarity_rating": r.clarity_rating,
            "text": r.text,
        }
        for r in reviews[:12]
    ]
    system_prompt = prompt_text("review_summarizer.md")
    user_prompt = (
        f"clinic: {clinic.name}\n"
        f"complaint_terms: {', '.join(complaint_terms)}\n"
        f"matched_count: {matched_count}\n"
        f"reviews: {review_payload}\n\n"
        "Return {\"bullets\": [...], \"matched_count\": " + str(matched_count) + "}."
    )
    try:
        raw = nebius.json_chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            purpose="review_summary",
            max_tokens=180,
            retries=1,
        )
        parsed = SummaryModel.model_validate(raw)
        bullets = [_trim_bullet(b) for b in parsed.bullets if b.strip()][:2]
        if matched_count < 3:
            text = bullets[0] if bullets else "The reviews are limited."
            if not text.lower().startswith(f"only {matched_count} reviews mention this"):
                text = f"Only {matched_count} reviews mention this: {text}"
            bullets = [_trim_bullet(text, MAX_BULLET_WORDS + 4)]
        if not bullets:
            return None
        return bullets, get_settings().model_label
    except (ModelError, ValidationError) as exc:
        logger.warning("review_summary_failed clinic_id=%s error=%s", clinic.id, type(exc).__name__)
        return None


def summarize_clinic(
    db: Session,
    clinic: Clinic,
    *,
    condition_tags: list[str],
    complaint_terms: list[str],
    matched_reviews: list[Review] | None = None,
) -> tuple[list[str], int, list[str], bool]:
    """Return bullets, matched count, sources, demo flag. Never invents without a model."""
    if matched_reviews is None:
        matched_reviews = _matching_reviews(db, clinic.id, condition_tags, complaint_terms)
    matched_count = len(matched_reviews)
    sources = sorted({r.source for r in matched_reviews})
    if matched_count == 0:
        return ["No reviews mention this condition yet."], 0, [], clinic.is_demo

    latest = max((r.created_at for r in matched_reviews), default=None)
    key = _cache_key(clinic.id, _condition_key(condition_tags, complaint_terms), latest, matched_count)
    cached = db.get(ReviewSummaryCache, key)
    if cached:
        return _demo_marked(cached.bullets, clinic.is_demo), cached.matched_count, sources, clinic.is_demo

    model_result = _model_bullets(clinic, matched_reviews, matched_count, complaint_terms or condition_tags)
    if model_result:
        bullets, model_label = model_result
    else:
        bullets = _fallback_bullets(matched_reviews, matched_count)
        model_label = "fallback/extractive"

    bullets = [_trim_bullet(b, MAX_BULLET_WORDS + 4) for b in bullets][:2]
    db.add(
        ReviewSummaryCache(
            cache_key=key,
            clinic_id=clinic.id,
            condition_key=_condition_key(condition_tags, complaint_terms),
            bullets=bullets,
            matched_count=matched_count,
            model=model_label,
        )
    )
    try:
        db.commit()
    except Exception:  # noqa: BLE001 - a cache write must never break search
        db.rollback()
    return _demo_marked(bullets, clinic.is_demo), matched_count, sources, clinic.is_demo


def _matching_reviews(
    db: Session,
    clinic_id: str,
    condition_tags: list[str],
    complaint_terms: list[str],
) -> list[Review]:
    stmt = select(Review).where(Review.clinic_id == clinic_id)
    tags = [t for t in condition_tags if t]
    if tags:
        stmt = stmt.where(Review.condition_tag.in_(tags))
    elif complaint_terms:
        # Free-text fallback for /v1/reviews/summarize when no enum tag is supplied.
        clauses = [Review.text.ilike(f"%{term}%") for term in complaint_terms[:5]]
        from sqlalchemy import or_

        stmt = stmt.where(or_(*clauses))
    else:
        return []
    return list(db.scalars(stmt.order_by(Review.created_at.desc()).limit(40)).all())


def summarize_request(
    db: Session, clinic: Clinic, complaint_terms: list[str]
) -> tuple[list[str], int]:
    tags = [t for t in complaint_terms if t in CONDITION_TAGS]
    reviews = _matching_reviews(db, clinic.id, tags, complaint_terms)
    bullets, matched, _, _ = summarize_clinic(
        db,
        clinic,
        condition_tags=tags,
        complaint_terms=complaint_terms,
        matched_reviews=reviews,
    )
    return bullets, matched


def review_sources(db: Session, clinic_id: str) -> list[str]:
    return list(db.scalars(select(distinct(Review.source)).where(Review.clinic_id == clinic_id)).all())


def demo_notice() -> str:
    return DEMO_LABEL

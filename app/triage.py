"""Triage orchestration: deterministic red flags, then one model, then fallback."""
from __future__ import annotations

import logging
import time
from typing import Any

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import fallback
from app.config import get_settings
from app.constants import DISCLAIMER, SPECIALTY_SET
from app.errors import service_unavailable
from app.llm import ModelError, nebius, prompt_text
from app.models import TriageEvent
from app.red_flags import assess_red_flags, crosscheck_model_candidates, red_flag_summary
from app.schemas import Alternate, ModelTriageOutput, TriageRequest, TriageResponse
from app.utils import detect_language, extract_duration, new_id, normalize_space, sha256_hex

logger = logging.getLogger("tabiyat.triage")


def _truncate_summary(summary: str) -> str:
    words = summary.strip().split()
    if len(words) <= 30:
        return summary.strip()
    return " ".join(words[:29]).rstrip(".,;") + "."


def _emergency_response(text: str, start: float, hits) -> dict[str, Any]:
    codes = [hit.code for hit in hits]
    labels = red_flag_summary(codes)
    summary = f"Emergency warning signs reported: {labels}. Call 108 or go to the nearest emergency department now."
    return {
        "language_detected": detect_language(text),
        "normalized_complaint": f"Emergency symptoms reported: {labels}.",
        "specialty": "emergency_department",
        "specialty_confidence": 0.99,
        "alternates": [],
        "urgency": "emergency",
        "red_flags": codes,
        "follow_up_questions": [],
        "patient_summary": _truncate_summary(summary),
        "disclaimer": DISCLAIMER,
        "model": "rules/red_flags",
        "latency_ms": int((time.perf_counter() - start) * 1000),
    }


def _normalise_model_output(raw: dict[str, Any], text: str) -> ModelTriageOutput:
    # Accept a few harmless slips before rejecting an otherwise useful answer.
    if "red_flag_candidates" not in raw and "red_flags" in raw:
        raw["red_flag_candidates"] = raw.get("red_flags") or []
    alternates = raw.get("alternates")
    if isinstance(alternates, list):
        raw["alternates"] = [
            item
            for item in alternates
            if isinstance(item, dict) and item.get("specialty") in SPECIALTY_SET
        ]
    else:
        raw["alternates"] = []
    if "follow_up_questions" not in raw or not isinstance(raw.get("follow_up_questions"), list):
        raw["follow_up_questions"] = []
    output = ModelTriageOutput.model_validate(raw)
    confidence = output.specialty_confidence
    if confidence > 1:
        confidence = confidence / 100 if confidence <= 100 else 1.0
    output.specialty_confidence = max(0.0, min(1.0, confidence))

    allowed = []
    seen = {output.specialty}
    for alternate in output.alternates:
        if alternate.specialty in SPECIALTY_SET and alternate.specialty not in seen:
            allowed.append(alternate)
            seen.add(alternate.specialty)
    output.alternates = allowed[:2]

    if output.specialty_confidence < 0.55 and output.specialty != "general_physician":
        original = output.specialty
        output.specialty = "general_physician"
        if not any(a.specialty == original for a in output.alternates):
            output.alternates = ([Alternate(specialty=original, confidence=output.specialty_confidence)]
                                 + output.alternates)[:2]

    output.follow_up_questions = [q.strip() for q in output.follow_up_questions if q.strip()][:2]
    output.normalized_complaint = normalize_space(output.normalized_complaint or text)
    output.patient_summary = _truncate_summary(output.patient_summary or f"Patient reports {text}.")
    if not output.language_detected:
        output.language_detected = detect_language(text)
    return output


def _model_triage(text: str, language_hint: str) -> tuple[ModelTriageOutput | None, str]:
    if not nebius.configured:
        return None, "fallback/keyword"
    system_prompt = prompt_text("triage.md")
    user_prompt = (
        f"language_hint: {language_hint}\n"
        "patient_complaint:\n"
        f"{text}\n\n"
        "Return the JSON object now."
    )
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            raw = nebius.json_chat(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                purpose="triage",
                retries=0,
            )
            output = _normalise_model_output(raw, text)
            logger.info(
                "triage_model_ok attempt=%d specialty=%s confidence=%.2f urgency=%s",
                attempt + 1,
                output.specialty,
                output.specialty_confidence,
                output.urgency,
            )
            return output, get_settings().model_label
        except (ModelError, ValidationError) as exc:
            last_error = exc
            logger.warning(
                "triage_model_attempt_failed attempt=%d error=%s",
                attempt + 1,
                type(exc).__name__,
            )
    if last_error:
        logger.error("triage_model_failed error=%s falling_back=true", type(last_error).__name__)
    return None, "fallback/keyword"


def _fallback_triage(text: str) -> dict[str, Any]:
    result = fallback.classify(text)
    return {
        "language_detected": result.language_detected,
        "normalized_complaint": result.normalized_complaint,
        "specialty": result.specialty,
        "specialty_confidence": result.confidence,
        "alternates": [{"specialty": s, "confidence": c} for s, c in result.alternates],
        "urgency": result.urgency,
        "red_flags": [],
        "follow_up_questions": result.follow_up_questions,
        "patient_summary": result.patient_summary,
        "disclaimer": DISCLAIMER,
        "model": "fallback/keyword",
    }


def run_triage(db: Session, request: TriageRequest) -> TriageResponse:
    started = time.perf_counter()
    text = request.text
    hits = assess_red_flags(text)
    if hits:
        payload = _emergency_response(text, started, hits)
        model_label = "rules/red_flags"
        normalized: dict[str, Any] = {
            "red_flag_candidates": [hit.code for hit in hits],
            "emergency_labels": [hit.label for hit in hits],
            "duration": None,
        }
    else:
        output, label = _model_triage(text, request.language_hint)
        if output is None:
            payload = _fallback_triage(text)
            model_label = "fallback/keyword"
            normalized = {"fallback": True}
        else:
            candidates = output.red_flag_candidates
            confirmed = crosscheck_model_candidates(candidates, text)
            red_flags: list[str] = []
            if output.urgency == "emergency" or output.specialty == "emergency_department":
                payload_urgency = "emergency"
                payload_specialty = "emergency_department"
                red_flags = confirmed or ["model_flagged_emergency"]
            else:
                payload_urgency = output.urgency
                payload_specialty = output.specialty
            payload = {
                "language_detected": output.language_detected,
                "normalized_complaint": output.normalized_complaint,
                "specialty": payload_specialty,
                "specialty_confidence": output.specialty_confidence,
                "alternates": [a.model_dump() for a in output.alternates],
                "urgency": payload_urgency,
                "red_flags": red_flags,
                "follow_up_questions": [] if payload_urgency == "emergency" else output.follow_up_questions,
                "patient_summary": output.patient_summary,
                "disclaimer": DISCLAIMER,
                "model": label,
            }
            if payload_urgency == "emergency":
                payload["specialty_confidence"] = max(0.9, output.specialty_confidence)
                payload["patient_summary"] = _truncate_summary(
                    "Emergency warning signs reported. Call 108 or go to the nearest emergency department now."
                )
            model_label = label
            normalized = {
                "red_flag_candidates": candidates,
                "confirmed_candidates": confirmed,
                "duration": extract_duration(text),
                "alternates": payload["alternates"],
            }
        payload["latency_ms"] = int((time.perf_counter() - started) * 1000)

    if request.language_hint not in {"", "auto", None} and payload["language_detected"] in {"en", ""}:
        payload["language_detected"] = request.language_hint

    response = TriageResponse(triage_id=new_id("tr_"), **payload)
    normalized.update(
        {
            "patient_summary": response.patient_summary,
            "normalized_complaint": response.normalized_complaint,
            "follow_up_questions": response.follow_up_questions,
        }
    )
    event = TriageEvent(
        id=response.triage_id,
        text_raw=text,
        text_hash=sha256_hex(text),
        language=response.language_detected,
        specialty=response.specialty,
        confidence=response.specialty_confidence,
        urgency=response.urgency,
        red_flags=response.red_flags,
        normalized=normalized,
        model=model_label,
        latency_ms=response.latency_ms,
        session_ref=request.session_ref,
    )
    try:
        db.add(event)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("triage_persist_failed triage_id=%s", response.triage_id)
        raise service_unavailable("DATABASE_UNAVAILABLE", "Could not save the triage event.") from None
    return response

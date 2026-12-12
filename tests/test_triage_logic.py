from __future__ import annotations

import pytest

from app.fallback import classify
from app.llm import ModelOutputError, _parse_json_object
from app.triage import _normalise_model_output


def test_low_confidence_is_forced_to_general_physician():
    output = _normalise_model_output(
        {
            "language_detected": "en",
            "normalized_complaint": "itchy rash",
            "specialty": "dermatologist",
            "specialty_confidence": 0.4,
            "alternates": [],
            "urgency": "routine",
            "red_flag_candidates": [],
            "follow_up_questions": [],
            "patient_summary": "Two weeks of itchy rash.",
        },
        "itchy rash",
    )
    assert output.specialty == "general_physician"
    assert output.alternates[0].specialty == "dermatologist"


def test_alternates_are_capped_and_deduplicated():
    output = _normalise_model_output(
        {
            "language_detected": "en",
            "normalized_complaint": "x",
            "specialty": "gastroenterologist",
            "specialty_confidence": 0.8,
            "alternates": [
                {"specialty": "general_physician", "confidence": 0.1},
                {"specialty": "general_physician", "confidence": 0.1},
                {"specialty": "physician", "confidence": 0.1},
            ],
            "urgency": "routine",
            "red_flag_candidates": [],
            "follow_up_questions": ["a", "b", "c"],
            "patient_summary": "one two three",
        },
        "x",
    )
    assert len(output.alternates) == 1
    assert len(output.follow_up_questions) == 2


def test_summary_is_truncated_to_30_words():
    summary = " ".join(f"word{i}" for i in range(50))
    output = _normalise_model_output(
        {
            "language_detected": "en",
            "normalized_complaint": "x",
            "specialty": "general_physician",
            "specialty_confidence": 0.8,
            "urn": "routine",
            "urgency": "routine",
            "patient_summary": summary,
        },
        "x",
    )
    assert len(output.patient_summary.split()) <= 30


def test_parse_json_fence():
    assert _parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}


def test_parse_json_failure():
    with pytest.raises(ModelOutputError):
        _parse_json_object("not json")


def test_fallback_classifier_handles_hinglish_and_kannada():
    assert classify("6 hafte se seene mein jalan").specialty == "gastroenterologist"
    assert classify("kannu nodoke blur agide").specialty == "ophthalmologist"


def test_fallback_is_general_physician_when_unknown():
    result = classify("something feels off")
    assert result.specialty == "general_physician"
    assert result.confidence == pytest.approx(0.3)

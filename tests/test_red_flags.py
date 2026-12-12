from __future__ import annotations

import pytest

from app.red_flags import assess_red_flags, red_flag_codes


def codes(text: str) -> set[str]:
    return {hit.code for hit in assess_red_flags(text)}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("I have chest pain and I am sweating", "chest_pain_with_sweating_or_radiation"),
        ("chest tightness going to my left arm", "chest_pain_with_sweating_or_radiation"),
        ("her face is drooping and speech is slurred", "stroke_signs"),
        ("one side arm weakness since morning", "stroke_signs"),
        ("breathless at rest and cannot speak full sentences", "breathless_at_rest"),
        ("bleeding heavily and blood is not stopping", "uncontrolled_bleeding"),
        ("first seizure today", "seizure"),
        ("sudden vision loss in the left eye", "sudden_vision_loss"),
        ("severe abdominal pain and a rigid abdomen", "rigid_abdomen"),
        ("high fever with neck stiffness", "fever_with_neck_stiffness_or_rash"),
        ("fever and rash all over", "fever_with_neck_stiffness_or_rash"),
        ("I want to die", "suicidal_intent"),
        ("I am 8 weeks pregnant and bleeding", "pregnancy_with_bleeding"),
        ("my 2 month old baby has fever", "infant_under_3_months_with_fever"),
        ("lips and tongue swelling", "airway_swelling"),
        ("swelling of the throat", "airway_swelling"),
        ("head injury and vomiting", "head_injury_with_vomiting_or_drowsiness"),
        ("fell and hit head, now very drowsy", "head_injury_with_vomiting_or_drowsiness"),
    ],
)
def test_emergencies_fire(text: str, expected: str):
    assert expected in codes(text)


@pytest.mark.parametrize(
    "text",
    [
        "no chest pain, just acidity",
        "I have chest pain but no sweating",
        "chest pain and no sweating",
        "no chest pain and sweating",
        "I am not breathless at rest",
        "no bleeding at all",
        "no seizure ever",
        "no sudden vision loss",
        "fever but no neck stiffness and no rash",
        "I am not suicidal",
        "I have no thoughts of self harm",
        "not pregnant and no bleeding",
        "my 8 month old baby has fever",
        "head injury but no vomiting and not drowsy",
        "no throat swelling",
        "no face droop and no arm weakness",
    ],
)
def test_negation_does_not_fire(text: str):
    assert red_flag_codes(text) == []


def test_negation_after_concept():
    assert red_flag_codes("chest pain nahi hai") == []
    assert red_flag_codes("bukhar nahi hai, rash bhi nahi") == []


def test_contrast_clause_does_not_hide_emergency():
    assert "chest_pain_with_sweating_or_radiation" in codes(
        "I am not sure what it is but I have chest pain and sweating"
    )


def test_english_chest_pain_without_sweat_is_not_this_rule():
    assert codes("chest pain when I climb stairs") == set()


def test_emergency_labels_are_human_readable():
    hits = assess_red_flags("sudden vision loss")
    assert hits[0].label == "Sudden loss of vision"

from __future__ import annotations

from app.utils import detect_language, hash_phone, new_id


def test_id_shape_and_prefix():
    rid = new_id("tr_")
    assert rid.startswith("tr_")
    assert 25 <= len(rid) <= 30


def test_phone_hash_is_salted_sha256():
    first = hash_phone("+919876543210")
    second = hash_phone("+91 98765 43210")
    assert first == second
    assert first.startswith("sha256:")
    assert len(first) == 71
    assert "+919876543210" not in first


def test_language_detection():
    assert detect_language("मुझे बुखार है") == "hi"
    assert detect_language("ನನಗೆ ಜ್ವರ ಇದೆ") == "kn"
    assert detect_language("mujhe pet mein dard hai bahut din se") in {"hi-Latn", "en"}
    assert detect_language("I have a fever and body ache") == "en"

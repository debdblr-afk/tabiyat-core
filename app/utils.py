from __future__ import annotations

import hashlib
import math
import os
import re
import secrets
import time
from datetime import UTC, datetime

from app.config import get_settings

_ULID_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def new_id(prefix: str) -> str:
    """A monotonic-enough ULID with the contract's short prefix."""
    stamp = int(time.time() * 1000)
    time_part = "".join(_ULID_ALPHABET[(stamp >> (5 * i)) & 31] for i in range(9, -1, -1))
    random_part = "".join(secrets.choice(_ULID_ALPHABET) for _ in range(16))
    return f"{prefix}{time_part}{random_part}"


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def hash_phone(e164: str) -> str:
    """`phone_hash = sha256(salt + e164)`, as specified in the contract."""
    salt = os.getenv("PHONE_HASH_SALT") or get_settings().phone_hash_salt
    normalized = e164.strip().replace(" ", "").replace("-", "")
    return "sha256:" + sha256_hex(salt + normalized)


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    radius = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def iso_utc(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def utcnow() -> datetime:
    return datetime.now(UTC)


def detect_language(text: str) -> str:
    """Cheap script detection; the model refines this when available."""
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    if re.search(r"[\u0C80-\u0CFF]", text):
        return "kn"
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if re.search(r"[\u0C00-\u0C7F]", text):
        return "te"
    if re.search(r"[\u0980-\u09FF]", text):
        return "bn"
    if re.search(r"[\u0A80-\u0AFF]", text):
        return "gu"
    hinglish_markers = {
        "hai", "nahi", "nahin", "mujhe", "mera", "meri", "pet", "dard", "bukhar",
        "saans", "khoon", "sir", "aankh", "thak", "bahut", "din", "se", "ho", "raha",
        "rahi", "ka", "ki", "mein", "aur", "ko", "wala", "roz", "abhi",
    }
    words = set(re.findall(r"[a-z]+", text.lower()))
    if len(words & hinglish_markers) >= 2:
        return "hi-Latn"
    return "en"


def extract_duration(text: str) -> str:
    text_l = text.lower()
    patterns = [
        (r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s*(day|days|din)\b", "days"),
        (r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s*(week|weeks|hafte|hafta|hafte se)\b", "weeks"),
        (r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s*(month|months|mahine|mahina)\b", "months"),
        (r"\b(\d+|one|two|three|four|five)\s*(year|years|saal|sal)\b", "years"),
        (r"\b(\d+)\s*(hour|hours|ghante|ghanta)\b", "hours"),
    ]
    for pattern, unit in patterns:
        match = re.search(pattern, text_l)
        if match:
            return f"{match.group(1)} {unit}"
    if "since yesterday" in text_l or "kal se" in text_l:
        return "since yesterday"
    if "today" in text_l or "aaj" in text_l:
        return "since today"
    if "many years" in text_l or "saalon" in text_l:
        return "many years"
    return "not stated"


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()

"""Turn demo clinic hours into a real, timezone-aware next slot."""
from __future__ import annotations

from datetime import datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def _parse_sessions(hours: dict[str, Any], day_key: str) -> list[tuple[time, time]]:
    raw = hours.get(day_key)
    if isinstance(raw, str):
        if raw.lower() in {"closed", "off", ""}:
            return []
        raw = [part.strip() for part in raw.split(",")]
    sessions: list[tuple[time, time]] = []
    if not raw:
        return sessions
    for item in raw:
        if isinstance(item, str):
            if "-" not in item:
                continue
            start_s, end_s = item.split("-", 1)
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            start_s, end_s = item
        else:
            continue
        try:
            sessions.append((time.fromisoformat(start_s.strip()), time.fromisoformat(end_s.strip())))
        except ValueError:
            continue
    return sessions


def day_sessions(hours: dict[str, Any], day: datetime) -> list[tuple[time, time]]:
    key = WEEKDAYS[day.weekday()]
    sessions = _parse_sessions(hours, key)
    # `mon_sat` is a convenient seed shorthand.
    if not sessions and key in {"mon", "tue", "wed", "thu", "fri", "sat"}:
        sessions = _parse_sessions(hours, "mon_sat")
    return sessions


def next_slot(hours: dict[str, Any], now: datetime, lookahead_days: int = 14) -> datetime | None:
    now_ist = now.astimezone(IST)
    earliest = now_ist + timedelta(hours=2)
    for offset in range(lookahead_days):
        day = (now_ist + timedelta(days=offset)).date()
        probe = datetime.combine(day, time(0, 0), tzinfo=IST)
        for start, end in day_sessions(hours, probe):
            cursor = datetime.combine(day, start, tzinfo=IST)
            close = datetime.combine(day, end, tzinfo=IST)
            while cursor + timedelta(minutes=30) <= close:
                if cursor >= earliest:
                    return cursor
                cursor += timedelta(minutes=30)
    return None

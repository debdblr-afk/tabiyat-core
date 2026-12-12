#!/usr/bin/env python3
"""Redact raw triage text older than the retention window (default 30 days).

Bookings keep their pre-visit note, but the triage event itself is scrubbed so
the original free-text complaint is no longer retained. Run daily via cron:

    0 3 * * * cd /srv/tabiyat-core && .venv/bin/python scripts/purge_old_triage.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text

from app.db import engine


def purge(days: int) -> int:
    with engine.begin() as conn:
        result = conn.execute(
            text(
                """
                UPDATE triage_events
                SET text_raw = '[redacted after retention window]',
                    normalized = jsonb_build_object('purged', true)
                WHERE created_at < now() - make_interval(days => :days)
                  AND text_raw <> '[redacted after retention window]'
                """
            ),
            {"days": days},
        )
        return result.rowcount or 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=30)
    args = parser.parse_args()
    count = purge(args.days)
    print(f"redacted {count} triage event(s) older than {args.days} days")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

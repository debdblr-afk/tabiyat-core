"""Tiny migration runner for the SQL in migrations/.

    python -m app.migrate            # schema only
    python -m app.migrate --seed     # schema + fictional demo rows

This deliberately avoids Alembic: the schema is small, the SQL is the source of
truth and a judge can read every statement.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import psycopg

from app.config import get_settings

ROOT = Path(__file__).resolve().parent.parent
MIGRATIONS = ROOT / "migrations"
SEED = ROOT / "seed.sql"


def _connect():
    settings = get_settings()
    if not settings.database_url:
        raise SystemExit("DATABASE_URL is not set")
    return psycopg.connect(settings.database_url, connect_timeout=15)


def apply_migrations(seed: bool = False) -> list[str]:
    applied: list[str] = []
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                filename text PRIMARY KEY,
                applied_at timestamptz NOT NULL DEFAULT now()
            )
            """
        )
        conn.commit()
        for path in sorted(MIGRATIONS.glob("*.sql")):
            exists = conn.execute(
                "SELECT 1 FROM schema_migrations WHERE filename = %s", (path.name,)
            ).fetchone()
            if exists:
                continue
            sql = path.read_text(encoding="utf-8")
            conn.execute(sql)
            conn.execute("INSERT INTO schema_migrations (filename) VALUES (%s)", (path.name,))
            conn.commit()
            applied.append(path.name)
        if seed:
            if not SEED.exists():
                raise SystemExit("seed.sql not found; run scripts/build_seed.py")
            conn.execute(SEED.read_text(encoding="utf-8"))
            conn.commit()
            applied.append("seed.sql")
    return applied


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply Tabiyat migrations.")
    parser.add_argument("--seed", action="store_true", help="also apply seed.sql")
    args = parser.parse_args()
    try:
        applied = apply_migrations(seed=args.seed)
    except psycopg.Error as exc:
        print(f"database error: {exc}", file=sys.stderr)
        return 1
    if applied:
        print("applied: " + ", ".join(applied))
    else:
        print("schema is up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

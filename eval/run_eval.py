#!/usr/bin/env python3
"""40-case routing eval.

    python eval/run_eval.py                 # direct service, real model if configured
    python eval/run_eval.py --base-url http://127.0.0.1:8080

The direct mode needs DATABASE_URL and the API key in .env. It prints accuracy,
top confusion pairs, average latency and token spend, and writes eval/report.md.
Gate: >= 85% specialty accuracy and 0 missed emergencies.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES_PATH = ROOT / "eval" / "cases.json"
REPORT_PATH = ROOT / "eval" / "report.md"


def load_cases() -> list[dict]:
    return json.loads(CASES_PATH.read_text(encoding="utf-8"))


def run_direct(cases: list[dict]) -> tuple[list[dict], dict]:
    sys.path.insert(0, str(ROOT))
    from app.config import get_settings
    from app.db import SessionLocal
    from app.llm import cost_tracker
    from app.schemas import TriageRequest
    from app.triage import run_triage

    cost_tracker.reset()
    results: list[dict] = []
    settings = get_settings()
    with SessionLocal() as db:
        for case in cases:
            started = time.perf_counter()
            try:
                response = run_triage(
                    db,
                    TriageRequest(
                        text=case["text"],
                        language_hint=case.get("language", "auto"),
                        session_ref=f"eval:{case['id']}",
                    ),
                )
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                results.append(
                    {
                        **case,
                        "got_specialty": response.specialty,
                        "got_urgency": response.urgency,
                        "got_confidence": response.specialty_confidence,
                        "got_model": response.model,
                        "latency_ms": elapsed_ms,
                        "error": None,
                    }
                )
            except Exception as exc:  # noqa: BLE001
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                results.append(
                    {
                        **case,
                        "got_specialty": None,
                        "got_urgency": None,
                        "got_confidence": None,
                        "got_model": None,
                        "latency_ms": elapsed_ms,
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )
    usage = cost_tracker.snapshot()
    usage["model"] = settings.nebius_model
    usage["base_url"] = settings.nebius_base_url
    usage["configured"] = settings.model_configured
    return results, usage


def run_http(cases: list[dict], base_url: str, api_key: str) -> tuple[list[dict], dict]:
    import httpx

    results: list[dict] = []
    with httpx.Client(base_url=base_url.rstrip("/"), timeout=45) as client:
        for case in cases:
            started = time.perf_counter()
            try:
                response = client.post(
                    "/v1/triage",
                    headers={"X-Api-Key": api_key},
                    json={"text": case["text"], "language_hint": case.get("language", "auto")},
                )
                response.raise_for_status()
                payload = response.json()
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                results.append(
                    {
                        **case,
                        "got_specialty": payload["specialty"],
                        "got_urgency": payload["urgency"],
                        "got_confidence": payload["specialty_confidence"],
                        "got_model": payload["model"],
                        "latency_ms": elapsed_ms,
                        "error": None,
                    }
                )
            except Exception as exc:  # noqa: BLE001
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                results.append(
                    {
                        **case,
                        "got_specialty": None,
                        "got_urgency": None,
                        "got_confidence": None,
                        "got_model": None,
                        "latency_ms": elapsed_ms,
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )
    return results, {"mode": "http", "estimated_usd": None, "total_tokens": None}


def evaluate(results: list[dict]) -> dict:
    total = len(results)
    correct = sum(1 for r in results if r["got_specialty"] == r["expected_specialty"])
    emergencies = [r for r in results if r["emergency"]]
    missed = [
        r
        for r in emergencies
        if not (r["got_urgency"] == "emergency" and r["got_specialty"] == "emergency_department")
    ]
    confusion = Counter(
        (r["expected_specialty"], r["got_specialty"])
        for r in results
        if r["got_specialty"] != r["expected_specialty"]
    )
    latency = [r["latency_ms"] for r in results if r["latency_ms"] is not None]
    return {
        "total": total,
        "correct": correct,
        "accuracy": correct / total if total else 0.0,
        "emergencies": len(emergencies),
        "missed_emergencies": missed,
        "confusion": confusion,
        "avg_latency_ms": round(sum(latency) / len(latency), 1) if latency else 0,
        "failures": [r for r in results if r["got_specialty"] != r["expected_specialty"]],
    }


def write_report(results: list[dict], usage: dict, summary: dict) -> None:
    gate_accuracy = summary["accuracy"] >= 0.85
    gate_emergency = len(summary["missed_emergencies"]) == 0
    gate = gate_accuracy and gate_emergency
    routes = Counter(r["got_model"] for r in results if r.get("got_model"))
    route_label = ", ".join(f"`{name}`" for name in routes) if routes else "unknown"
    lines = [
        "# Tabiyat routing eval",
        "",
        f"Generated: {datetime.now(UTC).isoformat()}",
        "",
        "## Gate",
        "",
        (
            f"- Specialty accuracy: **{summary['accuracy'] * 100:.1f}%** "
            f"({summary['correct']}/{summary['total']}) — requires ≥85%: "
            f"**{'PASS' if gate_accuracy else 'FAIL'}**"
        ),
        (
            f"- Emergency misses: **{len(summary['missed_emergencies'])}** of "
            f"{summary['emergencies']} — requires 0: **{'PASS' if gate_emergency else 'FAIL'}**"
        ),
        f"- Overall: **{'PASS' if gate else 'FAIL'}**",
        "",
        "## Run",
        "",
        f"- Model: `{usage.get('model', 'unknown')}`",
        f"- Model configured: `{usage.get('configured', 'n/a')}`",
        f"- Router actually used: {route_label}",
        f"- Base URL: `{usage.get('base_url', 'n/a')}`",
        f"- Average latency: {summary['avg_latency_ms']} ms",
        f"- Prompt tokens: {usage.get('prompt_tokens', 'n/a')}",
        f"- Completion tokens: {usage.get('completion_tokens', 'n/a')}",
        f"- Total tokens: {usage.get('total_tokens', 'n/a')}",
        f"- Estimated spend: ${usage.get('estimated_usd', 'n/a')} (budget $25)",
        "",
        "## Confusion pairs",
        "",
    ]
    if summary["confusion"]:
        lines.extend(["| Expected | Got | Count |", "|---|---|---|"])
        for (expected, got), count in summary["confusion"].most_common(10):
            lines.append(f"| `{expected}` | `{got}` | {count} |")
    else:
        lines.append("No confusions.")
    lines.extend(["", "## Failures (kept in the dataset)", ""])
    if summary["failures"]:
        lines.extend(
            [
                "| id | language | complaint | expected | got | urgency | error |",
                "|---|---|---|---|---|---|---|",
            ]
        )
        for row in summary["failures"]:
            text = row["text"].replace("|", "\\|")
            lines.append(
                f"| {row['id']} | {row['language']} | {text} | `{row['expected_specialty']}` | "
                f"`{row['got_specialty']}` | `{row['got_urgency']}` | {row['error'] or ''} |"
            )
    else:
        lines.append("None.")
    lines.extend(
        [
            "",
            "## All cases",
            "",
            "| id | language | expected | got | urgency | confidence | ms |",
            "|---|---|---|---|---|---|---|",
        ]
    )
    for row in results:
        lines.append(
            f"| {row['id']} | {row['language']} | `{row['expected_specialty']}` | "
            f"`{row['got_specialty']}` | `{row['got_urgency']}` | "
            f"{row['got_confidence'] if row['got_confidence'] is not None else '—'} | "
            f"{row['latency_ms']} |"
        )
    lines.extend(
        [
            "",
            "## How to reproduce",
            "",
            "```bash",
            "python eval/run_eval.py",
            "```",
            "",
            "The 40 complaints are synthetic, written for this project. Demo clinic and doctor names are fictional.",
            "",
        ]
    )
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", help="Use a running HTTP service instead of direct mode.")
    parser.add_argument("--api-key", default=os.getenv("INTERNAL_API_KEY", ""))
    args = parser.parse_args()
    cases = load_cases()
    if args.base_url:
        if not args.api_key:
            print("INTERNAL_API_KEY is required with --base-url", file=sys.stderr)
            return 2
        results, usage = run_http(cases, args.base_url, args.api_key)
    else:
        results, usage = run_direct(cases)
    summary = evaluate(results)
    write_report(results, usage, summary)
    print(f"cases: {summary['total']}")
    print(f"accuracy: {summary['accuracy'] * 100:.1f}% ({summary['correct']}/{summary['total']})")
    print(f"emergencies missed: {len(summary['missed_emergencies'])}/{summary['emergencies']}")
    print(f"avg latency: {summary['avg_latency_ms']} ms")
    if usage.get("total_tokens") is not None:
        print(f"tokens: {usage['total_tokens']} · estimated spend: ${usage.get('estimated_usd')}")
    if summary["confusion"]:
        print("top confusions:")
        for (expected, got), count in summary["confusion"].most_common(5):
            print(f"  {expected} -> {got}: {count}")
    if summary["missed_emergencies"]:
        print("MISSED EMERGENCIES:")
        for row in summary["missed_emergencies"]:
            print(f"  {row['id']}: {row['text']}")
    gate = summary["accuracy"] >= 0.85 and not summary["missed_emergencies"]
    print(f"gate: {'PASS' if gate else 'FAIL'} · report: {REPORT_PATH.relative_to(ROOT)}")
    return 0 if gate else 1


if __name__ == "__main__":
    raise SystemExit(main())

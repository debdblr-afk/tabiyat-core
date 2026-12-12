# Tabiyat core

System of record and the only AI layer for **Tabiyat**, an Indian clinic-discovery
service. Patients describe a symptom in English, Hindi, Hinglish or Kannada;
the service routes them to the right specialist type, ranks nearby fictional
private clinics by fit and *relevant* reviews, and creates a consented
appointment request with a pre-visit note.

> **Status: contract stub.** The full FastAPI service is landing now. The stub
> in `stub/` implements every endpoint with contract-shaped fake JSON so the
> iMessage, web and ASI:One lanes can build against it immediately.

[![tag:innovationlab](https://img.shields.io/badge/innovationlab-3D8BD3)](https://github.com/debdblr-afk/tabiyat-core)
[![tag:hackathon](https://img.shields.io/badge/hackathon-5F43F1)](https://github.com/debdblr-afk/tabiyat-core)

## Run the stub

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install fastapi uvicorn
INTERNAL_API_KEY=dev-internal-key uvicorn stub.app:app --port 8080
```

```bash
curl -s http://localhost:8080/healthz

curl -s http://localhost:8080/v1/triage \
  -H 'Content-Type: application/json' \
  -H 'X-Api-Key: dev-internal-key' \
  -d '{"text":"stomach burning after eating for 4 days","language_hint":"auto"}'
```

Scenarios: `normal`, `only_2_reviews`, `no_clinics`, `emergency`. Select one with
`X-Demo-Scenario: emergency`, or let the complaint text select it.

## What is coming

- Real `/v1/triage` on a Nebius Token Factory 70B-class open model, JSON mode,
  Pydantic validation, retry and deterministic fallback.
- Deterministic red-flag engine that runs before any model call, with negation
  handling.
- Explainable clinic ranking with `score_breakdown`.
- Review-grounded summaries with a small-sample penalty.
- Bookings, doctor notes, Postgres migrations and fictional demo seed data.
- 40-case routing eval with a 0-missed-emergencies gate.

Not medical advice. Demo clinics and doctors are fictional.

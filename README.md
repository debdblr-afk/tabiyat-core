# Tabiyat core

**Text what's wrong. Get the right specialist, the right nearby clinic, in your language.**

Tabiyat is an Indian clinic-discovery service. A patient in Bengaluru writes a
symptom in English, Hindi, Hinglish or transliterated Kannada. This service maps
it to a specialist type, finds the three most useful nearby **private clinics**
using specialty fit and *relevant* patient reviews, and creates a consented
pre-visit appointment request.

It is the system of record and the only place the AI lives. The iMessage agent,
the Next.js clinic console and an ASI:One agent are clients.

[![tag:innovationlab](https://img.shields.io/badge/innovationlab-3D8BD3)](https://github.com/debdblr-afk/tabiyat-core)
[![tag:hackathon](https://img.shields.io/badge/hackathon-5F43F1)](https://github.com/debdblr-afk/tabiyat-core)
[![Python 3.11](https://img.shields.io/badge/python-3.11-3776AB)](https://www.python.org/)
[![API only](https://img.shields.io/badge/UI-none-555555)](#)

Not a diagnosis engine. It never prescribes and never names a disease as fact.
Demo clinics and doctors are fictional and flagged `is_demo=true`.

## 3-minute quickstart

```bash
git clone https://github.com/debdblr-afk/tabiyat-core.git
cd tabiyat-core
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
```

Fill these four values in `.env` from your own consoles:

```dotenv
NEBIUS_BASE_URL=https://api.tokenfactory.eu-south-1.nebius.com/v1/   # copy from the Nebius endpoint card
NEBIUS_API_KEY=...                                                    # Nebius console → API keys
NEBIUS_MODEL=...                                                      # a 70B-class model id from the console
DATABASE_URL=postgresql://postgres.<ref>:<password>@aws-1-ap-south-1.pooler.supabase.com:5432/postgres?sslmode=require
```

Generate the internal key and phone salt in place:

```bash
python - <<'PY'
import pathlib, secrets
p = pathlib.Path(".env")
s = p.read_text()
s = s.replace("replace-with-a-random-internal-key", secrets.token_hex(24))
s = s.replace("replace-with-a-random-salt", secrets.token_hex(24))
p.write_text(s)
PY
```

Then:

```bash
python -m app.migrate --seed
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

Call it:

```bash
export API=http://localhost:8080
export KEY=$(grep '^INTERNAL_API_KEY=' .env | cut -d= -f2)

curl -s $API/healthz

curl -s $API/v1/triage \
  -H 'Content-Type: application/json' \
  -H "X-Api-Key: $KEY" \
  -d '{"text":"6 weeks of burning behind my breastbone after meals","language_hint":"auto"}'
```

If `NEBIUS_API_KEY` is missing, the service still runs and routes with the
deterministic keyword fallback. Add the key to switch `/v1/triage` to the live
model. No client is ever blocked on the model.

### Client stub (no DB, no model)

The original contract-shaped stub is kept in `stub/` so client lanes can work
without Postgres or a Nebius key:

```bash
INTERNAL_API_KEY=dev-internal-key uvicorn stub.app:app --port 8081
```

It has four fixtures: `normal`, `only_2_reviews`, `no_clinics` and `emergency`.
Select one with `X-Demo-Scenario: emergency` or let the complaint text choose.

### Supabase

Use the **session pooler** URL from *Project settings → Database → Connection
string → Session pooler*, not the direct connection. The free-tier project used
for the demo runs in `ap-south-1`. The schema and 124 fictional reviews are applied
with `python -m app.migrate --seed`.

### Local Postgres instead

```bash
createdb tabiyat_core
# in .env: DATABASE_URL=postgresql://localhost/tabiyat_core
python -m app.migrate --seed
```

## Architecture

```
                       +---------------------------+
   judge/user text --> |  iMessage agent (Linq)    |--+
                       +---------------------------+  |
                       +---------------------------+  |
   web fallback     --> |  Next.js clinic console   |--+
                       +---------------------------+  |
                       +---------------------------+  |
   other agents     --> |  ASI:One agent (Fetch)    |--+
                                                      v
                              +---------------------------------------+
                              |          TABIYAT CORE :8080           |
                              |                                       |
                              |  1. deterministic red flags (no LLM)  |
                              |  2. Nebius 70B triage, JSON mode      |
                              |  3. explainable clinic ranking        |
                              |  4. review evidence + small-sample    |
                              |     penalty, cached summariser        |
                              |  5. consented booking + doctor note   |
                              +------------------+--------------------+
                                                 |
                                      +----------v-----------+
                                      |  Postgres / Supabase |
                                      |  clinics · doctors   |
                                      |  reviews · bookings  |
                                      |  triage_events       |
                                      +----------------------+
```

Only this service touches the database. Every `/v1/*` call needs
`X-Api-Key: $INTERNAL_API_KEY`.

### Why the ranking is explainable

```
score = 0.35*specialty_fit + 0.25*review_relevance + 0.20*review_quality
      + 0.12*distance + 0.08*availability
```

Every result carries `score_breakdown`. `review_relevance` is the decayed share
of reviews tagged for this specialty; fewer than 3 matches gets a ×0.6 penalty
and an honest "Only N reviews mention this" bullet. `review_quality` is a
Bayesian average, not a raw star rating. If no clinic clears 0.35, the API returns
fewer than three results rather than padding the list.

## Model and prompts

| Item | Value |
|---|---|
| Provider | Nebius Token Factory, OpenAI-compatible |
| Base URL | from the endpoint card, e.g. `https://api.tokenfactory.eu-south-1.nebius.com/v1/` |
| Model | `meta-llama/Meta-Llama-3.1-70B-Instruct` in this build; set the exact console id in `NEBIUS_MODEL` |
| Temperature | `0.1` |
| Max output | `700` tokens |
| Triage prompt | [`prompts/triage.md`](prompts/triage.md) |
| Review summariser | [`prompts/review_summarizer.md`](prompts/review_summarizer.md) |
| Budget | hard stop at `$25`; running token/cost counter in logs |

The model output is parsed as JSON, validated with Pydantic, retried once, then
falls back to the keyword classifier. `logs/usage.jsonl` records token counts and
estimated spend. Review summaries are cached per clinic + condition key.

## Eval

```bash
make eval
# or: python eval/run_eval.py
```

The 40 synthetic complaints cover English, Hinglish, Devanagari Hindi and
transliterated Kannada. Six are emergencies that must never be missed.

Latest run is in [`eval/report.md`](eval/report.md). Gate:

- **≥85% specialty accuracy**
- **0 missed emergencies out of 6**

The 40 cases are committed, including any failures, so the next run is
comparable. The report includes accuracy, top confusion pairs, average latency,
token spend and the exact failing phrases.

> **Honesty note:** the committed report was generated in this build environment
> without a Nebius key, so `Model configured` is `False` and the router column says
> `rules/red_flags` + `fallback/keyword`. Add `NEBIUS_API_KEY` and `NEBIUS_MODEL`
> to `.env`, run `make eval`, and the same harness will regenerate the report with
> the live 70B model and real token spend. The deterministic fallback is deliberately
> strong enough to keep clients working while the key is being provisioned.

## Curl examples

Set `API` and `KEY` as above. These are all endpoints in the contract.

### Triage

```bash
curl -s $API/v1/triage \
  -H 'Content-Type: application/json' \
  -H "X-Api-Key: $KEY" \
  -d '{"text":"mujhe 6 hafte se seene mein jalan hai khane ke baad","language_hint":"auto"}'
```

### Clinic search

```bash
curl -s $API/v1/clinics/search \
  -H 'Content-Type: application/json' \
  -H "X-Api-Key: $KEY" \
  -d '{"triage_id":"tr_REPLACE","area":"Marathahalli","radius_km":6,"limit":3}'
```

### Create a booking

```bash
PHONE_HASH=$(.venv/bin/python -c 'from app.utils import hash_phone; print(hash_phone("+919876543210"))')

curl -s $API/v1/bookings \
  -H 'Content-Type: application/json' \
  -H "X-Api-Key: $KEY" \
  -d "{
    \"triage_id\":\"tr_REPLACE\",
    \"clinic_id\":\"cl_001\",
    \"slot\":\"2026-12-14T18:30:00+05:30\",
    \"channel\":\"web\",
    \"patient_name\":\"A. Kumar\",
    \"phone_hash\":\"$PHONE_HASH\",
    \"consent\":true
  }"
```

### Clinic inbox

```bash
curl -s "$API/v1/bookings?clinic_id=cl_001&status=requested" \
  -H "X-Api-Key: $KEY"
```

### Confirm / decline / reschedule

```bash
curl -s -X PATCH $API/v1/bookings/bk_REPLACE \
  -H 'Content-Type: application/json' \
  -H "X-Api-Key: $KEY" \
  -d '{"status":"confirmed"}'
```

### Public clinic profile

```bash
curl -s $API/v1/clinics/cl_001 -H "X-Api-Key: $KEY"
```

### Submit a review

```bash
curl -s $API/v1/clinics/cl_001/reviews \
  -H 'Content-Type: application/json' \
  -H "X-Api-Key: $KEY" \
  -d '{
    "source":"patient_submitted",
    "condition_tag":"gastroenterologist",
    "rating":5,
    "wait_time_rating":4,
    "clarity_rating":5,
    "text":"The doctor explained the next steps clearly.",
    "doctor_id":"d_001_1"
  }'
```

### Summarise reviews for a complaint

```bash
curl -s $API/v1/reviews/summarize \
  -H 'Content-Type: application/json' \
  -H "X-Api-Key: $KEY" \
  -d '{"clinic_id":"cl_002","complaint_terms":["dermatologist","rash"]}'
```

### Health

```bash
curl -s $API/healthz
```

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `DATABASE_URL` | yes | Supabase session-pooler URL (or local Postgres) |
| `INTERNAL_API_KEY` | yes | shared secret for every `/v1/*` call |
| `NEBIUS_BASE_URL` | for live model | OpenAI-compatible endpoint from the console |
| `NEBIUS_API_KEY` | for live model | Nebius key; absent means deterministic fallback |
| `NEBIUS_MODEL` | for live model | 70B-class model id from the console |
| `PHONE_HASH_SALT` | yes | salt for `sha256(salt + e164)` |
| `PORT` | no | default `8080` |
| `AUTO_MIGRATE` | no | apply migrations at startup |
| `MODEL_INPUT_USD_PER_M` / `MODEL_OUTPUT_USD_PER_M` | no | cost counter prices |
| `MODEL_BUDGET_USD` | no | hard cap, default `25` |

Never commit `.env`. It is ignored. `.env.example` contains placeholders only.

## Repo layout

```
app/                 FastAPI, SQLAlchemy, triage, red flags, ranking, bookings
prompts/             the two system prompts, versioned with the code
migrations/          hand-readable Postgres schema
seed.sql             12 fictional clinics, 24 fictional doctors, 124 reviews
eval/                40 cases and the report generator
stub/                contract-shaped fake API with 4 scenarios, for client lanes
tests/               red-flag negation, ranking, API, consent/privacy
scripts/             seed generator, triage retention purge
docs/contract.md     frozen contract, v1.1 additive notes
```

## Demo data

12 clinics across Marathahalli, Indiranagar, Koramangala, HSR, Whitefield and
Jayanagar. ₹350–₹900 fees, 1–3 doctors each, MBBS/MD qualifications,
Kannada/Hindi/English, Mon–Sat evening hours, some closed Sunday. Deliberately
included: one clinic with only 2 reviews (small-sample penalty), one GP-only
clinic (fallback fit), and several Sunday-closed clinics.

All names, addresses, phone numbers and review text are fictional. Every clinic
is flagged `is_demo=true`. Reviews exist only with
`patient_submitted | clinic_onboarded | partner_feed`. There is no Google/Practo
scrape.

## Safety and privacy

- Hard-coded red-flag rules run **before** the model, with negation handling
  ("no chest pain" does not fire). Emergency: `108` or nearest ED, zero clinic
  cards.
- The model never diagnoses, doses or interprets a test. The API returns a
  disclaimer on every triage.
- Booking requires `consent: true`; the timestamp is stored.
- Phones are hashed with a server-side salt before the request. Raw phones are
  never stored or logged.
- Triage text is retained for 30 days; `scripts/purge_old_triage.py` removes
  older rows.

## Tests

```bash
make test
```

65 tests: red-flag positives and negations, ranking math, location-aware scheduling,
fallback routing, model-output validation, API-level emergency, ranking, consent,
booking-note and privacy checks.

## Contract

The frozen field-level contract is [`docs/contract.md`](docs/contract.md). v1.1
is additive only. If a client lane needs a change, bump the version there first.

## License

MIT for the code. Demo data is fictional and provided for the hackathon demo.

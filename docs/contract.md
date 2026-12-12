# Tabiyat core contract — v1.1

This is the frozen internal contract. v1.1 is additive over v1.0: no endpoint or
field was renamed or removed. Additions are marked **[v1.1]** and clients that
ignore them continue to work.

Base URL (local): `http://localhost:8080`
Auth: `X-Api-Key: $INTERNAL_API_KEY` on every `/v1/*` call. `GET /healthz` is public.
Content type: `application/json`. Timestamps: ISO-8601 with an explicit offset;
audit timestamps are UTC, `next_slot` is Asia/Kolkata business time.

Errors:

```json
{"error":{"code":"SNAKE_CASE","message":"human readable"}}
```

| Status | Code examples |
|---|---|
| 400 | `INVALID_LOCATION`, `CONSENT_REQUIRED`, `SLOT_IN_PAST`, `EMERGENCY_BOOKING_NOT_ALLOWED` |
| 401 | `UNAUTHORIZED` |
| 404 | `TRIAGE_NOT_FOUND`, `CLINIC_NOT_FOUND`, `BOOKING_NOT_FOUND`, `UNKNOWN_AREA` |
| 422 | `VALIDATION_ERROR` |
| 503 | `DATABASE_UNAVAILABLE` |

## 1. POST /v1/triage

Request:

```json
{"text": "stomach burning after eating for 6 weeks", "language_hint": "auto", "session_ref": "linq:msg_123"}
```

Response `200`:

```json
{
  "triage_id": "tr_01H...",
  "language_detected": "en",
  "normalized_complaint": "burning upper-abdominal pain after meals for 6 weeks",
  "specialty": "gastroenterologist",
  "specialty_confidence": 0.86,
  "alternates": [{"specialty": "general_physician", "confidence": 0.11}],
  "urgency": "soon_72h",
  "red_flags": [],
  "follow_up_questions": ["Any vomiting blood or black stools?"],
  "patient_summary": "Six weeks of burning upper-abdominal pain after meals, without alarm features.",
  "disclaimer": "Tabiyat helps you find care. It is not medical advice.",
  "model": "nebius/<model-id>",
  "latency_ms": 940
}
```

Rules:

- `specialty` is one of the 20 closed values in §3. `urgency` is one of
  `emergency | urgent_24h | soon_72h | routine`.
- Deterministic red flags run before any model call. When `red_flags` is non-empty,
  `urgency` is `emergency`, `specialty` is `emergency_department`, there are no
  follow-ups and clients must stop and show the 108 message. No clinic cards.
- Confidence below 0.55 is converted to `general_physician`.
- If the model itself escalates to emergency without a deterministic hit, core
  returns `red_flags: ["model_flagged_emergency"]`. This is a safety-first
  **[v1.1]** addition; it is not a diagnosis.
- Model timeout/5xx: one retry, then keyword fallback; if that cannot classify,
  `general_physician` at confidence 0.3.

## 2. POST /v1/clinics/search

Request:

```json
{"triage_id": "tr_01H...", "area": "Marathahalli", "radius_km": 6, "limit": 3}
```

Location can be `area`, `pincode`, or `lat` + `lng`. `limit` is capped at 3.

Response `200`:

```json
{
  "results": [{
    "clinic_id": "cl_001",
    "name": "Sunrise Gastro & General Clinic",
    "doctor": {"name": "Dr. Meera Rao", "specialty": "gastroenterologist", "qualifications": "MBBS, MD (Gastroenterology)", "years": 12},
    "address": "14, 2nd Main Road, Marathahalli, Bengaluru 560037",
    "area": "Marathahalli",
    "distance_km": 0.0,
    "fees_inr": 500,
    "next_slot": "2026-12-12T17:00:00+05:30",
    "score": 0.9151,
    "score_breakdown": {"specialty_fit": 1.0, "review_relevance": 0.7784, "review_quality": 0.8526, "distance": 1.0, "availability": 1.0},
    "review_evidence": {
      "matched_reviews": 8,
      "summary_bullets": ["Reviewers mention short waiting times and a quick consultation. (demo data)"],
      "sources": ["clinic_onboarded", "partner_feed", "patient_submitted"],
      "demo_data": true
    }
  }],
  "search_meta": {"radius_km_requested": 6, "radius_km_used": 6, "widened": false, "notice": null}
}
```

Ranking:

```
score = 0.35*specialty_fit + 0.25*review_relevance + 0.20*review_quality
      + 0.12*distance + 0.08*availability
```

- `specialty_fit`: `1.0` exact, `0.6` GP fallback, otherwise not returned.
- `review_relevance`: decayed share of reviews whose `condition_tag` matches the
  requested specialty, using a 12-month half-life. Fewer than 3 matched reviews
  multiplies the share by 0.6 and the first bullet starts `Only N reviews mention this`.
- `review_quality`: `((8 * global_mean) + sum(ratings)) / (8 + n)`, normalised by 5.
- `distance`: `exp(-km/4)`.
- `availability`: 1.0 within 48h, 0.5 within 7 days, 0 otherwise.
- Scores below 0.35 are never returned. Fewer than 3 results is valid.
- If fewer than `limit` fit inside the requested radius, core widens to 12 km,
  sets `search_meta.widened=true` and says so in `search_meta.notice` **[v1.1]**.
- If the triage was an emergency, results are empty and `search_meta.notice`
  directs the patient to 108.

## 3. Specialty and urgency enums

```
general_physician, gastroenterologist, dermatologist, ent_specialist, ophthalmologist,
orthopaedic, neurologist, cardiologist, pulmonologist, endocrinologist, urologist,
gynaecologist, paediatrician, psychiatrist, dentist, nephrologist, rheumatologist,
general_surgeon, physiotherapist, emergency_department
```

```
emergency, urgent_24h, soon_72h, routine
```

Condition tags are the same list plus `general`. No other value is accepted.

## 4. POST /v1/bookings

Request:

```json
{
  "triage_id": "tr_01H...",
  "clinic_id": "cl_001",
  "slot": "2026-12-14T18:30:00+05:30",
  "channel": "web",
  "patient_name": "A. Kumar",
  "phone_hash": "sha256:<64 hex chars>",
  "consent": true
}
```

Response `201`:

```json
{
  "booking_id": "bk_01H...",
  "status": "requested",
  "doctor_note": "TABIYAT PRE-VISIT NOTE\n...",
  "confirmation_eta": "usually within 2 hours"
}
```

`consent` must literally be `true`; the server stores `consent_ts`. `phone_hash`
must be `sha256(salt + E.164)` and is never returned. `doctor_note` is plain text,
<=900 characters, and contains no diagnosis.

## 5. GET /v1/bookings?clinic_id=cl_001&status=requested

`clinic_id` is required. Response **[v1.1]**:

```json
{"bookings": [{"booking_id": "bk_...", "clinic_id": "cl_001", "doctor_id": "d_001_1", "triage_id": "tr_...", "slot": "...", "status": "requested", "channel": "web", "patient_name": "A. Kumar", "doctor_note": "...", "consent_ts": "...", "created_at": "...", "updated_at": "..."}]}
```

`phone_hash` is intentionally omitted from console responses.

## 6. PATCH /v1/bookings/{id}

```json
{"status": "confirmed"}
```

Allowed: `confirmed`, `declined`, `rescheduled`. `rescheduled` requires a future
`slot` with an offset. Returns the booking object from §5.

## 7. GET /v1/clinics/{id}

Public profile with safe fields only: name, address, area, pincode, fees, hours,
`is_demo`, doctors, review count, average rating, five recent reviews and the
standard disclaimer. No phone, email or clinic-user records.

## 8. POST /v1/clinics/{id}/reviews

```json
{
  "source": "patient_submitted",
  "condition_tag": "gastroenterologist",
  "rating": 5,
  "wait_time_rating": 4,
  "clarity_rating": 5,
  "text": "The doctor explained the next steps clearly.",
  "doctor_id": "d_001_1",
  "verified": false
}
```

`source` is exactly one of `patient_submitted`, `clinic_onboarded`,
`partner_feed`. Patient-submitted reviews are always stored unverified. Returns
the review with `review_id` and `created_at`.

## 9. POST /v1/reviews/summarize

```json
{"clinic_id": "cl_002", "complaint_terms": ["dermatologist", "rash"]}
```

```json
{"bullets": ["Only 2 reviews mention this: ..."], "matched_count": 2}
```

At most 2 bullets, each <=18 words except the explicit small-sample sentence.
Cached per clinic + condition key. Never invents review content.

## 10. GET /healthz

```json
{"ok": true, "db": "up", "model": "up"}
```

`model` is `up` when a key/model is configured, `fallback` when the deterministic
keyword router will be used, `down` if the model is known to be failing. DB down
returns `503` with `ok:false`.

## 11. Data and privacy

Tables: `clinics, doctors, reviews, bookings, triage_events, clinic_users`, plus
the additive `review_summary_cache` and `model_usage` support tables.

Indexes: `reviews(clinic_id, condition_tag)`, `bookings(clinic_id, status)`,
`clinics(area)`, plus lookup indexes.

Demo data is fictional, flagged `is_demo=true`, and never describes a real named
doctor. Clinics, doctors and reviews are generated for this project; no Google or
Practo scrape exists. Triage raw text is retained for at most 30 days; run
`python scripts/purge_old_triage.py` on a schedule.

Phone numbers are hashed before they reach this service. The service never logs
request bodies or raw phone numbers.

## 12. Changelog

- **v1.1** — Additive only: `search_meta` (radius/widened/notice),
  `review_evidence.demo_data`, `model_flagged_emergency` red-flag code, documented
  GET bookings envelope, and support tables. No v1.0 field renamed or removed.
- **v1.0** — Initial frozen contract.

-- Tabiyat core schema v1.1
-- Run with: python -m app.migrate
-- All timestamps are timezone-aware; the API serialises UTC.

CREATE TABLE IF NOT EXISTS clinics (
    id            text PRIMARY KEY,
    slug          text NOT NULL UNIQUE,
    name          text NOT NULL,
    address       text NOT NULL,
    area          text NOT NULL,
    pincode       text NOT NULL,
    lat           double precision NOT NULL,
    lng           double precision NOT NULL,
    phone         text,
    fees_inr      integer NOT NULL CHECK (fees_inr >= 0),
    hours_json    jsonb NOT NULL DEFAULT '{}'::jsonb,
    is_demo       boolean NOT NULL DEFAULT true,
    created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS doctors (
    id              text PRIMARY KEY,
    clinic_id       text NOT NULL REFERENCES clinics(id) ON DELETE CASCADE,
    name            text NOT NULL,
    specialty       text NOT NULL CHECK (specialty IN (
        'general_physician','gastroenterologist','dermatologist','ent_specialist',
        'ophthalmologist','orthopaedic','neurologist','cardiologist','pulmonologist',
        'endocrinologist','urologist','gynaecologist','paediatrician','psychiatrist',
        'dentist','nephrologist','rheumatologist','general_surgeon','physiotherapist',
        'emergency_department'
    )),
    qualifications  text NOT NULL,
    years           integer NOT NULL CHECK (years >= 0),
    languages       text[] NOT NULL DEFAULT '{}',
    created_at      timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS reviews (
    id                text PRIMARY KEY,
    clinic_id         text NOT NULL REFERENCES clinics(id) ON DELETE CASCADE,
    doctor_id         text REFERENCES doctors(id) ON DELETE SET NULL,
    source            text NOT NULL CHECK (source IN (
        'patient_submitted','clinic_onboarded','partner_feed'
    )),
    condition_tag     text NOT NULL CHECK (condition_tag IN (
        'general','general_physician','gastroenterologist','dermatologist','ent_specialist',
        'ophthalmologist','orthopaedic','neurologist','cardiologist','pulmonologist',
        'endocrinologist','urologist','gynaecologist','paediatrician','psychiatrist',
        'dentist','nephrologist','rheumatologist','general_surgeon','physiotherapist',
        'emergency_department'
    )),
    rating            integer NOT NULL CHECK (rating BETWEEN 1 AND 5),
    wait_time_rating  integer NOT NULL CHECK (wait_time_rating BETWEEN 1 AND 5),
    clarity_rating    integer NOT NULL CHECK (clarity_rating BETWEEN 1 AND 5),
    text              text NOT NULL,
    created_at        timestamptz NOT NULL,
    verified          boolean NOT NULL DEFAULT false
);

CREATE TABLE IF NOT EXISTS triage_events (
    id            text PRIMARY KEY,
    text_raw      text NOT NULL,
    text_hash     text NOT NULL,
    language      text NOT NULL,
    specialty     text NOT NULL,
    confidence    double precision NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    urgency       text NOT NULL CHECK (urgency IN ('emergency','urgent_24h','soon_72h','routine')),
    red_flags     jsonb NOT NULL DEFAULT '[]'::jsonb,
    normalized    jsonb NOT NULL DEFAULT '{}'::jsonb,
    model         text NOT NULL,
    latency_ms    integer NOT NULL DEFAULT 0,
    session_ref   text,
    created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS bookings (
    id            text PRIMARY KEY,
    clinic_id     text NOT NULL REFERENCES clinics(id),
    doctor_id     text NOT NULL REFERENCES doctors(id),
    triage_id     text NOT NULL REFERENCES triage_events(id),
    slot          timestamptz NOT NULL,
    status        text NOT NULL CHECK (status IN ('requested','confirmed','declined','rescheduled')),
    channel       text NOT NULL CHECK (channel IN ('imessage','web','asi_one')),
    patient_name  text,
    phone_hash    text NOT NULL,
    doctor_note   text NOT NULL CHECK (char_length(doctor_note) <= 900),
    consent_ts    timestamptz NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now(),
    updated_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS clinic_users (
    id          text PRIMARY KEY,
    clinic_id   text NOT NULL REFERENCES clinics(id) ON DELETE CASCADE,
    email       text NOT NULL,
    role        text NOT NULL DEFAULT 'reception',
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS review_summary_cache (
    cache_key      text PRIMARY KEY,
    clinic_id      text NOT NULL REFERENCES clinics(id) ON DELETE CASCADE,
    condition_key  text NOT NULL,
    bullets        jsonb NOT NULL DEFAULT '[]'::jsonb,
    matched_count  integer NOT NULL DEFAULT 0,
    model          text NOT NULL,
    created_at     timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS model_usage (
    id                 text PRIMARY KEY,
    purpose            text NOT NULL,
    model              text NOT NULL,
    prompt_tokens      integer NOT NULL DEFAULT 0,
    completion_tokens  integer NOT NULL DEFAULT 0,
    estimated_usd      double precision NOT NULL DEFAULT 0,
    created_at         timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_reviews_clinic_condition ON reviews(clinic_id, condition_tag);
CREATE INDEX IF NOT EXISTS idx_reviews_created_at ON reviews(clinic_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_bookings_clinic_status ON bookings(clinic_id, status);
CREATE INDEX IF NOT EXISTS idx_bookings_triage ON bookings(triage_id);
CREATE INDEX IF NOT EXISTS idx_clinics_area ON clinics(area);
CREATE INDEX IF NOT EXISTS idx_clinics_pincode ON clinics(pincode);
CREATE INDEX IF NOT EXISTS idx_triage_created_at ON triage_events(created_at DESC);

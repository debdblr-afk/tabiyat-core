#!/usr/bin/env python3
"""Build seed.sql: twelve fictional Bengaluru clinics, fictional doctors and
fictional reviews. Nothing here describes a real person or a scraped review.

Run: python scripts/build_seed.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "seed.sql"


def q(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'"


def arr(values: list[str]) -> str:
    return "ARRAY[" + ", ".join(q(v) for v in values) + "]::text[]"


def j(value) -> str:
    return q(json.dumps(value, ensure_ascii=False)) + "::jsonb"


CLINICS = [
    {
        "id": "cl_001", "slug": "sunrise-gastro-marathahalli",
        "name": "Sunrise Gastro & General Clinic",
        "address": "14, 2nd Main Road, Marathahalli, Bengaluru 560037",
        "area": "Marathahalli", "pincode": "560037", "lat": 12.9569, "lng": 77.7011,
        "phone": "+918040001001", "fees": 500,
        "hours": {"mon_sat": [["10:00", "13:00"], ["17:00", "20:30"]], "sun": []},
        "doctors": [
            ("d_001_1", "Dr. Meera Rao", "gastroenterologist", "MBBS, MD (Gastroenterology)", 12, ["en", "hi", "kn"]),
            ("d_001_2", "Dr. Arjun Shetty", "general_physician", "MBBS", 8, ["en", "hi", "kn"]),
            ("d_001_3", "Dr. Ritu Jain", "gastroenterologist", "MBBS, DNB (Gastroenterology)", 6, ["en", "hi"]),
        ],
        "reviews": 12,
        "tags": [("gastroenterologist", 8), ("general_physician", 3), ("general", 1)],
        "sources": ["patient_submitted", "clinic_onboarded", "partner_feed"],
    },
    {
        "id": "cl_002", "slug": "indiranagar-skin-hair",
        "name": "Indiranagar Skin & Hair Clinic",
        "address": "12, 100 Feet Road, Indiranagar, Bengaluru 560038",
        "area": "Indiranagar", "pincode": "560038", "lat": 12.9784, "lng": 77.6408,
        "phone": "+918040001002", "fees": 600,
        "hours": {"mon_sat": [["11:00", "14:00"], ["17:00", "20:00"]], "sun": []},
        "doctors": [
            ("d_002_1", "Dr. Priya Nair", "dermatologist", "MBBS, MD (Dermatology)", 10, ["en", "hi", "kn"]),
            ("d_002_2", "Dr. Rohan Kulkarni", "dermatologist", "MBBS, DDVL", 6, ["en", "hi", "mr"]),
        ],
        "reviews": 2,
        "tags": [("dermatologist", 2)],
        "sources": ["patient_submitted"],
    },
    {
        "id": "cl_003", "slug": "koramangala-family-health",
        "name": "Koramangala Family Health Centre",
        "address": "5th Block, Koramangala, Bengaluru 560095",
        "area": "Koramangala", "pincode": "560034", "lat": 12.9352, "lng": 77.6245,
        "phone": "+918040001003", "fees": 350,
        "hours": {"mon_sat": [["09:30", "13:00"], ["17:00", "20:30"]], "sun": []},
        "doctors": [
            ("d_003_1", "Dr. Anil Menon", "general_physician", "MBBS, MD (General Medicine)", 16, ["en", "hi", "kn"]),
            ("d_003_2", "Dr. Rekha Suresh", "general_physician", "MBBS", 11, ["en", "kn"]),
            ("d_003_3", "Dr. Faisal Khan", "general_physician", "MBBS", 7, ["en", "hi"]),
        ],
        "reviews": 10,
        "tags": [("general_physician", 9), ("general", 1)],
        "sources": ["patient_submitted", "clinic_onboarded"],
    },
    {
        "id": "cl_004", "slug": "hsr-ent-allergy",
        "name": "HSR ENT & Allergy Centre",
        "address": "27, 17th Cross, HSR Layout, Bengaluru 560102",
        "area": "HSR", "pincode": "560102", "lat": 12.9121, "lng": 77.6446,
        "phone": "+918040001004", "fees": 550,
        "hours": {"mon_sat": [["10:00", "13:00"], ["17:00", "20:00"]], "sun": [["10:00", "13:00"]]},
        "doctors": [
            ("d_004_1", "Dr. Kavya Iyer", "ent_specialist", "MBBS, MS (ENT)", 9, ["en", "hi", "kn"]),
            ("d_004_2", "Dr. S. Ramesh", "ent_specialist", "MBBS, DLO", 15, ["en", "kn", "ta"]),
        ],
        "reviews": 9,
        "tags": [("ent_specialist", 7), ("general_physician", 2)],
        "sources": ["patient_submitted", "clinic_onboarded"],
    },
    {
        "id": "cl_005", "slug": "whitefield-childrens",
        "name": "Whitefield Children's Clinic",
        "address": "8, Varthur Main Road, Whitefield, Bengaluru 560066",
        "area": "Whitefield", "pincode": "560066", "lat": 12.9698, "lng": 77.7500,
        "phone": "+918040001005", "fees": 500,
        "hours": {"mon_sat": [["09:00", "13:00"], ["17:00", "20:30"]], "sun": []},
        "doctors": [
            ("d_005_1", "Dr. Neha Joseph", "paediatrician", "MBBS, MD (Paediatrics)", 13, ["en", "hi", "kn"]),
            ("d_005_2", "Dr. Vivek Bhat", "paediatrician", "MBBS, DCH", 6, ["en", "kn"]),
        ],
        "reviews": 11,
        "tags": [("paediatrician", 9), ("general_physician", 2)],
        "sources": ["patient_submitted", "clinic_onboarded", "partner_feed"],
    },
    {
        "id": "cl_006", "slug": "jayanagar-womens-health",
        "name": "Jayanagar Women's Health Clinic",
        "address": "31, 4th Block, Jayanagar, Bengaluru 560041",
        "area": "Jayanagar", "pincode": "560041", "lat": 12.9250, "lng": 77.5838,
        "phone": "+918040001006", "fees": 700,
        "hours": {"mon_sat": [["10:00", "14:00"], ["17:00", "20:00"]], "sun": [["10:00", "13:00"]]},
        "doctors": [
            ("d_006_1", "Dr. Lakshmi Srinivas", "gynaecologist", "MBBS, MS (Obstetrics & Gynaecology)", 18, ["en", "hi", "kn"]),
            ("d_006_2", "Dr. Ayesha Siddiqui", "gynaecologist", "MBBS, DNB (Obstetrics & Gynaecology)", 9, ["en", "hi", "ur"]),
        ],
        "reviews": 12,
        "tags": [("gynaecologist", 9), ("general_physician", 2), ("general", 1)],
        "sources": ["patient_submitted", "clinic_onboarded"],
    },
    {
        "id": "cl_007", "slug": "marathahalli-bone-joint",
        "name": "Marathahalli Bone & Joint Clinic",
        "address": "62, Outer Ring Road, Marathahalli, Bengaluru 560037",
        "area": "Marathahalli", "pincode": "560037", "lat": 12.9585, "lng": 77.6970,
        "phone": "+918040001007", "fees": 600,
        "hours": {"mon_sat": [["10:00", "13:30"], ["17:00", "20:30"]], "sun": []},
        "doctors": [
            ("d_007_1", "Dr. Suresh Kumar", "orthopaedic", "MBBS, MS (Orthopaedics)", 14, ["en", "hi", "kn"]),
            ("d_007_2", "Dr. Divya Prasad", "physiotherapist", "BPT, MPT (Musculoskeletal)", 7, ["en", "kn"]),
        ],
        "reviews": 13,
        "tags": [("orthopaedic", 9), ("physiotherapist", 2), ("general_physician", 2)],
        "sources": ["patient_submitted", "clinic_onboarded", "partner_feed"],
    },
    {
        "id": "cl_008", "slug": "indiranagar-mind-mood",
        "name": "Indiranagar Mind & Mood Clinic",
        "address": "44, 12th Main, Indiranagar, Bengaluru 560038",
        "area": "Indiranagar", "pincode": "560038", "lat": 12.9719, "lng": 77.6412,
        "phone": "+918040001008", "fees": 900,
        "hours": {"mon_sat": [["11:00", "14:00"], ["17:00", "20:00"]], "sun": []},
        "doctors": [
            ("d_008_1", "Dr. Farhan Ali", "psychiatrist", "MBBS, MD (Psychiatry)", 11, ["en", "hi", "kn"]),
        ],
        "reviews": 8,
        "tags": [("psychiatrist", 7), ("general_physician", 1)],
        "sources": ["patient_submitted", "clinic_onboarded"],
    },
    {
        "id": "cl_009", "slug": "koramangala-eye",
        "name": "Koramangala Eye Clinic",
        "address": "80 Feet Road, Koramangala, Bengaluru 560034",
        "area": "Koramangala", "pincode": "560034", "lat": 12.9330, "lng": 77.6200,
        "phone": "+918040001009", "fees": 450,
        "hours": {"mon_sat": [["10:00", "13:00"], ["17:00", "20:00"]], "sun": [["10:00", "13:00"]]},
        "doctors": [
            ("d_009_1", "Dr. Nandita Bose", "ophthalmologist", "MBBS, MS (Ophthalmology)", 8, ["en", "hi", "bn"]),
            ("d_009_2", "Dr. Girish Rao", "ophthalmologist", "MBBS, DO", 12, ["en", "kn", "hi"]),
        ],
        "reviews": 15,
        "tags": [("ophthalmologist", 12), ("general_physician", 2), ("general", 1)],
        "sources": ["patient_submitted", "clinic_onboarded", "partner_feed"],
    },
    {
        "id": "cl_010", "slug": "hsr-diabetes-thyroid",
        "name": "HSR Diabetes & Thyroid Centre",
        "address": "19, 24th Main, HSR Layout, Bengaluru 560102",
        "area": "HSR", "pincode": "560102", "lat": 12.9100, "lng": 77.6380,
        "phone": "+918040001010", "fees": 650,
        "hours": {"mon_sat": [["10:00", "13:00"], ["17:00", "20:30"]], "sun": []},
        "doctors": [
            ("d_010_1", "Dr. Shalini Gupta", "endocrinologist", "MBBS, MD (Endocrinology)", 10, ["en", "hi", "kn"]),
            ("d_010_2", "Dr. Manoj Pillai", "general_physician", "MBBS", 9, ["en", "hi", "ml"]),
        ],
        "reviews": 10,
        "tags": [("endocrinologist", 8), ("general_physician", 1), ("general", 1)],
        "sources": ["patient_submitted", "clinic_onboarded"],
    },
    {
        "id": "cl_011", "slug": "whitefield-dental",
        "name": "Whitefield Dental Studio",
        "address": "5, ITPL Main Road, Whitefield, Bengaluru 560066",
        "area": "Whitefield", "pincode": "560066", "lat": 12.9730, "lng": 77.7460,
        "phone": "+918040001011", "fees": 400,
        "hours": {"mon_sat": [["10:00", "14:00"], ["17:00", "20:00"]], "sun": [["10:00", "14:00"]]},
        "doctors": [
            ("d_011_1", "Dr. Kiran Mathew", "dentist", "BDS, MDS (Conservative Dentistry)", 9, ["en", "hi", "ml"]),
        ],
        "reviews": 8,
        "tags": [("dentist", 6), ("general_physician", 2)],
        "sources": ["patient_submitted", "clinic_onboarded"],
    },
    {
        "id": "cl_012", "slug": "jayanagar-chest-sleep",
        "name": "Jayanagar Chest & Sleep Clinic",
        "address": "18, 11th Main, Jayanagar, Bengaluru 560041",
        "area": "Jayanagar", "pincode": "560041", "lat": 12.9300, "lng": 77.5800,
        "phone": "+918040001012", "fees": 700,
        "hours": {"mon_sat": [["09:30", "13:00"], ["17:00", "20:30"]], "sun": []},
        "doctors": [
            ("d_012_1", "Dr. Anand Krishnan", "pulmonologist", "MBBS, MD (Pulmonary Medicine)", 15, ["en", "hi", "kn"]),
            ("d_012_2", "Dr. Sneha Rao", "pulmonologist", "MBBS, DNB (Pulmonology)", 6, ["en", "kn"]),
        ],
        "reviews": 14,
        "tags": [("pulmonologist", 11), ("general_physician", 2), ("general", 1)],
        "sources": ["patient_submitted", "clinic_onboarded", "partner_feed"],
    },
]

TEMPLATES: dict[str, list[str]] = {
    "gastroenterologist": [
        "The doctor explained my reflux symptoms in simple language and did not rush.",
        "Evening slots were useful after work; the wait was about fifteen minutes.",
        "Fees were clear before the consultation and the follow-up advice was practical.",
        "I had burning after meals for weeks; the consultation focused on triggers and next steps.",
        "Reception was organised and the clinic called to confirm the appointment.",
        "The doctor listened carefully and explained what symptoms to track at home.",
        "Parking is tight here, but the consultation started on time.",
        "They asked me to return after two weeks and the follow-up was useful.",
        "A calm consultation with clear diet and lifestyle suggestions, no pressure for tests.",
        "The evening queue moved quickly and the doctor answered all my questions.",
        "I was nervous about the burning pain; the doctor explained the plan without alarming me.",
        "Good experience overall. The clinic is small but clean and the staff were helpful.",
    ],
    "general_physician": [
        "I came with fever and body ache; the doctor explained when I should return.",
        "Waiting time was short on a weekday evening.",
        "The consultation was calm and the fee was reasonable for this area.",
        "Clear instructions and no unnecessary tests were suggested.",
        "The clinic is small but clean and the staff were helpful.",
        "The doctor listened to my cough and gave simple, practical advice.",
        "I appreciated that the consultation did not feel rushed.",
        "Evening hours made it possible to visit after work.",
        "Reception explained the fee and the follow-up timing clearly.",
        "A straightforward consultation for a routine problem; I would return.",
    ],
    "dermatologist": [
        "The doctor explained the skin care routine clearly and the evening slot was convenient.",
        "Reasonable fee and a short wait; I was asked to follow up if the rash spread.",
        "The clinic was clean and the doctor did not rush the consultation.",
        "I liked that the advice focused on what to avoid rather than expensive products.",
        "Waiting was under twenty minutes on a Saturday.",
        "The doctor listened to my concerns and explained how to use the treatment plan.",
        "Follow-up photos were reviewed carefully at the second visit.",
        "The consultation was practical and the fee was explained upfront.",
    ],
    "ent_specialist": [
        "The doctor examined my ear carefully and explained the options in plain language.",
        "Evening slots were available and the wait was short.",
        "I had a blocked nose for weeks; the consultation was thorough and unhurried.",
        "The clinic called to confirm the appointment and explained the fee.",
        "The doctor gave clear home-care advice and asked me to return if symptoms worsened.",
        "Hearing test advice was explained without pressure to buy anything.",
        "Reception was helpful and the consultation started close to the booked time.",
        "A good experience for a recurring throat problem; follow-up was easy to book.",
    ],
    "paediatrician": [
        "The doctor was patient with my child and explained the fever plan clearly.",
        "Evening appointments are useful for working parents; the wait was short.",
        "The clinic was clean and the staff helped calm my child.",
        "Fees were explained upfront and the follow-up call was helpful.",
        "The doctor listened to my concerns and gave simple feeding advice.",
        "We did not feel rushed and all our questions were answered.",
        "The clinic called the next day to check how my child was doing.",
        "A calm, child-friendly consultation. I would bring my child again.",
    ],
    "gynaecologist": [
        "The doctor explained my period pattern clearly and the consultation was unhurried.",
        "Evening slots were useful and the wait was shorter than expected.",
        "The clinic felt private and the staff were respectful.",
        "Fees were clear and the follow-up advice was practical.",
        "I appreciated that the doctor answered all my questions without rushing.",
        "The appointment started on time and the clinic was clean.",
        "The doctor explained the next steps and when to return.",
        "A comfortable experience; the reception team was helpful with scheduling.",
    ],
    "orthopaedic": [
        "The doctor examined my knee and explained the exercise plan clearly.",
        "Evening slots helped me visit after work; the wait was about twenty minutes.",
        "The consultation was thorough and the fee was reasonable.",
        "I was asked to return after two weeks and the follow-up was useful.",
        "The doctor did not push for surgery and explained conservative options first.",
        "The clinic is small but well organised; reception was helpful.",
        "Clear advice on what movements to avoid and when to restart walking.",
        "A good experience for long-standing back pain; the exercises were explained well.",
    ],
    "physiotherapist": [
        "The physiotherapist explained each exercise and checked my posture.",
        "Evening sessions were available and the clinic was not crowded.",
        "The treatment plan was practical and the fees were clear.",
        "I improved my knee movement after a few sessions and the follow-up was useful.",
        "The therapist listened carefully and adjusted the exercises to my pain.",
        "The clinic is clean and the sessions started on time.",
        "Good guidance on doing the exercises safely at home.",
        "The therapist coordinated with the orthopaedic doctor at the same clinic.",
    ],
    "psychiatrist": [
        "The doctor listened without judgement and explained the treatment plan clearly.",
        "Evening appointments were available and the clinic felt private.",
        "The consultation was unhurried and the fee was explained upfront.",
        "I appreciated the follow-up check and the practical sleep advice.",
        "The doctor asked careful questions and did not rush to conclusions.",
        "A calm, confidential space; reception was discreet and helpful.",
        "The plan was explained in simple language and I knew when to return.",
        "Good experience overall; the follow-up appointment was easy to book.",
    ],
    "ophthalmologist": [
        "The eye examination was thorough and the doctor explained the findings clearly.",
        "Evening slots were available and the wait was short.",
        "The clinic was clean and the staff helped with the paperwork.",
        "The fee was clear and the follow-up timing was explained.",
        "I had blurry vision for months; the consultation was unhurried and practical.",
        "The doctor did not rush and answered my questions about glasses.",
        "The appointment started close to the booked time.",
        "Reception was helpful and the eye tests were explained step by step.",
    ],
    "endocrinologist": [
        "The doctor explained the thyroid reports clearly and what to monitor next.",
        "Evening slots were useful and the wait was about fifteen minutes.",
        "The consultation was thorough and the fee was explained upfront.",
        "I appreciated the practical diet advice and the follow-up plan.",
        "The doctor answered all my questions about long-term management.",
        "The clinic called to confirm the appointment and shared the timing clearly.",
        "A calm consultation; I did not feel rushed.",
        "Follow-up tests were explained without pressure to do everything at once.",
    ],
    "dentist": [
        "The dentist explained the treatment options and the fee before starting.",
        "Evening slots were available and the clinic was clean.",
        "The procedure was comfortable and the follow-up was explained clearly.",
        "I did not feel rushed and all my questions were answered.",
        "The clinic called to confirm the appointment the same day.",
        "A practical consultation for tooth sensitivity; no unnecessary work was suggested.",
        "The staff were friendly and the appointment started on time.",
        "Good experience overall; the clinic is easy to reach in Whitefield.",
    ],
    "pulmonologist": [
        "The doctor listened to my long-standing cough and explained the tests clearly.",
        "Evening slots were useful and the wait was short.",
        "The consultation was thorough and the fee was reasonable.",
        "I appreciated the practical advice on inhaler use and follow-up.",
        "The doctor did not rush and answered all my questions about breathlessness.",
        "The clinic was clean and the staff were helpful.",
        "The follow-up appointment was easy to book and started on time.",
        "Good experience for a chronic cough; the plan was explained in simple language.",
    ],
    "general": [
        "The clinic was clean and the staff explained the fee and timing.",
        "A short wait and a calm consultation.",
        "The appointment started close to the booked time.",
        "Reception was helpful and the doctor answered my questions.",
    ],
}

PREFIXES = {
    "patient_submitted": "",
    "clinic_onboarded": "On the clinic's own intake form: ",
    "partner_feed": "Shared by a partner clinic network: ",
}


def review_doctor(doctors, tag: str) -> str:
    for doctor in doctors:
        if doctor[2] == tag:
            return doctor[0]
    return doctors[0][0]


def build() -> str:
    lines = [
        "-- AUTO-GENERATED by scripts/build_seed.py. Do not edit by hand.",
        "-- 12 fictional clinics, fictional doctors, fictional reviews. is_demo=true.",
        "-- Sources are only patient_submitted, clinic_onboarded or partner_feed.",
        "BEGIN;",
        "",
    ]
    for clinic in CLINICS:
        lines.append(
            "INSERT INTO clinics (id, slug, name, address, area, pincode, lat, lng, phone, "
            "fees_inr, hours_json, is_demo) VALUES ("
            f"{q(clinic['id'])}, {q(clinic['slug'])}, {q(clinic['name'])}, {q(clinic['address'])}, "
            f"{q(clinic['area'])}, {q(clinic['pincode'])}, {clinic['lat']}, {clinic['lng']}, "
            f"{q(clinic['phone'])}, {clinic['fees']}, {j(clinic['hours'])}, true"
            ") ON CONFLICT (id) DO NOTHING;"
        )
        for doctor in clinic["doctors"]:
            did, name, specialty, qual, years, langs = doctor
            lines.append(
                "INSERT INTO doctors (id, clinic_id, name, specialty, qualifications, years, languages) "
                f"VALUES ({q(did)}, {q(clinic['id'])}, {q(name)}, {q(specialty)}, {q(qual)}, "
                f"{years}, {arr(langs)}) ON CONFLICT (id) DO NOTHING;"
            )
        lines.append(
            "INSERT INTO clinic_users (id, clinic_id, email, role) VALUES ("
            f"{q('cu_' + clinic['id'][3:])}, {q(clinic['id'])}, "
            f"{q('reception.' + clinic['slug'] + '@example.test')}, 'reception'"
            ") ON CONFLICT (id) DO NOTHING;"
        )
        lines.append("")

    review_no = 0
    for clinic in CLINICS:
        tags: list[str] = []
        for tag, count in clinic["tags"]:
            tags.extend([tag] * count)
        tags = tags[: clinic["reviews"]]
        while len(tags) < clinic["reviews"]:
            tags.append(clinic["tags"][0][0])
        for index in range(clinic["reviews"]):
            review_no += 1
            tag = tags[index]
            doctor_id = review_doctor(clinic["doctors"], tag)
            source = clinic["sources"][index % len(clinic["sources"])]
            template_list = TEMPLATES.get(tag, TEMPLATES["general"])
            text = template_list[index % len(template_list)]
            text = PREFIXES[source] + text
            rating = [5, 4, 5, 4, 3, 5, 4, 4, 5, 4, 3, 5][index % 12]
            wait = [4, 5, 4, 3, 4, 5, 4, 4, 5, 3, 4, 5][index % 12]
            clarity = [5, 4, 5, 4, 4, 5, 4, 5, 5, 4, 4, 5][index % 12]
            days = 8 + (index * 37 + review_no * 11) % 690
            rid = f"rv_{review_no:04d}"
            verified = "true" if source != "patient_submitted" and index % 3 == 0 else "false"
            lines.append(
                "INSERT INTO reviews (id, clinic_id, doctor_id, source, condition_tag, rating, "
                "wait_time_rating, clarity_rating, text, created_at, verified) VALUES ("
                f"{q(rid)}, {q(clinic['id'])}, {q(doctor_id)}, {q(source)}, {q(tag)}, "
                f"{rating}, {wait}, {clarity}, {q(text)}, now() - interval '{days} days', {verified}"
                ") ON CONFLICT (id) DO NOTHING;"
            )
        lines.append("")

    # One live demo booking so the clinic console has something to confirm.
    demo_summary = "Four weeks of burning upper-abdominal pain after meals, without alarm features."
    normalized = {
        "patient_summary": demo_summary,
        "normalized_complaint": "burning upper-abdominal pain after meals for 4 weeks",
        "follow_up_questions": ["Any vomiting blood or black stools?"],
        "duration": "4 weeks",
        "red_flag_candidates": [],
        "confirmed_candidates": [],
    }
    demo_note = (
        "TABIYAT PRE-VISIT NOTE\n"
        "Ref: bk_demo_001\n"
        "Patient: Demo Patient · consent given (seeded)\n"
        'Complaint (their words): "stomach burning after eating for 4 weeks"\n'
        "Duration: 4 weeks · Language: en · Channel: web\n"
        f"Summary: {demo_summary}\n"
        "Red flags: none reported\n"
        "Requested: next weekday evening\n"
        "This is patient-selected specialist routing, not a diagnosis. Please confirm the slot."
    )
    lines.extend(
        [
            (
                "INSERT INTO triage_events (id, text_raw, text_hash, language, specialty, confidence, "
                "urgency, red_flags, normalized, model, latency_ms) VALUES ("
                f"{q('tr_demo_seed_001')}, {q('stomach burning after eating for 4 weeks')}, "
                f"{q('0' * 64)}, 'en', 'gastroenterologist', 0.82, 'soon_72h', '[]'::jsonb, "
                f"{j(normalized)}, 'seed/demo', 12) ON CONFLICT (id) DO NOTHING;"
            ),
            (
                "INSERT INTO bookings (id, clinic_id, doctor_id, triage_id, slot, status, channel, "
                "patient_name, phone_hash, doctor_note, consent_ts) VALUES ("
                f"{q('bk_demo_001')}, 'cl_001', 'd_001_1', 'tr_demo_seed_001', "
                "(date_trunc('day', now() AT TIME ZONE 'Asia/Kolkata') + interval '1 day 18 hours 30 minutes') "
                "AT TIME ZONE 'Asia/Kolkata', 'requested', 'web', 'Demo Patient', "
                f"{q('sha256:' + '0' * 64)}, {q(demo_note)}, now()) "
                "ON CONFLICT (id) DO NOTHING;"
            ),
            "",
            "COMMIT;",
            "",
        ]
    )
    return "\n".join(lines)


if __name__ == "__main__":
    sql = build()
    OUT.write_text(sql, encoding="utf-8")
    print(f"wrote {OUT} ({len(sql.splitlines())} lines)")

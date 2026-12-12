"""Deterministic keyword classifier used when the model is unavailable."""
from __future__ import annotations

from dataclasses import dataclass

from app.constants import SPECIALTY_SET
from app.utils import detect_language, extract_duration, normalize_space

KEYWORDS: dict[str, tuple[str, ...]] = {
    "gastroenterologist": (
        "acid reflux", "heartburn", "reflux", "burning in chest after eating",
        "burning after eating", "burning behind my breastbone", "burning after meals", "burning in my chest", "burning in chest", "burning upper abdomen", "gastric", "gastritis",
        "सीने में जलन", "खट्टी डकार",
        "loose motions for", "chronic diarrhea", "chronic constipation", "jaundice",
        "liver", "fatty liver", "seene mein jalan", "khatti dakar", "pet mein jalan",
        "hotte nalli uri", "hotte novu",
    ),
    "dermatologist": (
        "rash", "itching", "itchy", "skin", "acne", "pimple", "hair fall", "hair loss",
        "eczema", "psoriasis", "fungal", "dandruff", "hives", "khujli", "daane",
        "baal jhad", "charma", "charme", "kadige", "खुजली", "दाने",
    ),
    "ent_specialist": (
        "ear pain", "ear discharge", "sinus", "blocked nose", "tonsil", "sore throat",
        "hearing loss", "ear blocked", "snoring", "nose bleed", "kaan dard", "kaan se",
        "naak band", "gala kharab", "kivi novu", "muggu", "kivi", "कान से", "कान में",
    ),
    "ophthalmologist": (
        "eye pain", "red eye", "blurry vision", "blurred vision", "eyesight", "cataract",
        "glasses", "watery eyes", "eye infection", "aankh", "nazar", "kannu",
        "kannu novu", "kan glasse",
    ),
    "orthopaedic": (
        "knee pain", "back pain", "joint pain", "fracture", "sprain", "shoulder pain",
        "neck pain", "sciatica", "ankle", "bone", "ghutna", "kamar dard", "jodon",
        "kalu novu", "benu novu", "mudde", "ghutne", "घुटने", "घुटना",
    ),
    "neurologist": (
        "migraine", "recurrent headache", "one-sided headache", "headache with aura",
        "numbness", "tingling", "vertigo", "dizziness", "tremor", "memory loss",
        "fits", "seizure history", "adha sir dard", "chakkar", "jhunjhuni",
        "tale novu", "tale tirugu",
    ),
    "cardiologist": (
        "palpitations", "racing heart", "chest discomfort on exertion", "blood pressure",
        "heart problem", "cholesterol", "dil ki dhadkan", "dhadkan tez",
        "edey batti", "hrudaya",
    ),
    "pulmonologist": (
        "cough for 3 weeks", "cough for 6 weeks", "chronic cough", "asthma", "wheezing",
        "breathless on exertion", "breathlessness on walking", "tb", "tuberculosis",
        "khansi", "saans phool", "dam ghut", "kasa", "usirata",
    ),
    "endocrinologist": (
        "excessive thirst", "frequent urination", "thyroid", "weight loss", "weight gain",
        "diabetes", "sugar high", "pcos", "hormone", "pyaas", "baar baar peshab",
        "thyroid gland", "neeru", "thyroid", "very thirsty", "passing urine often",
    ),
    "urologist": (
        "burning urination", "urine infection", "frequent urination at night",
        "kidney stone", "prostate", "urinary", "peshab mein jalan", "peshab",
        "muttra", "muttra nalli", "frequent urination",
    ),
    "gynaecologist": (
        "periods", "irregular period", "menstrual", "white discharge", "pregnancy",
        "pregnant", "pcos", "breast lump", "menopause", "periods nahi", "mahwari",
        "garbha", "masika", "rite",
    ),
    "paediatrician": (
        "my child", "my baby", "toddler", "infant", "vaccination", "child fever",
        "bachcha", "bacche", "beta", "beti", "mole", "maggu", "k anda", "year old", "month old",
    ),
    "psychiatrist": (
        "anxiety", "depression", "panic attack", "low mood", "cannot sleep", "insomnia",
        "stress", "mental health", "suicidal thoughts", "ghabrahat", "mann udaas",
        "neend nahi", "tension", "santasa", "manasika",
    ),
    "dentist": (
        "tooth", "teeth", "gum", "cavity", "toothache", "dental", "daant", "masude",
        "halli", "danta", "hallu novu",
    ),
    "nephrologist": (
        "kidney disease", "creatinine", "dialysis", "swelling in feet", "protein in urine",
        "gurda", "kidney failure", "muttra kosa",
    ),
    "rheumatologist": (
        "morning stiffness", "arthritis", "rheumatoid", "lupus", "gout", "joint swelling",
        "jodon mein sujan", "sandhi", "jodon ki akadan", "jodon mein akadan", "ungliyon ke jodon",
    ),
    "general_surgeon": (
        "hernia", "lump", "appendix", "gallbladder", "piles", "fistula", "abscess",
        "surgery", "gand", "bawasir", "piles",
    ),
    "physiotherapist": (
        "physiotherapy", "rehab", "post fracture", "muscle stiffness", "frozen shoulder",
        "exercise therapy", "physio", "jodon ki therapy",
    ),
    "general_physician": (
        "fever", "cold", "cough", "vomiting", "body ache", "weakness", "tiredness",
        "headache", "sore throat", "bukhar", "sardi", "khansi", "ulti", "thakan",
        "kamzori", "sar dard", "jwara", "sardi", "kasa", "aalu",
    ),
}

FOLLOW_UPS: dict[str, list[str]] = {
    "gastroenterologist": ["Any vomiting blood or black stools?", "Is the pain worse at night?"],
    "dermatologist": ["Is the rash spreading or oozing?", "Any new soap, food or medicine?"],
    "ent_specialist": ["Is there discharge or hearing loss?", "Is the sore throat recurrent?"],
    "ophthalmologist": ["Is the vision change sudden or gradual?", "Is there pain or redness?"],
    "orthopaedic": ["Was there an injury or fall?", "Is the joint swollen or locking?"],
    "neurologist": ["Is the headache one-sided or with aura?", "Any weakness or numbness?"],
    "cardiologist": ["Does it happen at rest or only on exertion?", "Any swelling in the feet?"],
    "pulmonologist": ["How long has the cough lasted?", "Any fever or blood in the sputum?"],
    "endocrinologist": ["Any weight change or family history?", "Are you already on medication?"],
    "urologist": ["Any fever or back pain with urination?", "Is there blood in the urine?"],
    "gynaecologist": ["When was your last period?", "Any bleeding between periods?"],
    "paediatrician": ["How old is the child?", "Is the child feeding and passing urine normally?"],
    "psychiatrist": ["How long have you felt this way?", "Are you safe right now?"],
    "dentist": ["Is it sensitive to hot or cold?", "Is there swelling in the gum?"],
    "nephrologist": ["Any swelling in the legs or face?", "Do you know your creatinine level?"],
    "rheumatologist": ["Is the stiffness worse in the morning?", "Any swelling in the joints?"],
    "general_surgeon": ["Is there a visible lump or pain?", "Any fever or vomiting?"],
    "physiotherapist": ["What movement makes it worse?", "Was there a recent injury?"],
    "general_physician": ["How many days has this been going on?", "Any fever or vomiting?"],
}


@dataclass(frozen=True)
class FallbackResult:
    specialty: str
    confidence: float
    alternates: list[tuple[str, float]]
    urgency: str
    follow_up_questions: list[str]
    normalized_complaint: str
    patient_summary: str
    language_detected: str
    duration: str


def _scores(text: str) -> list[tuple[float, str]]:
    lowered = text.lower()
    scores: list[tuple[float, str]] = []
    for specialty, phrases in KEYWORDS.items():
        if specialty not in SPECIALTY_SET:
            continue
        score = 0.0
        for phrase in phrases:
            if phrase in lowered:
                score += 1.0 + 0.35 * (len(phrase.split()) - 1)
        if score:
            scores.append((score, specialty))
    return sorted(scores, reverse=True)


def classify(text: str) -> FallbackResult:
    cleaned = normalize_space(text)
    lowered = cleaned.lower()
    duration = extract_duration(cleaned)
    scores = _scores(cleaned)
    if not scores:
        specialty, confidence, alternates = "general_physician", 0.30, []
    else:
        top_score, top = scores[0]
        # A weak single generic keyword should not displace general practice.
        if top_score < 1.0:
            top = "general_physician"
        confidence = 0.48 if top_score >= 2.0 else 0.40
        alternates = [(s, round(min(0.22, 0.08 + 0.03 * i), 3)) for i, (_, s) in enumerate(scores[1:3]) if s != top]
        if top == "general_physician" and scores[0][1] != "general_physician":
            alternates = [(scores[0][1], 0.18)]
        specialty = top

    urgent_words = ("severe", "unbearable", "very bad", "bahut zyada", "tez")
    if any(word in lowered for word in urgent_words):
        urgency = "urgent_24h"
    elif any(unit in duration for unit in ("week", "month", "year")):
        urgency = "routine"
    else:
        urgency = "soon_72h"
    specialty = specialty if specialty in SPECIALTY_SET else "general_physician"
    summary = f"Patient reports {cleaned.rstrip('.')} ({duration})."
    if len(summary.split()) > 30:
        summary = " ".join(summary.split()[:29]) + "."
    return FallbackResult(
        specialty=specialty,
        confidence=confidence,
        alternates=alternates,
        urgency=urgency,
        follow_up_questions=FOLLOW_UPS.get(specialty, FOLLOW_UPS["general_physician"]),
        normalized_complaint=cleaned,
        patient_summary=summary,
        language_detected=detect_language(cleaned),
        duration=duration,
    )

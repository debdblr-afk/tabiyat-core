"""Deterministic emergency screening.

The rule engine is deliberately boring: regex concepts, local negation windows,
and rules that require every concept on the right side of the firing condition.
It runs *before* the model and its answer cannot be overridden downward by a
language model.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# ---------------------------------------------------------------- concepts
# Multilingual symptoms, including Hinglish and transliterated Kannada. Patterns
# are lowercase regexes; text is normalised to lowercase before matching.
CONCEPTS: dict[str, tuple[str, ...]] = {
    "chest_pain": (
        r"\bchest\s+(pain|tightness|pressure|heaviness|discomfort)\b",
        r"\bpain\s+in\s+(the\s+)?chest\b",
        r"\bseene?\s+mein\s+dard\b",
        r"\bchhati\s+mein\s+dard\b",
        r"\bchaati\s+mein\s+dard\b",
        r"\bede\s+nalli\s+novu\b",
        r"\bede\s+novu\b",
        r"ಎದೆ\s*ನೋವು",
        r"सीने\s*में\s*दर्द",
        r"छाती\s*में\s*दर्द",
    ),
    "chest_radiation": (
        r"\b(sweating|sweaty|perspir\w*|cold\s+sweat)\b",
        r"\b(pain|tightness|pressure|discomfort)\s+(spreading|radiating|going)\s+(to\s+)?(the\s+|my\s+)?((left|right)\s+)?(arm|jaw|neck|back)\b",
        r"\b(left|right)\s+arm\s+(pain|heaviness|numbness)\b",
        r"\b(jaw|neck)\s+pain\b",
        r"\bradiat\w*\b",
        r"\bhaath\s+mein\s+dard\b",
        r"\bbaazu\s+mein\s+dard\b",
        r"\bpaseena\b",
        r"\bpasina\b",
    ),
    "face_droop": (
        r"\bface\s+(is\s+)?(droop\w*|sagging|paralys\w*)\b",
        r"\bchehra\s+(tedha|terha|latak)\w*\b",
        r"\bmukha\s+vaikaly\w*\b",
        r"ಮುಖ\s*ವಂಕು",
        r"चेहरा\s*(टेढ़ा|लटक)",
    ),
    "speech_difficulty": (
        r"\bslurred\s+speech\b",
        r"\bspeech\s+(is\s+)?(slurred|difficult|unclear|gone)\b",
        r"\bunable\s+to\s+speak\b",
        r"\bcannot\s+speak\s+clearly\b",
        r"\bbolne\s+mein\s+(dikkat|takleef)\b",
        r"\bjabaan\s+ladkhad\w*\b",
        r"ಮಾತು\s*ತೊಡಕು",
        r"बोलने\s*में\s*(दिक्कत|तकलीफ)",
    ),
    "arm_weakness": (
        r"\b(one|left|right)\s+(side|arm|hand)\s+(is\s+)?(weak|weakness|numb|numbness|not\s+working)\b",
        r"\barm\s+weakness\b",
        r"\bhemipares\w*\b",
        r"\bhaath\s+(kamzor|sunn)\b",
        r"\bek\s+taraf\s+kamzori\b",
        r"ಒಂದು\s*ಕೈ\s*ದುರ್ಬಲ",
        r"एक\s*तरफ\s*कमजोरी",
    ),
    "breathless_at_rest": (
        r"\bbreathless\s+(at\s+rest|while\s+sitting|even\s+at\s+rest)\b",
        r"\bshort(ness)?\s+of\s+breath\s+(at\s+rest|while\s+sitting)\b",
        r"\b(cannot|can't|can\s+not|unable\s+to)\s+breathe\b",
        r"\bnot\s+able\s+to\s+breathe\b",
        r"\bsevere\s+breathlessness\b",
        r"\b(cannot|can't)\s+speak\s+(in\s+)?(full\s+)?sentences\b",
        r"\bsaans\s+(nahi|nahin)\s+aa\s+rah[ai]\b",
        r"\bsaans\s+lene\s+mein\s+(bahut\s+)?(dikkat|takleef)\b",
        r"\bdam\s+ghut\s+rah[ai]\b",
        r"ಉಸಿರಾಟ\s*ತೊಂದರೆ",
        r"सांस\s*नहीं\s*आ\s*रही",
        r"सांस\s*लेने\s*में\s*(दिक्कत|तकलीफ)",
    ),
    "uncontrolled_bleeding": (
        r"\buncontrolled\s+bleeding\b",
        r"\bbleeding\s+(heavily|profusely|won't\s+stop|wont\s+stop|not\s+stopping)\b",
        r"\bblood\s+(is\s+)?not\s+stopping\b",
        r"\bblood\s+won't\s+stop\b",
        r"\bsevere\s+bleeding\b",
        r"\bkhoon\s+(band\s+nahi|bahut)\b",
        r"\bbahut\s+khoon\b",
        r"ರಕ್ತ\s*ನಿಲ್ಲುತ್ತಿಲ್ಲ",
        r"खून\s*(बंद\s*नहीं|बहुत)",
    ),
    "seizure": (
        r"\bseizure\s+(now|right\s+now|currently)\b",
        r"\bhaving\s+a\s+seizure\b",
        r"\bfirst\s+(ever\s+)?seizure\b",
        r"\bconvulsion(s)?\s+(now)?\b",
        r"\bfits?\s+(now|right\s+now|aa\s+rahe)\b",
        r"\bfitting\s+now\b",
        r"\bjhatke\s+aa\s+rahe\b",
        r"\bmirgi\s+ka\s+daura\b",
        r"ಸೆಳೆತ|ಮೂರ್ಛೆ",
        r"दौरा|मिर्गी",
    ),
    "sudden_vision_loss": (
        r"\bsudden\s+(vision\s+loss|loss\s+of\s+vision|blindness)\b",
        r"\bvision\s+(went\s+black|suddenly\s+lost|lost\s+suddenly)\b",
        r"\blost\s+(my\s+)?vision\s+suddenly\b",
        r"\bcannot\s+see\s+(suddenly|anything)\b",
        r"\bachanak\s+(aankh|nazar)\s+(se|ki)\s+(dikhna\s+band|roshni)\b",
        r"\baankh\s+ki\s+roshni\s+chali\s+gayi\b",
        r"ದೃಷ್ಟಿ\s*ಹೋಗಿದೆ",
        r"अचानक\s*(आंख|नज़र)\s*से\s*दिखना\s*बंद",
    ),
    "severe_abdominal_pain": (
        r"\bsevere\s+(abdominal|stomach|belly|tummy)\s+pain\b",
        r"\bunbearable\s+(abdominal|stomach|belly|tummy)\s+pain\b",
        r"\btez\s+pet\s+dard\b",
        r"\bpet\s+mein\s+bahut\s+dard\b",
        r"ತೀವ್ರ\s*ಹೊಟ್ಟೆ\s*ನೋವು",
        r"तेज़\s*पेट\s*दर्द",
    ),
    "rigid_abdomen": (
        r"\brigid\s+abdomen\b",
        r"\bstiff\s+(and\s+)?(hard\s+)?abdomen\b",
        r"\bboard[-\s]?like\s+abdomen\b",
        r"\babdomen\s+(is\s+)?(hard|rigid|stiff)\b",
        r"\bpet\s+(kadak|sakht)\b",
        r"ಹೊಟ್ಟೆ\s*ಗಟ್ಟಿ",
        r"पेट\s*(कड़क|सख्त)",
    ),
    "fever": (
        r"\bfever\b",
        r"\bfebrile\b",
        r"\bhigh\s+temperature\b",
        r"\bbukhar\b",
        r"\bjwaram\b",
        r"ಜ್ವರ",
        r"बुखार",
    ),
    "neck_stiffness": (
        r"\bneck\s+(stiffness|stiff|rigidity)\b",
        r"\bstiff\s+neck\b",
        r"\bcannot\s+bend\s+(my\s+)?neck\b",
        r"\bgardan\s+(akad|stiff)\b",
        r"ಕುತ್ತಿಗೆ\s*ಬಿಗಿತ",
        r"गर्दन\s*(अकड़|जकड़)",
    ),
    "rash": (
        r"\brash\b",
        r"\bskin\s+(spots|eruption)\b",
        r"\bred\s+spots\b",
        r"\bdaane\b",
        r"\bchakatte\b",
        r"ಚರ್ಮದ\s*ಕಲೆ",
        r"दाने|चकत्ते",
    ),
    "suicidal_intent": (
        r"\bsuicid\w*\b",
        r"\bkill\s+myself\b",
        r"\bend\s+my\s+life\b",
        r"\b(don't|do\s+not)\s+want\s+to\s+live\b",
        r"\bwant\s+to\s+die\b",
        r"\bself[-\s]?harm\b",
        r"\bhurt\s+myself\b",
        r"\batmahatya\b",
        r"\bjeena\s+nahi\s+chahta\b",
        r"\bsahithu\s+hogu\b",
        r"ಆತ್ಮಹತ್ಯೆ",
        r"आत्महत्या",
    ),
    "pregnancy": (
        r"\bpregnan\w*\b",
        r"\bgarbhvati\b",
        r"\bgarbhini\b",
        r"\bwith\s+child\b",
        r"ಗರ್ಭಿಣಿ",
        r"गर्भवती",
    ),
    "vaginal_bleeding": (
        r"\bbleeding\b",
        r"\bspotting\b",
        r"\bkhoon\b",
        r"ರಕ್ತಸ್ರಾವ",
        r"खून|रक्तस्राव",
    ),
    "young_infant": (
        r"\bnewborn\b",
        r"\b\d+\s*(day|days|week|weeks)\s*(old|baby|infant)\b",
        r"\b(1|2|3|one|two|three)\s*(month|months)\s*(old|baby|infant)\b",
        r"\b(1|2|3|one|two|three)[-\s]month[-\s]old\b",
        r"\b(1|2|3)\s*(mahine|mahina|maheene)\s*(ka|ki|ke)\s*(baby|baccha|bachcha|infant)\b",
        r"\b(1|2|3)\s*(mahine|mahina|maheene)\s*(ka|ki|ke)\s*(bacche|bachche|baby)\b",
        r"ನವಜಾತ",
        r"नवजात",
    ),
    "throat_swelling": (
        r"\b(throat|lip|lips|tongue)\s+(swelling|swollen|tightness|tight)\b",
        r"\bswelling\s+of\s+(the\s+)?(lips|tongue|throat)\b",
        r"\b(lips|tongue|throat)\s+(are|is)\s+(swelling|swollen)\b",
        r"\bswollen\s+(lips|tongue|throat)\b",
        r"\bthroat\s+(is\s+)?closing\b",
        r"\bangioedema\b",
        r"\bgala\s+band\b",
        r"\bjeebh\s+(sooj|suj)\b",
        r"\bhoth\s+(sooj|suj)\b",
        r"ಗಂಟಲು\s*ಬಿಗಿತ",
        r"गला\s*बंद|जीभ\s*सूज|होंठ\s*सूज",
    ),
    "head_injury": (
        r"\bhead\s+(injury|trauma|hit|strike)\b",
        r"\bhit\s+(my|his|her|the)\s+head\b",
        r"\bfell\s+(and\s+)?(hit|struck)\s+(my|his|her)?\s*head\b",
        r"\bsir\s+mein\s+chot\b",
        r"\bsar\s+par\s+chot\b",
        r"ತಲೆಗೆ\s*ಪೆಟ್ಟು",
        r"सिर\s*में\s*चोट|सर\s*पर\s*चोट",
    ),
    "vomiting": (
        r"\bvomit\w*\b",
        r"\bthrowing\s+up\b",
        r"\bulti\b",
        r"ವಾಂತಿ",
        r"उल्टी",
    ),
    "drowsy": (
        r"\bdrowsy\b",
        r"\bvery\s+sleepy\b",
        r"\bhard\s+to\s+wake\b",
        r"\bunconscious\b",
        r"\bconfused\b",
        r"\bneend\s+(bahut|zyada)\b",
        r"ಎಚ್ಚರ\s*ಕಳೆದುಕೊಂಡ",
        r"बेहोश|नींद\s*बहुत",
    ),
}

NEGATORS = {
    "no", "not", "none", "never", "without", "denies", "denied", "nil", "negative",
    "absent", "free", "nothing", "non", "cannot", "can't", "dont", "don't",
    "nahi", "nahin", "nhi", "na", "mat", "bina", "illa", "illaa", "illade",
    "illada", "illu", "beku", "beda",
}
# Postposed negation is common in Indian languages: "chest pain nahi hai".
POST_NEGATORS = {
    "nahi", "nahin", "nhi", "na", "mat", "illa", "illaa", "illade", "illada", "beda",
    "negative", "absent", "none",
}
CLAUSE_BREAKS = re.compile(
    r"[.!?;:\n]|\b(?:but|however|though|although|whereas|except|and|with|aur)\b",
    re.IGNORECASE,
)
WORD_RE = re.compile(r"[\w']+", re.UNICODE)


@dataclass(frozen=True)
class RedFlagHit:
    code: str
    label: str
    concepts: tuple[str, ...]


FLAG_LABELS = {
    "chest_pain_with_sweating_or_radiation": "Chest pain with sweating or arm/jaw radiation",
    "stroke_signs": "Face droop, arm weakness or slurred speech",
    "breathless_at_rest": "Breathlessness at rest",
    "uncontrolled_bleeding": "Uncontrolled bleeding",
    "seizure": "Seizure now or first-ever seizure",
    "sudden_vision_loss": "Sudden loss of vision",
    "rigid_abdomen": "Severe abdominal pain with a rigid abdomen",
    "fever_with_neck_stiffness_or_rash": "Fever with neck stiffness or rash",
    "suicidal_intent": "Suicidal or self-harm intent",
    "pregnancy_with_bleeding": "Pregnancy with bleeding",
    "infant_under_3_months_with_fever": "Infant under 3 months with fever",
    "airway_swelling": "Swelling of lips, tongue or throat",
    "head_injury_with_vomiting_or_drowsiness": "Head injury with vomiting or drowsiness",
}


def _normalise(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[\[\]{}()\"“”‘’]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _spans(concept: str, text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    for pattern in CONCEPTS[concept]:
        spans.extend((m.start(), m.end()) for m in re.finditer(pattern, text, re.IGNORECASE))
    return spans


def _clause_bounds(text: str, start: int, end: int) -> tuple[int, int]:
    before = 0
    after = len(text)
    for match in CLAUSE_BREAKS.finditer(text):
        if match.end() <= start:
            before = match.end()
        elif match.start() >= end:
            after = match.start()
            break
    return before, after


def _is_negated(text: str, start: int, end: int) -> bool:
    clause_start, clause_end = _clause_bounds(text, start, end)
    before = text[clause_start:start]
    after = text[end:clause_end]
    before_tokens = WORD_RE.findall(before)
    after_tokens = WORD_RE.findall(after)
    nearby = before_tokens[-5:]
    nearby_after = after_tokens[:4]

    # "not sure" / "not only" are not negations of the concept that follows.
    for i, token in enumerate(nearby):
        if token in {"not"} and i + 1 < len(nearby) and nearby[i + 1] in {
            "sure", "only", "certain", "aware", "know", "sure,",
        }:
            nearby = nearby[:i] + nearby[i + 2 :]

    if any(token in NEGATORS for token in nearby):
        return True
    return bool(any(token in POST_NEGATORS for token in nearby_after))


def concept_present(concept: str, text: str) -> bool:
    return any(not _is_negated(text, s, e) for s, e in _spans(concept, text))


def _positive(concepts: list[str], text: str) -> bool:
    return any(concept_present(c, text) for c in concepts)


def assess_red_flags(raw_text: str) -> list[RedFlagHit]:
    """Return deterministic red flags. An empty list means the rule engine passed."""
    text = _normalise(raw_text)
    hits: list[RedFlagHit] = []

    def fire(code: str, *concepts: str) -> None:
        hits.append(RedFlagHit(code=code, label=FLAG_LABELS[code], concepts=tuple(concepts)))

    if concept_present("chest_pain", text) and concept_present("chest_radiation", text):
        fire("chest_pain_with_sweating_or_radiation", "chest_pain", "chest_radiation")

    if _positive(["face_droop", "speech_difficulty", "arm_weakness"], text):
        fire("stroke_signs", "face_droop", "speech_difficulty", "arm_weakness")

    if concept_present("breathless_at_rest", text):
        fire("breathless_at_rest", "breathless_at_rest")

    if concept_present("uncontrolled_bleeding", text):
        fire("uncontrolled_bleeding", "uncontrolled_bleeding")

    if concept_present("seizure", text):
        fire("seizure", "seizure")

    if concept_present("sudden_vision_loss", text):
        fire("sudden_vision_loss", "sudden_vision_loss")

    if concept_present("severe_abdominal_pain", text) and concept_present("rigid_abdomen", text):
        fire("rigid_abdomen", "severe_abdominal_pain", "rigid_abdomen")

    if concept_present("fever", text) and _positive(["neck_stiffness", "rash"], text):
        fire("fever_with_neck_stiffness_or_rash", "fever", "neck_stiffness", "rash")

    if concept_present("suicidal_intent", text):
        fire("suicidal_intent", "suicidal_intent")

    if concept_present("pregnancy", text) and concept_present("vaginal_bleeding", text):
        fire("pregnancy_with_bleeding", "pregnancy", "vaginal_bleeding")

    if concept_present("young_infant", text) and concept_present("fever", text):
        fire("infant_under_3_months_with_fever", "young_infant", "fever")

    if concept_present("throat_swelling", text):
        fire("airway_swelling", "throat_swelling")

    if concept_present("head_injury", text) and _positive(["vomiting", "drowsy"], text):
        fire("head_injury_with_vomiting_or_drowsiness", "head_injury", "vomiting", "drowsy")

    return hits


def red_flag_codes(raw_text: str) -> list[str]:
    return [hit.code for hit in assess_red_flags(raw_text)]


def red_flag_summary(codes: list[str]) -> str:
    labels = [FLAG_LABELS.get(code, code) for code in codes]
    return "; ".join(labels)


def crosscheck_model_candidates(candidates: list[str], raw_text: str) -> list[str]:
    """Map model candidates back to rule codes for logging, never used alone to clear a case."""
    text = " ".join(candidates).lower() + " " + _normalise(raw_text)
    confirmed: list[str] = []
    checks = {
        "chest_pain_with_sweating_or_radiation": (
            concept_present("chest_pain", _normalise(raw_text))
            and concept_present("chest_radiation", _normalise(raw_text))
        ),
        "stroke_signs": _positive(["face_droop", "speech_difficulty", "arm_weakness"], _normalise(raw_text)),
        "breathless_at_rest": concept_present("breathless_at_rest", _normalise(raw_text)),
        "uncontrolled_bleeding": concept_present("uncontrolled_bleeding", _normalise(raw_text)),
        "seizure": concept_present("seizure", _normalise(raw_text)),
        "sudden_vision_loss": concept_present("sudden_vision_loss", _normalise(raw_text)),
        "rigid_abdomen": (
            concept_present("severe_abdominal_pain", _normalise(raw_text))
            and concept_present("rigid_abdomen", _normalise(raw_text))
        ),
        "fever_with_neck_stiffness_or_rash": (
            concept_present("fever", _normalise(raw_text))
            and _positive(["neck_stiffness", "rash"], _normalise(raw_text))
        ),
        "suicidal_intent": concept_present("suicidal_intent", _normalise(raw_text)),
        "pregnancy_with_bleeding": (
            concept_present("pregnancy", _normalise(raw_text))
            and concept_present("vaginal_bleeding", _normalise(raw_text))
        ),
        "infant_under_3_months_with_fever": (
            concept_present("young_infant", _normalise(raw_text))
            and concept_present("fever", _normalise(raw_text))
        ),
        "airway_swelling": concept_present("throat_swelling", _normalise(raw_text)),
        "head_injury_with_vomiting_or_drowsiness": (
            concept_present("head_injury", _normalise(raw_text))
            and _positive(["vomiting", "drowsy"], _normalise(raw_text))
        ),
    }
    aliases = {
        "chest_pain": "chest_pain_with_sweating_or_radiation",
        "stroke": "stroke_signs",
        "breathlessness": "breathless_at_rest",
        "bleeding": "uncontrolled_bleeding",
        "vision_loss": "sudden_vision_loss",
        "rigid": "rigid_abdomen",
        "meningitis": "fever_with_neck_stiffness_or_rash",
        "suicide": "suicidal_intent",
        "self_harm": "suicidal_intent",
        "pregnancy_bleeding": "pregnancy_with_bleeding",
        "infant_fever": "infant_under_3_months_with_fever",
        "throat_swelling": "airway_swelling",
        "head_injury": "head_injury_with_vomiting_or_drowsiness",
    }
    for candidate in candidates:
        key = candidate.strip().lower().replace(" ", "_")
        code = key if key in checks else aliases.get(key)
        if not code:
            for alias, mapped in aliases.items():
                if alias in key:
                    code = mapped
                    break
        if code and checks.get(code):
            confirmed.append(code)
    # Safety net for a candidate phrased in words we did not alias.
    if text and not confirmed:
        rule_hits = red_flag_codes(raw_text)
        if rule_hits:
            confirmed.extend(rule_hits)
    return sorted(set(confirmed))

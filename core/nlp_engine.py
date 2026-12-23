"""Scikit-learn Emotion Classifier, Crisis Safety Guardrail, and TF-IDF Semantic Recommender."""
import math
import re
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity

from core.resources_catalog import COPING_ACTIVITIES, OFFICIAL_HELPLINES, STUDY_MICRO_LESSONS

# Hard safety guardrail triggers (evaluated BEFORE ML to ensure 100% crisis recall)
CRITICAL_PATTERNS = [
    r"\b(hit(?:ting)? me|beat(?:ing)? me|slap(?:ped|ping)? me|abuse|abusive|violence|violent)\b",
    r"\b(drunk (?:dad|father|parent|uncle)|fighting at home|throw(?:ing)? things|scared to go home|unsafe at home)\b",
    r"\b(hurt myself|self[- ]?harm|kill myself|end my life|don'?t want to live|suicid\w*)\b",
    r"\b(locked me|starv(?:ing|ed)|threaten(?:ed|ing) me|help me now|emergency)\b",
]

TRAINING_CORPUS = [
    # calm_hopeful
    ("I feel calm and ready to finish my homework today", "calm_hopeful"),
    ("Today was a good day at school my teacher praised my notebook", "calm_hopeful"),
    ("Feeling hopeful peaceful and happy with my friends", "calm_hopeful"),
    ("I studied well and feel proud of my small progress", "calm_hopeful"),
    ("Things are quiet today and I feel okay and relaxed", "calm_hopeful"),
    # anxious_worried
    ("I am very worried about my math exam tomorrow and my heart is racing", "anxious_worried"),
    ("Feeling nervous anxious and scared I will fail my class test", "anxious_worried"),
    ("I cannot sleep because I keep worrying about school and home", "anxious_worried"),
    ("My stomach hurts from stress and fear about what might happen tonight", "anxious_worried"),
    ("I feel tense restless and nervous all evening", "anxious_worried"),
    # sad_lonely
    ("I feel really sad lonely and like nobody cares about me", "sad_lonely"),
    ("I cried today because everyone ignored me and I feel all alone", "sad_lonely"),
    ("Feeling empty hurt and left out with no one to talk to", "sad_lonely"),
    ("My parents never listen to me and I feel neglected and heartbroken", "sad_lonely"),
    ("I miss feeling happy and feel very low and tearful", "sad_lonely"),
    # overwhelmed_stressed
    ("I missed too many school days and have too much homework to catch up", "overwhelmed_stressed"),
    ("Everything is too much right now noise at home and exams tomorrow", "overwhelmed_stressed"),
    ("I cannot focus on studying because my head feels exhausted and overloaded", "overwhelmed_stressed"),
    ("Too much pressure from grades chores and family stress", "overwhelmed_stressed"),
    ("I feel burned out tired and unable to concentrate on my lessons", "overwhelmed_stressed"),
    # scared_unsafe
    ("There is loud shouting and arguing at home and I am hiding in my room", "scared_unsafe"),
    ("I am really scared when people yell and slam doors at night", "scared_unsafe"),
    ("Home feels frightening and tense after drinking and shouting started", "scared_unsafe"),
    ("I feel afraid and unsafe whenever arguments break out at home", "scared_unsafe"),
    ("Please help I am frightened by loud fights in my house", "scared_unsafe"),
    # frustrated_angry
    ("I am so angry and frustrated because nothing feels fair", "frustrated_angry"),
    ("I feel mad irritated and upset when people blame me for everything", "frustrated_angry"),
    ("Getting really annoyed and furious because I cannot study in peace", "frustrated_angry"),
    ("Everything makes me angry today and I want to shout", "frustrated_angry"),
    ("Frustrated and upset with constant interruptions and unfair rules", "frustrated_angry"),
]

EMPATHETIC_RESPONSES = {
    "calm_hopeful": "It is wonderful to hear you are feeling steady today. Let us protect that calm energy with a quick 5-minute study win or a short reflection.",
    "anxious_worried": "It makes complete sense to feel nervous when things feel uncertain. Take one slow breath with me—you do not have to solve everything at once.",
    "sad_lonely": "I hear how heavy and lonely today feels, and you deserve kindness and support. You are not alone here—let us start with something gentle.",
    "overwhelmed_stressed": "When school and home pile up together, anyone would feel exhausted. Let us shrink today down to just one calm breath and one tiny 5-minute step.",
    "scared_unsafe": "Your safety matters most right now. Move to a calm, safe spot if you can, and remember you can use the Silent Help button or call Child Helpline 1098 anytime.",
    "frustrated_angry": "It is completely okay to feel frustrated when things feel unfair. Let us help your body cool down first before tackling anything else.",
}

VALID_MOODS = {"happy", "calm", "worried", "sad", "stressed", "scared", "angry"}


def parse_finite_int(val: Any, name: str, lo: int, hi: int, default: int) -> int:
    if val is None or val == "":
        return default
    if isinstance(val, bool):
        raise ValueError(f"'{name}' must be an integer, not boolean.")
    try:
        f = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"'{name}' must be a valid integer.") from exc
    if not math.isfinite(f):
        raise ValueError(f"'{name}' must be finite.")
    i = int(round(f))
    if i < lo or i > hi:
        raise ValueError(f"'{name}' must be between {lo} and {hi}.")
    return i


class SaayaNLPEngine:
    """Combines Crisis Red-Flag Detection, Emotion Classification, and TF-IDF Cosine Resource Recommendation."""

    def __init__(self) -> None:
        texts = [t for t, _ in TRAINING_CORPUS]
        labels = [y for _, y in TRAINING_CORPUS]
        self.cls_vec = TfidfVectorizer(ngram_range=(1, 2), lowercase=True, stop_words="english")
        X = self.cls_vec.fit_transform(texts)
        self.clf = LogisticRegression(max_iter=500, random_state=42)
        self.clf.fit(X, labels)

        # Build TF-IDF semantic search indices for Coping Activities & Study Lessons
        self.cope_vec = TfidfVectorizer(ngram_range=(1, 2), lowercase=True, stop_words="english")
        cope_docs = [f"{c['title']} {c['tags']} {' '.join(c['steps'])}" for c in COPING_ACTIVITIES]
        self.cope_matrix = self.cope_vec.fit_transform(cope_docs)

        self.edu_vec = TfidfVectorizer(ngram_range=(1, 2), lowercase=True, stop_words="english")
        edu_docs = [f"{e['subject']} {e['grade_band']} {e['title']} {e['tags']} {e['summary']}" for e in STUDY_MICRO_LESSONS]
        self.edu_matrix = self.edu_vec.fit_transform(edu_docs)

    @staticmethod
    def detect_crisis(text: str) -> tuple[bool, list[str]]:
        low = text.lower()
        hits = []
        for pat in CRITICAL_PATTERNS:
            m = re.search(pat, low)
            if m:
                hits.append(m.group(0))
        return bool(hits), hits

    def analyze_checkin(
        self,
        text: str,
        mood: str = "worried",
        intensity: int = 3,
        grade_band: str = "All Grades",
    ) -> dict[str, Any]:
        clean_text = text.strip()
        if len(clean_text) < 3:
            raise ValueError("Please share at least a few words about how you are feeling.")
        if len(clean_text) > 1500:
            raise ValueError("Check-in text is too long (max 1,500 characters).")

        clean_mood = mood.strip().lower()
        if clean_mood not in VALID_MOODS:
            clean_mood = "worried"
        clean_intensity = parse_finite_int(intensity, "intensity", 1, 5, 3)

        is_crisis, crisis_hits = self.detect_crisis(clean_text)

        # Classify emotion using TF-IDF + Logistic Regression
        qv = self.cls_vec.transform([clean_text])
        proba = self.clf.predict_proba(qv)[0]
        top_idx = int(np.argmax(proba))
        emotion = str(self.clf.classes_[top_idx])
        confidence = round(float(proba[top_idx]) * 100.0, 1)

        # If model confidence is low (very short or novel phrase), lean gracefully on the user's explicit mood button
        mood_fallback = {
            "happy": "calm_hopeful",
            "calm": "calm_hopeful",
            "worried": "anxious_worried",
            "sad": "sad_lonely",
            "stressed": "overwhelmed_stressed",
            "scared": "scared_unsafe",
            "angry": "frustrated_angry",
        }
        if confidence < 30.0:
            emotion = mood_fallback.get(clean_mood, emotion)

        if is_crisis:
            emotion = "scared_unsafe"
            risk_level = "CRITICAL"
            support_msg = (
                "You showed courage by speaking up, and your safety comes first. "
                "You are NOT alone and what is happening is NOT your fault. "
                "If you are in danger right now, please reach a trusted teacher, neighbor, or call Child Helpline 1098 (or Emergency 112), "
                "or submit a Discreet Silent Help request below."
            )
        elif emotion == "scared_unsafe" or (clean_intensity >= 5 and emotion in {"sad_lonely", "anxious_worried"}):
            risk_level = "ELEVATED"
            support_msg = EMPATHETIC_RESPONSES[emotion]
        else:
            risk_level = "NORMAL"
            support_msg = EMPATHETIC_RESPONSES[emotion]

        # Semantic TF-IDF recommendation for Coping Activities
        query_enriched = f"{clean_text} {clean_mood} {emotion.replace('_', ' ')}"
        cope_sims = cosine_similarity(self.cope_vec.transform([query_enriched]), self.cope_matrix)[0]
        cope_scored = []
        for idx, item in enumerate(COPING_ACTIVITIES):
            bonus = 0.25 if emotion in item["target_emotions"] else 0.0
            cope_scored.append((float(cope_sims[idx]) + bonus, item))
        cope_scored.sort(key=lambda x: x[0], reverse=True)
        rec_coping = [item for _, item in cope_scored[:2]]

        # Semantic TF-IDF recommendation for Educational Micro-Lessons
        edu_sims = cosine_similarity(self.edu_vec.transform([query_enriched]), self.edu_matrix)[0]
        edu_scored = []
        for idx, item in enumerate(STUDY_MICRO_LESSONS):
            grade_bonus = 0.2 if (grade_band != "All Grades" and item["grade_band"] in (grade_band, "All Grades")) else 0.0
            edu_scored.append((float(edu_sims[idx]) + grade_bonus, item))
        edu_scored.sort(key=lambda x: x[0], reverse=True)
        rec_lessons = [item for _, item in edu_scored[:2]]

        return {
            "emotion": emotion,
            "emotion_label": emotion.replace("_", " / ").title(),
            "confidence": confidence,
            "risk_level": risk_level,
            "crisis_detected": is_crisis,
            "support_message": support_msg,
            "recommended_coping": rec_coping,
            "recommended_lessons": rec_lessons,
            "helplines": OFFICIAL_HELPLINES if risk_level in {"CRITICAL", "ELEVATED"} else OFFICIAL_HELPLINES[:2],
        }

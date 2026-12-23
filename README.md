# SAAYA — Privacy-First AI-Assisted Emotional, Educational & Safety Support Ecosystem

A privacy-first **FastAPI + Scikit-learn + Fernet AES Encryption** ecosystem supporting children facing difficult family environments through emotional check-ins, encrypted private journaling, interactive coping activities, 5-minute study recovery micro-lessons, discreet silent help requests, and instant Quick-Exit protection.

## Key Features
- **Privacy-First Cryptography:** PBKDF2-HMAC-SHA256 password hashing (150,000 iterations), HS256 JWT authentication, strict per-user journal isolation, and **Fernet AES-128-HMAC-SHA256 encryption at rest** (zero plaintext journal entries stored in SQLite).
- **Instant Quick-Exit Safety UX:** 1-click **Quick Exit (Study Cover)** button (or double-tap **`Esc`**) instantly switches the entire screen to neutral Class 8 NCERT study notes with zero network delay.
- **Emotion Classifier + Crisis Red-Flag Guardrail:** Scikit-learn TF-IDF + LogisticRegression classifier paired with hard crisis/abuse escalation that surfaces official 24x7 Indian helplines (**Child Helpline 1098**, **ERSS 112**, **Tele-MANAS 14416**, **Cyber Crime 1930**) and auto-alerts the counselor queue.
- **TF-IDF Semantic Recommender:** Matches mood, check-in text, and grade level to personalized **Coping Activities** (including an interactive 4-4-4-4 Box Breathing guide) and **5-Minute Study Recovery Micro-Lessons** with quick self-check quizzes.
- **Browser Voice Accessibility:** Web Speech API voice input for emotional check-ins and gentle voice read-aloud for AI responses.

## Demo Accounts (Pre-Seeded on First Launch)
- **Student Account:** `asha_demo` / `Saaya@2026`
- **Counselor Account:** `counselor_demo` / `Care@2026`

## Quick Start (Windows 11)
1. Extract the ZIP (or clone the repo) and double-click **`run_windows.bat`**.
2. Open **`http://127.0.0.1:8000`** in Chrome or Edge.

## Running Automated Red-Hat Security & Privacy Tests
With the FastAPI server running on port 8000:
```powershell
python test_saaya_edge_cases.py
```

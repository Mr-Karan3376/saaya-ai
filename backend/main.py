"""Production-hardened FastAPI backend for SAAYA (Privacy-First Emotional, Educational & Safety Support)."""
import re
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from backend.database import (
    EmotionalCheckin,
    EncryptedJournal,
    SessionLocal,
    SilentHelpRequest,
    StudyProgress,
    UserAccount,
    init_db,
)
from core.nlp_engine import SaayaNLPEngine, parse_finite_int
from core.resources_catalog import COPING_ACTIVITIES, OFFICIAL_HELPLINES, STUDY_MICRO_LESSONS
from core.security import create_jwt, decode_jwt, decrypt_text, encrypt_text, hash_password, verify_password

ROOT_DIR = Path(__file__).resolve().parent.parent
LOGIN_MAX_FAILS = 5
LOGIN_WINDOW_SEC = 60
_login_fails: dict[str, deque[float]] = defaultdict(deque)

init_db()
nlp_engine = SaayaNLPEngine()

app = FastAPI(title="SAAYA — Privacy-First Emotional, Educational & Safety Ecosystem")
app.mount("/static", StaticFiles(directory=str(ROOT_DIR / "frontend" / "static")), name="static")
templates = Jinja2Templates(directory=str(ROOT_DIR / "frontend" / "templates"))


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def _check_login_rate_limit(client_ip: str) -> None:
    now = time.monotonic()
    bucket = _login_fails[client_ip]
    while bucket and (now - bucket[0]) > LOGIN_WINDOW_SEC:
        bucket.popleft()
    if len(bucket) >= LOGIN_MAX_FAILS:
        raise HTTPException(
            status_code=429,
            detail=f"Too many failed login attempts. Please wait {LOGIN_WINDOW_SEC} seconds.",
        )


def _get_current_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Authentication required. Please log in.")
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_jwt(token)
        return {
            "id": int(payload["sub"]),
            "username": payload["username"],
            "role": payload["role"],
        }
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc))


def _bootstrap_demo_users() -> None:
    """Seeds demo student & counselor accounts (credentials documented in README.md only)."""
    db = SessionLocal()
    try:
        if db.query(UserAccount).filter(UserAccount.username == "asha_demo").first() is None:
            student = UserAccount(
                username="asha_demo",
                display_name="Asha (Student)",
                role="student",
                grade_band="Grades 8-10",
                password_hash=hash_password("Saaya@2026"),
            )
            db.add(student)
            db.commit()
            db.refresh(student)

            # Seed 2 gentle check-ins & 1 Fernet-encrypted journal entry
            db.add_all([
                EmotionalCheckin(
                    user_id=student.id,
                    mood="worried",
                    intensity=3,
                    detected_emotion="anxious_worried",
                    risk_level="NORMAL",
                    encrypted_note=encrypt_text("Felt nervous about missed math lessons this week."),
                ),
                EmotionalCheckin(
                    user_id=student.id,
                    mood="calm",
                    intensity=2,
                    detected_emotion="calm_hopeful",
                    risk_level="NORMAL",
                    encrypted_note=encrypt_text("Box breathing helped me focus and finish one chapter."),
                ),
            ])
            db.add(
                EncryptedJournal(
                    user_id=student.id,
                    mood_tag="hopeful",
                    title_ciphertext=encrypt_text("My Safe Space Note"),
                    body_ciphertext=encrypt_text("Taking things one small 15-minute step at a time makes school feel much easier."),
                )
            )
            db.commit()

        if db.query(UserAccount).filter(UserAccount.username == "counselor_demo").first() is None:
            counselor = UserAccount(
                username="counselor_demo",
                display_name="Ms. Kavitha (School Counselor)",
                role="counselor",
                grade_band="All Grades",
                password_hash=hash_password("Care@2026"),
            )
            db.add(counselor)
            db.commit()
    finally:
        db.close()


_bootstrap_demo_users()


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=40)
    display_name: str = Field(..., min_length=2, max_length=80)
    password: str = Field(..., min_length=6, max_length=64)
    grade_band: str = "Grades 8-10"


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=4, max_length=64)


class CheckinRequest(BaseModel):
    text: str
    mood: str = "worried"
    intensity: Any = 3


class JournalCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    body: str = Field(..., min_length=2, max_length=3000)
    mood_tag: str = "calm"


class SilentHelpCreateRequest(BaseModel):
    urgency: str = "HIGH"
    safe_contact_hint: str = Field(default="School Counselor", max_length=150)
    message: str = Field(..., min_length=3, max_length=1000)


class StudyCompleteRequest(BaseModel):
    lesson_id: str
    quiz_correct: bool = True


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.get("/api/health")
def api_health():
    db = SessionLocal()
    try:
        return {
            "status": "ok",
            "users_count": db.query(UserAccount).count(),
            "encrypted_journals_count": db.query(EncryptedJournal).count(),
            "encryption_at_rest": "Fernet-AES128-HMAC-SHA256",
            "helplines_available": len(OFFICIAL_HELPLINES),
        }
    finally:
        db.close()


@app.get("/api/resources")
def get_public_resources():
    return {
        "coping_activities": COPING_ACTIVITIES,
        "study_lessons": STUDY_MICRO_LESSONS,
        "helplines": OFFICIAL_HELPLINES,
    }


@app.post("/api/auth/register")
def register_user(body: RegisterRequest):
    uname = body.username.strip().lower()
    if not re.match(r"^[a-z0-9_.-]{3,40}$", uname):
        raise HTTPException(status_code=400, detail="Username may only contain letters, numbers, underscores, hyphens, and dots.")
    grade = body.grade_band if body.grade_band in {"Grades 5-7", "Grades 8-10", "Grades 11-12", "All Grades"} else "Grades 8-10"

    db = SessionLocal()
    try:
        if db.query(UserAccount).filter(UserAccount.username == uname).first():
            raise HTTPException(status_code=409, detail="Username is already taken. Please choose another.")
        user = UserAccount(
            username=uname,
            display_name=body.display_name.strip()[:80],
            role="student",  # Self-registration is always restricted to student role
            grade_band=grade,
            password_hash=hash_password(body.password),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        token = create_jwt(user.id, user.username, user.role)
        return {"token": token, "user": user.to_public_dict()}
    finally:
        db.close()


@app.post("/api/auth/login")
def login_user(body: LoginRequest, request: Request):
    client_ip = request.client.host if request.client else "local"
    _check_login_rate_limit(client_ip)

    uname = body.username.strip().lower()
    db = SessionLocal()
    try:
        user = db.query(UserAccount).filter(UserAccount.username == uname).first()
        if not user or not verify_password(body.password, user.password_hash):
            _login_fails[client_ip].append(time.monotonic())
            raise HTTPException(status_code=401, detail="Invalid username or password.")
        _login_fails.pop(client_ip, None)
        token = create_jwt(user.id, user.username, user.role)
        return {"token": token, "user": user.to_public_dict()}
    finally:
        db.close()


@app.get("/api/auth/me")
def auth_me(current: dict = Depends(_get_current_user)):
    db = SessionLocal()
    try:
        user = db.get(UserAccount, current["id"])
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
        return {"user": user.to_public_dict()}
    finally:
        db.close()


@app.post("/api/checkin")
def submit_checkin(body: CheckinRequest, current: dict = Depends(_get_current_user)):
    db = SessionLocal()
    try:
        user = db.get(UserAccount, current["id"])
        grade_band = user.grade_band if user else "All Grades"
        try:
            intensity = parse_finite_int(body.intensity, "intensity", 1, 5, 3)
            analysis = nlp_engine.analyze_checkin(body.text, body.mood, intensity, grade_band)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

        row = EmotionalCheckin(
            user_id=current["id"],
            mood=body.mood.strip().lower()[:32],
            intensity=intensity,
            detected_emotion=analysis["emotion"],
            risk_level=analysis["risk_level"],
            encrypted_note=encrypt_text(body.text.strip()),
        )
        db.add(row)

        # Auto-create a discreet high-priority alert if critical crisis keywords were detected
        if analysis["crisis_detected"]:
            db.add(
                SilentHelpRequest(
                    user_id=current["id"],
                    student_alias=user.display_name if user else current["username"],
                    urgency="CRITICAL",
                    safe_contact_hint="Auto-escalated from Emotional Check-In",
                    message_ciphertext=encrypt_text(body.text.strip()),
                )
            )
        db.commit()
        db.refresh(row)
        return {"checkin": row.to_summary_dict(), "analysis": analysis}
    finally:
        db.close()


@app.get("/api/checkins")
def list_my_checkins(current: dict = Depends(_get_current_user)):
    db = SessionLocal()
    try:
        rows = (
            db.query(EmotionalCheckin)
            .filter(EmotionalCheckin.user_id == current["id"])
            .order_by(EmotionalCheckin.id.asc())
            .limit(30)
            .all()
        )
        return {"count": len(rows), "checkins": [r.to_summary_dict() for r in rows]}
    finally:
        db.close()


@app.get("/api/journals")
def list_my_journals(current: dict = Depends(_get_current_user)):
    db = SessionLocal()
    try:
        rows = (
            db.query(EncryptedJournal)
            .filter(EncryptedJournal.user_id == current["id"])
            .order_by(EncryptedJournal.id.desc())
            .limit(40)
            .all()
        )
        decrypted = []
        for r in rows:
            decrypted.append({
                "id": r.id,
                "mood_tag": r.mood_tag,
                "title": decrypt_text(r.title_ciphertext),
                "body": decrypt_text(r.body_ciphertext),
                "encrypted_at_rest": True,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            })
        return {"count": len(decrypted), "journals": decrypted}
    finally:
        db.close()


@app.post("/api/journals")
def create_journal(body: JournalCreateRequest, current: dict = Depends(_get_current_user)):
    clean_title = body.title.strip()
    clean_body = body.body.strip()
    if len(clean_title) < 1 or len(clean_body) < 2:
        raise HTTPException(status_code=400, detail="Journal title and entry cannot be empty.")

    db = SessionLocal()
    try:
        entry = EncryptedJournal(
            user_id=current["id"],
            mood_tag=body.mood_tag.strip().lower()[:32] or "calm",
            title_ciphertext=encrypt_text(clean_title),
            body_ciphertext=encrypt_text(clean_body),
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return {
            "status": "encrypted_and_saved",
            "journal": {
                "id": entry.id,
                "mood_tag": entry.mood_tag,
                "title": clean_title,
                "body": clean_body,
                "encrypted_at_rest": True,
                "created_at": entry.created_at.isoformat() if entry.created_at else None,
            },
        }
    finally:
        db.close()


@app.delete("/api/journals/{journal_id}")
def delete_journal(journal_id: int, current: dict = Depends(_get_current_user)):
    db = SessionLocal()
    try:
        entry = db.get(EncryptedJournal, journal_id)
        if not entry:
            raise HTTPException(status_code=404, detail="Journal entry not found.")
        if entry.user_id != current["id"]:
            raise HTTPException(status_code=403, detail="Access denied: you can only delete your own private journal.")
        db.delete(entry)
        db.commit()
        return {"status": "deleted", "id": journal_id}
    finally:
        db.close()


@app.post("/api/study/complete")
def mark_lesson_complete(body: StudyCompleteRequest, current: dict = Depends(_get_current_user)):
    valid_ids = {l["id"] for l in STUDY_MICRO_LESSONS}
    if body.lesson_id not in valid_ids:
        raise HTTPException(status_code=400, detail="Unknown study lesson ID.")

    db = SessionLocal()
    try:
        existing = (
            db.query(StudyProgress)
            .filter(StudyProgress.user_id == current["id"], StudyProgress.lesson_id == body.lesson_id)
            .first()
        )
        if not existing:
            db.add(StudyProgress(user_id=current["id"], lesson_id=body.lesson_id, quiz_correct=body.quiz_correct))
        else:
            existing.quiz_correct = body.quiz_correct
        db.commit()
        done_ids = [
            r.lesson_id for r in db.query(StudyProgress).filter(StudyProgress.user_id == current["id"]).all()
        ]
        return {"completed_lessons": done_ids, "total_lessons": len(STUDY_MICRO_LESSONS)}
    finally:
        db.close()


@app.get("/api/study/progress")
def get_study_progress(current: dict = Depends(_get_current_user)):
    db = SessionLocal()
    try:
        done_ids = [
            r.lesson_id for r in db.query(StudyProgress).filter(StudyProgress.user_id == current["id"]).all()
        ]
        return {"completed_lessons": done_ids, "total_lessons": len(STUDY_MICRO_LESSONS)}
    finally:
        db.close()


@app.post("/api/help/silent")
def create_silent_help(body: SilentHelpCreateRequest, current: dict = Depends(_get_current_user)):
    urg = body.urgency.strip().upper()
    if urg not in {"NORMAL", "HIGH", "CRITICAL"}:
        urg = "HIGH"

    db = SessionLocal()
    try:
        user = db.get(UserAccount, current["id"])
        req_row = SilentHelpRequest(
            user_id=current["id"],
            student_alias=user.display_name if user else current["username"],
            urgency=urg,
            safe_contact_hint=body.safe_contact_hint.strip()[:150] or "School Counselor",
            message_ciphertext=encrypt_text(body.message.strip()),
        )
        db.add(req_row)
        db.commit()
        db.refresh(req_row)
        return {
            "status": "silent_help_logged",
            "request_id": req_row.id,
            "urgency": req_row.urgency,
            "helplines": OFFICIAL_HELPLINES,
        }
    finally:
        db.close()


@app.get("/api/counselor/alerts")
def counselor_list_alerts(current: dict = Depends(_get_current_user)):
    if current["role"] != "counselor":
        raise HTTPException(status_code=403, detail="Counselor role required to view student help queue.")

    db = SessionLocal()
    try:
        rows = db.query(SilentHelpRequest).order_by(SilentHelpRequest.id.desc()).limit(40).all()
        items = []
        for r in rows:
            items.append({
                "id": r.id,
                "student_alias": r.student_alias,
                "urgency": r.urgency,
                "safe_contact_hint": r.safe_contact_hint,
                "message": decrypt_text(r.message_ciphertext),
                "resolved": r.resolved,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            })
        return {"count": len(items), "alerts": items}
    finally:
        db.close()


@app.post("/api/counselor/alerts/{alert_id}/resolve")
def counselor_resolve_alert(alert_id: int, current: dict = Depends(_get_current_user)):
    if current["role"] != "counselor":
        raise HTTPException(status_code=403, detail="Counselor role required.")

    db = SessionLocal()
    try:
        row = db.get(SilentHelpRequest, alert_id)
        if not row:
            raise HTTPException(status_code=404, detail="Help request not found.")
        row.resolved = True
        db.commit()
        return {"status": "resolved", "id": alert_id}
    finally:
        db.close()

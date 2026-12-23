"""SQLAlchemy SQLite database for SAAYA (Zero plaintext journal entries stored on disk)."""
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

ROOT_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = ROOT_DIR / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = ARTIFACTS_DIR / "saaya.db"
engine = create_engine(f"sqlite:///{DB_PATH.as_posix()}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class UserAccount(Base):
    __tablename__ = "user_accounts"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    display_name = Column(String(100), nullable=False)
    role = Column(String(24), nullable=False, default="student")  # student | counselor
    grade_band = Column(String(32), nullable=False, default="Grades 8-10")
    password_hash = Column(String(160), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_public_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "display_name": self.display_name,
            "role": self.role,
            "grade_band": self.grade_band,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class EmotionalCheckin(Base):
    """Stores mood telemetry & risk level (text is encrypted at rest)."""

    __tablename__ = "emotional_checkins"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    mood = Column(String(32), nullable=False)
    intensity = Column(Integer, nullable=False, default=3)
    detected_emotion = Column(String(40), nullable=False)
    risk_level = Column(String(20), nullable=False, default="NORMAL")
    encrypted_note = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_summary_dict(self) -> dict:
        return {
            "id": self.id,
            "mood": self.mood,
            "intensity": self.intensity,
            "detected_emotion": self.detected_emotion,
            "risk_level": self.risk_level,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class EncryptedJournal(Base):
    """Stores strictly Fernet-encrypted private child journal entries (zero plaintext in SQLite)."""

    __tablename__ = "encrypted_journals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    mood_tag = Column(String(32), nullable=False, default="calm")
    title_ciphertext = Column(Text, nullable=False)
    body_ciphertext = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class SilentHelpRequest(Base):
    """Discreet SOS & silent help queue viewable only by authorized counselors (body encrypted at rest)."""

    __tablename__ = "silent_help_requests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    student_alias = Column(String(100), nullable=False)
    urgency = Column(String(24), nullable=False, default="HIGH")
    safe_contact_hint = Column(String(160), nullable=False, default="School Counselor")
    message_ciphertext = Column(Text, nullable=False)
    resolved = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class StudyProgress(Base):
    __tablename__ = "study_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    lesson_id = Column(String(64), nullable=False)
    quiz_correct = Column(Boolean, nullable=False, default=True)
    completed_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)

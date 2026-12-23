"""Privacy-first cryptography: PBKDF2 password hashing, HMAC-SHA256 JWTs, and Fernet journal encryption."""
import base64
import hashlib
import hmac
import json
import os
import time
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

ROOT_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = ROOT_DIR / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
KEY_FILE = ARTIFACTS_DIR / ".vault_secret.key"

PBKDF2_ITERATIONS = 150_000
JWT_EXPIRY_SEC = 60 * 60 * 8  # 8 hours


def _load_or_create_master_key() -> bytes:
    """Loads Fernet key from SAAYA_VAULT_KEY env var or persists a local 32-byte key in artifacts/."""
    env_key = os.getenv("SAAYA_VAULT_KEY", "").strip()
    if env_key:
        return env_key.encode("utf-8")
    if KEY_FILE.exists():
        return KEY_FILE.read_bytes().strip()
    key = Fernet.generate_key()
    KEY_FILE.write_bytes(key)
    return key


_MASTER_KEY = _load_or_create_master_key()
_FERNET = Fernet(_MASTER_KEY)
_JWT_SECRET = hashlib.sha256(_MASTER_KEY + b":saaya-jwt-v1").digest()


def hash_password(password: str, salt_hex: str | None = None) -> str:
    if not password or len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")
    salt = bytes.fromhex(salt_hex) if salt_hex else os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"{salt.hex()}:{dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not password or ":" not in stored_hash:
        return False
    salt_hex, expected_hex = stored_hash.split(":", 1)
    try:
        candidate = hash_password(password, salt_hex).split(":", 1)[1]
    except ValueError:
        return False
    return hmac.compare_digest(candidate, expected_hex)


def encrypt_text(plaintext: str) -> str:
    """Encrypts sensitive child journal/help text using Fernet (AES-128-CBC + HMAC-SHA256)."""
    token = _FERNET.encrypt(plaintext.encode("utf-8"))
    return token.decode("ascii")


def decrypt_text(ciphertext: str) -> str:
    """Decrypts Fernet ciphertext back into plaintext."""
    try:
        return _FERNET.decrypt(ciphertext.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError) as exc:
        raise ValueError("Unable to decrypt stored record (key mismatch or tampered ciphertext).") from exc


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def create_jwt(user_id: int, username: str, role: str) -> str:
    """Creates a standard HS256 JWT without third-party JWT library version issues."""
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "iat": now,
        "exp": now + JWT_EXPIRY_SEC,
    }
    h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig = hmac.new(_JWT_SECRET, signing_input, hashlib.sha256).digest()
    return f"{h_b64}.{p_b64}.{_b64url_encode(sig)}"


def decode_jwt(token: str) -> dict[str, Any]:
    """Verifies HS256 JWT signature and expiry. Raises ValueError on invalid/expired token."""
    try:
        parts = token.strip().split(".")
        if len(parts) != 3:
            raise ValueError("Malformed JWT token.")
        h_b64, p_b64, s_b64 = parts
        signing_input = f"{h_b64}.{p_b64}".encode("ascii")
        expected_sig = hmac.new(_JWT_SECRET, signing_input, hashlib.sha256).digest()
        provided_sig = _b64url_decode(s_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            raise ValueError("Invalid JWT signature.")
        payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError("Session token has expired. Please log in again.")
        return payload
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Invalid authentication token.") from exc

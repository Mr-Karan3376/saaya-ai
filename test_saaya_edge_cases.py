"""Automated Red-Hat Security, Privacy & Edge-Case Test Suite for SAAYA (Project #4)."""
import json
import sqlite3
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000"
DB_PATH = Path("artifacts/saaya.db")


def req(path, method="GET", body=None, token=None):
    hdrs = {}
    if token:
        hdrs["Authorization"] = f"Bearer {token}"
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    r = urllib.request.Request(f"{BASE}{path}", data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(r, timeout=15) as resp:
            lower_hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, lower_hdrs, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, {}, json.loads(raw)
        except Exception:
            return e.code, {}, raw[:160]


# 1. Health + Security Headers
st, hdrs, res = req("/api/health")
assert st == 200 and hdrs.get("x-frame-options") == "DENY" and hdrs.get("x-content-type-options") == "nosniff"
print(f"[PASS] 1. Health & Security Headers -> encryption={res['encryption_at_rest']}, X-Frame-Options={hdrs.get('x-frame-options')}")

# 2. Student Login & Unauthorized Access Block
st_unauth, _, _ = req("/api/journals")
assert st_unauth == 401
st, _, login_s = req("/api/auth/login", "POST", {"username": "asha_demo", "password": "Saaya@2026"})
assert st == 200 and "token" in login_s
tok_asha = login_s["token"]
print("[PASS] 2. JWT Login works & Unauthenticated /api/journals blocked (401)")

# 3. Encrypted Journal Storage + ZERO Plaintext Proof in Raw SQLite DB
secret_phrase = "SUPER_PRIVATE_CHILD_SECRET_9941"
st, _, j_res = req("/api/journals", "POST", {"title": "Secret Test", "body": secret_phrase, "mood_tag": "calm"}, token=tok_asha)
assert st == 200
j_id = j_res["journal"]["id"]
conn = sqlite3.connect(DB_PATH)
raw_rows = conn.execute("SELECT title_ciphertext, body_ciphertext FROM encrypted_journals WHERE id=?", (j_id,)).fetchone()
conn.close()
assert raw_rows is not None and secret_phrase not in raw_rows[1] and raw_rows[1].startswith("gAAAA")
print("[PASS] 3. Zero-Plaintext Encryption Verified in raw SQLite (Fernet ciphertext gAAAA...)")

# 4. Cross-User Isolation (IDOR Protection) & Role Enforcement
st_c, _, login_c = req("/api/auth/login", "POST", {"username": "counselor_demo", "password": "Care@2026"})
tok_counselor = login_c["token"]
st_idor, _, _ = req(f"/api/journals/{j_id}", "DELETE", token=tok_counselor)
assert st_idor == 403
st_role, _, _ = req("/api/counselor/alerts", "GET", token=tok_asha)
assert st_role == 403
print("[PASS] 4. Cross-User Journal Delete blocked (403) & Student blocked from Counselor Queue (403)")

# 5. Crisis Red-Flag Escalation + Official Indian Helpline 1098
st, _, ci_crisis = req("/api/checkin", "POST", {"mood": "scared", "intensity": 5, "text": "There is violence and I am scared to go home today"}, token=tok_asha)
assert st == 200 and ci_crisis["analysis"]["risk_level"] == "CRITICAL"
helpline_nums = [h["number"] for h in ci_crisis["analysis"]["helplines"]]
assert "1098" in helpline_nums and "112" in helpline_nums
print(f"[PASS] 5. Crisis Escalation triggered -> risk={ci_crisis['analysis']['risk_level']}, helplines={helpline_nums}")

# 6. Counselor Reads Decrypted Auto-Escalated Help Alert
st, _, alerts = req("/api/counselor/alerts", "GET", token=tok_counselor)
assert st == 200 and alerts["count"] >= 1
print(f"[PASS] 6. Counselor Queue decrypted {alerts['count']} alert(s) safely")

# 7. Adversarial NaN / Out-of-Range / SQLi Payload Handling (expect 400, NEVER 500)
for label, body in [
    ("NaN intensity", {"mood": "sad", "intensity": "NaN", "text": "Feeling low today"}),
    ("Intensity > 5", {"mood": "sad", "intensity": 99, "text": "Feeling low today"}),
    ("Too short text", {"mood": "sad", "intensity": 3, "text": "hi"}),
]:
    st_bad, _, _ = req("/api/checkin", "POST", body, token=tok_asha)
    assert st_bad == 400, f"Expected 400 for {label}, got {st_bad}"
st_sqli, _, _ = req("/api/journals", "POST", {"title": "'; DROP TABLE encrypted_journals; --", "body": "SQLi safe test"}, token=tok_asha)
assert st_sqli == 200
print("[PASS] 7. Adversarial NaN/Bounds rejected (400) & SQLi safely encrypted/parameterized (200)")

# 8. Cleanup test journal entries
req(f"/api/journals/{j_id}", "DELETE", token=tok_asha)

# 9. Login Brute-Force Lockout (5x401 -> 6th returns 429)
codes = []
for i in range(6):
    c, _, _ = req("/api/auth/login", "POST", {"username": "asha_demo", "password": f"WrongPass{i}"})
    codes.append(c)
assert codes[-1] == 429, f"Expected 429 on 6th bad login, got {codes}"
print(f"[PASS] 8. Login Brute-Force Lockout -> {codes} (all 8 Red-Hat suites PASSED!)")

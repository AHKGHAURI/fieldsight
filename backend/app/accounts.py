"""Accounts, login sessions and each user's saved fields, in one SQLite file (config.DB_PATH).

So a farmer's login and fields work on any phone, not only in the browser where they signed up.
- Passwords and recovery codes are stored only as salted scrypt hashes.
- A login gives a random session token; only its SHA-256 is stored, so a copied database file
  cannot be used to log in.
- Error codes match the frontend's (name, identifier, password, exists, credentials, recovery).
"""
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager

from . import config

SESSION_DAYS = 90
MAX_FIELDS_PER_USER = 200
MAX_FIELD_BYTES = 50_000
CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I/L: easy to copy from paper

_init_lock = threading.Lock()
_initialised_for: str | None = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    identifier TEXT NOT NULL UNIQUE,
    pw_salt TEXT NOT NULL, pw_hash TEXT NOT NULL,
    rec_salt TEXT NOT NULL, rec_hash TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS fields (
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    field_id TEXT NOT NULL,
    data TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, field_id)
);
"""


class AccountError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@contextmanager
def _db():
    """One connection per call (endpoints run in threads); the schema is created on first use."""
    global _initialised_for
    path = config.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=10)
    try:
        con.execute("PRAGMA foreign_keys = ON")
        if _initialised_for != str(path):
            with _init_lock:
                con.executescript(SCHEMA)
                _initialised_for = str(path)
        with con:  # commit on success, roll back on error
            yield con
    finally:
        con.close()


# ---- helpers -------------------------------------------------------------------------------------

def normalize_identifier(raw: str | None) -> str | None:
    """Email (lower-cased) or Pakistani / international phone (canonical 03xx...). Same rules as the app."""
    s = (raw or "").strip().lower()
    if not s:
        return None
    if "@" in s:
        return s if re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", s) else None
    digits = re.sub(r"[\s\-()]", "", s)
    if not re.fullmatch(r"\+?\d{10,13}", digits):
        return None
    if digits.startswith("+92"):
        digits = "0" + digits[3:]
    elif digits.startswith("92") and len(digits) == 12:
        digits = "0" + digits[2:]
    return digits


def _hash(secret: str, salt: str) -> str:
    return hashlib.scrypt(secret.encode(), salt=salt.encode(), n=2**14, r=8, p=1, dklen=32).hex()


def _check(secret: str, salt: str, expected: str) -> bool:
    return hmac.compare_digest(_hash(secret, salt), expected)


def _new_code() -> str:
    chars = "".join(secrets.choice(CODE_ALPHABET) for _ in range(8))
    return f"{chars[:4]}-{chars[4:]}"


def _clean_code(code: str | None) -> str:
    return re.sub(r"[^A-Z0-9]", "", (code or "").upper())


def _public(row) -> dict:
    return {"id": row["id"], "name": row["name"], "identifier": row["identifier"], "guest": False}


def _new_session(con, user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    con.execute("INSERT INTO sessions VALUES (?, ?, ?)",
                (hashlib.sha256(token.encode()).hexdigest(), user_id, time.time() + SESSION_DAYS * 86400))
    return token


def _user_by_identifier(con, identifier: str):
    con.row_factory = sqlite3.Row
    return con.execute("SELECT * FROM users WHERE identifier = ?", (identifier,)).fetchone()


# ---- accounts ------------------------------------------------------------------------------------

def sign_up(name: str, identifier: str, password: str) -> dict:
    """New account. Returns {user, token, recovery_code}; the code is shown to the farmer once."""
    clean_name = (name or "").strip()[:40]
    if not clean_name:
        raise AccountError("name")
    ident = normalize_identifier(identifier)
    if not ident:
        raise AccountError("identifier")
    if len(password or "") < 6:
        raise AccountError("password")
    code = _new_code()
    pw_salt, rec_salt = secrets.token_hex(16), secrets.token_hex(16)
    user_id = uuid.uuid4().hex
    with _db() as con:
        try:
            con.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (user_id, clean_name, ident, pw_salt, _hash(password, pw_salt),
                         rec_salt, _hash(_clean_code(code), rec_salt), time.time()))
        except sqlite3.IntegrityError as exc:
            raise AccountError("exists") from exc
        token = _new_session(con, user_id)
    return {"user": {"id": user_id, "name": clean_name, "identifier": ident, "guest": False},
            "token": token, "recovery_code": code}


def log_in(identifier: str, password: str) -> dict:
    """Returns {user, token}. The same error for "no such account" and "wrong password"."""
    ident = normalize_identifier(identifier)
    with _db() as con:
        row = _user_by_identifier(con, ident) if ident else None
        if row is None:
            _hash(password or "", "timing-equaliser")  # same work either way: timing does not reveal accounts
            raise AccountError("credentials")
        if not _check(password or "", row["pw_salt"], row["pw_hash"]):
            raise AccountError("credentials")
        return {"user": _public(row), "token": _new_session(con, row["id"])}


def reset_password(identifier: str, code: str, password: str) -> dict:
    """Recovery code + new password. Returns {user, token, recovery_code} with a fresh code."""
    if len(password or "") < 6:
        raise AccountError("password")
    ident = normalize_identifier(identifier)
    with _db() as con:
        row = _user_by_identifier(con, ident) if ident else None
        if row is None or not _check(_clean_code(code), row["rec_salt"], row["rec_hash"]):
            raise AccountError("recovery")
        new_code = _new_code()
        pw_salt, rec_salt = secrets.token_hex(16), secrets.token_hex(16)
        con.execute("UPDATE users SET pw_salt=?, pw_hash=?, rec_salt=?, rec_hash=? WHERE id=?",
                    (pw_salt, _hash(password, pw_salt), rec_salt, _hash(_clean_code(new_code), rec_salt), row["id"]))
        con.execute("DELETE FROM sessions WHERE user_id = ?", (row["id"],))  # log out everywhere else
        return {"user": _public(row), "token": _new_session(con, row["id"]), "recovery_code": new_code}


def user_for_token(token: str | None) -> dict | None:
    if not token:
        return None
    with _db() as con:
        con.row_factory = sqlite3.Row
        row = con.execute(
            "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ? AND s.expires_at > ?",
            (hashlib.sha256(token.encode()).hexdigest(), time.time())).fetchone()
        return _public(row) if row else None


def log_out(token: str) -> None:
    with _db() as con:
        con.execute("DELETE FROM sessions WHERE token_hash = ?", (hashlib.sha256(token.encode()).hexdigest(),))


# ---- fields --------------------------------------------------------------------------------------

def list_fields(user_id: str) -> list[dict]:
    with _db() as con:
        rows = con.execute("SELECT data FROM fields WHERE user_id = ? ORDER BY updated_at DESC", (user_id,)).fetchall()
    return [json.loads(r[0]) for r in rows]


def save_field(user_id: str, field: dict) -> dict:
    """Insert or replace one field (the app's own field object, stored as-is)."""
    field_id = str(field.get("id") or "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", field_id):
        raise AccountError("field")
    data = json.dumps(field, ensure_ascii=False)
    if len(data.encode()) > MAX_FIELD_BYTES:
        raise AccountError("field")
    updated_at = str(field.get("updatedAt") or "")
    with _db() as con:
        exists = con.execute("SELECT 1 FROM fields WHERE user_id = ? AND field_id = ?", (user_id, field_id)).fetchone()
        if not exists:
            (count,) = con.execute("SELECT COUNT(*) FROM fields WHERE user_id = ?", (user_id,)).fetchone()
            if count >= MAX_FIELDS_PER_USER:
                raise AccountError("too_many_fields")
        con.execute("INSERT OR REPLACE INTO fields VALUES (?, ?, ?, ?)", (user_id, field_id, data, updated_at))
    return field


def delete_field(user_id: str, field_id: str) -> None:
    with _db() as con:
        con.execute("DELETE FROM fields WHERE user_id = ? AND field_id = ?", (user_id, field_id))

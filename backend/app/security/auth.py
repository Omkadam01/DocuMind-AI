"""Password hashing, signed bearer tokens, and ownership enforcement."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, Request, status

from app.core.database import Database, utc_now_iso

PBKDF2_ITERATIONS = 120_000


@dataclass(frozen=True)
class AuthenticatedUser:
    id: str
    display_name: str
    email: Optional[str]
    role: str
    is_guest: bool


def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), PBKDF2_ITERATIONS
    ).hex()
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_hex}${derived}"


def verify_password(password: str, stored_hash: Optional[str]) -> bool:
    if not stored_hash or not stored_hash.startswith("pbkdf2_sha256$"):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 4:
        return False
    try:
        iterations = int(parts[1])
        salt_hex = parts[2]
        expected = parts[3]
    except ValueError:
        return False
    derived = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), iterations
    ).hex()
    return hmac.compare_digest(derived, expected)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class AuthService:
    def __init__(self, db: Database, token_ttl_hours: int = 168):
        self.db = db
        self.token_ttl_hours = token_ttl_hours

    def _issue_token(self, user_id: str) -> tuple[str, str]:
        raw_token = f"dm_{secrets.token_urlsafe(32)}"
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=self.token_ttl_hours)).isoformat()
        with self.db.connect() as conn:
            conn.execute(
                "INSERT INTO auth_tokens (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                (hash_token(raw_token), user_id, utc_now_iso(), expires_at),
            )
        return raw_token, expires_at

    def register_user(self, email: str, password: str, display_name: str) -> dict:
        clean_email = email.strip().lower()
        if not clean_email or "@" not in clean_email or len(clean_email) > 254:
            raise HTTPException(status_code=400, detail="Please enter a valid email address.")
        if len(password) < 8:
            raise HTTPException(status_code=400, detail="Password must be at least 8 characters long.")
        clean_name = display_name.strip()[:80] or clean_email.split("@")[0]

        user_id = str(uuid.uuid4())
        now = utc_now_iso()
        with self.db.connect() as conn:
            existing = conn.execute("SELECT id FROM users WHERE email = ?", (clean_email,)).fetchone()
            if existing:
                raise HTTPException(status_code=409, detail="An account with this email already exists.")
            conn.execute(
                """
                INSERT INTO users (id, email, display_name, password_hash, role, is_guest, created_at, last_seen_at)
                VALUES (?, ?, ?, ?, 'user', 0, ?, ?)
                """,
                (user_id, clean_email, clean_name, hash_password(password), now, now),
            )
        token, expires_at = self._issue_token(user_id)
        return {
            "token": token,
            "expires_at": expires_at,
            "user": {
                "id": user_id,
                "email": clean_email,
                "display_name": clean_name,
                "role": "user",
                "is_guest": False,
            },
        }

    def login_user(self, email: str, password: str) -> dict:
        clean_email = email.strip().lower()
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (clean_email,)).fetchone()
            if not row or not verify_password(password, row["password_hash"]):
                raise HTTPException(status_code=401, detail="Invalid email or password.")
            conn.execute("UPDATE users SET last_seen_at = ? WHERE id = ?", (utc_now_iso(), row["id"]))
        token, expires_at = self._issue_token(row["id"])
        return {
            "token": token,
            "expires_at": expires_at,
            "user": {
                "id": row["id"],
                "email": row["email"],
                "display_name": row["display_name"],
                "role": row["role"],
                "is_guest": bool(row["is_guest"]),
            },
        }

    def create_guest_user(self, display_name: str = "Guest Researcher", role: str = "guest") -> dict:
        user_id = str(uuid.uuid4())
        now = utc_now_iso()
        clean_role = role if role in ("guest", "demo") else "guest"
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO users (id, email, display_name, password_hash, role, is_guest, created_at, last_seen_at)
                VALUES (?, NULL, ?, NULL, ?, 1, ?, ?)
                """,
                (user_id, display_name.strip()[:80] or "Guest Researcher", clean_role, now, now),
            )
        token, expires_at = self._issue_token(user_id)
        return {
            "token": token,
            "expires_at": expires_at,
            "user": {
                "id": user_id,
                "email": None,
                "display_name": display_name.strip()[:80] or "Guest Researcher",
                "role": clean_role,
                "is_guest": True,
            },
        }

    def revoke_token(self, raw_token: str) -> None:
        with self.db.connect() as conn:
            conn.execute("DELETE FROM auth_tokens WHERE token_hash = ?", (hash_token(raw_token),))

    def resolve_token(self, raw_token: Optional[str]) -> Optional[AuthenticatedUser]:
        if not raw_token:
            return None
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT u.id, u.display_name, u.email, u.role, u.is_guest, t.expires_at
                FROM auth_tokens t
                JOIN users u ON u.id = t.user_id
                WHERE t.token_hash = ?
                """,
                (hash_token(raw_token),),
            ).fetchone()
            if not row:
                return None
            try:
                expires = datetime.fromisoformat(row["expires_at"])
                if expires.tzinfo is None:
                    expires = expires.replace(tzinfo=timezone.utc)
                if expires < datetime.now(timezone.utc):
                    conn.execute("DELETE FROM auth_tokens WHERE token_hash = ?", (hash_token(raw_token),))
                    return None
            except ValueError:
                return None
            return AuthenticatedUser(
                id=row["id"],
                display_name=row["display_name"],
                email=row["email"],
                role=row["role"],
                is_guest=bool(row["is_guest"]),
            )


def extract_bearer_token(request: Request) -> Optional[str]:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        return token or None
    return None


def require_user(request: Request) -> AuthenticatedUser:
    auth_service: AuthService = request.app.state.auth_service
    token = extract_bearer_token(request)
    user = auth_service.resolve_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Sign in or start a guest workspace.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

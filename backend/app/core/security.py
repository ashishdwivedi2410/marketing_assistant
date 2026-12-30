"""Passwords, login tokens (JWT), and encryption for saved platform tokens."""

import base64
import hashlib
import json
import time
from typing import Any

import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import Settings


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def create_access_token(settings: Settings, subject: str, extra: dict[str, Any] | None = None) -> str:
    now = int(time.time())
    payload = {"sub": subject, "iat": now, "exp": now + settings.jwt_expire_minutes * 60}
    payload.update(extra or {})
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(settings: Settings, token: str) -> dict[str, Any]:
    """Returns the token payload. Raises jwt.PyJWTError if invalid or expired."""
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


class TokenCipher:
    """Encrypts platform OAuth tokens before they are saved.

    In production TOKEN_ENCRYPTION_KEY must be set (generate one with
    `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`).
    In development a key is derived from JWT_SECRET so things work out of the box.
    """

    def __init__(self, settings: Settings):
        key = settings.token_encryption_key
        if not key:
            if settings.is_production:
                raise RuntimeError("TOKEN_ENCRYPTION_KEY must be set in production")
            key = base64.urlsafe_b64encode(hashlib.sha256(settings.jwt_secret.encode()).digest()).decode()
        self._fernet = Fernet(key.encode())

    def encrypt(self, data: dict[str, Any]) -> str:
        return self._fernet.encrypt(json.dumps(data).encode()).decode()

    def decrypt(self, token: str) -> dict[str, Any]:
        try:
            return json.loads(self._fernet.decrypt(token.encode()))
        except InvalidToken as exc:
            raise ValueError("Could not decrypt token; was TOKEN_ENCRYPTION_KEY changed?") from exc

import uuid
from datetime import datetime, timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings
from app.core.time import utcnow

ALGORITHM = "HS256"
_password_hash = PasswordHash.recommended()
# Verified against when the email is unknown, so both cases take equally long.
_DUMMY_HASH = _password_hash.hash("not-a-real-password")


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed: str | None) -> bool:
    matches = _password_hash.verify(password, hashed or _DUMMY_HASH)
    return matches and hashed is not None


def create_access_token(user_id: int) -> tuple[str, datetime]:
    settings = get_settings()
    now = utcnow()
    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": str(user_id), "jti": uuid.uuid4().hex, "iat": now, "exp": expires_at}
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM), expires_at


def decode_access_token(token: str) -> dict:
    """Return the token's claims, or raise jwt.InvalidTokenError."""
    return jwt.decode(
        token,
        get_settings().secret_key,
        algorithms=[ALGORITHM],
        options={"require": ["sub", "jti", "exp"]},
    )

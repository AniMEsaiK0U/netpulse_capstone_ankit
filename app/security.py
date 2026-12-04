from datetime import datetime, timedelta, timezone
import secrets

import jwt
from pwdlib import PasswordHash

from app.config import (
    JWT_ACCESS_TOKEN_MINUTES,
    JWT_ALGORITHM,
    JWT_SECRET_KEY,
)


_password_hash = PasswordHash.recommended()
_dummy_password_hash = _password_hash.hash(secrets.token_urlsafe(32))


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return _password_hash.verify(password, hashed_password)
    except Exception:
        _password_hash.verify(password, _dummy_password_hash)
        return False


def verify_password_or_dummy(
    password: str, hashed_password: str | None
) -> bool:
    if hashed_password is None:
        verify_password(password, _dummy_password_hash)
        return False
    return verify_password(password, hashed_password)


def create_access_token(username: str) -> str:
    issued_at = datetime.now(timezone.utc)
    expires_at = issued_at + timedelta(minutes=JWT_ACCESS_TOKEN_MINUTES)
    return jwt.encode(
        {"sub": username, "iat": issued_at, "exp": expires_at},
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> str | None:
    try:
        claims = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "iat", "exp"]},
        )
    except (jwt.InvalidTokenError, TypeError, ValueError):
        return None

    subject = claims.get("sub")
    return subject if isinstance(subject, str) and subject else None
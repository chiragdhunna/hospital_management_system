from datetime import datetime

import jwt
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.core.time import utcnow
from app.crud import base as crud
from app.models import RevokedToken, User
from app.schemas.user import UserCreate


def register(db: Session, data: UserCreate) -> User:
    if crud.find(db, User, User.email == data.email):
        raise ConflictError("A user with this email already exists")
    user = User(
        email=data.email,
        full_name=data.full_name,
        role=data.role,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    db.commit()
    return user


def login(db: Session, email: str, password: str) -> tuple[str, datetime] | None:
    user = crud.find(db, User, User.email == email.strip().lower())
    if not verify_password(password, user.hashed_password if user else None):
        return None
    if not user.is_active:
        return None
    return create_access_token(user.id)


def authenticate(db: Session, token: str) -> User | None:
    """Return the active user a token belongs to, or None if it is not usable."""
    try:
        claims = decode_access_token(token)
        user_id = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None
    if db.get(RevokedToken, claims["jti"]) is not None:
        return None
    user = crud.get(db, User, user_id)
    return user if user and user.is_active else None


def logout(db: Session, token: str) -> None:
    claims = decode_access_token(token)
    db.execute(delete(RevokedToken).where(RevokedToken.expires_at < utcnow()))
    expires_at = datetime.fromtimestamp(claims["exp"], tz=utcnow().tzinfo)
    db.add(RevokedToken(jti=claims["jti"], expires_at=expires_at))
    db.commit()

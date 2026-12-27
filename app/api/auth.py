from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import AccessToken, AdminOnly, AnyStaff, CurrentUser, DbSession
from app.schemas.user import Token, UserCreate, UserRead
from app.services import auth

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register", response_model=UserRead, status_code=201, dependencies=[AdminOnly]
)
def register(data: UserCreate, db: DbSession):
    """Create a staff account. Only admins can do this."""
    return auth.register(db, data)


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    """Exchange an email (sent as `username`) and password for an access token."""
    result = auth.login(db, form.username, form.password)
    if result is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token, expires_at = result
    return Token(access_token=token, expires_at=expires_at)


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser):
    return user


@router.post("/logout", status_code=204, dependencies=[AnyStaff])
def logout(token: AccessToken, db: DbSession):
    """Revoke the token used for this request."""
    auth.logout(db, token)

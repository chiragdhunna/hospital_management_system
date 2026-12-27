from typing import Annotated

from fastapi import Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.crud import base as crud
from app.db.session import get_db
from app.models import User
from app.models.enums import Role
from app.services import auth

DbSession = Annotated[Session, Depends(get_db)]
AccessToken = Annotated[str, Depends(OAuth2PasswordBearer(tokenUrl="auth/login"))]


def get_current_user(db: DbSession, token: AccessToken) -> User:
    user = auth.authenticate(db, token)
    if user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def allow(*roles: Role):
    """Dependency that admits only the given roles and yields the user."""

    def check(user: CurrentUser) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Your role cannot do this")
        return user

    return Depends(check)


AdminOnly = allow(Role.ADMIN)
AnyStaff = Depends(get_current_user)
FrontDesk = allow(Role.ADMIN, Role.RECEPTIONIST)
Registration = allow(Role.ADMIN, Role.RECEPTIONIST, Role.NURSE)
Clinical = allow(Role.ADMIN, Role.DOCTOR, Role.NURSE)
Prescriber = allow(Role.ADMIN, Role.DOCTOR)


class Pagination:
    def __init__(
        self,
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
        offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
    ):
        self.limit = limit
        self.offset = offset

    def page(self, db: Session, model, filters: list, *order_by) -> dict:
        items, total = crud.paginate(db, model, filters, order_by, self.limit, self.offset)
        return {"items": items, "total": total, "limit": self.limit, "offset": self.offset}


Paging = Annotated[Pagination, Depends()]



def where(filters: dict) -> list:
    """Build equality filters from {column: value}, skipping values that are None."""
    return [column == value for column, value in filters.items() if value is not None]

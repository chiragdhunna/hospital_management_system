from datetime import datetime

from pydantic import Field

from app.models.enums import Role
from app.schemas.common import Email, InputModel, Name, OutputModel


class UserCreate(InputModel):
    email: Email
    full_name: Name
    password: str = Field(min_length=8, max_length=128)
    role: Role


class UserRead(OutputModel):
    id: int
    email: str
    full_name: str
    role: Role
    is_active: bool
    created_at: datetime


class Token(OutputModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime

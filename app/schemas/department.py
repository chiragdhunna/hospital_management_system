from datetime import datetime

from app.schemas.common import InputModel, LongText, OutputModel, ShortText


class DepartmentCreate(InputModel):
    name: ShortText
    description: LongText | None = None


class DepartmentUpdate(InputModel):
    name: ShortText = None
    description: LongText | None = None


class DepartmentRead(OutputModel):
    id: int
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime

from datetime import datetime
from typing import Annotated

from pydantic import AwareDatetime, Field

from app.models.enums import AppointmentStatus
from app.schemas.common import Id, InputModel, LongText, OutputModel

Reason = Annotated[str, Field(min_length=1, max_length=500)]
Duration = Annotated[int, Field(ge=5, le=480)]


class AppointmentCreate(InputModel):
    patient_id: Id
    doctor_id: Id
    starts_at: AwareDatetime
    duration_minutes: Duration = 30
    reason: Reason
    notes: LongText | None = None


class AppointmentUpdate(InputModel):
    doctor_id: Id = None
    starts_at: AwareDatetime = None
    duration_minutes: Duration = None
    reason: Reason = None
    notes: LongText | None = None
    status: AppointmentStatus = None


class AppointmentRead(OutputModel):
    id: int
    patient_id: int
    doctor_id: int
    starts_at: datetime
    ends_at: datetime
    duration_minutes: int
    reason: str
    notes: str | None
    status: AppointmentStatus
    created_at: datetime
    updated_at: datetime

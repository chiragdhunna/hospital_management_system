from datetime import datetime, time
from typing import Annotated

from pydantic import AfterValidator, Field, model_validator

from app.schemas.common import (
    Amount,
    AmountOut,
    Email,
    Id,
    InputModel,
    Name,
    OutputModel,
    Phone,
    ShortText,
)


class AvailabilitySlot(InputModel):
    weekday: int = Field(ge=0, le=6, description="0 = Monday, 6 = Sunday")
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def _valid_range(self):
        if self.start_time.tzinfo or self.end_time.tzinfo:
            raise ValueError("times must not have an offset; they use the hospital's time zone")
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


def _no_overlaps(slots: list[AvailabilitySlot]) -> list[AvailabilitySlot]:
    ordered = sorted(slots, key=lambda s: (s.weekday, s.start_time))
    for a, b in zip(ordered, ordered[1:], strict=False):
        if a.weekday == b.weekday and b.start_time < a.end_time:
            raise ValueError("availability slots must not overlap")
    return ordered


Availability = Annotated[
    list[AvailabilitySlot], Field(max_length=50), AfterValidator(_no_overlaps)
]
Qualification = Annotated[str, Field(min_length=1, max_length=200)]
LicenseNumber = Annotated[str, Field(min_length=1, max_length=50)]


class DoctorCreate(InputModel):
    full_name: Name
    department_id: Id
    user_id: Id | None = Field(default=None, description="Login account with the doctor role")
    email: Email | None = None
    phone: Phone
    specialization: ShortText
    qualification: Qualification
    license_number: LicenseNumber
    consultation_fee: Amount
    availability: Availability = Field(
        default=[], description="Weekly consultation hours. Empty means no restriction."
    )


class DoctorUpdate(InputModel):
    full_name: Name = None
    department_id: Id = None
    user_id: Id | None = None
    email: Email | None = None
    phone: Phone = None
    specialization: ShortText = None
    qualification: Qualification = None
    license_number: LicenseNumber = None
    consultation_fee: Amount = None
    availability: Availability = None
    is_active: bool = None


class AvailabilityRead(OutputModel):
    weekday: int
    start_time: time
    end_time: time


class DoctorRead(OutputModel):
    id: int
    user_id: int | None
    department_id: int
    full_name: str
    email: str | None
    phone: str
    specialization: str
    qualification: str
    license_number: str
    consultation_fee: AmountOut
    availability: list[AvailabilityRead]
    is_active: bool
    created_at: datetime
    updated_at: datetime

from datetime import date, datetime
from typing import Annotated

from pydantic import AfterValidator

from app.core.time import utcnow
from app.models.enums import BloodGroup, Gender
from app.schemas.common import Email, InputModel, LongText, Name, OutputModel, Phone


def _plausible_birth_date(value: date) -> date:
    # One day of slack: "today" may already be tomorrow in the hospital's time zone.
    if value.year < 1900 or (value - utcnow().date()).days > 1:
        raise ValueError("date_of_birth must be between 1900 and today")
    return value


BirthDate = Annotated[date, AfterValidator(_plausible_birth_date)]


class PatientCreate(InputModel):
    full_name: Name
    date_of_birth: BirthDate
    gender: Gender
    phone: Phone
    email: Email | None = None
    address: LongText | None = None
    emergency_contact_name: Name | None = None
    emergency_contact_phone: Phone | None = None
    blood_group: BloodGroup | None = None
    allergies: LongText | None = None
    chronic_conditions: LongText | None = None


class PatientUpdate(PatientCreate):
    full_name: Name = None
    date_of_birth: BirthDate = None
    gender: Gender = None
    phone: Phone = None
    is_active: bool = None


class PatientSummary(OutputModel):
    """What lists show: enough to find a patient, without medical details."""

    id: int
    full_name: str
    date_of_birth: date
    gender: Gender
    phone: str
    is_active: bool


class PatientRead(PatientSummary):
    email: str | None
    address: str | None
    emergency_contact_name: str | None
    emergency_contact_phone: str | None
    blood_group: BloodGroup | None
    allergies: str | None
    chronic_conditions: str | None
    created_at: datetime
    updated_at: datetime

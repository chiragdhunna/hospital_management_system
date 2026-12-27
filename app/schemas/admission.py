from datetime import datetime
from typing import Annotated

from pydantic import Field

from app.models.enums import AdmissionStatus
from app.schemas.common import Id, InputModel, LongText, OutputModel

Ward = Annotated[str, Field(min_length=1, max_length=50)]
Bed = Annotated[str, Field(min_length=1, max_length=20)]


class AdmissionCreate(InputModel):
    patient_id: Id
    doctor_id: Id
    ward: Ward
    bed_number: Bed
    reason: LongText


class AdmissionUpdate(InputModel):
    doctor_id: Id = None
    ward: Ward = None
    bed_number: Bed = None
    reason: LongText = None


class DischargeRequest(InputModel):
    discharge_summary: LongText


class AdmissionRead(OutputModel):
    id: int
    patient_id: int
    doctor_id: int
    ward: str
    bed_number: str
    reason: str
    status: AdmissionStatus
    admitted_at: datetime
    discharged_at: datetime | None
    discharge_summary: str | None
    created_at: datetime
    updated_at: datetime

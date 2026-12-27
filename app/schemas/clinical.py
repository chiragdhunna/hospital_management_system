from datetime import datetime
from typing import Annotated

from pydantic import Field

from app.schemas.common import Id, InputModel, LongText, OutputModel, ShortText

DOCTOR_ID_HELP = "Filled in automatically for doctors; required when an admin creates the entry"


class MedicalRecordCreate(InputModel):
    patient_id: Id
    doctor_id: Id | None = Field(default=None, description=DOCTOR_ID_HELP)
    appointment_id: Id | None = None
    admission_id: Id | None = None
    diagnosis: LongText
    clinical_notes: LongText | None = None
    treatment_plan: LongText | None = None


class MedicalRecordUpdate(InputModel):
    appointment_id: Id | None = None
    admission_id: Id | None = None
    diagnosis: LongText = None
    clinical_notes: LongText | None = None
    treatment_plan: LongText | None = None


class MedicalRecordRead(OutputModel):
    id: int
    patient_id: int
    doctor_id: int
    appointment_id: int | None
    admission_id: int | None
    diagnosis: str
    clinical_notes: str | None
    treatment_plan: str | None
    created_at: datetime
    updated_at: datetime


class PrescriptionItemIn(InputModel):
    medicine_name: Annotated[str, Field(min_length=1, max_length=200)]
    dosage: ShortText
    frequency: ShortText
    duration_days: int = Field(ge=1, le=365)
    instructions: Annotated[str, Field(min_length=1, max_length=500)] | None = None


class PrescriptionItemRead(OutputModel):
    medicine_name: str
    dosage: str
    frequency: str
    duration_days: int
    instructions: str | None


PrescriptionItems = Annotated[list[PrescriptionItemIn], Field(min_length=1, max_length=50)]


class PrescriptionCreate(InputModel):
    patient_id: Id
    doctor_id: Id | None = Field(default=None, description=DOCTOR_ID_HELP)
    medical_record_id: Id | None = None
    appointment_id: Id | None = None
    admission_id: Id | None = None
    items: PrescriptionItems
    notes: LongText | None = None


class PrescriptionUpdate(InputModel):
    medical_record_id: Id | None = None
    appointment_id: Id | None = None
    admission_id: Id | None = None
    items: PrescriptionItems = None
    notes: LongText | None = None


class PrescriptionRead(OutputModel):
    id: int
    patient_id: int
    doctor_id: int
    medical_record_id: int | None
    appointment_id: int | None
    admission_id: int | None
    items: list[PrescriptionItemRead]
    notes: str | None
    created_at: datetime
    updated_at: datetime

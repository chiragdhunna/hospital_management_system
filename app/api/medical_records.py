from typing import Annotated

from fastapi import APIRouter

from app.api.deps import AdminOnly, Clinical, DbSession, Paging, Prescriber, where
from app.models import MedicalRecord, User
from app.schemas.clinical import MedicalRecordCreate, MedicalRecordRead, MedicalRecordUpdate
from app.schemas.common import Id, Page
from app.services import medical_records
from app.services.common import get_or_404

router = APIRouter(prefix="/medical-records", tags=["Medical Records"])


@router.post("", response_model=MedicalRecordRead, status_code=201)
def create_record(
    data: MedicalRecordCreate, db: DbSession, user: Annotated[User, Prescriber]
):
    return medical_records.create(db, data, user)


@router.get("", response_model=Page[MedicalRecordRead], dependencies=[Clinical])
def list_records(
    db: DbSession, paging: Paging, patient_id: Id | None = None, doctor_id: Id | None = None
):
    filters = where({MedicalRecord.patient_id: patient_id, MedicalRecord.doctor_id: doctor_id})
    return paging.page(db, MedicalRecord, filters, MedicalRecord.id.desc())


@router.get("/{record_id}", response_model=MedicalRecordRead, dependencies=[Clinical])
def get_record(record_id: Id, db: DbSession):
    return get_or_404(db, MedicalRecord, record_id)


@router.put("/{record_id}", response_model=MedicalRecordRead)
def update_record(
    record_id: Id,
    data: MedicalRecordUpdate,
    db: DbSession,
    user: Annotated[User, Prescriber],
):
    return medical_records.update(db, record_id, data, user)


@router.delete("/{record_id}", status_code=204, dependencies=[AdminOnly])
def delete_record(record_id: Id, db: DbSession):
    """Permanently delete a record. Refused while prescriptions refer to it."""
    medical_records.delete(db, record_id)

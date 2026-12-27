from typing import Annotated

from fastapi import APIRouter

from app.api.deps import Clinical, DbSession, Paging, Prescriber, where
from app.models import Prescription, User
from app.schemas.clinical import PrescriptionCreate, PrescriptionRead, PrescriptionUpdate
from app.schemas.common import Id, Page
from app.services import prescriptions
from app.services.common import get_or_404

router = APIRouter(prefix="/prescriptions", tags=["Prescriptions"])


@router.post("", response_model=PrescriptionRead, status_code=201)
def create_prescription(
    data: PrescriptionCreate, db: DbSession, user: Annotated[User, Prescriber]
):
    return prescriptions.create(db, data, user)


@router.get("", response_model=Page[PrescriptionRead], dependencies=[Clinical])
def list_prescriptions(
    db: DbSession, paging: Paging, patient_id: Id | None = None, doctor_id: Id | None = None
):
    filters = where({Prescription.patient_id: patient_id, Prescription.doctor_id: doctor_id})
    return paging.page(db, Prescription, filters, Prescription.id.desc())


@router.get("/{prescription_id}", response_model=PrescriptionRead, dependencies=[Clinical])
def get_prescription(prescription_id: Id, db: DbSession):
    return get_or_404(db, Prescription, prescription_id)


@router.put("/{prescription_id}", response_model=PrescriptionRead)
def update_prescription(
    prescription_id: Id,
    data: PrescriptionUpdate,
    db: DbSession,
    user: Annotated[User, Prescriber],
):
    """Update a prescription. `items`, if sent, replaces the whole list."""
    return prescriptions.update(db, prescription_id, data, user)


@router.delete("/{prescription_id}", status_code=204)
def delete_prescription(
    prescription_id: Id, db: DbSession, user: Annotated[User, Prescriber]
):
    prescriptions.delete(db, prescription_id, user)

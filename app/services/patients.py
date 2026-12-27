from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.crud import base as crud
from app.crud.appointment import has_upcoming
from app.models import Admission, Appointment, Patient
from app.schemas.patient import PatientCreate, PatientUpdate
from app.services.common import apply, get_or_404


def create(db: Session, data: PatientCreate) -> Patient:
    patient = Patient(**data.model_dump())
    db.add(patient)
    db.commit()
    return patient


def _check_can_deactivate(db: Session, id: int) -> None:
    if has_upcoming(db, Appointment.patient_id == id):
        raise ConflictError("Patient still has upcoming appointments")
    if crud.find(db, Admission, Admission.patient_id == id, Admission.discharged_at.is_(None)):
        raise ConflictError("Patient is currently admitted")


def update(db: Session, id: int, data: PatientUpdate) -> Patient:
    patient = get_or_404(db, Patient, id, lock=True)
    if data.is_active is False and patient.is_active:
        _check_can_deactivate(db, id)
    apply(patient, data)
    db.commit()
    return patient


def deactivate(db: Session, id: int) -> None:
    """Patients are never erased: their medical and billing history must survive."""
    update(db, id, PatientUpdate(is_active=False))

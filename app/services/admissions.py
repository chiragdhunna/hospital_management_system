from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.core.time import utcnow
from app.crud import base as crud
from app.models import Admission, Doctor, Patient, User
from app.schemas.admission import AdmissionCreate, AdmissionUpdate, DischargeRequest
from app.services.common import apply, check_acts_for, get_active, get_or_404

_OPEN = Admission.discharged_at.is_(None)


def _check_bed_free(db: Session, ward: str, bed_number: str, exclude_id: int = 0) -> None:
    if crud.find(
        db,
        Admission,
        _OPEN,
        Admission.ward == ward,
        Admission.bed_number == bed_number,
        Admission.id != exclude_id,
    ):
        raise ConflictError(f"Bed {bed_number} in {ward} is occupied")


def _get_open(db: Session, id: int, user: User) -> Admission:
    admission = get_or_404(db, Admission, id, lock=True)
    check_acts_for(db, user, admission.doctor_id)
    if admission.discharged_at is not None:
        raise ConflictError("Patient has already been discharged")
    return admission


def create(db: Session, data: AdmissionCreate, user: User) -> Admission:
    check_acts_for(db, user, data.doctor_id)
    get_active(db, Doctor, data.doctor_id)
    get_active(db, Patient, data.patient_id)
    if crud.find(db, Admission, _OPEN, Admission.patient_id == data.patient_id):
        raise ConflictError("Patient is already admitted")
    _check_bed_free(db, data.ward, data.bed_number)
    admission = Admission(**data.model_dump())
    db.add(admission)
    db.commit()
    return admission


def update(db: Session, id: int, data: AdmissionUpdate, user: User) -> Admission:
    admission = _get_open(db, id, user)
    if data.doctor_id is not None and data.doctor_id != admission.doctor_id:
        get_active(db, Doctor, data.doctor_id)
    apply(admission, data)
    with db.no_autoflush:
        _check_bed_free(db, admission.ward, admission.bed_number, exclude_id=id)
    db.commit()
    return admission


def discharge(db: Session, id: int, data: DischargeRequest, user: User) -> Admission:
    admission = _get_open(db, id, user)
    admission.discharged_at = utcnow()
    admission.discharge_summary = data.discharge_summary
    db.commit()
    return admission

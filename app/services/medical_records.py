from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.crud import base as crud
from app.models import MedicalRecord, Patient, Prescription, User
from app.schemas.clinical import MedicalRecordCreate, MedicalRecordUpdate
from app.services.common import apply, author_id, check_acts_for, check_links, get_or_404


def create(db: Session, data: MedicalRecordCreate, user: User) -> MedicalRecord:
    doctor_id = author_id(db, user, data.doctor_id)
    get_or_404(db, Patient, data.patient_id)
    check_links(db, data.patient_id, data)
    record = MedicalRecord(**data.model_dump(exclude={"doctor_id"}), doctor_id=doctor_id)
    db.add(record)
    db.commit()
    return record


def update(db: Session, id: int, data: MedicalRecordUpdate, user: User) -> MedicalRecord:
    record = get_or_404(db, MedicalRecord, id)
    check_acts_for(db, user, record.doctor_id)
    check_links(db, record.patient_id, data)
    apply(record, data)
    db.commit()
    return record


def delete(db: Session, id: int) -> None:
    record = get_or_404(db, MedicalRecord, id)
    if crud.find(db, Prescription, Prescription.medical_record_id == id):
        raise ConflictError("Record has prescriptions linked to it")
    db.delete(record)
    db.commit()

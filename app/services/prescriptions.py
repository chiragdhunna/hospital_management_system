from sqlalchemy.orm import Session

from app.models import Patient, Prescription, PrescriptionItem, User
from app.schemas.clinical import PrescriptionCreate, PrescriptionItemIn, PrescriptionUpdate
from app.services.common import apply, author_id, check_acts_for, check_links, get_or_404


def _items(items: list[PrescriptionItemIn]) -> list[PrescriptionItem]:
    return [PrescriptionItem(**item.model_dump()) for item in items]


def create(db: Session, data: PrescriptionCreate, user: User) -> Prescription:
    doctor_id = author_id(db, user, data.doctor_id)
    get_or_404(db, Patient, data.patient_id)
    check_links(db, data.patient_id, data)
    prescription = Prescription(
        **data.model_dump(exclude={"doctor_id", "items"}),
        doctor_id=doctor_id,
        items=_items(data.items),
    )
    db.add(prescription)
    db.commit()
    return prescription


def update(db: Session, id: int, data: PrescriptionUpdate, user: User) -> Prescription:
    prescription = get_or_404(db, Prescription, id)
    check_acts_for(db, user, prescription.doctor_id)
    check_links(db, prescription.patient_id, data)
    apply(prescription, data, exclude={"items"})
    if data.items is not None:
        prescription.items = _items(data.items)
    db.commit()
    return prescription


def delete(db: Session, id: int, user: User) -> None:
    prescription = get_or_404(db, Prescription, id)
    check_acts_for(db, user, prescription.doctor_id)
    db.delete(prescription)
    db.commit()

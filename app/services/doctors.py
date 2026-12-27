from sqlalchemy.orm import Session

from app.core.errors import ConflictError, InvalidError
from app.crud import base as crud
from app.crud.appointment import has_upcoming
from app.models import Admission, Appointment, Department, Doctor, DoctorAvailability, User
from app.models.enums import Role
from app.schemas.doctor import AvailabilitySlot, DoctorCreate, DoctorUpdate
from app.services.common import apply, get_or_404


def _check(db: Session, data: DoctorCreate | DoctorUpdate, exclude_id: int = 0) -> None:
    others = Doctor.id != exclude_id
    if data.department_id is not None:
        get_or_404(db, Department, data.department_id)
    if data.license_number is not None and crud.find(
        db, Doctor, Doctor.license_number == data.license_number, others
    ):
        raise ConflictError("A doctor with this license number already exists")
    if data.user_id is not None:
        if get_or_404(db, User, data.user_id).role != Role.DOCTOR:
            raise InvalidError("user_id must be an account with the doctor role")
        if crud.find(db, Doctor, Doctor.user_id == data.user_id, others):
            raise ConflictError("This account is already linked to another doctor")


def _slots(slots: list[AvailabilitySlot]) -> list[DoctorAvailability]:
    return [DoctorAvailability(**slot.model_dump()) for slot in slots]


def create(db: Session, data: DoctorCreate) -> Doctor:
    _check(db, data)
    doctor = Doctor(
        **data.model_dump(exclude={"availability"}), availability=_slots(data.availability)
    )
    db.add(doctor)
    db.commit()
    return doctor


def _check_can_deactivate(db: Session, id: int) -> None:
    if has_upcoming(db, Appointment.doctor_id == id):
        raise ConflictError("Doctor still has upcoming appointments")
    if crud.find(db, Admission, Admission.doctor_id == id, Admission.discharged_at.is_(None)):
        raise ConflictError("Doctor still has admitted patients")


def update(db: Session, id: int, data: DoctorUpdate) -> Doctor:
    doctor = get_or_404(db, Doctor, id, lock=True)
    _check(db, data, exclude_id=id)
    if data.is_active is False and doctor.is_active:
        _check_can_deactivate(db, id)
    apply(doctor, data, exclude={"availability"})
    if data.availability is not None:
        doctor.availability = _slots(data.availability)
    db.commit()
    return doctor


def deactivate(db: Session, id: int) -> None:
    update(db, id, DoctorUpdate(is_active=False))

from pydantic import BaseModel
from sqlalchemy import or_
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.core.errors import ConflictError, ForbiddenError, InvalidError, NotFoundError
from app.crud import base as crud
from app.db.base import Base
from app.models import Admission, Appointment, Doctor, MedicalRecord, Patient, User
from app.models.enums import Role

LABELS = {"MedicalRecord": "Medical record"}


def get_or_404[M: Base](db: Session, model: type[M], id: int, *, lock: bool = False) -> M:
    obj = crud.get(db, model, id, lock=lock)
    if obj is None:
        label = LABELS.get(model.__name__, model.__name__)
        raise NotFoundError(f"{label} {id} not found")
    return obj


def get_active[M: (Doctor, Patient)](db: Session, model: type[M], id: int) -> M:
    """Lock and return a doctor or patient who may take part in something new.

    The lock serialises bookings for the same person. Always lock the doctor
    before the patient, so two requests cannot deadlock.
    """
    person = get_or_404(db, model, id, lock=True)
    if not person.is_active:
        raise ConflictError(f"{model.__name__} {id} is inactive")
    return person


def apply(obj: Base, data: BaseModel, *, exclude: set[str] = frozenset()) -> None:
    """Copy only the fields the client actually sent."""
    for field in data.model_fields_set - exclude:
        setattr(obj, field, getattr(data, field))


def contains(text: str, *columns: InstrumentedAttribute):
    """Case-insensitive substring match in any of the columns."""
    return or_(*(column.icontains(text, autoescape=True) for column in columns))


def own_doctor_profile(db: Session, user: User) -> Doctor:
    doctor = crud.find(db, Doctor, Doctor.user_id == user.id)
    if doctor is None or not doctor.is_active:
        raise ForbiddenError("Your account is not linked to an active doctor profile")
    return doctor


def check_acts_for(db: Session, user: User, doctor_id: int) -> None:
    """Doctors may only change their own work; other permitted roles are not limited."""
    if user.role == Role.DOCTOR and own_doctor_profile(db, user).id != doctor_id:
        raise ForbiddenError("Doctors can only manage their own entries")


def author_id(db: Session, user: User, doctor_id: int | None) -> int:
    """The doctor a new clinical entry is attributed to."""
    if user.role == Role.DOCTOR:
        own_id = own_doctor_profile(db, user).id
        if doctor_id not in (None, own_id):
            raise ForbiddenError("Doctors can only manage their own entries")
        return own_id
    if doctor_id is None:
        raise InvalidError("doctor_id is required")
    return get_or_404(db, Doctor, doctor_id).id


def check_links(db: Session, patient_id: int, data: BaseModel) -> None:
    """Whatever an entry refers to must exist and belong to the same patient."""
    links = {
        "appointment_id": Appointment,
        "admission_id": Admission,
        "medical_record_id": MedicalRecord,
    }
    for field, model in links.items():
        id = getattr(data, field, None)
        if id is not None and get_or_404(db, model, id).patient_id != patient_id:
            raise InvalidError(f"{field} belongs to a different patient")

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ConflictError, InvalidError
from app.core.time import utcnow
from app.crud.appointment import find_overlap
from app.models import Appointment, Doctor, Patient, User
from app.models.enums import AppointmentStatus
from app.schemas.appointment import AppointmentCreate, AppointmentUpdate
from app.services.common import apply, check_acts_for, get_active, get_or_404


def _check_available(doctor: Doctor, starts_at: datetime, ends_at: datetime) -> None:
    if not doctor.availability:
        return
    zone = ZoneInfo(get_settings().hospital_timezone)
    start, end = starts_at.astimezone(zone), ends_at.astimezone(zone)
    fits = start.date() == end.date() and any(
        slot.weekday == start.weekday()
        and slot.start_time <= start.time()
        and end.time() <= slot.end_time
        for slot in doctor.availability
    )
    if not fits:
        raise ConflictError("The doctor is not available at this time")


def _reserve(
    db: Session,
    doctor_id: int,
    patient_id: int,
    starts_at: datetime,
    ends_at: datetime,
    exclude_id: int | None = None,
) -> None:
    """Lock both people and make sure the time suits them."""
    if starts_at <= utcnow():
        raise InvalidError("starts_at must be in the future")
    doctor = get_active(db, Doctor, doctor_id)
    get_active(db, Patient, patient_id)
    _check_available(doctor, starts_at, ends_at)
    if find_overlap(db, Appointment.doctor_id == doctor_id, starts_at, ends_at, exclude_id):
        raise ConflictError("The doctor already has an appointment at this time")
    if find_overlap(db, Appointment.patient_id == patient_id, starts_at, ends_at, exclude_id):
        raise ConflictError("The patient already has an appointment at this time")


def create(db: Session, data: AppointmentCreate, user: User) -> Appointment:
    check_acts_for(db, user, data.doctor_id)
    ends_at = data.starts_at + timedelta(minutes=data.duration_minutes)
    _reserve(db, data.doctor_id, data.patient_id, data.starts_at, ends_at)
    appointment = Appointment(
        **data.model_dump(exclude={"duration_minutes"}),
        ends_at=ends_at,
        status=AppointmentStatus.BOOKED,
    )
    db.add(appointment)
    db.commit()
    return appointment


def update(db: Session, id: int, data: AppointmentUpdate, user: User) -> Appointment:
    appointment = get_or_404(db, Appointment, id, lock=True)
    check_acts_for(db, user, appointment.doctor_id)

    sent = data.model_fields_set
    moves = bool(sent & {"doctor_id", "starts_at", "duration_minutes"})
    changes_status = data.status is not None and data.status != appointment.status
    if appointment.status != AppointmentStatus.BOOKED and (moves or changes_status):
        raise ConflictError(f"Appointment is already {appointment.status}")
    if moves and changes_status:
        raise InvalidError("Reschedule and change the status in separate requests")
    if changes_status and data.status == AppointmentStatus.MISSED:
        if appointment.starts_at > utcnow():
            raise ConflictError("Appointment has not started yet")

    if moves:
        doctor_id = data.doctor_id or appointment.doctor_id
        starts_at = data.starts_at or appointment.starts_at
        minutes = data.duration_minutes or appointment.duration_minutes
        ends_at = starts_at + timedelta(minutes=minutes)
        check_acts_for(db, user, doctor_id)
        _reserve(db, doctor_id, appointment.patient_id, starts_at, ends_at, exclude_id=id)
        appointment.ends_at = ends_at
    apply(appointment, data, exclude={"duration_minutes"})
    db.commit()
    return appointment


def cancel(db: Session, id: int, user: User) -> None:
    update(db, id, AppointmentUpdate(status=AppointmentStatus.CANCELLED), user)

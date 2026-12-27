from fastapi import APIRouter
from pydantic import AwareDatetime

from app.api.deps import AnyStaff, CurrentUser, DbSession, Paging, where
from app.models import Appointment
from app.models.enums import AppointmentStatus
from app.schemas.appointment import AppointmentCreate, AppointmentRead, AppointmentUpdate
from app.schemas.common import Id, Page
from app.services import appointments
from app.services.common import get_or_404

router = APIRouter(prefix="/appointments", tags=["Appointments"], dependencies=[AnyStaff])


@router.post("", response_model=AppointmentRead, status_code=201)
def book_appointment(data: AppointmentCreate, db: DbSession, user: CurrentUser):
    return appointments.create(db, data, user)


@router.get("", response_model=Page[AppointmentRead])
def list_appointments(
    db: DbSession,
    paging: Paging,
    patient_id: Id | None = None,
    doctor_id: Id | None = None,
    status: AppointmentStatus | None = None,
    starts_from: AwareDatetime | None = None,
    starts_before: AwareDatetime | None = None,
):
    filters = where(
        {
            Appointment.patient_id: patient_id,
            Appointment.doctor_id: doctor_id,
            Appointment.status: status,
        }
    )
    if starts_from:
        filters.append(Appointment.starts_at >= starts_from)
    if starts_before:
        filters.append(Appointment.starts_at < starts_before)
    return paging.page(db, Appointment, filters, Appointment.starts_at, Appointment.id)


@router.get("/{appointment_id}", response_model=AppointmentRead)
def get_appointment(appointment_id: Id, db: DbSession):
    return get_or_404(db, Appointment, appointment_id)


@router.put("/{appointment_id}", response_model=AppointmentRead)
def update_appointment(
    appointment_id: Id, data: AppointmentUpdate, db: DbSession, user: CurrentUser
):
    """Reschedule an appointment or change its status."""
    return appointments.update(db, appointment_id, data, user)


@router.delete("/{appointment_id}", status_code=204)
def cancel_appointment(appointment_id: Id, db: DbSession, user: CurrentUser):
    """Cancel an appointment. It stays on record with the status `cancelled`."""
    appointments.cancel(db, appointment_id, user)

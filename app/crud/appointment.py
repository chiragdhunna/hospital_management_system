from datetime import datetime

from sqlalchemy import ColumnElement
from sqlalchemy.orm import Session

from app.core.time import utcnow
from app.crud import base
from app.models import Appointment
from app.models.enums import AppointmentStatus


def find_overlap(
    db: Session,
    who: ColumnElement[bool],
    starts_at: datetime,
    ends_at: datetime,
    exclude_id: int | None,
) -> Appointment | None:
    filters = [
        who,
        Appointment.status == AppointmentStatus.BOOKED,
        Appointment.starts_at < ends_at,
        Appointment.ends_at > starts_at,
    ]
    if exclude_id is not None:
        filters.append(Appointment.id != exclude_id)
    return base.find(db, Appointment, *filters)


def has_upcoming(db: Session, who: ColumnElement[bool]) -> bool:
    return (
        base.find(
            db,
            Appointment,
            who,
            Appointment.status == AppointmentStatus.BOOKED,
            Appointment.ends_at > utcnow(),
        )
        is not None
    )

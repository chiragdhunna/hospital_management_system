from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import utcnow
from app.db.base import Base, TimestampMixin
from app.db.types import UTCDateTime
from app.models.enums import AdmissionStatus

_ACTIVE = text("discharged_at IS NULL")


class Admission(TimestampMixin, Base):
    __tablename__ = "admissions"
    # The database itself guarantees one open admission per patient and per bed.
    __table_args__ = (
        Index(
            "uq_admissions_active_patient",
            "patient_id",
            unique=True,
            postgresql_where=_ACTIVE,
            sqlite_where=_ACTIVE,
        ),
        Index(
            "uq_admissions_active_bed",
            "ward",
            "bed_number",
            unique=True,
            postgresql_where=_ACTIVE,
            sqlite_where=_ACTIVE,
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), index=True)
    ward: Mapped[str] = mapped_column(String(50))
    bed_number: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(Text)
    admitted_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    discharged_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    discharge_summary: Mapped[str | None] = mapped_column(Text)

    @property
    def status(self) -> AdmissionStatus:
        return AdmissionStatus.DISCHARGED if self.discharged_at else AdmissionStatus.ADMITTED

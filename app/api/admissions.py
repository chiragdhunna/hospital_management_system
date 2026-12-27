from typing import Annotated

from fastapi import APIRouter

from app.api.deps import AnyStaff, CurrentUser, DbSession, Paging, Prescriber, where
from app.models import Admission, User
from app.models.enums import AdmissionStatus
from app.schemas.admission import (
    AdmissionCreate,
    AdmissionRead,
    AdmissionUpdate,
    DischargeRequest,
)
from app.schemas.common import Id, Page
from app.services import admissions
from app.services.common import get_or_404

router = APIRouter(prefix="/admissions", tags=["Admissions"], dependencies=[AnyStaff])


@router.post("", response_model=AdmissionRead, status_code=201)
def admit_patient(data: AdmissionCreate, db: DbSession, user: CurrentUser):
    return admissions.create(db, data, user)


@router.get("", response_model=Page[AdmissionRead])
def list_admissions(
    db: DbSession,
    paging: Paging,
    patient_id: Id | None = None,
    doctor_id: Id | None = None,
    ward: str | None = None,
    status: AdmissionStatus | None = None,
):
    filters = where(
        {
            Admission.patient_id: patient_id,
            Admission.doctor_id: doctor_id,
            Admission.ward: ward,
        }
    )
    if status == AdmissionStatus.ADMITTED:
        filters.append(Admission.discharged_at.is_(None))
    elif status == AdmissionStatus.DISCHARGED:
        filters.append(Admission.discharged_at.is_not(None))
    return paging.page(db, Admission, filters, Admission.admitted_at.desc(), Admission.id.desc())


@router.get("/{admission_id}", response_model=AdmissionRead)
def get_admission(admission_id: Id, db: DbSession):
    return get_or_404(db, Admission, admission_id)


@router.put("/{admission_id}", response_model=AdmissionRead)
def update_admission(admission_id: Id, data: AdmissionUpdate, db: DbSession, user: CurrentUser):
    """Move an admitted patient to another bed or doctor, or correct the reason."""
    return admissions.update(db, admission_id, data, user)


@router.post("/{admission_id}/discharge", response_model=AdmissionRead)
def discharge_patient(
    admission_id: Id,
    data: DischargeRequest,
    db: DbSession,
    user: Annotated[User, Prescriber],
):
    return admissions.discharge(db, admission_id, data, user)

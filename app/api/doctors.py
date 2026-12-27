from fastapi import APIRouter

from app.api.deps import AdminOnly, AnyStaff, DbSession, Paging, where
from app.models import Doctor
from app.schemas.common import Id, Page
from app.schemas.doctor import DoctorCreate, DoctorRead, DoctorUpdate
from app.services import doctors
from app.services.common import contains, get_or_404

router = APIRouter(prefix="/doctors", tags=["Doctors"])


@router.post("", response_model=DoctorRead, status_code=201, dependencies=[AdminOnly])
def create_doctor(data: DoctorCreate, db: DbSession):
    return doctors.create(db, data)


@router.get("", response_model=Page[DoctorRead], dependencies=[AnyStaff])
def list_doctors(
    db: DbSession,
    paging: Paging,
    department_id: Id | None = None,
    search: str | None = None,
    is_active: bool | None = True,
):
    """List doctors. `search` matches the name or specialization."""
    filters = where({Doctor.department_id: department_id, Doctor.is_active: is_active})
    if search:
        filters.append(contains(search, Doctor.full_name, Doctor.specialization))
    return paging.page(db, Doctor, filters, Doctor.full_name, Doctor.id)


@router.get("/{doctor_id}", response_model=DoctorRead, dependencies=[AnyStaff])
def get_doctor(doctor_id: Id, db: DbSession):
    return get_or_404(db, Doctor, doctor_id)


@router.put("/{doctor_id}", response_model=DoctorRead, dependencies=[AdminOnly])
def update_doctor(doctor_id: Id, data: DoctorUpdate, db: DbSession):
    return doctors.update(db, doctor_id, data)


@router.delete("/{doctor_id}", status_code=204, dependencies=[AdminOnly])
def deactivate_doctor(doctor_id: Id, db: DbSession):
    """Deactivate a doctor. Their past work stays on record."""
    doctors.deactivate(db, doctor_id)

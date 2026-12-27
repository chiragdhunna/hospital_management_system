from fastapi import APIRouter

from app.api.deps import AdminOnly, AnyStaff, DbSession, Paging, Registration, where
from app.models import Patient
from app.schemas.common import Id, Page
from app.schemas.patient import PatientCreate, PatientRead, PatientSummary, PatientUpdate
from app.services import patients
from app.services.common import contains, get_or_404

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.post("", response_model=PatientRead, status_code=201, dependencies=[Registration])
def create_patient(data: PatientCreate, db: DbSession):
    return patients.create(db, data)


@router.get("", response_model=Page[PatientSummary], dependencies=[AnyStaff])
def list_patients(
    db: DbSession, paging: Paging, search: str | None = None, is_active: bool | None = True
):
    """List patients without medical details. `search` matches the name or phone."""
    filters = where({Patient.is_active: is_active})
    if search:
        filters.append(contains(search, Patient.full_name, Patient.phone))
    return paging.page(db, Patient, filters, Patient.full_name, Patient.id)


@router.get("/{patient_id}", response_model=PatientRead, dependencies=[AnyStaff])
def get_patient(patient_id: Id, db: DbSession):
    return get_or_404(db, Patient, patient_id)


@router.put("/{patient_id}", response_model=PatientRead, dependencies=[Registration])
def update_patient(patient_id: Id, data: PatientUpdate, db: DbSession):
    return patients.update(db, patient_id, data)


@router.delete("/{patient_id}", status_code=204, dependencies=[AdminOnly])
def deactivate_patient(patient_id: Id, db: DbSession):
    """Deactivate a patient. Their history stays on record."""
    patients.deactivate(db, patient_id)

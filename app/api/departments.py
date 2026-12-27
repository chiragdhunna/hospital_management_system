from fastapi import APIRouter

from app.api.deps import AdminOnly, AnyStaff, DbSession, Paging
from app.models import Department
from app.schemas.common import Id, Page
from app.schemas.department import DepartmentCreate, DepartmentRead, DepartmentUpdate
from app.services import departments
from app.services.common import get_or_404

router = APIRouter(prefix="/departments", tags=["Departments"])


@router.post("", response_model=DepartmentRead, status_code=201, dependencies=[AdminOnly])
def create_department(data: DepartmentCreate, db: DbSession):
    return departments.create(db, data)


@router.get("", response_model=Page[DepartmentRead], dependencies=[AnyStaff])
def list_departments(db: DbSession, paging: Paging):
    return paging.page(db, Department, [], Department.name)


@router.get("/{department_id}", response_model=DepartmentRead, dependencies=[AnyStaff])
def get_department(department_id: Id, db: DbSession):
    return get_or_404(db, Department, department_id)


@router.put("/{department_id}", response_model=DepartmentRead, dependencies=[AdminOnly])
def update_department(department_id: Id, data: DepartmentUpdate, db: DbSession):
    return departments.update(db, department_id, data)


@router.delete("/{department_id}", status_code=204, dependencies=[AdminOnly])
def delete_department(department_id: Id, db: DbSession):
    """Delete a department that has no doctors."""
    departments.delete(db, department_id)

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.crud import base as crud
from app.models import Department, Doctor
from app.schemas.department import DepartmentCreate, DepartmentUpdate
from app.services.common import apply, get_or_404


def _check_name_free(db: Session, name: str, exclude_id: int = 0) -> None:
    same_name = func.lower(Department.name) == name.lower()
    if crud.find(db, Department, same_name, Department.id != exclude_id):
        raise ConflictError("A department with this name already exists")


def create(db: Session, data: DepartmentCreate) -> Department:
    _check_name_free(db, data.name)
    department = Department(**data.model_dump())
    db.add(department)
    db.commit()
    return department


def update(db: Session, id: int, data: DepartmentUpdate) -> Department:
    department = get_or_404(db, Department, id)
    if data.name is not None:
        _check_name_free(db, data.name, exclude_id=id)
    apply(department, data)
    db.commit()
    return department


def delete(db: Session, id: int) -> None:
    department = get_or_404(db, Department, id)
    if crud.find(db, Doctor, Doctor.department_id == id):
        raise ConflictError("Move this department's doctors before deleting it")
    db.delete(department)
    db.commit()

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError, IntegrityError

from app.api import (
    admissions,
    appointments,
    auth,
    bills,
    departments,
    doctors,
    medical_records,
    patients,
    prescriptions,
)
from app.core.errors import AppError

app = FastAPI(
    title="Hospital Management System",
    description="API for managing hospital operations",
    version="1.0.0",
)

for module in (
    auth,
    patients,
    doctors,
    departments,
    appointments,
    admissions,
    medical_records,
    prescriptions,
    bills,
):
    app.include_router(module.router)


@app.exception_handler(AppError)
def handle_app_error(_request: Request, exc: AppError):
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)


@app.exception_handler(IntegrityError)
def handle_integrity_error(_request: Request, _exc: IntegrityError):
    """A concurrent request won the race between our check and the database's own."""
    return JSONResponse({"detail": "Conflicts with existing data"}, status_code=409)


@app.exception_handler(DataError)
def handle_data_error(_request: Request, _exc: DataError):
    """The database cannot store a value, such as text with a NUL character."""
    return JSONResponse({"detail": "A value cannot be stored"}, status_code=422)


@app.get("/", tags=["Status"])
def read_root():
    return {"message": "Hospital API is running"}

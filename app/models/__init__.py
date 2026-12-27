"""Importing this package registers every table on Base.metadata."""

from app.models.admission import Admission
from app.models.appointment import Appointment
from app.models.billing import Bill, BillItem, Payment
from app.models.clinical import MedicalRecord, Prescription, PrescriptionItem
from app.models.department import Department
from app.models.doctor import Doctor, DoctorAvailability
from app.models.patient import Patient
from app.models.user import RevokedToken, User

__all__ = [
    "Admission",
    "Appointment",
    "Bill",
    "BillItem",
    "Department",
    "Doctor",
    "DoctorAvailability",
    "MedicalRecord",
    "Patient",
    "Payment",
    "Prescription",
    "PrescriptionItem",
    "RevokedToken",
    "User",
]

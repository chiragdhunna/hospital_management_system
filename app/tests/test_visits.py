"""Appointments and admissions."""

from datetime import timedelta

import pytest
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.time import utcnow
from app.models import Appointment
from app.models.enums import Role


@pytest.fixture
def book(receptionist, doctor, patient, tomorrow):
    def make(expect=201, minutes_later=0, **extra):
        body = {
            "patient_id": patient["id"],
            "doctor_id": doctor["id"],
            "starts_at": (tomorrow + timedelta(minutes=minutes_later)).isoformat(),
            "reason": "Chest pain",
        }
        return receptionist.post("/appointments", body | extra, expect=expect)

    return make


def test_book_and_list(receptionist, book, tomorrow):
    appointment = book()
    assert appointment["status"] == "booked"
    assert appointment["duration_minutes"] == 30
    assert receptionist.get(f"/appointments/{appointment['id']}") == appointment

    book(minutes_later=60)
    later = (tomorrow + timedelta(minutes=30)).isoformat()
    assert receptionist.get("/appointments")["total"] == 2
    assert receptionist.get("/appointments", starts_from=later)["total"] == 1
    assert receptionist.get("/appointments", starts_before=later)["total"] == 1
    assert receptionist.get("/appointments", status="cancelled")["total"] == 0


def test_double_booking_is_refused(book, make_patient, make_doctor):
    book()
    other_patient, other_doctor = make_patient()["id"], make_doctor("LIC-2")["id"]
    book(409, minutes_later=29, patient_id=other_patient)
    book(409, minutes_later=-29, doctor_id=other_doctor)
    book(minutes_later=30)
    book(patient_id=other_patient, doctor_id=other_doctor)


def test_booking_rules(admin, book, doctor, patient):
    book(422, starts_at=(utcnow() - timedelta(hours=1)).isoformat())
    book(422, starts_at="2999-01-01T10:00:00")
    book(422, duration_minutes=1)
    book(404, patient_id=999)
    admin.delete(f"/patients/{patient['id']}")
    book(409)


def test_availability_uses_hospital_time(admin, book, doctor, tomorrow):
    # The 05:00 UTC slot is 10:30 in Asia/Kolkata.
    path = f"/doctors/{doctor['id']}"
    slot = {"weekday": tomorrow.weekday(), "start_time": "10:30", "end_time": "11:00"}
    admin.put(path, {"availability": [slot]})
    book(409, minutes_later=1)
    book(409, minutes_later=-1)
    book()
    admin.put(path, {"availability": [slot | {"weekday": (slot["weekday"] + 1) % 7}]})
    book(409, minutes_later=60)


def test_reschedule(receptionist, book, tomorrow):
    first, second = book(), book(minutes_later=60)
    path = f"/appointments/{first['id']}"
    # Overlapping its own old time is fine; overlapping another appointment is not.
    moved = receptionist.put(
        path, {"starts_at": (tomorrow + timedelta(minutes=15)).isoformat()}
    )
    assert moved["duration_minutes"] == 30
    receptionist.put(path, {"starts_at": second["starts_at"]}, expect=409)
    receptionist.put(path, {"duration_minutes": 60}, expect=409)
    assert receptionist.get(path)["ends_at"] == moved["ends_at"]


def test_cancel_frees_the_slot_and_is_final(receptionist, book, tomorrow):
    path = f"/appointments/{book()['id']}"
    receptionist.delete(path)
    assert receptionist.get(path)["status"] == "cancelled"
    book()
    receptionist.put(path, {"status": "booked"}, expect=409)
    receptionist.put(path, {"starts_at": tomorrow.isoformat()}, expect=409)
    receptionist.put(path, {"notes": "Called to cancel"})


def test_missed_only_after_start(receptionist, book, tables):
    path = f"/appointments/{book()['id']}"
    receptionist.put(path, {"status": "missed"}, expect=409)
    with Session(tables) as db:
        past = utcnow() - timedelta(hours=1)
        db.execute(
            update(Appointment).values(starts_at=past, ends_at=past + timedelta(minutes=30))
        )
        db.commit()
    assert receptionist.put(path, {"status": "missed"})["status"] == "missed"


def test_doctors_manage_only_their_own_appointments(book, doctor_login, make_doctor, patient):
    own = book()
    other = book(minutes_later=60, doctor_id=make_doctor("LIC-2")["id"])
    assert doctor_login.put(f"/appointments/{own['id']}", {"status": "completed"})
    doctor_login.put(f"/appointments/{other['id']}", {"status": "completed"}, expect=403)
    doctor_login.delete(f"/appointments/{other['id']}", expect=403)


def test_unlinked_doctor_account_cannot_act(book, sign_in):
    appointment = book()
    sign_in(Role.DOCTOR).delete(f"/appointments/{appointment['id']}", expect=403)


def test_people_with_upcoming_appointments_stay_active(admin, book, doctor, patient):
    appointment = book()
    admin.delete(f"/doctors/{doctor['id']}", expect=409)
    admin.put(f"/patients/{patient['id']}", {"is_active": False}, expect=409)
    admin.delete(f"/appointments/{appointment['id']}")
    admin.delete(f"/doctors/{doctor['id']}")
    admin.delete(f"/patients/{patient['id']}")


@pytest.fixture
def admit(nurse, doctor, patient):
    def make(expect=201, **extra):
        body = {
            "patient_id": patient["id"],
            "doctor_id": doctor["id"],
            "ward": "ICU",
            "bed_number": "1",
            "reason": "Observation",
        }
        return nurse.post("/admissions", body | extra, expect=expect)

    return make


def test_admission_flow(admin, nurse, admit, doctor_login, patient):
    admission = admit()
    path = f"/admissions/{admission['id']}"
    assert admission["status"] == "admitted"
    assert nurse.put(path, {"bed_number": "2"})["bed_number"] == "2"
    admin.delete(f"/patients/{patient['id']}", expect=409)

    summary = {"discharge_summary": "Recovered"}
    nurse.post(f"{path}/discharge", summary, expect=403)
    done = doctor_login.post(f"{path}/discharge", summary, expect=200)
    assert done["status"] == "discharged" and done["discharged_at"]

    doctor_login.post(f"{path}/discharge", summary, expect=409)
    nurse.put(path, {"ward": "General"}, expect=409)
    assert nurse.get("/admissions", status="admitted")["total"] == 0
    assert nurse.get("/admissions", status="discharged")["total"] == 1
    admit()


def test_one_bed_one_patient(nurse, admit, make_patient):
    admit()
    other = make_patient()["id"]
    admit(409, bed_number="2")
    admit(409, patient_id=other)
    second = admit(patient_id=other, bed_number="2")
    nurse.put(f"/admissions/{second['id']}", {"bed_number": "1"}, expect=409)


def test_doctor_cannot_discharge_someone_elses_patient(admit, doctor_login, make_doctor):
    admission = admit(doctor_id=make_doctor("LIC-2")["id"])
    doctor_login.post(
        f"/admissions/{admission['id']}/discharge", {"discharge_summary": "x"}, expect=403
    )

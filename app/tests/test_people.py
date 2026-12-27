"""Departments, doctors and patients."""

import pytest

from app.models.enums import Role


def test_department_crud(admin, nurse):
    created = admin.post("/departments", {"name": " Pediatrics ", "description": "Children"})
    assert created["name"] == "Pediatrics"
    path = f"/departments/{created['id']}"
    assert nurse.get(path) == created
    assert nurse.get("/departments")["total"] == 1

    admin.post("/departments", {"name": "pediatrics"}, expect=409)
    updated = admin.put(path, {"name": "PEDIATRICS", "description": None})
    assert (updated["name"], updated["description"]) == ("PEDIATRICS", None)

    nurse.delete(path, expect=403)
    admin.delete(path)
    admin.get(path, expect=404)


def test_department_with_doctors_cannot_be_deleted(admin, department, doctor):
    admin.delete(f"/departments/{department['id']}", expect=409)


def test_doctor_crud_and_search(admin, receptionist, department, doctor, make_doctor):
    path = f"/doctors/{doctor['id']}"
    assert doctor["consultation_fee"] == "500.00"
    make_doctor("LIC-2", full_name="Vikram Shah", specialization="Orthopedics")

    assert receptionist.get("/doctors", search="ortho")["items"][0]["full_name"] == "Vikram Shah"
    assert receptionist.get("/doctors", search="%")["total"] == 0
    assert receptionist.get("/doctors", department_id=department["id"])["total"] == 2
    assert receptionist.get("/doctors", limit=1)["total"] == 2

    updated = admin.put(path, {"consultation_fee": "650.5"})
    assert updated["consultation_fee"] == "650.50"
    assert updated["full_name"] == doctor["full_name"]
    receptionist.put(path, {"phone": "1234567"}, expect=403)

    admin.delete(path)
    assert admin.get(path)["is_active"] is False
    assert admin.get("/doctors")["total"] == 1
    assert admin.get("/doctors", is_active=False)["total"] == 1


def test_doctor_references_are_checked(admin, nurse, sign_in, doctor, make_doctor):
    path = f"/doctors/{doctor['id']}"
    admin.put(path, {"department_id": 999}, expect=404)
    admin.put(path, {"user_id": nurse.user.id}, expect=422)
    other = make_doctor("LIC-2")
    admin.put(f"/doctors/{other['id']}", {"license_number": "LIC-1"}, expect=409)

    account = sign_in(Role.DOCTOR)
    admin.put(path, {"user_id": account.user.id})
    admin.put(f"/doctors/{other['id']}", {"user_id": account.user.id}, expect=409)


@pytest.mark.parametrize(
    "slots",
    [
        [{"weekday": 7, "start_time": "09:00", "end_time": "10:00"}],
        [{"weekday": 0, "start_time": "10:00", "end_time": "09:00"}],
        [{"weekday": 0, "start_time": "09:00Z", "end_time": "10:00Z"}],
        [
            {"weekday": 0, "start_time": "09:00", "end_time": "12:00"},
            {"weekday": 0, "start_time": "11:00", "end_time": "13:00"},
        ],
    ],
)
def test_bad_availability_is_rejected(admin, doctor, slots):
    admin.put(f"/doctors/{doctor['id']}", {"availability": slots}, expect=422)


def test_patient_crud(admin, receptionist, sign_in):
    body = {
        "full_name": "Meera Iyer",
        "date_of_birth": "1985-02-28",
        "gender": "female",
        "phone": "9000000001",
        "emergency_contact_name": "Arun Iyer",
        "emergency_contact_phone": "9000000002",
        "blood_group": "O+",
        "allergies": "Penicillin",
    }
    created = receptionist.post("/patients", body)
    path = f"/patients/{created['id']}"
    assert created.items() >= body.items()

    listed = receptionist.get("/patients", search="meera")["items"][0]
    assert "allergies" not in listed

    updated = receptionist.put(path, {"allergies": None, "phone": "9000000009"})
    assert (updated["allergies"], updated["phone"]) == (None, "9000000009")
    assert updated["blood_group"] == "O+"

    sign_in(Role.DOCTOR).post("/patients", body, expect=403)
    receptionist.delete(path, expect=403)
    admin.delete(path)
    assert receptionist.get("/patients")["total"] == 0
    assert receptionist.get(path)["is_active"] is False


@pytest.mark.parametrize(
    "change",
    [
        {"full_name": None},
        {"full_name": "   "},
        {"date_of_birth": "2999-01-01"},
        {"phone": "call me"},
        {"email": "nope"},
        {"blood_group": "Z+"},
        {"unknown": 1},
    ],
)
def test_bad_patient_input_is_rejected(admin, patient, change):
    admin.put(f"/patients/{patient['id']}", change, expect=422)


def test_missing_and_out_of_range_ids(admin):
    for path in ("patients", "doctors", "departments", "appointments", "admissions"):
        admin.get(f"/{path}/999", expect=404)
        admin.get(f"/{path}/99999999999999999999", expect=422)
    for path in ("medical-records", "prescriptions", "bills"):
        admin.get(f"/{path}/999", expect=404)

"""Medical records and prescriptions."""

import pytest

ITEM = {
    "medicine_name": "Aspirin",
    "dosage": "75 mg",
    "frequency": "Once a day",
    "duration_days": 30,
}


@pytest.fixture
def record(doctor_login, patient):
    return doctor_login.post(
        "/medical-records", {"patient_id": patient["id"], "diagnosis": "Angina"}
    )


@pytest.fixture
def prescription(doctor_login, patient, record):
    return doctor_login.post(
        "/prescriptions",
        {"patient_id": patient["id"], "medical_record_id": record["id"], "items": [ITEM]},
    )


def test_record_crud(admin, nurse, doctor_login, doctor, patient, record):
    path = f"/medical-records/{record['id']}"
    assert record["doctor_id"] == doctor["id"]
    assert nurse.get("/medical-records", patient_id=patient["id"])["items"] == [record]

    updated = doctor_login.put(path, {"treatment_plan": "Rest"})
    assert (updated["diagnosis"], updated["treatment_plan"]) == ("Angina", "Rest")
    nurse.put(path, {"diagnosis": "x"}, expect=403)
    doctor_login.delete(path, expect=403)
    admin.delete(path)
    nurse.get(path, expect=404)


def test_receptionists_cannot_see_clinical_data(receptionist, record, prescription):
    for path in (
        "/medical-records",
        f"/medical-records/{record['id']}",
        "/prescriptions",
        f"/prescriptions/{prescription['id']}",
    ):
        receptionist.get(path, expect=403)


def test_admin_must_name_the_doctor(admin, doctor, patient):
    body = {"patient_id": patient["id"], "diagnosis": "Flu"}
    admin.post("/medical-records", body, expect=422)
    admin.post("/medical-records", body | {"doctor_id": 999}, expect=404)
    admin.post("/medical-records", body | {"doctor_id": doctor["id"]})


def test_doctors_write_only_their_own_entries(admin, doctor_login, make_doctor, patient):
    other = {
        "patient_id": patient["id"],
        "doctor_id": make_doctor("LIC-2")["id"],
        "diagnosis": "Flu",
    }
    doctor_login.post("/medical-records", other, expect=403)
    record = admin.post("/medical-records", other)
    doctor_login.put(f"/medical-records/{record['id']}", {"diagnosis": "x"}, expect=403)


def test_links_must_belong_to_the_same_patient(doctor_login, make_patient, record):
    stranger = make_patient()["id"]
    body = {"patient_id": stranger, "medical_record_id": record["id"], "items": [ITEM]}
    doctor_login.post("/prescriptions", body, expect=422)
    doctor_login.post("/prescriptions", body | {"medical_record_id": 999}, expect=404)


def test_prescription_crud(admin, nurse, doctor_login, record, prescription):
    path = f"/prescriptions/{prescription['id']}"
    assert prescription["items"] == [ITEM | {"instructions": None}]
    admin.delete(f"/medical-records/{record['id']}", expect=409)

    items = [ITEM | {"medicine_name": "Atorvastatin"}, ITEM]
    doctor_login.put(path, {"items": items})
    names = [item["medicine_name"] for item in nurse.get(path)["items"]]
    assert names == ["Atorvastatin", "Aspirin"]
    assert len(doctor_login.put(path, {"notes": "After food"})["items"]) == 2

    doctor_login.put(path, {"items": []}, expect=422)
    nurse.delete(path, expect=403)
    doctor_login.delete(path)
    nurse.get(path, expect=404)

import pytest


@pytest.fixture
def make_bill(receptionist, patient):
    def make(expect=201, **extra):
        body = {
            "patient_id": patient["id"],
            "items": [
                {"description": "Consultation", "unit_price": "500.00"},
                {"description": "Dressing", "quantity": 3, "unit_price": "33.35"},
            ],
            "discount": "50.05",
            "tax": "10.00",
        }
        return receptionist.post("/bills", body | extra, expect=expect)

    return make


def pay(api, bill, amount, expect=201):
    return api.post(
        f"/bills/{bill['id']}/payment", {"amount": amount, "method": "upi"}, expect=expect
    )


def test_totals_and_payments(receptionist, make_bill):
    bill = make_bill()
    assert bill["invoice_number"] == f"INV-{bill['id']:06d}"
    assert (bill["subtotal"], bill["total"]) == ("600.05", "560.00")
    assert (bill["status"], bill["balance_due"]) == ("unpaid", "560.00")

    partial = pay(receptionist, bill, "100.10")
    assert (partial["status"], partial["balance_due"]) == ("partially_paid", "459.90")
    assert partial["payments"][0]["received_by_id"] == receptionist.user.id

    pay(receptionist, bill, "459.91", expect=409)
    paid = pay(receptionist, bill, "459.90")
    assert (paid["status"], paid["balance_due"]) == ("paid", "0.00")
    pay(receptionist, bill, "0.01", expect=409)
    assert receptionist.get(f"/bills/{bill['id']}") == paid
    assert receptionist.get("/bills", status="paid")["total"] == 1


def test_edit_until_paid(receptionist, make_bill):
    bill = make_bill()
    path = f"/bills/{bill['id']}"
    items = [{"description": "Scan", "unit_price": "1000"}]
    updated = receptionist.put(path, {"items": items, "discount": "0"})
    assert updated["total"] == "1010.00"
    pay(receptionist, bill, "10")
    receptionist.put(path, {"tax": "0"}, expect=409)
    receptionist.put(path, {"status": "cancelled"}, expect=409)
    assert receptionist.put(path, {"notes": "Insurance claim"})["total"] == "1010.00"


def test_cancel(receptionist, make_bill):
    bill = make_bill()
    path = f"/bills/{bill['id']}"
    receptionist.put(path, {"status": "paid"}, expect=422)
    cancelled = receptionist.put(path, {"status": "cancelled"})
    assert (cancelled["status"], cancelled["balance_due"]) == ("cancelled", "0.00")
    pay(receptionist, bill, "1", expect=409)


def test_bad_amounts(receptionist, make_bill):
    make_bill(422, discount="600.06")
    make_bill(422, tax="-1")
    make_bill(422, items=[])
    make_bill(422, items=[{"description": "x", "unit_price": "1.001"}])
    make_bill(404, patient_id=999)
    bill = make_bill()
    for amount in ("0", "-5", "1.001"):
        pay(receptionist, bill, amount, expect=422)


def test_clinical_staff_cannot_see_bills(nurse, doctor_login, make_bill):
    bill = make_bill()
    for api in (nurse, doctor_login):
        api.get("/bills", expect=403)
        api.get(f"/bills/{bill['id']}", expect=403)
        pay(api, bill, "1", expect=403)

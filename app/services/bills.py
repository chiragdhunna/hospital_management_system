from sqlalchemy.orm import Session

from app.core.errors import ConflictError, InvalidError
from app.models import Bill, BillItem, Patient, Payment, User
from app.models.enums import BillStatus
from app.schemas.billing import BillCreate, BillItemIn, BillUpdate, PaymentCreate
from app.services.common import apply, check_links, get_or_404


def _items(items: list[BillItemIn]) -> list[BillItem]:
    return [BillItem(**item.model_dump()) for item in items]


def _recalculate(bill: Bill) -> None:
    if bill.discount > bill.subtotal:
        raise InvalidError("discount cannot be more than the subtotal")
    bill.total = bill.subtotal - bill.discount + bill.tax
    if bill.amount_paid >= bill.total:
        bill.status = BillStatus.PAID
    elif bill.amount_paid > 0:
        bill.status = BillStatus.PARTIALLY_PAID
    else:
        bill.status = BillStatus.UNPAID


def create(db: Session, data: BillCreate) -> Bill:
    get_or_404(db, Patient, data.patient_id)
    check_links(db, data.patient_id, data)
    bill = Bill(**data.model_dump(exclude={"items"}), items=_items(data.items))
    _recalculate(bill)
    db.add(bill)
    db.commit()
    return bill


def _get_open(db: Session, id: int) -> Bill:
    bill = get_or_404(db, Bill, id, lock=True)
    if bill.status == BillStatus.CANCELLED:
        raise ConflictError("Bill is cancelled")
    return bill


def update(db: Session, id: int, data: BillUpdate) -> Bill:
    bill = _get_open(db, id)
    if bill.payments and data.model_fields_set - {"notes"}:
        raise ConflictError("Only the notes can change once a payment has been recorded")
    check_links(db, bill.patient_id, data)
    apply(bill, data, exclude={"items", "status"})
    if data.items is not None:
        bill.items = _items(data.items)
    _recalculate(bill)
    if data.status is not None:
        bill.status = BillStatus.CANCELLED
    db.commit()
    return bill


def record_payment(db: Session, id: int, data: PaymentCreate, user: User) -> Bill:
    bill = _get_open(db, id)
    if data.amount > bill.balance_due:
        raise ConflictError(f"Payment is more than the balance due ({bill.balance_due:.2f})")
    bill.payments.append(Payment(**data.model_dump(), received_by_id=user.id))
    _recalculate(bill)
    db.commit()
    return bill

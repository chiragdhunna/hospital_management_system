from typing import Annotated

from fastapi import APIRouter

from app.api.deps import DbSession, FrontDesk, Paging, where
from app.models import Bill, User
from app.models.enums import BillStatus
from app.schemas.billing import BillCreate, BillRead, BillUpdate, PaymentCreate
from app.schemas.common import Id, Page
from app.services import bills
from app.services.common import get_or_404

router = APIRouter(prefix="/bills", tags=["Billing"], dependencies=[FrontDesk])


@router.post("", response_model=BillRead, status_code=201)
def create_bill(data: BillCreate, db: DbSession):
    return bills.create(db, data)


@router.get("", response_model=Page[BillRead])
def list_bills(
    db: DbSession,
    paging: Paging,
    patient_id: Id | None = None,
    status: BillStatus | None = None,
):
    filters = where({Bill.patient_id: patient_id, Bill.status: status})
    return paging.page(db, Bill, filters, Bill.id.desc())


@router.get("/{bill_id}", response_model=BillRead)
def get_bill(bill_id: Id, db: DbSession):
    return get_or_404(db, Bill, bill_id)


@router.put("/{bill_id}", response_model=BillRead)
def update_bill(bill_id: Id, data: BillUpdate, db: DbSession):
    """Correct or cancel a bill. Only its notes can change once a payment is recorded."""
    return bills.update(db, bill_id, data)


@router.post("/{bill_id}/payment", response_model=BillRead, status_code=201)
def record_payment(
    bill_id: Id, data: PaymentCreate, db: DbSession, user: Annotated[User, FrontDesk]
):
    """Record a full or partial payment."""
    return bills.record_payment(db, bill_id, data, user)

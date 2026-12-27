from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field

from app.models.enums import BillStatus, PaymentMethod
from app.schemas.common import Amount, AmountOut, Id, InputModel, LongText, OutputModel, ShortText


class BillItemIn(InputModel):
    description: Annotated[str, Field(min_length=1, max_length=200)]
    quantity: int = Field(default=1, ge=1, le=1000)
    unit_price: Amount


BillItems = Annotated[list[BillItemIn], Field(min_length=1, max_length=100)]


class BillCreate(InputModel):
    patient_id: Id
    appointment_id: Id | None = None
    admission_id: Id | None = None
    items: BillItems
    discount: Amount = Decimal("0")
    tax: Amount = Decimal("0")
    notes: LongText | None = None


class BillUpdate(InputModel):
    appointment_id: Id | None = None
    admission_id: Id | None = None
    items: BillItems = None
    discount: Amount = None
    tax: Amount = None
    notes: LongText | None = None
    # Other statuses follow from the payments, so they cannot be set by hand.
    status: Literal["cancelled"] = None


class PaymentCreate(InputModel):
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    method: PaymentMethod
    reference: ShortText | None = None


class BillItemRead(OutputModel):
    description: str
    quantity: int
    unit_price: AmountOut
    amount: AmountOut


class PaymentRead(OutputModel):
    id: int
    amount: AmountOut
    method: PaymentMethod
    reference: str | None
    received_by_id: int
    paid_at: datetime


class BillRead(OutputModel):
    id: int
    invoice_number: str
    patient_id: int
    appointment_id: int | None
    admission_id: int | None
    items: list[BillItemRead]
    payments: list[PaymentRead]
    subtotal: AmountOut
    discount: AmountOut
    tax: AmountOut
    total: AmountOut
    amount_paid: AmountOut
    balance_due: AmountOut
    status: BillStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime

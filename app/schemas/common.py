from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, PlainSerializer


class InputModel(BaseModel):
    """Base for request bodies: trims text and rejects unknown fields.

    In update schemas, a field typed without `None` may be left out but not set to null.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class OutputModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int


Name = Annotated[str, Field(min_length=1, max_length=120)]
ShortText = Annotated[str, Field(min_length=1, max_length=100)]
LongText = Annotated[str, Field(min_length=1, max_length=5000)]
Email = Annotated[EmailStr, AfterValidator(str.lower)]
Phone = Annotated[str, Field(pattern=r"^\+?[0-9][0-9 \-]{5,17}[0-9]$")]
Id = Annotated[int, Field(gt=0, le=2_147_483_647)]
Amount = Annotated[Decimal, Field(ge=0, le=1_000_000, decimal_places=2)]
AmountOut = Annotated[Decimal, PlainSerializer(lambda v: f"{v:.2f}", return_type=str)]

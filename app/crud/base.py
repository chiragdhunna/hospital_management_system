from collections.abc import Sequence

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.db.base import Base


def get[M: Base](db: Session, model: type[M], id: int, *, lock: bool = False) -> M | None:
    """Fetch by primary key; `lock` holds the row until the transaction ends."""
    if not lock:
        return db.get(model, id)
    return db.get(model, id, with_for_update=True, populate_existing=True)


def find[M: Base](db: Session, model: type[M], *filters: ColumnElement[bool]) -> M | None:
    """Return any one row that matches."""
    return db.scalars(select(model).where(*filters).limit(1)).first()


def paginate[M: Base](
    db: Session,
    model: type[M],
    filters: Sequence[ColumnElement[bool]],
    order_by: Sequence,
    limit: int,
    offset: int,
) -> tuple[Sequence[M], int]:
    total = db.scalar(select(func.count()).select_from(model).where(*filters))
    query = select(model).where(*filters).order_by(*order_by).limit(limit).offset(offset)
    return db.scalars(query).all(), total

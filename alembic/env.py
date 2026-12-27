from alembic import context
from sqlalchemy import Connection

import app.models  # noqa: F401  (registers the tables)
from app.db.base import Base
from app.db.session import engine
from app.db.types import Money, UTCDateTime


def render_item(kind, obj, _autogen_context):
    """Keep migrations independent of the application's own column types."""
    if kind == "type" and isinstance(obj, UTCDateTime):
        return "sa.DateTime(timezone=True)"
    if kind == "type" and isinstance(obj, Money):
        return "sa.Numeric(precision=14, scale=2).with_variant(sa.String(length=20), 'sqlite')"
    return False


def run(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_item=render_item,
        # SQLite can only alter a table by rebuilding it.
        render_as_batch=connection.dialect.name == "sqlite",
    )
    with context.begin_transaction():
        context.run_migrations()


# Tests pass their own connection; the command line uses DATABASE_URL.
if connection := context.config.attributes.get("connection"):
    run(connection)
else:
    with engine.connect() as connection:
        run(connection)

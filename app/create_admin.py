"""Create an admin account: python -m app.create_admin"""

import sys
from getpass import getpass

from pydantic import ValidationError

from app.core.errors import AppError
from app.db.session import SessionLocal
from app.models.enums import Role
from app.schemas.user import UserCreate
from app.services.auth import register


def main() -> None:
    email = input("Email: ")
    full_name = input("Full name: ")
    password = getpass("Password (at least 8 characters): ")
    if password != getpass("Repeat password: "):
        sys.exit("Passwords do not match")
    try:
        data = UserCreate(email=email, full_name=full_name, password=password, role=Role.ADMIN)
        with SessionLocal() as db:
            user = register(db, data)
    except ValidationError as exc:
        sys.exit("\n".join(f"{e['loc'][0]}: {e['msg']}" for e in exc.errors()))
    except AppError as exc:
        sys.exit(exc.detail)
    print(f"Created admin {user.email}")


if __name__ == "__main__":
    main()

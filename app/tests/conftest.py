"""Tests use in-memory SQLite, or the empty database named by TEST_DATABASE_URL."""

import os

os.environ["SECRET_KEY"] = "test-only-secret-key-that-is-long-enough"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["HOSPITAL_TIMEZONE"] = "Asia/Kolkata"

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.session import build_engine, get_db
from app.main import app as fastapi_app
from app.models import User
from app.models.enums import Role

PASSWORD = "correct-horse-battery"
_HASH = hash_password(PASSWORD)


@pytest.fixture(scope="session")
def engine():
    url = os.environ.get("TEST_DATABASE_URL")
    engine = build_engine(url) if url else build_engine("sqlite://", poolclass=StaticPool)
    yield engine
    engine.dispose()


@pytest.fixture
def tables(engine):
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


class Api:
    """HTTP client signed in as one user, with helpers that expect success."""

    def __init__(self, client: TestClient, user: User):
        self.client, self.user = client, user
        self.headers = {"Authorization": f"Bearer {create_access_token(user.id)[0]}"}

    def request(self, method: str, path: str, expect: int, json=None, **params):
        response = self.client.request(
            method, path, json=json, params=params, headers=self.headers
        )
        assert response.status_code == expect, response.text
        return response.json() if response.content else None

    def get(self, path, expect=200, **params):
        return self.request("GET", path, expect, **params)

    def post(self, path, json=None, expect=201):
        return self.request("POST", path, expect, json)

    def put(self, path, json, expect=200):
        return self.request("PUT", path, expect, json)

    def delete(self, path, expect=204):
        return self.request("DELETE", path, expect)


@pytest.fixture
def client(tables):
    def override():
        with Session(tables, expire_on_commit=False) as db:
            yield db

    fastapi_app.dependency_overrides[get_db] = override
    yield TestClient(fastapi_app)
    fastapi_app.dependency_overrides.clear()


@pytest.fixture
def sign_in(client, tables):
    def make(role: Role, email: str | None = None) -> Api:
        with Session(tables, expire_on_commit=False) as db:
            user = User(
                email=email or f"{role}@example.com",
                full_name=f"Test {role}",
                role=role,
                hashed_password=_HASH,
            )
            db.add(user)
            db.commit()
        return Api(client, user)

    return make


@pytest.fixture
def admin(sign_in):
    return sign_in(Role.ADMIN)


@pytest.fixture
def receptionist(sign_in):
    return sign_in(Role.RECEPTIONIST)


@pytest.fixture
def nurse(sign_in):
    return sign_in(Role.NURSE)


@pytest.fixture
def department(admin):
    return admin.post("/departments", {"name": "Cardiology"})


@pytest.fixture
def make_doctor(admin, department):
    def make(license_number: str = "LIC-1", **extra):
        body = {
            "full_name": "Asha Rao",
            "department_id": department["id"],
            "phone": "+91 98765 43210",
            "specialization": "Cardiology",
            "qualification": "MBBS, MD",
            "license_number": license_number,
            "consultation_fee": "500.00",
        }
        return admin.post("/doctors", body | extra)

    return make


@pytest.fixture
def doctor(make_doctor):
    return make_doctor()


@pytest.fixture
def doctor_login(sign_in, admin, doctor):
    """The account of `doctor`."""
    api = sign_in(Role.DOCTOR)
    admin.put(f"/doctors/{doctor['id']}", {"user_id": api.user.id})
    return api


@pytest.fixture
def make_patient(admin):
    def make(**extra):
        body = {
            "full_name": "Ravi Kumar",
            "date_of_birth": "1990-05-01",
            "gender": "male",
            "phone": "9876500000",
        }
        return admin.post("/patients", body | extra)

    return make


@pytest.fixture
def patient(make_patient):
    return make_patient()


@pytest.fixture
def tomorrow():
    """Tomorrow at 05:00 UTC, which is 10:30 in the test hospital's time zone."""
    day = datetime.now(UTC) + timedelta(days=1)
    return day.replace(hour=5, minute=0, second=0, microsecond=0)

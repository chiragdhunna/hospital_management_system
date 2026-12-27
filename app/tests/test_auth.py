from datetime import timedelta

import jwt
import pytest
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.time import utcnow
from app.models import User
from app.tests.conftest import PASSWORD

NEW_USER = {
    "email": "New.Nurse@Example.com",
    "full_name": "New Nurse",
    "password": "a-long-password",
    "role": "nurse",
}


def login(client, email, password):
    return client.post("/auth/login", data={"username": email, "password": password})


def test_register_login_me_logout(client, admin):
    created = admin.post("/auth/register", NEW_USER)
    assert created["email"] == "new.nurse@example.com"
    assert "password" not in str(created)

    response = login(client, "NEW.nurse@example.com", NEW_USER["password"])
    assert response.status_code == 200
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    assert client.get("/auth/me", headers=headers).json()["id"] == created["id"]

    assert client.post("/auth/logout", headers=headers).status_code == 204
    assert client.get("/auth/me", headers=headers).status_code == 401


def test_logout_leaves_other_sessions_alone(client, admin):
    tokens = [
        login(client, "admin@example.com", PASSWORD).json()["access_token"] for _ in range(2)
    ]
    first, second = ({"Authorization": f"Bearer {t}"} for t in tokens)
    client.post("/auth/logout", headers=first)
    assert client.get("/auth/me", headers=second).status_code == 200


def test_register_is_admin_only(client, receptionist):
    receptionist.post("/auth/register", NEW_USER, expect=403)
    assert client.post("/auth/register", json=NEW_USER).status_code == 401


def test_register_rejects_duplicates_and_bad_input(admin):
    admin.post("/auth/register", NEW_USER)
    admin.post("/auth/register", NEW_USER | {"email": "new.nurse@example.com"}, expect=409)
    admin.post("/auth/register", NEW_USER | {"password": "short"}, expect=422)
    admin.post("/auth/register", NEW_USER | {"role": "owner"}, expect=422)


def test_login_failures_look_the_same(client, admin):
    wrong = login(client, "admin@example.com", "wrong-password")
    unknown = login(client, "nobody@example.com", PASSWORD)
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_inactive_user_is_locked_out(client, admin, tables):
    with Session(tables) as db:
        db.get(User, admin.user.id).is_active = False
        db.commit()
    assert login(client, "admin@example.com", PASSWORD).status_code == 401
    admin.get("/auth/me", expect=401)


@pytest.mark.parametrize(
    "changes, key",
    [
        ({"exp": utcnow() - timedelta(minutes=1)}, None),
        ({}, "another-secret-key-that-is-long-enough"),
        ({"sub": "not-a-number"}, None),
        ({"sub": "999999"}, None),
        ({"jti": None}, None),
    ],
)
def test_bad_tokens_are_rejected(client, admin, changes, key):
    claims = {
        "sub": str(admin.user.id),
        "jti": "abc",
        "exp": utcnow() + timedelta(minutes=5),
    } | changes
    claims = {k: v for k, v in claims.items() if v is not None}
    token = jwt.encode(claims, key or get_settings().secret_key, algorithm="HS256")
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_every_route_except_login_and_status_needs_a_token(client):
    schema = client.get("/openapi.json").json()
    checked = 0
    for path, operations in schema["paths"].items():
        for method in operations:
            if path in ("/", "/auth/login"):
                continue
            url = path.replace("{", "").replace("}", "")
            assert client.request(method, url).status_code == 401, f"{method} {path}"
            checked += 1
    assert checked == 43

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine, select
from sqlmodel.pool import StaticPool

from auth.auth import hash_token, password_hash, utc_now
from db.database import get_session
from main import app
from models import Element, LoginSession, User

ORIGIN = "http://localhost:5173"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AUTH_ALLOWED_ORIGINS", ORIGIN)
    monkeypatch.setenv("AUTH_COOKIE_SECURE", "false")
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(User(username="admin", password_hash=password_hash.hash("correct-password")))
        session.commit()

    def test_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = test_session
    with TestClient(app, headers={"origin": ORIGIN}) as test_client:
        yield test_client, engine
    app.dependency_overrides.clear()
    engine.dispose()


def login(client, username="admin", password="correct-password"):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def test_login_protection_and_logout(client):
    test_client, engine = client
    assert test_client.get("/api/auth/me").status_code == 401
    assert test_client.get("/api/elements/").status_code == 401
    assert login(test_client, password="wrong").status_code == 401
    assert login(test_client, username="missing").status_code == 401

    response = login(test_client)
    assert response.status_code == 200
    assert response.json() == {"username": "admin"}
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "SameSite=strict" in response.headers["set-cookie"]
    assert response.headers["cache-control"] == "no-store"
    token = test_client.cookies["session"]
    with Session(engine) as session:
        stored = session.exec(select(LoginSession)).one()
        assert stored.token_hash == hash_token(token)
        assert stored.token_hash != token

    assert test_client.get("/api/auth/me").json() == {"username": "admin"}
    assert test_client.get("/api/elements/").json() == {"elements": []}
    assert test_client.post("/api/auth/logout").status_code == 204
    assert test_client.get("/api/auth/me").status_code == 401
    test_client.cookies.set("session", token)
    assert test_client.get("/api/auth/me").status_code == 401


def test_origin_check_blocks_login_and_logout(client):
    test_client, _ = client
    credentials = {"username": "admin", "password": "correct-password"}
    assert test_client.post(
        "/api/auth/login", json=credentials, headers={"origin": "https://evil.example"}
    ).status_code == 403
    assert login(test_client).status_code == 200
    assert test_client.post(
        "/api/auth/logout", headers={"origin": "https://evil.example"}
    ).status_code == 403
    assert test_client.get("/api/auth/me").status_code == 200


def test_expired_or_disabled_users_cannot_access_api(client):
    test_client, engine = client
    assert login(test_client).status_code == 200
    with Session(engine) as session:
        stored = session.exec(select(LoginSession)).one()
        stored.expires_at = utc_now() - timedelta(seconds=1)
        session.add(stored)
        session.commit()
    assert test_client.get("/api/auth/me").status_code == 401
    assert login(test_client).status_code == 200
    with Session(engine) as session:
        user = session.exec(select(User)).one()
        user.is_active = False
        session.add(user)
        session.commit()
    assert test_client.get("/api/elements/").status_code == 401
    assert login(test_client).status_code == 401


def test_login_rotates_existing_session(client):
    test_client, engine = client
    assert login(test_client).status_code == 200
    old_token = test_client.cookies["session"]
    assert login(test_client).status_code == 200
    assert test_client.cookies["session"] != old_token
    with Session(engine) as session:
        assert session.get(LoginSession, hash_token(old_token)) is None


def test_create_element_uses_database_session(client):
    test_client, engine = client
    assert test_client.post("/api/elements/create/", json={"name": "Example"}).status_code == 401
    assert login(test_client).status_code == 200
    response = test_client.post(
        "/api/elements/create/", json={"name": "Example", "description": "A test element"}
    )
    assert response.status_code == 201
    element = response.json()["element"]
    assert element["id"] is not None
    with Session(engine) as session:
        saved = session.get(Element, element["id"])
        assert saved is not None
        assert saved.name == "Example"
        assert saved.description == "A test element"


def test_element_request_validation_and_update(client):
    test_client, engine = client
    assert login(test_client).status_code == 200
    response = test_client.post("/api/elements/create/", json={"name": "Example"})
    assert response.status_code == 201
    element_id = response.json()["element"]["id"]
    assert response.json()["element"]["description"] is None

    updated = test_client.put(
        f"/api/elements/update/{element_id}",
        json={"name": "Updated", "description": "New description"},
    )
    assert updated.status_code == 200
    with Session(engine) as session:
        saved = session.get(Element, element_id)
        assert saved is not None
        assert (saved.name, saved.description) == ("Updated", "New description")

    for data in ({"description": "Missing name"}, {"name": "x" * 101},
                 {"name": "Valid", "description": "x" * 256}):
        assert test_client.post("/api/elements/create/", json=data).status_code == 422
        assert test_client.put(f"/api/elements/update/{element_id}", json=data).status_code == 422
    with Session(engine) as session:
        saved = session.get(Element, element_id)
        assert saved is not None
        assert (saved.name, saved.description) == ("Updated", "New description")

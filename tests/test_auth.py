from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, delete, select
from sqlalchemy.orm import Session

from app.config import JWT_ALGORITHM, JWT_SECRET_KEY
from app.db.database import Base, get_session
from app.db.models import UserRow
from app.main import create_app
from app.security import hash_password


@pytest.fixture
def auth_context(tmp_path: Path) -> Iterator[tuple[TestClient, Engine]]:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'auth-test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)

    def override_session() -> Iterator[Session]:
        session = Session(engine)
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    with Session(engine) as session:
        session.add_all(
            [
                UserRow(
                    username="admin",
                    hashed_password=hash_password("admin-test-password"),
                    role="admin",
                    is_active=True,
                ),
                UserRow(
                    username="viewer",
                    hashed_password=hash_password("viewer-test-password"),
                    role="viewer",
                    is_active=True,
                ),
                UserRow(
                    username="malformed",
                    hashed_password="not-a-valid-hash",
                    role="viewer",
                    is_active=True,
                ),
            ]
        )
        session.commit()

    app = create_app()
    app.dependency_overrides[get_session] = override_session
    try:
        with TestClient(app) as client:
            yield client, engine
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def get_token(client: TestClient, username: str, password: str) -> str:
    response = client.post(
        "/auth/login", json={"username": username, "password": password}
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def make_device(device_id: str = "AUTH-101") -> dict[str, str]:
    return {
        "device_id": device_id,
        "name": "Auth Test Router",
        "device_type": "router",
        "ip_address": "192.168.10.101",
        "status": "online",
    }


def test_health_login_profile_and_protected_reads(auth_context) -> None:
    client, _ = auth_context
    assert client.get("/health").status_code == 200

    unauthorized = client.get("/devices")
    assert unauthorized.status_code == 401
    assert unauthorized.headers["WWW-Authenticate"] == "Bearer"
    assert client.get("/auth/me").status_code == 401

    token = get_token(client, "admin", "admin-test-password")
    headers = bearer(token)
    assert client.get("/devices", headers=headers).status_code == 200
    profile = client.get("/auth/me", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["username"] == "admin"
    assert profile.json()["role"] == "admin"
    assert profile.json()["created_at"].endswith("Z")
    assert "hashed_password" not in profile.json()
    assert "password" not in profile.json()


def test_invalid_and_malformed_credentials_return_generic_401(auth_context) -> None:
    client, _ = auth_context
    for username, password in (
        ("missing", "wrong-password"),
        ("admin", "wrong-password"),
        ("malformed", "some-password"),
    ):
        response = client.post(
            "/auth/login", json={"username": username, "password": password}
        )
        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid username or password"
        assert response.headers["WWW-Authenticate"] == "Bearer"


def test_token_expiry_tampering_and_required_claims(auth_context) -> None:
    client, _ = auth_context
    current_time = datetime.now(timezone.utc)
    expired = jwt.encode(
        {
            "sub": "admin",
            "iat": current_time - timedelta(minutes=2),
            "exp": current_time - timedelta(minutes=1),
        },
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )
    missing_claim = jwt.encode(
        {"sub": "admin", "iat": current_time},
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )
    unsupported_algorithm = jwt.encode(
        {
            "sub": "admin",
            "iat": current_time,
            "exp": current_time + timedelta(minutes=5),
        },
        JWT_SECRET_KEY,
        algorithm="HS512",
    )
    valid = get_token(client, "admin", "admin-test-password")
    tampered = valid[:-1] + ("a" if valid[-1] != "a" else "b")

    for token in (expired, missing_claim, unsupported_algorithm, tampered):
        response = client.get("/auth/me", headers=bearer(token))
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"


def test_active_user_is_rechecked_for_each_request(auth_context) -> None:
    client, engine = auth_context
    token = get_token(client, "admin", "admin-test-password")
    with Session(engine) as session:
        user = session.scalar(select(UserRow).where(UserRow.username == "admin"))
        assert user is not None
        user.is_active = False
        session.commit()

    response = client.get("/auth/me", headers=bearer(token))
    assert response.status_code == 401
    assert client.post(
        "/auth/login", json={"username": "admin", "password": "admin-test-password"}
    ).status_code == 401


def test_deleted_user_token_is_rejected(auth_context) -> None:
    client, engine = auth_context
    token = get_token(client, "viewer", "viewer-test-password")
    with Session(engine) as session:
        session.execute(delete(UserRow).where(UserRow.username == "viewer"))
        session.commit()

    response = client.get("/auth/me", headers=bearer(token))
    assert response.status_code == 401


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("get", "/devices", None),
        ("get", "/devices/summary", None),
        ("get", "/devices/AUTH-101", None),
        ("get", "/devices/AUTH-101/probe", None),
        ("get", "/alerts", None),
        ("get", "/analytics/devices", None),
        ("post", "/devices", {"device_id": "X", "name": "x", "device_type": "router", "ip_address": "10.0.0.1", "status": "online"}),
        ("patch", "/devices/AUTH-101/status", {"status": "offline"}),
    ],
)
def test_data_routes_reject_missing_bearer_token(
    auth_context, method: str, path: str, body: dict[str, str] | None
) -> None:
    client, _ = auth_context
    response = client.request(method, path, json=body)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_admin_can_write_and_viewer_can_only_read(auth_context) -> None:
    client, _ = auth_context
    admin_headers = bearer(get_token(client, "admin", "admin-test-password"))
    viewer_headers = bearer(get_token(client, "viewer", "viewer-test-password"))

    assert client.get("/devices", headers=viewer_headers).status_code == 200
    assert client.get("/alerts", headers=viewer_headers).status_code == 200
    assert client.get("/analytics/devices", headers=viewer_headers).status_code == 200

    created = client.post("/devices", json=make_device(), headers=admin_headers)
    assert created.status_code == 201
    assert client.post(
        "/devices", json=make_device("AUTH-102"), headers=viewer_headers
    ).status_code == 403
    assert client.patch(
        "/devices/AUTH-101/status",
        json={"status": "offline"},
        headers=viewer_headers,
    ).status_code == 403
    updated = client.patch(
        "/devices/AUTH-101/status",
        json={"status": "offline"},
        headers=admin_headers,
    )
    assert updated.status_code == 200


def test_validation_error_does_not_echo_password_input(auth_context) -> None:
    client, _ = auth_context
    too_long_password = "p" * 129
    response = client.post(
        "/auth/login",
        json={"username": "admin", "password": too_long_password},
    )

    assert response.status_code == 422
    assert too_long_password not in response.text


def test_cors_is_restricted_and_security_headers_are_present(auth_context) -> None:
    client, _ = auth_context
    allowed_origin = "http://localhost:5173"
    preflight = client.options(
        "/auth/login",
        headers={
            "Origin": allowed_origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["Access-Control-Allow-Origin"] == allowed_origin

    denied = client.get("/health", headers={"Origin": "https://untrusted.example"})
    assert "Access-Control-Allow-Origin" not in denied.headers
    assert denied.headers["X-Content-Type-Options"] == "nosniff"
    assert denied.headers["X-Frame-Options"] == "DENY"
    assert denied.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
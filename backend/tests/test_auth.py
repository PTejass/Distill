import json
import uuid
from collections.abc import Generator

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.core.db import Base, get_db
from app.main import create_app
from app.services.supabase_auth import SupabaseAuthVerifier


def _make_mock_transport() -> httpx.MockTransport:
    """Create a stateful mock Supabase GoTrue transport for auth tests."""
    users_by_email: dict[str, dict[str, str]] = {}
    tokens_by_value: dict[str, dict[str, str]] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        query = request.url.query.decode("utf-8") if request.url.query else ""
        full_path = f"{path}?{query}" if query else path

        if request.method == "POST" and path == "/auth/v1/signup":
            body = json.loads(request.content.decode("utf-8"))
            email = body["email"].lower()
            if email in users_by_email:
                return httpx.Response(
                    422,
                    json={"error_code": "user_already_exists", "msg": "User already registered"},
                )
            user_id = str(uuid.uuid4())
            token = f"tok-{user_id}"
            users_by_email[email] = {
                "id": user_id,
                "email": email,
                "password": body["password"],
            }
            tokens_by_value[token] = {"id": user_id, "email": email}
            return httpx.Response(
                200,
                json={
                    "access_token": token,
                    "expires_in": 3600,
                    "user": {"id": user_id, "email": email},
                },
            )

        if request.method == "POST" and full_path == "/auth/v1/token?grant_type=password":
            body = json.loads(request.content.decode("utf-8"))
            email = body["email"].lower()
            record = users_by_email.get(email)
            if not record or record["password"] != body["password"]:
                return httpx.Response(
                    400,
                    json={
                        "error_code": "invalid_credentials",
                        "error_description": "Invalid login credentials",
                    },
                )
            token = f"tok-{record['id']}"
            tokens_by_value[token] = {"id": record["id"], "email": email}
            return httpx.Response(
                200,
                json={
                    "access_token": token,
                    "expires_in": 3600,
                    "user": {"id": record["id"], "email": email},
                },
            )

        if request.method == "GET" and path == "/auth/v1/user":
            auth = request.headers.get("Authorization", "")
            token = auth.removeprefix("Bearer ").strip()
            user = tokens_by_value.get(token)
            if not user:
                return httpx.Response(401, json={"msg": "Invalid token"})
            return httpx.Response(200, json=user)

        if request.method == "POST" and path == "/auth/v1/logout":
            return httpx.Response(204)

        return httpx.Response(404, json={"msg": "Not found"})

    return httpx.MockTransport(handler)


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient backed by in-memory SQLite and mocked Supabase."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    app = create_app()
    test_settings = Settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_ANON_KEY="test-anon-key",
        COOKIE_SECURE=False,
    )
    app.state.auth_verifier = SupabaseAuthVerifier(
        test_settings, transport=_make_mock_transport()
    )

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client


def test_signup_normalizes_email_and_sets_cookie(client: TestClient) -> None:
    res = client.post("/auth/signup", json={"email": "Alex@Example.com", "password": "Password123"})
    assert res.status_code == 201
    data = res.json()
    assert data["user"]["email"] == "alex@example.com"
    assert data["requires_email_confirmation"] is False
    assert "access_token" in res.cookies


def test_signup_duplicate_returns_409(client: TestClient) -> None:
    payload = {"email": "dup@example.com", "password": "Password123"}
    assert client.post("/auth/signup", json=payload).status_code == 201
    dup_res = client.post("/auth/signup", json=payload)
    assert dup_res.status_code == 409


def test_signup_validation_errors(client: TestClient) -> None:
    assert client.post("/auth/signup", json={"email": "not-an-email", "password": "Password123"}).status_code == 422
    assert client.post("/auth/signup", json={"email": "short@example.com", "password": "123"}).status_code == 422


def test_login_wrong_password_returns_401(client: TestClient) -> None:
    client.post("/auth/signup", json={"email": "user@example.com", "password": "Password123"})
    client.cookies.clear()
    bad_res = client.post("/auth/login", json={"email": "user@example.com", "password": "WrongPassword"})
    assert bad_res.status_code == 401


def test_me_and_logout_flow(client: TestClient) -> None:
    assert client.get("/auth/me").status_code == 401

    client.post("/auth/signup", json={"email": "me@example.com", "password": "Password123"})
    me_res = client.get("/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "me@example.com"

    logout_res = client.post("/auth/logout")
    assert logout_res.status_code == 204
    assert client.get("/auth/me").status_code == 401

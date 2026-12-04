import json
import uuid
from collections.abc import Generator

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.core.db import Base, get_db
from app.core.rate_limit import limiter
from app.main import create_app
from app.models import Analysis, Submission, SubmissionItem
from app.services.ai_service import AITimeoutError, AIUnavailableError
from app.services.supabase_auth import SupabaseAuthVerifier


def _make_valid_texts(prefix: str = "topic") -> list[str]:
    return [" ".join(f"{prefix}{i}_{w}" for w in range(160)) for i in range(1, 11)]


class _MockAIService:
    def __init__(self, outcome: str | Exception = "Themes: clarity. Tone: calm. Takeaway: focus.") -> None:
        self.outcome = outcome
        self.calls = 0

    async def analyze(self, texts: list[str]) -> tuple[str, str]:
        self.calls += 1
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome, "gemini-3.5-flash-lite"


def _make_mock_auth_transport() -> httpx.MockTransport:
    users_by_email: dict[str, dict[str, str]] = {}
    tokens: dict[str, dict[str, str]] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if request.method == "POST" and path == "/auth/v1/signup":
            body = json.loads(request.content.decode("utf-8"))
            email = body["email"].lower()
            uid = str(uuid.uuid4())
            tok = f"tok-{uid}"
            users_by_email[email] = {"id": uid, "email": email}
            tokens[tok] = {"id": uid, "email": email}
            return httpx.Response(
                200,
                json={"access_token": tok, "expires_in": 3600, "user": {"id": uid, "email": email}},
            )
        if request.method == "GET" and path == "/auth/v1/user":
            tok = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
            user = tokens.get(tok)
            if not user:
                return httpx.Response(401, json={"msg": "Invalid token"})
            return httpx.Response(200, json=user)
        return httpx.Response(404)

    return httpx.MockTransport(handler)


@pytest.fixture()
def env_client() -> Generator[tuple[TestClient, sessionmaker, _MockAIService], None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    limiter.reset()
    app = create_app()
    test_settings = Settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_ANON_KEY="test-anon-key",
        COOKIE_SECURE=False,
        RATE_LIMIT_SUBMIT="5/hour",
    )
    app.state.auth_verifier = SupabaseAuthVerifier(
        test_settings, transport=_make_mock_auth_transport()
    )
    mock_ai = _MockAIService()
    app.state.ai_service = mock_ai

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSession, mock_ai


def _signup_user(client: TestClient, email: str) -> None:
    res = client.post("/auth/signup", json={"email": email, "password": "Password123"})
    assert res.status_code == 201


def test_submissions_require_auth(env_client: tuple[TestClient, sessionmaker, _MockAIService]) -> None:
    client, _, _ = env_client
    assert client.post("/submissions", json={"texts": _make_valid_texts()}).status_code == 401
    assert client.get("/submissions").status_code == 401
    assert client.get(f"/submissions/{uuid.uuid4()}").status_code == 401


def test_submissions_validation_errors(env_client: tuple[TestClient, sessionmaker, _MockAIService]) -> None:
    client, _, _ = env_client
    _signup_user(client, "val@example.com")

    # 9 items
    assert client.post("/submissions", json={"texts": _make_valid_texts()[:9]}).status_code == 422
    # 11 items
    assert client.post("/submissions", json={"texts": _make_valid_texts() + ["x " * 160]}).status_code == 422

    # Item 3 has 149 words -> 422 mentioning Text 3
    bad_short = _make_valid_texts()
    bad_short[2] = " ".join(["word"] * 149)
    res_short = client.post("/submissions", json={"texts": bad_short})
    assert res_short.status_code == 422
    assert "Text 3" in res_short.text

    # Item 4 has 251 words -> 422
    bad_long = _make_valid_texts()
    bad_long[3] = " ".join(["word"] * 251)
    assert client.post("/submissions", json={"texts": bad_long}).status_code == 422

    # Over max chars
    bad_chars = _make_valid_texts()
    bad_chars[0] = "a" * 10_001
    assert client.post("/submissions", json={"texts": bad_chars}).status_code == 422


def test_create_submission_and_cache_hit(
    env_client: tuple[TestClient, sessionmaker, _MockAIService],
) -> None:
    client, TestingSession, mock_ai = env_client
    _signup_user(client, "cache@example.com")

    texts = _make_valid_texts("alpha")
    res1 = client.post("/submissions", json={"texts": texts})
    assert res1.status_code == 201
    data1 = res1.json()
    assert len(data1["items"]) == 10
    assert [it["position"] for it in data1["items"]] == list(range(1, 11))
    assert data1["analysis"]["word_count"] <= 100
    assert mock_ai.calls == 1

    # Same 10 texts again -> cache hit (AI not called), new submission created
    res2 = client.post("/submissions", json={"texts": texts})
    assert res2.status_code == 201
    assert res2.json()["id"] != data1["id"]
    assert res2.json()["analysis"]["analysis_text"] == data1["analysis"]["analysis_text"]
    assert mock_ai.calls == 1

    with TestingSession() as db:
        assert db.execute(select(func.count(Submission.id))).scalar_one() == 2
        assert db.execute(select(func.count(SubmissionItem.id))).scalar_one() == 20
        assert db.execute(select(func.count(Analysis.id))).scalar_one() == 2


def test_ai_failure_stores_nothing(
    env_client: tuple[TestClient, sessionmaker, _MockAIService],
) -> None:
    client, TestingSession, mock_ai = env_client
    _signup_user(client, "fail@example.com")

    mock_ai.outcome = AIUnavailableError("AI down")
    res_503 = client.post("/submissions", json={"texts": _make_valid_texts("fail1")})
    assert res_503.status_code == 503

    mock_ai.outcome = AITimeoutError("Timed out")
    res_504 = client.post("/submissions", json={"texts": _make_valid_texts("fail2")})
    assert res_504.status_code == 504

    with TestingSession() as db:
        assert db.execute(select(func.count(Submission.id))).scalar_one() == 0
        assert db.execute(select(func.count(SubmissionItem.id))).scalar_one() == 0
        assert db.execute(select(func.count(Analysis.id))).scalar_one() == 0


def test_history_pagination_and_ownership_404(
    env_client: tuple[TestClient, sessionmaker, _MockAIService],
) -> None:
    client, _, _ = env_client

    _signup_user(client, "owner@example.com")
    sub1 = client.post("/submissions", json={"texts": _make_valid_texts("one")}).json()["id"]
    sub2 = client.post("/submissions", json={"texts": _make_valid_texts("two")}).json()["id"]

    list_res = client.get("/submissions?limit=1&offset=0")
    assert list_res.status_code == 200
    body = list_res.json()
    assert body["total"] == 2
    assert len(body["items"]) == 1
    assert body["items"][0]["id"] == sub2  # newest first

    detail_res = client.get(f"/submissions/{sub1}")
    assert detail_res.status_code == 200
    assert [it["position"] for it in detail_res.json()["items"]] == list(range(1, 11))

    # Another user gets 404, never 403
    client.cookies.clear()
    _signup_user(client, "other@example.com")
    assert client.get(f"/submissions/{sub1}").status_code == 404
    assert client.get("/submissions").json()["total"] == 0


def test_rate_limit_429(
    env_client: tuple[TestClient, sessionmaker, _MockAIService],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, _, _ = env_client
    _signup_user(client, "limit@example.com")

    from app.core.config import get_settings

    monkeypatch.setenv("RATE_LIMIT_SUBMIT", "2/minute")
    get_settings.cache_clear()
    try:
        assert client.post("/submissions", json={"texts": _make_valid_texts("r1")}).status_code == 201
        assert client.post("/submissions", json={"texts": _make_valid_texts("r2")}).status_code == 201
        res_429 = client.post("/submissions", json={"texts": _make_valid_texts("r3")})
        assert res_429.status_code == 429
    finally:
        get_settings.cache_clear()

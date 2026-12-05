import json
import uuid
from collections.abc import AsyncIterator, Generator
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.rate_limit import limiter
from app.main import create_app
from app.services.ai_service import AITimeoutError, AIUnavailableError
from app.services.supabase_auth import SupabaseAuthVerifier
from app.services.supabase_rest import SupabaseRestClient


def _make_valid_texts(prefix: str = "topic") -> list[str]:
    return [" ".join(f"{prefix}{i}_{w}" for w in range(160)) for i in range(1, 11)]


class _MockAIService:
    def __init__(
        self,
        title: str = "Systems Clarity Synthesis",
        genre: str = "general",
        outcome: str | Exception = "Themes: clarity. Tone: calm. Takeaway: focus.",
    ) -> None:
        self.title = title
        self.genre = genre
        self.outcome = outcome
        self.calls = 0

    async def analyze(self, texts: list[str]) -> tuple[str, str, str, str]:
        self.calls += 1
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.title, self.genre, self.outcome, "gemini-3.5-flash-lite"

    async def stream_analyze(self, texts: list[str]) -> AsyncIterator[tuple[str, Any]]:
        self.calls += 1
        if isinstance(self.outcome, Exception):
            raise self.outcome
        yield ("chunk", f"TITLE: {self.title}\nGENRE: {self.genre}\n")
        yield ("chunk", self.outcome)
        yield ("result", (self.title, self.genre, self.outcome, "gemini-3.5-flash-lite"))


class _InMemorySupabaseStore:
    """In-memory store backing MockTransport for PostgREST + Auth tests."""

    def __init__(self) -> None:
        self.tokens: dict[str, dict[str, str]] = {}
        self.public_users: dict[str, dict[str, str]] = {}
        self.submissions: list[dict[str, Any]] = []
        self._tick = 0

    def next_timestamp(self) -> str:
        self._tick += 1
        return (datetime(2026, 12, 4, tzinfo=timezone.utc) + timedelta(seconds=self._tick)).isoformat()


def _make_mock_transport(store: _InMemorySupabaseStore) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)

        if request.method == "POST" and path == "/auth/v1/signup":
            body = json.loads(request.content.decode("utf-8"))
            email = body["email"].lower()
            uid = str(uuid.uuid4())
            tok = f"tok-{uid}"
            store.tokens[tok] = {"id": uid, "email": email}
            return httpx.Response(
                200,
                json={"access_token": tok, "expires_in": 3600, "user": {"id": uid, "email": email}},
            )

        if request.method == "GET" and path == "/auth/v1/user":
            tok = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
            user = store.tokens.get(tok)
            if not user:
                return httpx.Response(401, json={"msg": "Invalid token"})
            return httpx.Response(200, json=user)

        if request.method == "POST" and path == "/rest/v1/users":
            body = json.loads(request.content.decode("utf-8"))
            uid = body["id"]
            row = store.public_users.get(uid) or {
                "id": uid,
                "email": body["email"],
                "created_at": store.next_timestamp(),
            }
            store.public_users[uid] = row
            return httpx.Response(201, json=[row])

        if request.method == "POST" and path == "/rest/v1/rpc/create_submission_with_analysis":
            body = json.loads(request.content.decode("utf-8"))
            now = store.next_timestamp()
            sub_id = str(uuid.uuid4())
            ana_id = str(uuid.uuid4())
            record = {
                "id": sub_id,
                "user_id": body["p_user_id"],
                "content_hash": body["p_content_hash"],
                "created_at": now,
                "analysis": {
                    "id": ana_id,
                    "title": body.get("p_title"),
                    "genre": body.get("p_genre", "general"),
                    "analysis_text": body["p_analysis_text"],
                    "word_count": body["p_word_count"],
                    "model_used": body["p_model_used"],
                    "created_at": now,
                },
                "items": sorted(body["p_items"], key=lambda x: x["position"]),
            }
            store.submissions.append(record)
            return httpx.Response(
                200,
                json={
                    "id": record["id"],
                    "created_at": record["created_at"],
                    "analysis": record["analysis"],
                    "items": record["items"],
                },
            )

        if request.method == "GET" and path == "/rest/v1/submissions":
            # Cache lookup by content_hash
            if "content_hash" in params:
                target_hash = params["content_hash"].removeprefix("eq.")
                matches = [s for s in reversed(store.submissions) if s["content_hash"] == target_hash]
                if not matches:
                    return httpx.Response(200, json=[])
                latest = matches[0]
                return httpx.Response(200, json=[{"analyses": latest["analysis"]}])

            # Single submission detail by id + user_id
            if "id" in params:
                target_id = params["id"].removeprefix("eq.")
                target_uid = params["user_id"].removeprefix("eq.")
                match = next(
                    (s for s in store.submissions if s["id"] == target_id and s["user_id"] == target_uid),
                    None,
                )
                if not match:
                    return httpx.Response(200, json=[])
                return httpx.Response(
                    200,
                    json=[
                        {
                            "id": match["id"],
                            "created_at": match["created_at"],
                            "analysis": match["analysis"],
                            "items": list(reversed(match["items"])),  # test sorting by position
                        }
                    ],
                )

            # Stats query
            if params.get("select") == "analysis:analyses(genre)":
                target_uid = params["user_id"].removeprefix("eq.")
                user_rows = [
                    {"analysis": {"genre": s["analysis"].get("genre", "general")}}
                    for s in store.submissions
                    if s["user_id"] == target_uid
                ]
                return httpx.Response(200, json=user_rows)

            # Paginated list by user_id
            target_uid = params["user_id"].removeprefix("eq.")
            user_rows = [s for s in reversed(store.submissions) if s["user_id"] == target_uid]
            total = len(user_rows)
            offset = int(params.get("offset", "0"))
            limit = int(params.get("limit", "10"))
            sliced = user_rows[offset : offset + limit]
            payload = [
                {"id": s["id"], "created_at": s["created_at"], "analysis": s["analysis"]}
                for s in sliced
            ]
            return httpx.Response(
                200,
                json=payload,
                headers={"Content-Range": f"{offset}-{offset + len(sliced)}/{total}"},
            )

        if request.method == "DELETE" and path == "/rest/v1/submissions":
            target_id = params["id"].removeprefix("eq.")
            target_uid = params["user_id"].removeprefix("eq.")
            idx = next(
                (
                    i
                    for i, s in enumerate(store.submissions)
                    if s["id"] == target_id and s["user_id"] == target_uid
                ),
                None,
            )
            if idx is None:
                return httpx.Response(200, json=[])
            removed = store.submissions.pop(idx)
            return httpx.Response(200, json=[{"id": removed["id"]}])

        return httpx.Response(404)

    return httpx.MockTransport(handler)


@pytest.fixture()
def env_client() -> Generator[tuple[TestClient, _InMemorySupabaseStore, _MockAIService], None, None]:
    limiter.reset()
    store = _InMemorySupabaseStore()
    transport = _make_mock_transport(store)

    app = create_app()
    test_settings = Settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_ANON_KEY="test-anon-key",
        SUPABASE_SERVICE_ROLE_KEY="test-service-key",
        COOKIE_SECURE=False,
        RATE_LIMIT_SUBMIT="5/hour",
    )
    app.state.auth_verifier = SupabaseAuthVerifier(test_settings, transport=transport)
    app.state.supabase_rest = SupabaseRestClient(test_settings, transport=transport)
    mock_ai = _MockAIService()
    app.state.ai_service = mock_ai

    with TestClient(app) as client:
        yield client, store, mock_ai


def _signup_user(client: TestClient, email: str) -> None:
    res = client.post("/auth/signup", json={"email": email, "password": "Password123"})
    assert res.status_code == 201


def test_submissions_require_auth(
    env_client: tuple[TestClient, _InMemorySupabaseStore, _MockAIService],
) -> None:
    client, _, _ = env_client
    assert client.post("/submissions", json={"texts": _make_valid_texts()}).status_code == 401
    assert client.get("/submissions").status_code == 401
    assert client.get(f"/submissions/{uuid.uuid4()}").status_code == 401


def test_submissions_validation_errors(
    env_client: tuple[TestClient, _InMemorySupabaseStore, _MockAIService],
) -> None:
    client, _, _ = env_client
    _signup_user(client, "val@example.com")

    assert client.post("/submissions", json={"texts": _make_valid_texts()[:9]}).status_code == 422
    assert client.post("/submissions", json={"texts": _make_valid_texts() + ["x " * 160]}).status_code == 422

    bad_short = _make_valid_texts()
    bad_short[2] = " ".join(["word"] * 149)
    res_short = client.post("/submissions", json={"texts": bad_short})
    assert res_short.status_code == 422
    assert "Text 3" in res_short.text

    bad_long = _make_valid_texts()
    bad_long[3] = " ".join(["word"] * 251)
    assert client.post("/submissions", json={"texts": bad_long}).status_code == 422

    bad_chars = _make_valid_texts()
    bad_chars[0] = "a" * 10_001
    assert client.post("/submissions", json={"texts": bad_chars}).status_code == 422


def test_create_submission_and_cache_hit(
    env_client: tuple[TestClient, _InMemorySupabaseStore, _MockAIService],
) -> None:
    client, store, mock_ai = env_client
    _signup_user(client, "cache@example.com")

    texts = _make_valid_texts("alpha")
    res1 = client.post("/submissions", json={"texts": texts})
    assert res1.status_code == 201
    data1 = res1.json()
    assert len(data1["items"]) == 10
    assert [it["position"] for it in data1["items"]] == list(range(1, 11))
    assert data1["analysis"]["word_count"] <= 100
    assert mock_ai.calls == 1

    res2 = client.post("/submissions", json={"texts": texts})
    assert res2.status_code == 201
    assert res2.json()["id"] != data1["id"]
    assert res2.json()["analysis"]["analysis_text"] == data1["analysis"]["analysis_text"]
    assert mock_ai.calls == 1
    assert len(store.submissions) == 2


def test_ai_failure_stores_nothing(
    env_client: tuple[TestClient, _InMemorySupabaseStore, _MockAIService],
) -> None:
    client, store, mock_ai = env_client
    _signup_user(client, "fail@example.com")

    mock_ai.outcome = AIUnavailableError("AI down")
    assert client.post("/submissions", json={"texts": _make_valid_texts("fail1")}).status_code == 503

    mock_ai.outcome = AITimeoutError("Timed out")
    assert client.post("/submissions", json={"texts": _make_valid_texts("fail2")}).status_code == 504

    assert len(store.submissions) == 0


def test_history_pagination_and_ownership_404(
    env_client: tuple[TestClient, _InMemorySupabaseStore, _MockAIService],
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
    assert body["items"][0]["id"] == sub2

    detail_res = client.get(f"/submissions/{sub1}")
    assert detail_res.status_code == 200
    assert [it["position"] for it in detail_res.json()["items"]] == list(range(1, 11))

    client.cookies.clear()
    _signup_user(client, "other@example.com")
    assert client.get(f"/submissions/{sub1}").status_code == 404
    assert client.get("/submissions").json()["total"] == 0


def test_rate_limit_429(
    env_client: tuple[TestClient, _InMemorySupabaseStore, _MockAIService],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, _, _ = env_client
    _signup_user(client, "limit@example.com")

    monkeypatch.setenv("RATE_LIMIT_SUBMIT", "2/minute")
    get_settings.cache_clear()
    try:
        assert client.post("/submissions", json={"texts": _make_valid_texts("r1")}).status_code == 201
        assert client.post("/submissions", json={"texts": _make_valid_texts("r2")}).status_code == 201
        assert client.post("/submissions", json={"texts": _make_valid_texts("r3")}).status_code == 429
    finally:
        get_settings.cache_clear()


def test_delete_submission_and_ownership_404(
    env_client: tuple[TestClient, _InMemorySupabaseStore, _MockAIService],
) -> None:
    client, _, _ = env_client
    _signup_user(client, "del1@example.com")
    sub_id = client.post("/submissions", json={"texts": _make_valid_texts("del")}).json()["id"]

    # Another user gets 404
    client.cookies.clear()
    _signup_user(client, "del2@example.com")
    assert client.delete(f"/submissions/{sub_id}").status_code == 404

    # Owner deletes -> 204, then 404
    client.cookies.clear()
    _signup_user(client, "del1b@example.com")
    own_id = client.post("/submissions", json={"texts": _make_valid_texts("delown")}).json()["id"]
    assert client.delete(f"/submissions/{own_id}").status_code == 204
    assert client.get(f"/submissions/{own_id}").status_code == 404


def test_rerun_submission_bypasses_cache(
    env_client: tuple[TestClient, _InMemorySupabaseStore, _MockAIService],
) -> None:
    client, _, mock_ai = env_client
    _signup_user(client, "rerun@example.com")
    first = client.post("/submissions", json={"texts": _make_valid_texts("rr")}).json()
    assert first["analysis"]["title"] == "Systems Clarity Synthesis"
    assert mock_ai.calls == 1

    mock_ai.title = "Refreshed Synthesis Title"
    rerun_res = client.post(f"/submissions/{first['id']}/rerun")
    assert rerun_res.status_code == 201
    second = rerun_res.json()
    assert second["id"] != first["id"]
    assert second["analysis"]["title"] == "Refreshed Synthesis Title"
    assert mock_ai.calls == 2


def test_genre_stats_endpoint(
    env_client: tuple[TestClient, _InMemorySupabaseStore, _MockAIService],
) -> None:
    client, _, mock_ai = env_client
    assert client.get("/submissions/stats").status_code == 401

    _signup_user(client, "stats@example.com")
    mock_ai.genre = "fictional"
    client.post("/submissions", json={"texts": _make_valid_texts("f1")})
    mock_ai.genre = "philosophical"
    client.post("/submissions", json={"texts": _make_valid_texts("p1")})
    client.post("/submissions", json={"texts": _make_valid_texts("p2")})

    stats_res = client.get("/submissions/stats")
    assert stats_res.status_code == 200
    body = stats_res.json()
    assert body["total"] == 3
    assert body["counts"]["fictional"] == 1
    assert body["counts"]["philosophical"] == 2
    assert body["counts"]["general"] == 0


def _parse_sse_events(raw_body: str) -> list[tuple[str, dict[str, Any]]]:
    events: list[tuple[str, dict[str, Any]]] = []
    for block in raw_body.strip().split("\n\n"):
        if not block.strip():
            continue
        event_name = "message"
        data_line = "{}"
        for line in block.splitlines():
            if line.startswith("event:"):
                event_name = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data_line = line.split(":", 1)[1].strip()
        events.append((event_name, json.loads(data_line)))
    return events


def test_stream_submission_sse_and_failure(
    env_client: tuple[TestClient, _InMemorySupabaseStore, _MockAIService],
) -> None:
    client, store, mock_ai = env_client
    assert client.post("/submissions/stream", json={"texts": _make_valid_texts()}).status_code == 401

    _signup_user(client, "stream@example.com")

    res = client.post("/submissions/stream", json={"texts": _make_valid_texts("stream1")})
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/event-stream")
    events = _parse_sse_events(res.text)
    chunk_events = [data for name, data in events if name == "chunk"]
    done_events = [data for name, data in events if name == "done"]
    assert len(chunk_events) == 2
    assert len(done_events) == 1
    assert done_events[0]["analysis"]["title"] == "Systems Clarity Synthesis"
    assert len(store.submissions) == 1

    mock_ai.outcome = AITimeoutError("Analysis timed out")
    err_res = client.post("/submissions/stream", json={"texts": _make_valid_texts("stream2")})
    assert err_res.status_code == 200
    err_events = _parse_sse_events(err_res.text)
    assert err_events[-1][0] == "error"
    assert err_events[-1][1]["status"] == 504
    assert len(store.submissions) == 1

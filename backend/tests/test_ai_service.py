from types import SimpleNamespace

import httpx
import pytest
from google.genai import errors as genai_errors

from app.core.config import Settings
from app.services.ai_service import (
    AITimeoutError,
    AIUnavailableError,
    GeminiAnalysisService,
)
from app.services.word_utils import count_words

SAMPLE_TEXTS = ["word " * 160 for _ in range(10)]


class _FakeModels:
    def __init__(self, outcomes: list[object]) -> None:
        self._outcomes = list(outcomes)
        self.calls = 0

    def generate_content(self, **kwargs: object) -> object:
        self.calls += 1
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return SimpleNamespace(text=outcome)


class _FakeClient:
    def __init__(self, outcomes: list[object]) -> None:
        self.models = _FakeModels(outcomes)


def _make_settings(**overrides: object) -> Settings:
    defaults: dict[str, object] = {
        "GEMINI_API_KEY": "test-gemini-key",
        "GEMINI_MODEL": "gemini-3.5-flash-lite",
        "AI_TIMEOUT_SECONDS": 5,
    }
    defaults.update(overrides)
    return Settings(**defaults)


@pytest.mark.anyio
async def test_ai_normal_response() -> None:
    client = _FakeClient(["Main themes cover resilience and focus. Tone is calm."])
    service = GeminiAnalysisService(_make_settings(), client=client, retry_delay=0.0)

    text, model = await service.analyze(SAMPLE_TEXTS)
    assert model == "gemini-3.5-flash-lite"
    assert count_words(text) <= 100
    assert "resilience" in text


@pytest.mark.anyio
async def test_ai_truncates_over_100_words() -> None:
    long_output = " ".join(f"insight{i}" for i in range(140))
    client = _FakeClient([long_output])
    service = GeminiAnalysisService(_make_settings(), client=client, retry_delay=0.0)

    text, _ = await service.analyze(SAMPLE_TEXTS)
    assert count_words(text) == 100


@pytest.mark.anyio
async def test_ai_timeout_retries_once_then_raises() -> None:
    client = _FakeClient([TimeoutError("slow"), TimeoutError("still slow")])
    service = GeminiAnalysisService(_make_settings(), client=client, retry_delay=0.0)

    with pytest.raises(AITimeoutError):
        await service.analyze(SAMPLE_TEXTS)
    assert client.models.calls == 2


@pytest.mark.anyio
async def test_ai_empty_response_raises_unavailable() -> None:
    client = _FakeClient(["   "])
    service = GeminiAnalysisService(_make_settings(), client=client, retry_delay=0.0)

    with pytest.raises(AIUnavailableError):
        await service.analyze(SAMPLE_TEXTS)


@pytest.mark.anyio
async def test_ai_provider_5xx_retries_once_then_raises() -> None:
    err = genai_errors.ServerError(503, {"error": {"message": "overloaded"}}, httpx.Response(503))
    client = _FakeClient([err, err])
    service = GeminiAnalysisService(_make_settings(), client=client, retry_delay=0.0)

    with pytest.raises(AIUnavailableError):
        await service.analyze(SAMPLE_TEXTS)
    assert client.models.calls == 2


@pytest.mark.anyio
async def test_ai_provider_4xx_auth_error_does_not_retry() -> None:
    err = genai_errors.ClientError(401, {"error": {"message": "bad key"}}, httpx.Response(401))
    client = _FakeClient([err])
    service = GeminiAnalysisService(_make_settings(), client=client, retry_delay=0.0)

    with pytest.raises(AIUnavailableError):
        await service.analyze(SAMPLE_TEXTS)
    assert client.models.calls == 1

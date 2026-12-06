from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.core.config import Settings
from app.core.retry import parse_retry_after_seconds
from app.github.client import GitHubClient
from app.review_engine.llm_factory import LLMFactory


def test_parse_retry_after_and_github_ratelimit_reset():
    assert parse_retry_after_seconds({"Retry-After": "3"}) == 3.0
    assert (
        parse_retry_after_seconds(
            {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1010"},
            now=1000.0,
        )
        == 10.0
    )
    assert parse_retry_after_seconds({"X-RateLimit-Remaining": "5"}) is None


@pytest.mark.asyncio
async def test_github_client_retries_on_429_and_403_rate_limit(monkeypatch):
    req = httpx.Request("GET", "https://api.github.com/repos/o/r/pulls/1")
    responses = [
        httpx.Response(429, headers={"Retry-After": "0.01"}, request=req),
        httpx.Response(
            403,
            headers={"X-RateLimit-Remaining": "0", "Retry-After": "0.01"},
            request=req,
        ),
        httpx.Response(200, json={"number": 1, "title": "OK"}, request=req),
    ]
    call_idx = 0

    async def fake_request(method, url, headers=None, json=None):
        nonlocal call_idx
        resp = responses[call_idx]
        call_idx += 1
        return resp

    mock_http = AsyncMock(spec=httpx.AsyncClient)
    mock_http.request = AsyncMock(side_effect=fake_request)

    gh = GitHubClient(installation_id=123, client=mock_http)
    with patch("app.github.client.get_installation_access_token", AsyncMock(return_value="tok")):
        pr = await gh.get_pull_request("o", "r", 1)

    assert pr["title"] == "OK"
    assert mock_http.request.call_count == 3


@pytest.mark.asyncio
async def test_github_client_does_not_retry_422():
    req = httpx.Request("POST", "https://api.github.com/repos/o/r/pulls/1/reviews")
    mock_http = AsyncMock(spec=httpx.AsyncClient)
    mock_http.request = AsyncMock(return_value=httpx.Response(422, request=req))

    gh = GitHubClient(installation_id=123, client=mock_http)
    with patch("app.github.client.get_installation_access_token", AsyncMock(return_value="tok")):
        with pytest.raises(httpx.HTTPStatusError):
            await gh.create_pull_request_review(
                owner="o",
                repo="r",
                pull_number=1,
                commit_id="abc",
                event="COMMENT",
                body="hi",
            )

    assert mock_http.request.call_count == 1


@pytest.mark.asyncio
async def test_llm_ainvoke_with_retry_succeeds_after_rate_limit():
    attempts = 0

    class FlakyLLM:
        async def ainvoke(self, messages):
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise RuntimeError("429 RESOURCE_EXHAUSTED: rate limit exceeded")
            return "recovered_ok"

    cfg = Settings(
        LLM_MAX_RETRIES=3,
        RETRY_BASE_DELAY_SECONDS=0.01,
        RETRY_MAX_DELAY_SECONDS=0.05,
    )
    res = await LLMFactory.ainvoke_with_retry(FlakyLLM(), ["hello"], settings=cfg)
    assert res == "recovered_ok"
    assert attempts == 3


@pytest.mark.asyncio
async def test_llm_ainvoke_falls_back_to_secondary_provider():
    class FailingPrimary:
        async def ainvoke(self, messages):
            raise RuntimeError("429 Too Many Requests")

    class HealthyFallback:
        async def ainvoke(self, messages):
            return "fallback_ok"

    cfg = Settings(
        LLM_MAX_RETRIES=1,
        RETRY_BASE_DELAY_SECONDS=0.01,
        RETRY_MAX_DELAY_SECONDS=0.02,
    )
    res = await LLMFactory.ainvoke_with_retry(
        FailingPrimary(),
        ["hello"],
        fallback_runnable=HealthyFallback(),
        settings=cfg,
    )
    assert res == "fallback_ok"


def test_get_fallback_chat_model_configuration():
    cfg_none = Settings(LLM_PROVIDER="gemini", LLM_FALLBACK_PROVIDER="")
    assert LLMFactory.get_fallback_chat_model(cfg_none) is None

    cfg_same = Settings(LLM_PROVIDER="gemini", LLM_FALLBACK_PROVIDER="gemini")
    assert LLMFactory.get_fallback_chat_model(cfg_same) is None

    cfg_openai = Settings(
        LLM_PROVIDER="gemini",
        LLM_FALLBACK_PROVIDER="openai",
        LLM_FALLBACK_MODEL="gpt-4o-mini",
        OPENAI_API_KEY="sk-test",
    )
    fb = LLMFactory.get_fallback_chat_model(cfg_openai)
    assert fb is not None
    assert fb.model_name == "gpt-4o-mini"

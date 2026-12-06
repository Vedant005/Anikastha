from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.analyzer.license_checker import LicenseChecker, clear_license_cache
from app.analyzer.osv_client import OSVClient, clear_vuln_cache
from app.core import cache
from app.github.auth import clear_token_cache, get_installation_access_token
from app.schemas.dependency import Dependency
from tests.conftest import FakeRedis


@pytest.mark.asyncio
async def test_github_token_shared_via_redis_across_workers(monkeypatch):
    clear_token_cache()
    fake_redis = FakeRedis()
    monkeypatch.setattr(cache, "get_redis_client", AsyncMock(return_value=fake_redis))

    mock_response = {
        "token": "ghs_shared_redis_token_123",
        "expires_at": "2030-01-01T00:00:00Z",
    }
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    resp_mock = MagicMock()
    resp_mock.json = MagicMock(return_value=mock_response)
    resp_mock.raise_for_status = MagicMock()
    mock_client.post = AsyncMock(return_value=resp_mock)

    with patch("app.github.auth.generate_app_jwt", return_value="mock_jwt"):
        # Worker 1 fetches and populates Redis
        t1 = await get_installation_access_token(installation_id=5555, client=mock_client)
        assert t1 == "ghs_shared_redis_token_123"
        assert mock_client.post.call_count == 1
        assert await fake_redis.get("github:inst_token:5555") is not None

        # Simulate Worker 2 (fresh process with empty L1 cache)
        clear_token_cache()
        t2 = await get_installation_access_token(installation_id=5555, client=mock_client)
        assert t2 == "ghs_shared_redis_token_123"
        assert mock_client.post.call_count == 1  # Served from shared Redis


@pytest.mark.asyncio
async def test_osv_details_shared_via_redis_across_workers(monkeypatch):
    clear_vuln_cache()
    fake_redis = FakeRedis()
    monkeypatch.setattr(cache, "get_redis_client", AsyncMock(return_value=fake_redis))

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    resp_mock = MagicMock()
    resp_mock.status_code = 200
    resp_mock.json = MagicMock(
        return_value={"id": "GHSA-test-1234", "summary": "Test vulnerability"}
    )
    mock_client.get = AsyncMock(return_value=resp_mock)

    osv = OSVClient(client=mock_client)
    # Worker 1 fetches from OSV and writes to Redis
    d1 = await osv.get_vulnerability_details("GHSA-test-1234")
    assert d1 is not None and d1["summary"] == "Test vulnerability"
    assert mock_client.get.call_count == 1

    # Simulate Worker 2 (empty L1 cache)
    clear_vuln_cache()
    d2 = await osv.get_vulnerability_details("GHSA-test-1234")
    assert d2 is not None and d2["summary"] == "Test vulnerability"
    assert mock_client.get.call_count == 1  # Served from shared Redis


@pytest.mark.asyncio
async def test_license_shared_via_redis_across_workers(monkeypatch):
    clear_license_cache()
    fake_redis = FakeRedis()
    monkeypatch.setattr(cache, "get_redis_client", AsyncMock(return_value=fake_redis))

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    resp_mock = MagicMock()
    resp_mock.status_code = 200
    resp_mock.json = MagicMock(return_value={"info": {"license": "BSD-3-Clause"}})
    mock_client.get = AsyncMock(return_value=resp_mock)

    checker = LicenseChecker(client=mock_client)
    dep = Dependency(
        name="httpx", version="0.27.0", ecosystem="PyPI", manifest_file="requirements.txt"
    )

    # Worker 1 fetches from PyPI and writes to Redis
    lic1 = await checker.resolve_package_license(dep)
    assert lic1 == "BSD-3-Clause"
    assert mock_client.get.call_count == 1

    # Simulate Worker 2 (empty L1 cache)
    clear_license_cache()
    lic2 = await checker.resolve_package_license(dep)
    assert lic2 == "BSD-3-Clause"
    assert mock_client.get.call_count == 1  # Served from shared Redis


@pytest.mark.asyncio
async def test_cache_helpers_fail_open_when_redis_unavailable(monkeypatch):
    monkeypatch.setattr(
        cache,
        "get_redis_client",
        AsyncMock(side_effect=ConnectionError("Redis offline")),
    )

    assert await cache.cache_get_json("any:key") is None
    await cache.cache_set_json("any:key", {"ok": True}, ttl_seconds=60)

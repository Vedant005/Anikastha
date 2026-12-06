import hashlib
import hmac
import json

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.models.policy import Policy
from app.models.repository import Repository
from app.models.review_run import ReviewRun


def sign_payload(payload_bytes: bytes, secret: str = "test_webhook_secret_key_123") -> str:
    digest = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


@pytest.mark.asyncio
async def test_webhook_ping(client: AsyncClient):
    payload = json.dumps({"zen": "Keep it logically awesome."}).encode("utf-8")
    sig = sign_payload(payload)

    response = await client.post(
        "/api/v1/webhooks/github",
        content=payload,
        headers={
            "X-GitHub-Event": "ping",
            "X-Hub-Signature-256": sig,
            "X-GitHub-Delivery": "test-delivery-uuid-1",
            "Content-Type": "application/json",
        },
    )
    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "pong"
    assert data["delivery"] == "test-delivery-uuid-1"


@pytest.mark.asyncio
async def test_webhook_invalid_signature_rejected(client: AsyncClient):
    payload = json.dumps({"action": "opened"}).encode("utf-8")
    invalid_sig = "sha256=0000000000000000000000000000000000000000000000000000000000000000"

    response = await client.post(
        "/api/v1/webhooks/github",
        content=payload,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-Hub-Signature-256": invalid_sig,
            "Content-Type": "application/json",
        },
    )
    assert response.status_code == 401
    assert "Invalid X-Hub-Signature-256" in response.json()["detail"]


@pytest.mark.asyncio
async def test_webhook_pr_opened_enqueues_review(client: AsyncClient, db_session, mock_arq_pool):
    payload_data = {
        "action": "opened",
        "number": 101,
        "pull_request": {
            "number": 101,
            "title": "Add authentication router",
            "state": "open",
            "user": {"login": "octocat"},
            "head": {"sha": "headsha123456", "ref": "feature/auth"},
            "base": {"sha": "baseshaabcdef", "ref": "main"},
        },
        "repository": {
            "id": 999888,
            "name": "super-app",
            "full_name": "octocat/super-app",
            "private": False,
        },
        "installation": {
            "id": 54321,
        },
    }
    payload_bytes = json.dumps(payload_data).encode("utf-8")
    sig = sign_payload(payload_bytes)

    response = await client.post(
        "/api/v1/webhooks/github",
        content=payload_bytes,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-Hub-Signature-256": sig,
            "X-GitHub-Delivery": "pr-delivery-101",
            "Content-Type": "application/json",
        },
    )
    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "queued"
    assert data["repository"] == "octocat/super-app"
    assert data["pull_number"] == 101
    assert "run_id" in data

    # Verify database persistence
    res = await db_session.execute(select(Repository).where(Repository.github_repo_id == 999888))
    repo = res.scalar_one_or_none()
    assert repo is not None
    assert repo.full_name == "octocat/super-app"
    assert repo.installation_id == 54321

    # Verify default policy was created
    res_policy = await db_session.execute(select(Policy).where(Policy.repository_id == repo.id))
    policy = res_policy.scalar_one_or_none()
    assert policy is not None
    assert policy.fail_on_severity == "HIGH"
    assert policy.block_prohibited_licenses is True

    # Verify review_run record was created with status PENDING
    res_run = await db_session.execute(select(ReviewRun).where(ReviewRun.pull_number == 101))
    run = res_run.scalar_one_or_none()
    assert run is not None
    assert run.status == "PENDING"
    assert run.commit_sha == "headsha123456"

    # Verify ARQ job enqueued
    mock_arq_pool.enqueue_job.assert_called_once_with(
        "process_pull_request_review",
        run_id=str(run.id),
    )


@pytest.mark.asyncio
async def test_webhook_pr_unhandled_action_ignored(client: AsyncClient):
    payload_data = {
        "action": "closed",
        "number": 102,
        "repository": {"id": 1, "name": "a", "full_name": "o/a", "private": False},
    }
    payload_bytes = json.dumps(payload_data).encode("utf-8")
    sig = sign_payload(payload_bytes)

    response = await client.post(
        "/api/v1/webhooks/github",
        content=payload_bytes,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-Hub-Signature-256": sig,
            "Content-Type": "application/json",
        },
    )
    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "ignored"
    assert data["action"] == "closed"


@pytest.mark.asyncio
async def test_webhook_installation_creates_repositories(client: AsyncClient, db_session):
    payload_data = {
        "action": "created",
        "installation": {"id": 998877},
        "repositories": [
            {"id": 445566, "name": "my-service", "full_name": "acme/my-service"},
            {"id": 445567, "name": "my-worker", "full_name": "acme/my-worker"},
        ],
    }
    payload_bytes = json.dumps(payload_data).encode("utf-8")
    sig = sign_payload(payload_bytes)

    response = await client.post(
        "/api/v1/webhooks/github",
        content=payload_bytes,
        headers={
            "X-GitHub-Event": "installation",
            "X-Hub-Signature-256": sig,
            "Content-Type": "application/json",
        },
    )
    assert response.status_code == 202
    assert response.json()["status"] == "success"

    # Verify both repositories and their default policies were created
    res = await db_session.execute(
        select(Repository).where(Repository.installation_id == 998877)
    )
    repos = res.scalars().all()
    assert len(repos) == 2
    assert {r.full_name for r in repos} == {"acme/my-service", "acme/my-worker"}

    # Verify default policy was created
    pol_res = await db_session.execute(
        select(Policy).where(Policy.repository_id == repos[0].id)
    )
    policy = pol_res.scalar_one_or_none()
    assert policy is not None
    assert policy.fail_on_severity == "HIGH"


@pytest.mark.asyncio
async def test_webhook_duplicate_delivery_ignored(client: AsyncClient, db_session, mock_arq_pool):
    payload_data = {
        "action": "opened",
        "number": 201,
        "pull_request": {
            "number": 201,
            "title": "Test duplicate delivery",
            "state": "open",
            "user": {"login": "octocat"},
            "head": {"sha": "sha_dup_111", "ref": "feat/dup"},
            "base": {"sha": "sha_base_000", "ref": "main"},
        },
        "repository": {
            "id": 777111,
            "name": "dup-repo",
            "full_name": "octocat/dup-repo",
            "private": False,
        },
        "installation": {"id": 65432},
    }
    payload_bytes = json.dumps(payload_data).encode("utf-8")
    sig = sign_payload(payload_bytes)
    headers = {
        "X-GitHub-Event": "pull_request",
        "X-Hub-Signature-256": sig,
        "X-GitHub-Delivery": "same-delivery-uuid-999",
        "Content-Type": "application/json",
    }

    first_resp = await client.post("/api/v1/webhooks/github", content=payload_bytes, headers=headers)
    assert first_resp.status_code == 202
    assert first_resp.json()["status"] == "queued"

    second_resp = await client.post("/api/v1/webhooks/github", content=payload_bytes, headers=headers)
    assert second_resp.status_code == 202
    assert second_resp.json() == {"status": "duplicate", "delivery": "same-delivery-uuid-999"}

    # Only 1 ReviewRun and 1 enqueue_job call should exist
    runs = (await db_session.execute(select(ReviewRun).where(ReviewRun.pull_number == 201))).scalars().all()
    assert len(runs) == 1
    mock_arq_pool.enqueue_job.assert_called_once()


@pytest.mark.asyncio
async def test_webhook_rapid_synchronize_debounces_and_cancels_previous(
    client: AsyncClient, db_session, mock_arq_pool, mock_redis_client
):
    from datetime import timedelta

    from app.core.config import get_settings

    settings = get_settings()

    def make_sync_payload(sha: str) -> bytes:
        return json.dumps(
            {
                "action": "synchronize",
                "number": 301,
                "pull_request": {
                    "number": 301,
                    "title": "Rapid push PR",
                    "state": "open",
                    "user": {"login": "octocat"},
                    "head": {"sha": sha, "ref": "feat/rapid"},
                    "base": {"sha": "base_000", "ref": "main"},
                },
                "repository": {
                    "id": 888222,
                    "name": "rapid-repo",
                    "full_name": "octocat/rapid-repo",
                    "private": False,
                },
                "installation": {"id": 77777},
            }
        ).encode("utf-8")

    # First push
    p1 = make_sync_payload("commit_sha_111")
    r1 = await client.post(
        "/api/v1/webhooks/github",
        content=p1,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-Hub-Signature-256": sign_payload(p1),
            "X-GitHub-Delivery": "rapid-delivery-1",
            "Content-Type": "application/json",
        },
    )
    assert r1.status_code == 202
    run1_id = r1.json()["run_id"]

    # Second push immediately after
    p2 = make_sync_payload("commit_sha_222")
    r2 = await client.post(
        "/api/v1/webhooks/github",
        content=p2,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-Hub-Signature-256": sign_payload(p2),
            "X-GitHub-Delivery": "rapid-delivery-2",
            "Content-Type": "application/json",
        },
    )
    assert r2.status_code == 202
    run2_id = r2.json()["run_id"]

    # Verify both enqueued with _defer_by debounce
    assert mock_arq_pool.enqueue_job.call_count == 2
    mock_arq_pool.enqueue_job.assert_any_call(
        "process_pull_request_review",
        run_id=run1_id,
        _defer_by=timedelta(seconds=settings.PR_DEBOUNCE_SECONDS),
    )
    mock_arq_pool.enqueue_job.assert_any_call(
        "process_pull_request_review",
        run_id=run2_id,
        _defer_by=timedelta(seconds=settings.PR_DEBOUNCE_SECONDS),
    )

    # First PENDING run should now be CANCELLED; second should be PENDING
    db_session.expire_all()
    runs = (
        await db_session.execute(
            select(ReviewRun).where(ReviewRun.pull_number == 301).order_by(ReviewRun.created_at)
        )
    ).scalars().all()
    assert len(runs) == 2
    by_id = {str(r.id): r for r in runs}
    assert by_id[run1_id].status == "CANCELLED"
    assert "commit_" in (by_id[run1_id].error_message or "")
    assert by_id[run2_id].status == "PENDING"

    # Redis latest_sha should point to the second commit
    repo = (
        await db_session.execute(select(Repository).where(Repository.github_repo_id == 888222))
    ).scalar_one()
    assert await mock_redis_client.get(f"pr:latest_sha:{repo.id}:301") == "commit_sha_222"


@pytest.mark.asyncio
async def test_worker_skips_superseded_review_run(db_session, monkeypatch):
    from contextlib import asynccontextmanager
    from unittest.mock import AsyncMock

    from app.worker import tasks
    from tests.conftest import FakeRedis

    # Seed repo + stale PENDING ReviewRun
    repo = Repository(
        github_repo_id=555444,
        full_name="octocat/stale-repo",
        installation_id=12345,
        is_active=True,
    )
    db_session.add(repo)
    await db_session.flush()

    stale_run = ReviewRun(
        repository_id=repo.id,
        pull_number=401,
        commit_sha="old_sha_111",
        title="Stale PR",
        pr_author="octocat",
        status="PENDING",
    )
    db_session.add(stale_run)
    await db_session.commit()
    stale_run_id = stale_run.id

    # Redis already has a newer SHA for this PR
    fake_redis = FakeRedis()
    await fake_redis.set(f"pr:latest_sha:{repo.id}:401", "new_sha_999")

    @asynccontextmanager
    async def fake_session_local():
        yield db_session

    monkeypatch.setattr(tasks, "AsyncSessionLocal", fake_session_local)
    monkeypatch.setattr(tasks, "get_redis_client", AsyncMock(return_value=fake_redis))
    gh_spy = AsyncMock()
    monkeypatch.setattr(tasks, "GitHubClient", gh_spy)

    result = await tasks.process_pull_request_review({}, str(stale_run_id))
    assert result["status"] == "cancelled"
    assert result["reason"] == "superseded_before_start"
    gh_spy.assert_not_called()

    db_session.expire_all()
    refreshed = (
        await db_session.execute(select(ReviewRun).where(ReviewRun.id == stale_run_id))
    ).scalar_one()
    assert refreshed.status == "CANCELLED"

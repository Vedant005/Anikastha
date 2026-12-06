import asyncio
import json

import pytest
from httpx import AsyncClient

from app.core.events import publish_review_event, review_channel
from app.models.repository import Repository
from app.models.review_run import ReviewRun


@pytest.mark.asyncio
async def test_sse_receives_pushed_redis_pubsub_events_without_db_polling(
    client: AsyncClient, db_session, mock_redis_client
):
    repo = Repository(
        github_repo_id=444333,
        full_name="acme/sse-repo",
        installation_id=222333,
        is_active=True,
    )
    db_session.add(repo)
    await db_session.flush()

    run = ReviewRun(
        repository_id=repo.id,
        pull_number=99,
        commit_sha="sse_sha_001",
        title="SSE Push Test",
        pr_author="octocat",
        status="PENDING",
    )
    db_session.add(run)
    await db_session.commit()
    run_id = run.id

    async def push_updates():
        # Wait briefly for SSE client to subscribe
        await asyncio.sleep(0.05)
        run.status = "PROCESSING"
        await publish_review_event(run, redis=mock_redis_client)

        await asyncio.sleep(0.05)
        run.status = "COMPLETED"
        run.verdict = "APPROVE"
        run.execution_time_ms = 420
        await publish_review_event(run, redis=mock_redis_client)

    publisher_task = asyncio.create_task(push_updates())

    received_events: list[dict] = []
    async with client.stream("GET", f"/api/v1/reviews/{run_id}/events") as response:
        assert response.status_code == 200
        async for line in response.aiter_lines():
            if line.startswith("data: "):
                received_events.append(json.loads(line[len("data: ") :]))

    await publisher_task

    assert [e["status"] for e in received_events] == ["PENDING", "PROCESSING", "COMPLETED"]
    assert received_events[-1]["verdict"] == "APPROVE"
    assert received_events[-1]["execution_time_ms"] == 420
    # PubSub subscription cleaned up on exit
    assert len(mock_redis_client._subscribers.get(review_channel(run_id), set())) == 0


@pytest.mark.asyncio
async def test_sse_not_found_returns_error_event(client: AsyncClient):
    import uuid

    missing_id = uuid.uuid4()
    res = await client.get(f"/api/v1/reviews/{missing_id}/events")
    assert res.status_code == 200
    assert '{"error": "not_found"}' in res.text

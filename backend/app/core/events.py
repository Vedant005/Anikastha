import json
import logging
import uuid
from typing import Any

from app.core.redis import get_redis_client
from app.models.review_run import ReviewRun

logger = logging.getLogger("pr_sentinel.events")

TERMINAL_REVIEW_STATUSES = ("COMPLETED", "FAILED", "CANCELLED")


def review_channel(review_id: uuid.UUID | str) -> str:
    """Return the Redis Pub/Sub channel name for a given ReviewRun ID."""
    return f"review:events:{review_id}"


def build_review_event_payload(run: ReviewRun) -> dict[str, Any]:
    """Build the SSE JSON payload from a ReviewRun ORM instance."""
    return {
        "id": str(run.id),
        "status": run.status,
        "verdict": run.verdict,
        "total_findings": run.total_findings,
        "critical_count": run.critical_count,
        "high_count": run.high_count,
        "medium_count": run.medium_count,
        "low_count": run.low_count,
        "execution_time_ms": run.execution_time_ms,
    }


async def publish_review_event(run: ReviewRun, redis: Any | None = None) -> None:
    """
    Publish a ReviewRun state update to Redis Pub/Sub (fail-open).
    Used by workers, webhooks, and rerun endpoints to push live SSE updates
    without database polling.
    """
    try:
        client = redis or await get_redis_client()
        payload = json.dumps(build_review_event_payload(run))
        await client.publish(review_channel(run.id), payload)
    except Exception as exc:
        logger.debug("Failed to publish review event for run_id=%s: %s", run.id, exc)

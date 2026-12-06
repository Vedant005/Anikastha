import asyncio
import json
import logging
import time
import uuid
from collections.abc import AsyncGenerator
from typing import Annotated

from arq.connections import ArqRedis
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_arq_pool, get_current_user_optional, get_db, get_redis_client
from app.core.events import (
    TERMINAL_REVIEW_STATUSES,
    build_review_event_payload,
    publish_review_event,
    review_channel,
)
from app.models.repository import Repository
from app.models.review_run import ReviewRun
from app.models.user import User
from app.schemas.review_run import ReviewRunRead

logger = logging.getLogger("pr_sentinel.reviews")
router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.get(
    "",
    response_model=list[ReviewRunRead],
    summary="List Review Runs",
)
async def list_reviews(
    repo_id: uuid.UUID | None = Query(None, description="Filter by repository ID"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Annotated[User | None, Depends(get_current_user_optional)] = None,
    db: AsyncSession = Depends(get_db),
) -> list[ReviewRun]:
    """Retrieve paginated list of recent review runs with user installation isolation."""
    # Unauthenticated requests return empty list
    if not current_user:
        return []

    user_inst_ids = [inst.installation_id for inst in current_user.installations]
    if not user_inst_ids:
        return []

    query = (
        select(ReviewRun)
        .options(selectinload(ReviewRun.findings))
        .join(ReviewRun.repository)
        .where(Repository.installation_id.in_(user_inst_ids))
        .order_by(ReviewRun.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    if repo_id:
        query = query.where(ReviewRun.repository_id == repo_id)

    result = await db.execute(query)
    return list(result.scalars().all())


@router.get(
    "/{review_id}",
    response_model=ReviewRunRead,
    summary="Get Review Details",
)
async def get_review(
    review_id: uuid.UUID,
    current_user: Annotated[User | None, Depends(get_current_user_optional)] = None,
    db: AsyncSession = Depends(get_db),
) -> ReviewRun:
    """Retrieve detailed information and findings for a specific review run."""
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to view review details.",
        )

    result = await db.execute(
        select(ReviewRun)
        .options(selectinload(ReviewRun.findings), selectinload(ReviewRun.repository))
        .where(ReviewRun.id == review_id)
    )
    review_run = result.scalar_one_or_none()
    if not review_run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Review run '{review_id}' not found.",
        )

    user_inst_ids = [inst.installation_id for inst in current_user.installations]
    if not review_run.repository or review_run.repository.installation_id not in user_inst_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Review run '{review_id}' not found.",
        )

    return review_run


@router.post(
    "/{review_id}/rerun",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger Review Rerun",
)
async def rerun_review(
    review_id: uuid.UUID,
    current_user: Annotated[User | None, Depends(get_current_user_optional)] = None,
    db: AsyncSession = Depends(get_db),
    arq_pool: ArqRedis = Depends(get_arq_pool),
    redis: Redis = Depends(get_redis_client),
):
    """Manually trigger a re-run of an existing PR review."""
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to trigger review re-run.",
        )

    result = await db.execute(
        select(ReviewRun).options(selectinload(ReviewRun.repository)).where(ReviewRun.id == review_id)
    )
    review_run = result.scalar_one_or_none()
    if not review_run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Review run '{review_id}' not found.",
        )

    user_inst_ids = [inst.installation_id for inst in current_user.installations]
    if not review_run.repository or review_run.repository.installation_id not in user_inst_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Review run '{review_id}' not found.",
        )

    review_run.status = "PENDING"
    review_run.error_message = None
    await db.commit()

    try:
        await redis.set(
            f"pr:latest_sha:{review_run.repository_id}:{review_run.pull_number}",
            review_run.commit_sha,
            ex=86400,
        )
    except Exception:
        pass

    await arq_pool.enqueue_job("process_pull_request_review", run_id=str(review_id))
    await publish_review_event(review_run, redis=redis)
    return {"status": "queued", "run_id": str(review_id)}


@router.get(
    "/{review_id}/events",
    summary="Live Review Event Stream (SSE)",
)
async def stream_review_events(
    review_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis_client),
) -> StreamingResponse:
    """Stream real-time status updates for a review run via Redis Pub/Sub (with DB fallback)."""

    async def event_generator() -> AsyncGenerator[str, None]:
        # 1. Single initial snapshot from database
        result = await db.execute(select(ReviewRun).where(ReviewRun.id == review_id))
        run = result.scalar_one_or_none()
        if not run:
            yield f"data: {json.dumps({'error': 'not_found'})}\n\n"
            return

        initial_payload = build_review_event_payload(run)
        yield f"data: {json.dumps(initial_payload)}\n\n"

        if run.status in TERMINAL_REVIEW_STATUSES:
            return

        # 2. Subscribe to Redis Pub/Sub push updates (zero DB polling)
        channel = review_channel(review_id)
        deadline = time.monotonic() + 120.0
        pubsub = None
        try:
            pubsub = redis.pubsub()
            await pubsub.subscribe(channel)

            while time.monotonic() < deadline:
                msg = await pubsub.get_message(
                    ignore_subscribe_messages=True,
                    timeout=15.0,
                )
                if msg is None:
                    yield ": keep-alive\n\n"
                    continue

                raw_data = msg.get("data")
                if isinstance(raw_data, bytes):
                    raw_data = raw_data.decode("utf-8")
                if not isinstance(raw_data, str):
                    raw_data = json.dumps(raw_data)

                yield f"data: {raw_data}\n\n"

                try:
                    parsed = json.loads(raw_data)
                    if parsed.get("status") in TERMINAL_REVIEW_STATUSES:
                        return
                except Exception:
                    pass
            return
        except Exception as exc:
            logger.warning(
                "Redis Pub/Sub SSE failed for review_id=%s (%s); falling back to DB polling.",
                review_id,
                exc,
            )
        finally:
            if pubsub is not None:
                try:
                    await pubsub.unsubscribe(channel)
                    await pubsub.close()
                except Exception:
                    pass

        # 3. Degraded fallback: bounded DB polling only if Redis Pub/Sub is unavailable
        for _ in range(60):
            await asyncio.sleep(1.5)
            db.expire_all()
            res = await db.execute(select(ReviewRun).where(ReviewRun.id == review_id))
            polled_run = res.scalar_one_or_none()
            if not polled_run:
                yield f"data: {json.dumps({'error': 'not_found'})}\n\n"
                break

            yield f"data: {json.dumps(build_review_event_payload(polled_run))}\n\n"
            if polled_run.status in TERMINAL_REVIEW_STATUSES:
                break

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )

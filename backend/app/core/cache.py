import json
import logging
from typing import Any

from app.core.redis import get_redis_client

logger = logging.getLogger("pr_sentinel.cache")


async def cache_get_json(key: str) -> Any | None:
    """Read a JSON-serialized value from Redis, failing open on connection errors."""
    try:
        redis = await get_redis_client()
        raw = await redis.get(key)
        if raw is not None:
            return json.loads(raw)
    except Exception as exc:
        logger.debug("Redis cache_get_json miss/error for key=%s: %s", key, exc)
    return None


async def cache_set_json(key: str, value: Any, ttl_seconds: int) -> None:
    """Write a JSON-serialized value to Redis with TTL, failing open on errors."""
    if ttl_seconds <= 0:
        return
    try:
        redis = await get_redis_client()
        await redis.set(key, json.dumps(value), ex=ttl_seconds)
    except Exception as exc:
        logger.debug("Redis cache_set_json error for key=%s: %s", key, exc)


async def cache_delete(key: str) -> None:
    """Delete a cache key from Redis, failing open on errors."""
    try:
        redis = await get_redis_client()
        await redis.delete(key)
    except Exception as exc:
        logger.debug("Redis cache_delete error for key=%s: %s", key, exc)

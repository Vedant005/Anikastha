import asyncio
import logging
import random
import time
from collections.abc import Awaitable, Callable, Mapping
from typing import TypeVar

import httpx

T = TypeVar("T")


def parse_retry_after_seconds(
    headers: Mapping[str, str],
    now: float | None = None,
) -> float | None:
    """
    Extract wait duration in seconds from standard Retry-After or
    GitHub X-RateLimit-Reset headers.
    """
    retry_after = headers.get("Retry-After") or headers.get("retry-after")
    if retry_after:
        try:
            return max(0.0, float(retry_after.strip()))
        except ValueError:
            pass

    remaining = headers.get("X-RateLimit-Remaining") or headers.get("x-ratelimit-remaining")
    reset_hdr = headers.get("X-RateLimit-Reset") or headers.get("x-ratelimit-reset")
    if remaining == "0" and reset_hdr:
        try:
            reset_ts = float(reset_hdr.strip())
            current = now if now is not None else time.time()
            return max(0.0, reset_ts - current)
        except ValueError:
            pass

    return None


def compute_backoff_delay(
    attempt: int,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    retry_after: float | None = None,
) -> float:
    """Compute exponential backoff delay with jitter, honoring Retry-After when present."""
    if retry_after is not None and retry_after > 0:
        return min(retry_after, max_delay)

    exp_delay = base_delay * (2**attempt)
    jitter = random.uniform(0.0, 0.5 * base_delay)
    return min(exp_delay + jitter, max_delay)


def is_retryable_http_exception(exc: Exception) -> bool:
    """Return True for transient network errors, HTTP 429, 5xx, or rate-limited 403."""
    if isinstance(exc, (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError)):
        return True

    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        if status == 429 or status >= 500:
            return True
        if status == 403:
            headers = exc.response.headers
            if (
                headers.get("X-RateLimit-Remaining") == "0"
                or "Retry-After" in headers
                or "retry-after" in headers
            ):
                return True

    return False


def is_retryable_llm_exception(exc: Exception) -> bool:
    """Return True for LLM rate-limit (429), quota, timeout, or transient 5xx errors."""
    status = getattr(exc, "status_code", None)
    if status is None:
        resp = getattr(exc, "response", None)
        status = getattr(resp, "status_code", None)
    if isinstance(status, int) and (status == 429 or status >= 500):
        return True

    msg = str(exc).lower()
    transient_markers = (
        "429",
        "rate limit",
        "rate_limit",
        "resource_exhausted",
        "too many requests",
        "quota",
        "overloaded",
        "temporarily unavailable",
        "timeout",
        "timed out",
    )
    return any(marker in msg for marker in transient_markers)


async def retry_async(
    operation: Callable[[], Awaitable[T]],
    *,
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    should_retry: Callable[[Exception], bool],
    get_retry_after: Callable[[Exception], float | None] | None = None,
    logger: logging.Logger | None = None,
    operation_name: str = "operation",
) -> T:
    """Execute an async operation with exponential backoff + jitter on retryable failures."""
    attempt = 0
    while True:
        try:
            return await operation()
        except Exception as exc:
            if attempt >= max_retries or not should_retry(exc):
                raise

            retry_after = get_retry_after(exc) if get_retry_after else None
            delay = compute_backoff_delay(
                attempt=attempt,
                base_delay=base_delay,
                max_delay=max_delay,
                retry_after=retry_after,
            )
            if logger:
                logger.warning(
                    "%s failed (attempt %d/%d): %s. Retrying in %.2fs...",
                    operation_name,
                    attempt + 1,
                    max_retries + 1,
                    exc,
                    delay,
                )
            await asyncio.sleep(delay)
            attempt += 1

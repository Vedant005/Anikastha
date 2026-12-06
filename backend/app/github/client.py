import base64
import logging
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.retry import (
    is_retryable_http_exception,
    parse_retry_after_seconds,
    retry_async,
)
from app.github.auth import get_installation_access_token

logger = logging.getLogger("pr_sentinel.github.client")
settings = get_settings()


class GitHubClient:
    """
    Async client for GitHub REST API powered by GitHub App Installation Tokens.
    Includes automatic rate-limit (429 / 403) and transient error backoff retries.
    """

    BASE_URL = "https://api.github.com"

    def __init__(self, installation_id: int, client: httpx.AsyncClient | None = None):
        self.installation_id = installation_id
        self._external_client = client is not None
        self._client = client or httpx.AsyncClient(timeout=30.0)

    async def __aenter__(self) -> "GitHubClient":
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if not self._external_client:
            await self._client.aclose()

    async def _get_headers(self, accept: str = "application/vnd.github+json") -> dict[str, str]:
        token = await get_installation_access_token(self.installation_id, client=self._client)
        return {
            "Authorization": f"Bearer {token}",
            "Accept": accept,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "PR-Sentinel-Security-Reviewer",
        }

    async def _request_with_retry(
        self,
        method: str,
        url: str,
        *,
        accept: str = "application/vnd.github+json",
        json_body: dict[str, Any] | None = None,
        allow_404: bool = False,
    ) -> httpx.Response:
        """Execute a GitHub REST request with exponential backoff on rate limits and 5xx."""

        async def _do_request() -> httpx.Response:
            headers = await self._get_headers(accept=accept)
            response = await self._client.request(
                method,
                url,
                headers=headers,
                json=json_body,
            )
            if allow_404 and response.status_code == 404:
                return response
            response.raise_for_status()
            return response

        def _get_retry_after(exc: Exception) -> float | None:
            if isinstance(exc, httpx.HTTPStatusError):
                return parse_retry_after_seconds(exc.response.headers)
            return None

        return await retry_async(
            _do_request,
            max_retries=settings.HTTP_MAX_RETRIES,
            base_delay=settings.RETRY_BASE_DELAY_SECONDS,
            max_delay=settings.RETRY_MAX_DELAY_SECONDS,
            should_retry=is_retryable_http_exception,
            get_retry_after=_get_retry_after,
            logger=logger,
            operation_name=f"GitHub {method} {url}",
        )

    async def get_pull_request(self, owner: str, repo: str, pull_number: int) -> dict[str, Any]:
        """Fetch PR metadata."""
        url = f"{self.BASE_URL}/repos/{owner}/{repo}/pulls/{pull_number}"
        response = await self._request_with_retry("GET", url)
        return response.json()

    async def get_pull_request_diff(self, owner: str, repo: str, pull_number: int) -> str:
        """Fetch raw unified diff string of the PR."""
        url = f"{self.BASE_URL}/repos/{owner}/{repo}/pulls/{pull_number}"
        response = await self._request_with_retry(
            "GET",
            url,
            accept="application/vnd.github.v3.diff",
        )
        return response.text

    async def get_pull_request_files(
        self, owner: str, repo: str, pull_number: int
    ) -> list[dict[str, Any]]:
        """Fetch list of changed files and their patch hunks in the PR."""
        url = f"{self.BASE_URL}/repos/{owner}/{repo}/pulls/{pull_number}/files"
        response = await self._request_with_retry("GET", url)
        return response.json()

    async def get_file_content(self, owner: str, repo: str, path: str, ref: str) -> str | None:
        """Fetch and base64 decode a file's content at a specific ref/commit SHA."""
        url = f"{self.BASE_URL}/repos/{owner}/{repo}/contents/{path}?ref={ref}"
        response = await self._request_with_retry("GET", url, allow_404=True)
        if response.status_code == 404:
            return None
        data = response.json()
        if data.get("encoding") == "base64" and "content" in data:
            return base64.b64decode(data["content"]).decode("utf-8", errors="replace")
        return None

    async def create_pull_request_review(
        self,
        owner: str,
        repo: str,
        pull_number: int,
        commit_id: str,
        event: str,  # APPROVE, REQUEST_CHANGES, COMMENT
        body: str,
        comments: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """
        Create a GitHub PR review with a summary body and inline comments.
        Each comment: {"path": str, "line": int, "side": "RIGHT", "body": str}
        """
        url = f"{self.BASE_URL}/repos/{owner}/{repo}/pulls/{pull_number}/reviews"
        payload: dict[str, Any] = {
            "commit_id": commit_id,
            "body": body,
            "event": event,
        }
        if comments:
            payload["comments"] = comments

        response = await self._request_with_retry("POST", url, json_body=payload)
        return response.json()

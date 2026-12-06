import asyncio
import logging
import time
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.analyzer.context_builder import RepositoryContextBuilder
from app.analyzer.dependency_parser import DependencyParser
from app.analyzer.license_checker import LicenseChecker
from app.analyzer.osv_client import OSVClient
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.core.events import publish_review_event
from app.core.redis import get_redis_client
from app.github.client import GitHubClient
from app.github.diff_parser import DiffParser
from app.github.publisher import GitHubReviewPublisher
from app.models.finding import Finding
from app.models.repository import Repository
from app.models.review_run import ReviewRun
from app.review_engine.graph import review_engine_graph
from app.review_engine.state import ReviewState
from app.schemas.dependency import Dependency, LicenseCheckResult, Vulnerability

logger = logging.getLogger("pr_sentinel.worker")
settings = get_settings()

SKIPPED_AST_FILENAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "uv.lock",
    "cargo.lock",
    "gemfile.lock",
    "composer.lock",
}


def _should_skip_ast_context(file_path: str) -> bool:
    """Skip AST context building for lockfiles and minified bundles."""
    lower = file_path.lower().replace("\\", "/")
    base = lower.rsplit("/", 1)[-1]
    return (
        base in SKIPPED_AST_FILENAMES
        or lower.endswith(".min.js")
        or lower.endswith(".min.css")
    )


async def _fetch_file_content_bounded(
    semaphore: asyncio.Semaphore,
    gh_client: GitHubClient,
    owner: str,
    repo_name: str,
    path: str,
    ref: str,
) -> str | None:
    """Fetch a single file's content from GitHub bounded by a concurrency semaphore."""
    async with semaphore:
        try:
            return await gh_client.get_file_content(
                owner=owner,
                repo=repo_name,
                path=path,
                ref=ref,
            )
        except Exception as exc:
            logger.warning("Failed to fetch content for %s: %s", path, exc)
            return None


async def _get_latest_pr_sha(repo_id: uuid.UUID, pull_number: int) -> str | None:
    """Fetch the latest recorded head commit SHA for a PR from Redis (fail-open)."""
    try:
        redis = await get_redis_client()
        return await redis.get(f"pr:latest_sha:{repo_id}:{pull_number}")
    except Exception as exc:
        logger.warning("Could not read latest PR SHA from Redis: %s", exc)
        return None


async def process_pull_request_review(ctx: dict[str, Any], run_id: str) -> dict[str, Any]:
    """
    ARQ Background Task: Full multi-agent security review pipeline for a GitHub Pull Request.
    """
    logger.info("Starting PR review processing for run_id=%s", run_id)
    start_time = time.time()
    run_uuid = uuid.UUID(run_id)

    async with AsyncSessionLocal() as session:
        # Load ReviewRun with Repository and Policy
        result = await session.execute(
            select(ReviewRun)
            .options(selectinload(ReviewRun.repository).selectinload(Repository.policy))
            .where(ReviewRun.id == run_uuid)
        )
        review_run = result.scalar_one_or_none()

        if not review_run:
            logger.error("ReviewRun with id=%s not found.", run_id)
            return {"status": "error", "message": f"ReviewRun {run_id} not found"}

        if review_run.status == "CANCELLED":
            logger.info("ReviewRun %s is already CANCELLED; skipping.", run_id)
            return {"status": "cancelled", "run_id": run_id, "reason": "already_cancelled"}

        latest_sha = await _get_latest_pr_sha(
            review_run.repository_id, review_run.pull_number
        )
        if latest_sha and latest_sha != review_run.commit_sha:
            logger.info(
                "ReviewRun %s (sha=%s) superseded by newer commit %s; cancelling.",
                run_id,
                review_run.commit_sha[:7],
                latest_sha[:7],
            )
            review_run.status = "CANCELLED"
            review_run.error_message = f"Superseded by newer commit {latest_sha[:7]}"
            review_run.completed_at = datetime.now(UTC)
            await session.commit()
            await publish_review_event(review_run)
            return {"status": "cancelled", "run_id": run_id, "reason": "superseded_before_start"}

        # Update status to PROCESSING
        review_run.status = "PROCESSING"
        review_run.started_at = datetime.now(UTC)
        await session.commit()
        await publish_review_event(review_run)

        repo = review_run.repository
        policy = repo.policy
        policy_dict = {
            "fail_on_severity": policy.fail_on_severity if policy else "HIGH",
            "block_prohibited_licenses": policy.block_prohibited_licenses if policy else True,
            "prohibited_licenses": policy.prohibited_licenses
            if policy
            else ["GPL-3.0", "AGPL-3.0"],
            "auto_request_changes": policy.auto_request_changes if policy else True,
        }

        owner, repo_name = (
            repo.full_name.split("/", 1) if "/" in repo.full_name else ("", repo.full_name)
        )

        try:
            # 1. Initialize GitHub Client
            async with GitHubClient(installation_id=repo.installation_id) as gh_client:
                # Retrieve PR metadata & diff
                await gh_client.get_pull_request(
                    owner=owner, repo=repo_name, pull_number=review_run.pull_number
                )
                diff_text = await gh_client.get_pull_request_diff(
                    owner=owner, repo=repo_name, pull_number=review_run.pull_number
                )

                # 2. Parse diff hunks
                diff_files = DiffParser.parse_diff(diff_text)
                logger.info("Parsed %d modified files from git diff.", len(diff_files))

                # 3. Security intelligence & context extraction (parallel file fetch + batched dep/license)
                file_contexts: list[dict[str, Any]] = []
                all_dependencies: list[Dependency] = []
                vulnerabilities: list[Vulnerability] = []
                license_alerts: list[LicenseCheckResult] = []

                active_diff_files = [
                    df for df in diff_files if df.status != "deleted" and not df.is_binary
                ]

                fetch_semaphore = asyncio.Semaphore(settings.GITHUB_FETCH_CONCURRENCY)
                file_contents = await asyncio.gather(
                    *[
                        _fetch_file_content_bounded(
                            semaphore=fetch_semaphore,
                            gh_client=gh_client,
                            owner=owner,
                            repo_name=repo_name,
                            path=df.new_path,
                            ref=review_run.commit_sha,
                        )
                        for df in active_diff_files
                    ]
                )

                for df, content in zip(active_diff_files, file_contents):
                    if DependencyParser.is_manifest_file(df.new_path):
                        deps = DependencyParser.parse_manifest(df.new_path, content or "")
                        all_dependencies.extend(deps)

                    if not _should_skip_ast_context(df.new_path):
                        f_ctx = RepositoryContextBuilder.build_file_context(df, content)
                        file_contexts.append(f_ctx.model_dump())

                if all_dependencies:
                    async with OSVClient() as osv_client, LicenseChecker() as license_checker:
                        vulnerabilities, license_alerts = await asyncio.gather(
                            osv_client.query_batch(all_dependencies, fetch_details=False),
                            license_checker.check_dependencies(
                                all_dependencies,
                                prohibited_licenses=policy_dict.get("prohibited_licenses", []),
                            ),
                        )

                # 4. Prepare LangGraph Review State
                initial_state: ReviewState = {
                    "repo_name": repo.full_name,
                    "pull_number": review_run.pull_number,
                    "commit_sha": review_run.commit_sha,
                    "diff_files": [df.model_dump() for df in diff_files],
                    "file_contexts": file_contexts,
                    "dependencies": [d.model_dump() for d in all_dependencies],
                    "vulnerabilities": [v.model_dump() for v in vulnerabilities],
                    "license_alerts": [la.model_dump() for la in license_alerts],
                    "policy": policy_dict,
                    "raw_findings": [],
                    "synthesized_findings": [],
                    "verified_findings": [],
                    "verdict": "APPROVE",
                    "summary_markdown": "",
                }

                # 5. Run LangGraph Review Pipeline
                final_state = await review_engine_graph.ainvoke(initial_state)

                verified_findings = final_state.get("verified_findings", [])
                verdict = final_state.get("verdict", "APPROVE")
                summary_markdown = final_state.get("summary_markdown", "")

                # 6. Persist Findings to Database
                for vf in verified_findings:
                    finding_record = Finding(
                        review_run_id=review_run.id,
                        category=vf.category,
                        severity=vf.severity,
                        title=vf.title,
                        description=vf.description,
                        file_path=vf.file_path,
                        line_start=vf.line_start,
                        line_end=vf.line_end,
                        code_snippet=vf.code_snippet,
                        suggestion_markdown=vf.suggestion_markdown,
                        cve_id=vf.cve_id,
                        package_name=vf.package_name,
                        is_verified=vf.is_verified,
                        verification_reason=vf.verification_reason,
                        published_inline=vf.is_in_diff_hunk,
                    )
                    session.add(finding_record)

                # 7. Check if superseded before publishing to GitHub
                latest_sha_before_pub = await _get_latest_pr_sha(
                    repo.id, review_run.pull_number
                )
                if latest_sha_before_pub and latest_sha_before_pub != review_run.commit_sha:
                    logger.info(
                        "ReviewRun %s (sha=%s) superseded by %s before publishing; skipping GitHub post.",
                        run_id,
                        review_run.commit_sha[:7],
                        latest_sha_before_pub[:7],
                    )
                    review_run.status = "CANCELLED"
                    review_run.error_message = (
                        f"Superseded by newer commit {latest_sha_before_pub[:7]}"
                    )
                    review_run.completed_at = datetime.now(UTC)
                    await session.commit()
                    await publish_review_event(review_run)
                    return {
                        "status": "cancelled",
                        "run_id": run_id,
                        "reason": "superseded_before_publish",
                    }

                # 8. Publish Review to GitHub
                publisher = GitHubReviewPublisher(gh_client)
                try:
                    await publisher.publish_review(
                        owner=owner,
                        repo=repo_name,
                        pull_number=review_run.pull_number,
                        commit_sha=review_run.commit_sha,
                        verdict=verdict,
                        summary_markdown=summary_markdown,
                        verified_findings=verified_findings,
                    )
                    logger.info("Successfully published review to GitHub.")
                except Exception as pub_exc:
                    logger.error("Failed to publish review to GitHub: %s", pub_exc)

                # 8. Update ReviewRun execution metrics & status
                execution_time = int((time.time() - start_time) * 1000)
                review_run.status = "COMPLETED"
                review_run.verdict = verdict
                review_run.total_findings = len(verified_findings)
                review_run.critical_count = sum(
                    1 for f in verified_findings if f.severity == "CRITICAL"
                )
                review_run.high_count = sum(1 for f in verified_findings if f.severity == "HIGH")
                review_run.medium_count = sum(
                    1 for f in verified_findings if f.severity == "MEDIUM"
                )
                review_run.low_count = sum(1 for f in verified_findings if f.severity == "LOW")
                review_run.summary_markdown = summary_markdown
                review_run.execution_time_ms = execution_time
                review_run.completed_at = datetime.now(UTC)
                await session.commit()
                await publish_review_event(review_run)

                logger.info(
                    "Review completed for run_id=%s with verdict=%s (%d findings, %dms)",
                    run_id,
                    verdict,
                    len(verified_findings),
                    execution_time,
                )

                return {
                    "status": "success",
                    "run_id": run_id,
                    "verdict": verdict,
                    "total_findings": len(verified_findings),
                    "execution_time_ms": execution_time,
                }

        except Exception as exc:
            logger.exception("Error processing PR review for run_id=%s: %s", run_id, exc)
            execution_time = int((time.time() - start_time) * 1000)
            review_run.status = "FAILED"
            review_run.error_message = str(exc)
            review_run.completed_at = datetime.now(UTC)
            review_run.execution_time_ms = execution_time
            await session.commit()
            await publish_review_event(review_run)
            return {"status": "failed", "run_id": run_id, "error": str(exc)}

import asyncio
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

import pytest

from app.models.repository import Repository
from app.models.review_run import ReviewRun
from app.worker import tasks
from tests.conftest import FakeRedis


@pytest.mark.asyncio
async def test_worker_parallel_file_fetch_and_batched_dep_audit(db_session, monkeypatch):
    repo = Repository(
        github_repo_id=333222,
        full_name="acme/parallel-repo",
        installation_id=99999,
        is_active=True,
    )
    db_session.add(repo)
    await db_session.flush()

    run = ReviewRun(
        repository_id=repo.id,
        pull_number=88,
        commit_sha="parallel_sha_123",
        title="Parallel test PR",
        pr_author="octocat",
        status="PENDING",
    )
    db_session.add(run)
    await db_session.commit()
    run_id = run.id

    sample_diff = """diff --git a/app/a.py b/app/a.py
--- a/app/a.py
+++ b/app/a.py
@@ -1,1 +1,2 @@
 x = 1
+y = 2
diff --git a/app/b.py b/app/b.py
--- a/app/b.py
+++ b/app/b.py
@@ -1,1 +1,2 @@
 a = 1
+b = 2
diff --git a/requirements.txt b/requirements.txt
--- a/requirements.txt
+++ b/requirements.txt
@@ -1,1 +1,2 @@
 fastapi==0.110.0
+requests==2.31.0
diff --git a/package-lock.json b/package-lock.json
--- a/package-lock.json
+++ b/package-lock.json
@@ -1,1 +1,2 @@
 {}
+{ "lockfileVersion": 3 }
"""

    active_fetches = 0
    max_active_fetches = 0

    class FakeGitHubClient:
        def __init__(self, installation_id: int):
            self.installation_id = installation_id

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get_pull_request(self, owner: str, repo: str, pull_number: int):
            return {"number": pull_number}

        async def get_pull_request_diff(self, owner: str, repo: str, pull_number: int):
            return sample_diff

        async def get_file_content(self, owner: str, repo: str, path: str, ref: str):
            nonlocal active_fetches, max_active_fetches
            active_fetches += 1
            max_active_fetches = max(max_active_fetches, active_fetches)
            try:
                await asyncio.sleep(0.03)
                if path == "requirements.txt":
                    return "fastapi==0.110.0\nrequests==2.31.0\n"
                return "x = 1\ny = 2\n"
            finally:
                active_fetches -= 1

    osv_calls = 0
    license_calls = 0

    class FakeOSVClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def query_batch(self, deps, fetch_details=False):
            nonlocal osv_calls
            osv_calls += 1
            return []

    class FakeLicenseChecker:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def check_dependencies(self, deps, prohibited_licenses=None):
            nonlocal license_calls
            license_calls += 1
            return []

    captured_state = {}

    class FakeGraph:
        async def ainvoke(self, state):
            captured_state.update(state)
            return {
                "verified_findings": [],
                "verdict": "APPROVE",
                "summary_markdown": "Clean",
            }

    class FakePublisher:
        def __init__(self, gh_client):
            pass

        async def publish_review(self, **kwargs):
            return {}

    @asynccontextmanager
    async def fake_session_local():
        yield db_session

    fake_redis = FakeRedis()
    await fake_redis.set(f"pr:latest_sha:{repo.id}:88", "parallel_sha_123")

    monkeypatch.setattr(tasks, "AsyncSessionLocal", fake_session_local)
    monkeypatch.setattr(tasks, "get_redis_client", AsyncMock(return_value=fake_redis))
    monkeypatch.setattr(tasks, "GitHubClient", FakeGitHubClient)
    monkeypatch.setattr(tasks, "OSVClient", FakeOSVClient)
    monkeypatch.setattr(tasks, "LicenseChecker", FakeLicenseChecker)
    monkeypatch.setattr(tasks, "review_engine_graph", FakeGraph())
    monkeypatch.setattr(tasks, "GitHubReviewPublisher", FakePublisher)
    monkeypatch.setattr(tasks.settings, "GITHUB_FETCH_CONCURRENCY", 3)

    res = await tasks.process_pull_request_review({}, str(run_id))
    assert res["status"] == "success"
    assert res["verdict"] == "APPROVE"

    # Parallel file fetches occurred and respected semaphore cap (<=3)
    assert max_active_fetches == 3
    # Batched OSV & License checks ran once for all manifests combined
    assert osv_calls == 1
    assert license_calls == 1
    # package-lock.json was skipped from AST file_contexts
    ctx_paths = {fc["file_path"] for fc in captured_state["file_contexts"]}
    assert "package-lock.json" not in ctx_paths
    assert {"app/a.py", "app/b.py", "requirements.txt"}.issubset(ctx_paths)

import asyncio
import os
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# Set test environment
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"
os.environ["GITHUB_WEBHOOK_SECRET"] = "test_webhook_secret_key_123"
os.environ["GITHUB_APP_ID"] = "12345"

from app.api.deps import get_arq_pool, get_db, get_redis_client
from app.core.database import Base
from app.main import app

# Test SQLite Engine
test_engine = create_async_engine(
    "sqlite+aiosqlite:///:memory:",
    echo=False,
    connect_args={"check_same_thread": False},
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest.fixture(scope="session")
def rsa_key_pair():
    """Generate ephemeral RSA 2048-bit key pair for GitHub App JWT testing."""
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    pem_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_key = private_key.public_key()
    return pem_bytes, public_key


@pytest.fixture(autouse=True)
async def setup_test_db():
    """Create all tables in memory before each test and drop them after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with TestingSessionLocal() as session:
        yield session


class FakePubSub:
    """In-memory async Redis Pub/Sub stub for unit/integration tests."""

    def __init__(self, broker: "FakeRedis") -> None:
        self._broker = broker
        self._channels: set[str] = set()
        self._queue: asyncio.Queue[dict[str, str]] = asyncio.Queue()

    async def subscribe(self, *channels: str) -> None:
        for ch in channels:
            self._channels.add(ch)
            self._broker._subscribers.setdefault(ch, set()).add(self._queue)

    async def unsubscribe(self, *channels: str) -> None:
        for ch in channels:
            self._channels.discard(ch)
            subs = self._broker._subscribers.get(ch)
            if subs:
                subs.discard(self._queue)

    async def get_message(
        self, ignore_subscribe_messages: bool = True, timeout: float = 0.0
    ) -> dict[str, str] | None:
        try:
            if timeout and timeout > 0:
                return await asyncio.wait_for(self._queue.get(), timeout=timeout)
            return self._queue.get_nowait()
        except (TimeoutError, asyncio.QueueEmpty):
            return None

    async def close(self) -> None:
        for ch in list(self._channels):
            await self.unsubscribe(ch)


class FakeRedis:
    """In-memory async Redis stub for unit/integration tests."""

    def __init__(self) -> None:
        self._store: dict[str, str] = {}
        self._subscribers: dict[str, set[asyncio.Queue[dict[str, str]]]] = {}

    async def get(self, key: str) -> str | None:
        return self._store.get(key)

    async def set(
        self,
        key: str,
        value: str,
        ex: int | None = None,
        nx: bool = False,
    ) -> bool | None:
        if nx and key in self._store:
            return None
        self._store[key] = value
        return True

    async def delete(self, key: str) -> int:
        return 1 if self._store.pop(key, None) is not None else 0

    async def publish(self, channel: str, message: str) -> int:
        subs = list(self._subscribers.get(channel, set()))
        for q in subs:
            await q.put({"type": "message", "channel": channel, "data": message})
        return len(subs)

    def pubsub(self) -> FakePubSub:
        return FakePubSub(self)


@pytest.fixture
def mock_redis_client() -> FakeRedis:
    """In-memory FakeRedis client."""
    return FakeRedis()


@pytest.fixture
def mock_arq_pool():
    """Mock ARQ Redis connection pool."""
    pool = AsyncMock()
    pool.enqueue_job = AsyncMock(return_value=MagicMock(job_id="mock_job_123"))
    return pool


@pytest.fixture
async def client(
    db_session: AsyncSession,
    mock_arq_pool,
    mock_redis_client: FakeRedis,
) -> AsyncGenerator[AsyncClient, None]:
    """Test HTTP client with overridden DB session, ARQ queue, and Redis dependencies."""

    async def override_get_db():
        yield db_session

    async def override_get_arq_pool():
        return mock_arq_pool

    async def override_get_redis_client():
        return mock_redis_client

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_arq_pool] = override_get_arq_pool
    app.dependency_overrides[get_redis_client] = override_get_redis_client

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    app.dependency_overrides.clear()

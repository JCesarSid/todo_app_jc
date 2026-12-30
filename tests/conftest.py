# pytest -m debug -v -s ./tests/test_tasks.py

import logging
import os

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Use an in-memory SQLite for tests — never touches the real DB
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["SECRET_KEY"] = "test-secret-key-for-unit-tests-only-32ch"

from app.core.database import Base, get_db  # noqa: E402
from app.core.logging import setup_logging  # noqa: E402
from app.main import app  # noqa: E402

# ---------------------------------------------------------------------------
# Logging — ensure the file handler is active during test runs too
# ---------------------------------------------------------------------------
setup_logging(level=logging.INFO)
logger = logging.getLogger("tests")

TEST_ENGINE = create_async_engine(
    "sqlite+aiosqlite:///:memory:",
    connect_args={"check_same_thread": False},
)

TestSessionLocal = async_sessionmaker(
    bind=TEST_ENGINE,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_db(request):
    """Create all tables before each test, drop after."""
    test_name = request.node.nodeid
    logger.info("=" * 70)
    logger.info("TEST START | %s", test_name)
    logger.info("=" * 70)
    logger.info("Setting the DB")

    async with TEST_ENGINE.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("FIXTURE | setup_db | tables created (in-memory SQLite)")

    yield

    # Teardown commented out intentionally — preserves data between test runs
    # so records created via the frontend and backend remain visible.
    # Uncomment to restore full isolation between tests.
    # async with TEST_ENGINE.begin() as conn:
    #     await conn.run_sync(Base.metadata.drop_all)
    # logger.info("FIXTURE | setup_db | tables dropped")
    logger.info("TEST END   | %s", test_name)


@pytest_asyncio.fixture
async def db_session() -> AsyncSession:
    logger.info("FIXTURE | db_session | opening session")
    logger.info("=" * 70)
    async with TestSessionLocal() as session:
        yield session
    logger.info("FIXTURE | db_session | session closed")


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    """Async HTTP client with the test DB injected."""
    logger.info("FIXTURE | client | creating AsyncClient with test DB override")
    logger.info("=" * 70)

    async def override_get_db():
        async with TestSessionLocal() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        logger.info("FIXTURE | client | ready")
        yield ac

    app.dependency_overrides.clear()
    logger.info("FIXTURE | client | dependency overrides cleared")


# ---------------------------------------------------------------------------
# Helper fixtures
# ---------------------------------------------------------------------------

REGISTER_PAYLOAD = {
    "username": "testuser",
    "email": "test@example.com",
    "password": "Str0ngPass",
}


@pytest_asyncio.fixture
async def registered_user(client: AsyncClient) -> dict:
    """Register a user and return the response JSON."""
    logger.info(
        "FIXTURE | registered_user | registering username=%s email=%s",
        REGISTER_PAYLOAD["username"],
        REGISTER_PAYLOAD["email"],
    )
    
    resp = await client.post("/api/v1/auth/register", json=REGISTER_PAYLOAD)
    assert resp.status_code == 201
    data = resp.json()
    logger.info(
        "FIXTURE | registered_user | success | user_id=%d username=%s",
        data["id"],
        data["username"],
    )
    return data


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient, registered_user) -> dict:
    """Return Authorization headers for the registered user."""
    logger.info(
        "FIXTURE | auth_headers | logging in as username=%s",
        REGISTER_PAYLOAD["username"],
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"username": REGISTER_PAYLOAD["username"], "password": REGISTER_PAYLOAD["password"]},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    logger.info("FIXTURE | auth_headers | token obtained for user_id=%d", registered_user["id"])
    return {"Authorization": f"Bearer {token}"}

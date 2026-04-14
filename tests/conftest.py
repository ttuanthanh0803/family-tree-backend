import os
from collections.abc import AsyncGenerator
from typing import Annotated

os.environ.setdefault("POSTGRES_USER", "testuser")
os.environ.setdefault("POSTGRES_PASSWORD", "testpass")
os.environ.setdefault("POSTGRES_SERVER", "localhost")
os.environ.setdefault("POSTGRES_PORT", "5432")
os.environ.setdefault("POSTGRES_DB", "testdb")
os.environ.setdefault("SECRET_KEY", "supersecretkey-for-testing")

import pytest_asyncio
from fastapi import Depends
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.adapters.clients.security import PasswordHasherAdapter
from app.adapters.repository.models import Base
from app.adapters.repository.unit_of_work import SqlAlchemyUnitOfWork
from app.core.services import auth as auth_app
from app.entrypoints.api.dependencies import get_db, get_uow
from main import create_app
from tests.helpers import (
    SYSTEM_ADMIN_FULL_NAME,
    SYSTEM_ADMIN_PASSWORD,
    SYSTEM_ADMIN_PHONE,
)

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite+aiosqlite:///:memory:")

if TEST_DATABASE_URL.startswith("sqlite"):
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
else:
    engine = create_async_engine(TEST_DATABASE_URL, pool_pre_ping=True)

TestingSessionLocal = async_sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class _EmptyCursor:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    def __aiter__(self):
        return self

    async def __anext__(self):
        raise StopAsyncIteration


class _DummyAqlExecutor:
    async def execute(self, *args, **kwargs):
        return _EmptyCursor()


class _DummyCollection:
    async def get(self, *args, **kwargs):
        return None

    async def insert(self, *args, **kwargs):
        return None

    async def update(self, *args, **kwargs):
        return None

    async def delete(self, *args, **kwargs):
        return None


class DummyGraphDb:
    def __init__(self) -> None:
        self.aql = _DummyAqlExecutor()

    def collection(self, name: str) -> _DummyCollection:
        return _DummyCollection()

    async def version(self) -> str:
        return "test"


async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with TestingSessionLocal() as session:
        yield session


def override_get_uow(
    db: Annotated[AsyncSession, Depends(override_get_db)],
) -> SqlAlchemyUnitOfWork:
    return SqlAlchemyUnitOfWork(db, DummyGraphDb())


@pytest_asyncio.fixture(scope="function", autouse=True)
async def db_schema():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with TestingSessionLocal() as session:
        uow = SqlAlchemyUnitOfWork(session, DummyGraphDb())
        await auth_app.create_system_admin(
            uow,
            PasswordHasherAdapter(),
            auth_app.CreateManagedUserInput(
                phone_number=SYSTEM_ADMIN_PHONE,
                password=SYSTEM_ADMIN_PASSWORD,
                full_name=SYSTEM_ADMIN_FULL_NAME,
                must_change_password=False,
            ),
        )
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def db() -> AsyncGenerator[AsyncSession, None]:
    async with TestingSessionLocal() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def client() -> AsyncGenerator[AsyncClient, None]:
    test_app = create_app()
    test_app.dependency_overrides[get_db] = override_get_db
    test_app.dependency_overrides[get_uow] = override_get_uow
    transport = ASGITransport(app=test_app)
    async with AsyncClient(
        transport=transport, base_url="http://testserver"
    ) as test_client:
        yield test_client

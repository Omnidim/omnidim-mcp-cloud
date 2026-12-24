import json
import os
import secrets
from collections.abc import AsyncIterator, Callable, Iterator

import httpx
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://omni:omni@localhost:5433/omni_mcp")
os.environ.setdefault("PUBLIC_BASE_URL", "http://testserver")
os.environ.setdefault("DASHBOARD_BASE_URL", "http://localhost:3000")
os.environ.setdefault("ODOO_INTERNAL_BASE_URL", "http://localhost:8069")
os.environ.setdefault("ODOO_INTERNAL_SHARED_SECRET", "test-shared-secret")
os.environ.setdefault("TOKEN_SIGNING_KEY", "test-signing-key-padded-to-32-bytes!!")
os.environ.setdefault("BACKEND_BASE_URL", "https://omnidim.io/api/v1")

from app.main import create_app
from app.services import dispatcher, upstream_keys


@pytest.fixture
async def app() -> AsyncIterator[FastAPI]:
    instance = create_app()
    async with instance.router.lifespan_context(instance):
        yield instance


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    own_address = {"X-Real-IP": f"test-{secrets.token_hex(8)}"}
    async with AsyncClient(
        transport=transport, base_url="http://testserver", headers=own_address
    ) as ac:
        yield ac


@pytest.fixture
def session_factory(app: FastAPI) -> async_sessionmaker[AsyncSession]:
    factory: async_sessionmaker[AsyncSession] = app.state.session_factory
    return factory


@pytest.fixture
def revoked_key_ids() -> Iterator[list[int]]:
    ids: list[int] = []

    def handler(req: httpx.Request) -> httpx.Response:
        ids.append(json.loads(req.content)["api_key_id"])
        return httpx.Response(200, json={"revoked": True})

    transport = httpx.MockTransport(handler)
    upstream_keys.set_client_factory(lambda: httpx.AsyncClient(transport=transport))
    yield ids
    upstream_keys.reset_client_factory()


@pytest.fixture
def mock_backend() -> Callable[[Callable[[httpx.Request], httpx.Response]], list[httpx.Request]]:
    captured: list[httpx.Request] = []

    def setup(handler: Callable[[httpx.Request], httpx.Response]) -> list[httpx.Request]:
        def wrapped(req: httpx.Request) -> httpx.Response:
            captured.append(req)
            return handler(req)

        transport = httpx.MockTransport(wrapped)
        dispatcher.set_client_factory(lambda: httpx.AsyncClient(transport=transport))
        return captured

    yield setup
    dispatcher.reset_client_factory()

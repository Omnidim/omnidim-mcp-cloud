from datetime import timedelta

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import AuthorizeAttempts
from app.security import hash_secret
from app.services import authorize_limit
from app.services.purge import GRACE_AFTER_EXPIRY, purge_expired


@pytest.fixture(autouse=True)
def three_attempts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(authorize_limit, "MAX_ATTEMPTS", 3)


async def attempt(client: AsyncClient, **headers: str) -> Response:
    params = {
        "client_id": "unknown",
        "redirect_uri": "https://app.example.com/callback",
        "response_type": "code",
        "code_challenge": "c" * 43,
        "code_challenge_method": "S256",
    }
    sent = {name.replace("_", "-"): value for name, value in headers.items()}
    return await client.get("/authorize", params=params, headers=sent)


async def use_up_attempts(client: AsyncClient) -> None:
    for _ in range(3):
        assert (await attempt(client)).status_code == 400


async def test_attempts_over_the_limit_are_refused(client: AsyncClient) -> None:
    await use_up_attempts(client)
    res = await attempt(client)
    assert res.status_code == 429
    assert res.headers["retry-after"] == "60"
    assert res.json()["error"] == "temporarily_unavailable"


async def test_another_address_has_its_own_limit(client: AsyncClient) -> None:
    await use_up_attempts(client)
    other = client.headers["x-real-ip"] + "-other"
    assert (await attempt(client, x_real_ip=other)).status_code == 400


async def test_forwarded_for_header_does_not_reset_the_limit(client: AsyncClient) -> None:
    await use_up_attempts(client)
    assert (await attempt(client, x_forwarded_for="198.51.100.7")).status_code == 429


async def test_attempts_are_allowed_again_in_the_next_window(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await use_up_attempts(client)
    assert (await attempt(client)).status_code == 429
    monkeypatch.setattr(authorize_limit, "WINDOW", timedelta(0))
    assert (await attempt(client)).status_code == 400
    monkeypatch.undo()
    monkeypatch.setattr(authorize_limit, "MAX_ATTEMPTS", 1)
    assert (await attempt(client)).status_code == 429


async def test_purge_removes_only_old_attempts(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await attempt(client)
    address_hash = hash_secret(client.headers["x-real-ip"])
    row = select(AuthorizeAttempts.window_started_at).where(
        AuthorizeAttempts.address_hash == address_hash
    )
    async with session_factory() as session:
        started = (await session.execute(row)).scalar_one()
        rows = select(func.count()).select_from(row.subquery())
        await purge_expired(session, started + GRACE_AFTER_EXPIRY)
        assert (await session.execute(rows)).scalar_one() == 1
        await purge_expired(session, started + GRACE_AFTER_EXPIRY + timedelta(seconds=1))
        assert (await session.execute(rows)).scalar_one() == 0

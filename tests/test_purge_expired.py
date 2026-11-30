import json
from datetime import UTC, datetime, timedelta

import httpx
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import AccessToken, AuthorizationCode, AuthorizationRequest, RefreshToken
from app.services import upstream_keys
from app.services.purge import Purged, purge_expired
from tests.oauth_flow import SECRET, approve, new_browser_id, new_user_id, refresh

TWO_DAYS_ON = timedelta(days=2)


async def _purge(
    session_factory: async_sessionmaker[AsyncSession], ahead: timedelta = TWO_DAYS_ON
) -> Purged:
    async with session_factory() as session:
        purged = await purge_expired(session, datetime.now(UTC) + ahead)
    return purged


async def _rows(
    session_factory: async_sessionmaker[AsyncSession],
    model: type[AccessToken]
    | type[RefreshToken]
    | type[AuthorizationRequest]
    | type[AuthorizationCode],
    client_id: str,
) -> int:
    async with session_factory() as session:
        count = (
            await session.execute(
                select(func.count()).select_from(model).where(model.client_id == client_id)
            )
        ).scalar_one()
    return int(count)


async def _connections(client: AsyncClient, odoo_user_id: int) -> list[dict[str, object]]:
    res = await client.get(f"/internal/connections/{odoo_user_id}", headers=SECRET)
    assert res.status_code == 200, res.text
    connections: list[dict[str, object]] = res.json()["connections"]
    return connections


async def test_an_idle_connection_still_refreshes_and_lists_after_a_purge(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    revoked_key_ids: list[int],
) -> None:
    user = new_user_id()
    grant = await approve(
        client, app_name="Claude", odoo_user_id=user, api_key_id=901, browser_id=new_browser_id()
    )
    grant = await refresh(client, grant)
    grant = await refresh(client, grant)
    listed_before = await _connections(client, user)

    await _purge(session_factory)

    assert await _rows(session_factory, AccessToken, grant["client_id"]) == 2
    assert await _connections(client, user) == listed_before
    assert 901 not in revoked_key_ids
    grant = await refresh(client, grant)
    res = await client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {grant['access_token']}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
    )
    assert res.status_code == 200, res.text


async def test_a_reused_refresh_token_still_ends_the_connection_after_a_purge(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    revoked_key_ids: list[int],
) -> None:
    user = new_user_id()
    first = await approve(
        client, app_name="Cursor", odoo_user_id=user, api_key_id=902, browser_id=None
    )
    second = await refresh(client, first)

    await _purge(session_factory)

    reused = await client.post(
        "/token",
        data={
            "grant_type": "refresh_token",
            "client_id": first["client_id"],
            "refresh_token": first["refresh_token"],
        },
    )
    assert reused.status_code == 400
    assert revoked_key_ids.count(902) == 1
    after = await client.post(
        "/token",
        data={
            "grant_type": "refresh_token",
            "client_id": second["client_id"],
            "refresh_token": second["refresh_token"],
        },
    )
    assert after.status_code == 400


async def test_an_ended_connection_leaves_no_token_rows(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    revoked_key_ids: list[int],
) -> None:
    user = new_user_id()
    grant = await approve(
        client, app_name="Windsurf", odoo_user_id=user, api_key_id=903, browser_id=None
    )
    await refresh(client, grant)
    res = await client.post(
        "/internal/connections/disconnect",
        headers=SECRET,
        json={"odoo_user_id": user, "apps": ["Windsurf"]},
    )
    assert res.status_code == 200, res.text
    assert revoked_key_ids == [903]

    await _purge(session_factory)

    assert revoked_key_ids.count(903) == 1
    assert await _rows(session_factory, AccessToken, grant["client_id"]) == 0
    assert await _rows(session_factory, RefreshToken, grant["client_id"]) == 0


async def test_a_lapsed_connection_has_its_api_key_revoked_before_its_rows_go(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    revoked_key_ids: list[int],
) -> None:
    grant = await approve(
        client, app_name="Codex", odoo_user_id=new_user_id(), api_key_id=904, browser_id=None
    )

    await _purge(session_factory, ahead=timedelta(days=92))

    assert 904 in revoked_key_ids
    assert await _rows(session_factory, AccessToken, grant["client_id"]) == 0
    assert await _rows(session_factory, RefreshToken, grant["client_id"]) == 0


async def test_unfinished_sign_ins_are_removed_once_expired(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    revoked_key_ids: list[int],
) -> None:
    res = await client.post(
        "/register",
        json={"redirect_uris": ["https://example.com/cb"], "client_name": "Abandoned"},
    )
    client_id = res.json()["client_id"]
    res = await client.get(
        "/authorize",
        params={
            "client_id": client_id,
            "redirect_uri": "https://example.com/cb",
            "response_type": "code",
            "code_challenge": "x" * 43,
            "code_challenge_method": "S256",
            "scope": "omnidim:all",
            "state": "s",
        },
        follow_redirects=False,
    )
    assert res.status_code in (302, 303), res.text
    unused = await client.get(
        "/authorize",
        params={
            "client_id": client_id,
            "redirect_uri": "https://example.com/cb",
            "response_type": "code",
            "code_challenge": "y" * 43,
            "code_challenge_method": "S256",
            "scope": "omnidim:all",
            "state": "s",
        },
        follow_redirects=False,
    )
    res = await client.post(
        "/internal/issue-code",
        headers=SECRET,
        json={
            "request_id": unused.headers["location"].rsplit("=", 1)[1],
            "odoo_user_id": new_user_id(),
            "odoo_api_key_id": 905,
            "odoo_api_key_value": "key-905",
            "approved_scope": "omnidim:all",
        },
    )
    assert res.status_code == 200, res.text

    await _purge(session_factory, ahead=timedelta(seconds=0))
    assert await _rows(session_factory, AuthorizationRequest, client_id) == 2
    assert await _rows(session_factory, AuthorizationCode, client_id) == 1

    await _purge(session_factory)
    assert await _rows(session_factory, AuthorizationRequest, client_id) == 0
    assert await _rows(session_factory, AuthorizationCode, client_id) == 0


async def test_a_lapsed_connection_keeps_its_rows_until_odoo_confirms_the_revoke(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    odoo_up = False
    revoked: list[int] = []

    def odoo(req: httpx.Request) -> httpx.Response:
        if not odoo_up:
            return httpx.Response(503)
        revoked.append(json.loads(req.content)["api_key_id"])
        return httpx.Response(200, json={"revoked": True})

    upstream_keys.set_client_factory(lambda: httpx.AsyncClient(transport=httpx.MockTransport(odoo)))
    try:
        grant = await approve(
            client, app_name="Zed", odoo_user_id=new_user_id(), api_key_id=906, browser_id=None
        )

        await _purge(session_factory, ahead=timedelta(days=92))
        assert await _rows(session_factory, AccessToken, grant["client_id"]) > 0

        odoo_up = True
        await _purge(session_factory, ahead=timedelta(days=92))
        assert 906 in revoked
        assert await _rows(session_factory, AccessToken, grant["client_id"]) == 0
    finally:
        upstream_keys.reset_client_factory()

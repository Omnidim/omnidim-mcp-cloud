import asyncio

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.services.token import TokenError, exchange_authorization_code
from tests.oauth_flow import REDIRECT, SECRET, new_user_id, pkce


async def _issued_code(client: AsyncClient) -> dict[str, str]:
    res = await client.post("/register", json={"redirect_uris": [REDIRECT], "client_name": "t"})
    client_id = res.json()["client_id"]
    verifier, challenge = pkce()
    res = await client.get(
        "/authorize",
        params={
            "client_id": client_id,
            "redirect_uri": REDIRECT,
            "response_type": "code",
            "code_challenge": challenge,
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
            "request_id": res.headers["location"].rsplit("=", 1)[1],
            "odoo_user_id": new_user_id(),
            "odoo_api_key_id": 1,
            "odoo_api_key_value": "key-1",
            "approved_scope": "omnidim:all",
        },
    )
    assert res.status_code == 200, res.text
    return {
        "client_id": client_id,
        "client_secret": None,
        "code": res.json()["code"],
        "redirect_uri": REDIRECT,
        "code_verifier": verifier,
    }


async def test_a_code_exchanged_in_two_open_transactions_issues_tokens_once(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    exchange = await _issued_code(client)
    async with session_factory() as first, session_factory() as second:
        await exchange_authorization_code(first, **exchange)
        racing = asyncio.create_task(exchange_authorization_code(second, **exchange))
        await asyncio.wait({racing}, timeout=0.5)
        await first.commit()
        with pytest.raises(TokenError, match="code already used"):
            await racing

from typing import Any

import pytest
from httpx import AsyncClient

from app.config import get_settings
from tests.oauth_flow import mint_access_token


async def _rpc(client: AsyncClient, method: str, params: dict[str, Any] | None = None) -> Any:
    token = await mint_access_token(client)
    res = await client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {token}"},
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
    )
    return res.json()


async def test_connect_integration_is_listed_as_read_only(client: AsyncClient) -> None:
    body = await _rpc(client, "tools/list")
    tools = {t["name"]: t for t in body["result"]["tools"]}

    tool = tools["connectIntegration"]
    assert tool["annotations"]["readOnlyHint"] is True
    assert tool["inputSchema"]["required"] == ["integration_type"]


@pytest.mark.parametrize("integration_type", ["calendly", "google_sheets", "hubspot"])
async def test_connect_integration_returns_the_connect_dialog_link(
    client: AsyncClient, integration_type: str
) -> None:
    body = await _rpc(
        client,
        "tools/call",
        {"name": "connectIntegration", "arguments": {"integration_type": integration_type}},
    )

    text = body["result"]["content"][0]["text"]
    base = get_settings().dashboard_base_url.rstrip("/")
    assert body["result"]["isError"] is False
    assert f"{base}/integration?connect={integration_type}" in text
    assert "`listIntegrations`" in text


async def test_connect_integration_refuses_a_type_without_sign_in(client: AsyncClient) -> None:
    body = await _rpc(
        client,
        "tools/call",
        {"name": "connectIntegration", "arguments": {"integration_type": "custom_api"}},
    )

    assert body["error"]["code"] == -32602
    assert "calendly" in body["error"]["message"]


async def test_connect_integration_needs_a_token(client: AsyncClient) -> None:
    res = await client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "connectIntegration", "arguments": {"integration_type": "slack"}},
        },
    )

    assert res.status_code == 401

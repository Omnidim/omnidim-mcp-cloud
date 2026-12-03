import re
from typing import Any

import pytest
from httpx import AsyncClient

from app.config import get_settings
from app.routes.mcp import _tools_for_listing
from tests.oauth_flow import mint_access_token


async def _rpc(client: AsyncClient, method: str, params: dict[str, Any] | None = None) -> Any:
    token = await mint_access_token(client)
    res = await client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {token}"},
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
    )
    return res.json()


async def test_connect_phone_number_is_listed_as_read_only(client: AsyncClient) -> None:
    body = await _rpc(client, "tools/list")
    tools = {t["name"]: t for t in body["result"]["tools"]}

    tool = tools["connectPhoneNumber"]
    assert tool["annotations"]["readOnlyHint"] is True
    assert tool["inputSchema"]["required"] == ["provider"]


@pytest.mark.parametrize(
    ("provider", "path", "list_tool"),
    [
        ("twilio", "/phone-numbers?import=twilio", "listPhoneNumbers"),
        ("exotel", "/phone-numbers?import=exotel", "listPhoneNumbers"),
        ("sip_trunk", "/phone-numbers?import=sip_trunk", "listPhoneNumbers"),
        ("whatsapp", "/whatsapp/connect", "listWhatsappNumbers"),
    ],
)
async def test_connect_phone_number_returns_the_dashboard_link(
    client: AsyncClient, provider: str, path: str, list_tool: str
) -> None:
    body = await _rpc(
        client, "tools/call", {"name": "connectPhoneNumber", "arguments": {"provider": provider}}
    )

    text = body["result"]["content"][0]["text"]
    assert body["result"]["isError"] is False
    assert f"{get_settings().dashboard_base_url.rstrip('/')}{path}" in text
    assert f"`{list_tool}`" in text


async def test_connect_phone_number_refuses_an_unknown_provider(client: AsyncClient) -> None:
    body = await _rpc(
        client, "tools/call", {"name": "connectPhoneNumber", "arguments": {"provider": "plivo"}}
    )

    assert body["error"]["code"] == -32602
    assert "twilio" in body["error"]["message"]


_SECRET_INPUT = re.compile(r"(password|secret|token|api_key|^pin|^headers)$", re.IGNORECASE)


def _secret_inputs(node: Any, path: str) -> list[str]:
    if not isinstance(node, dict):
        return []
    found: list[str] = []
    for key, prop in (node.get("properties") or {}).items():
        if _SECRET_INPUT.search(key) or (
            isinstance(prop, dict) and prop.get("format") == "password"
        ):
            found.append(f"{path}.{key}")
        found += _secret_inputs(prop, f"{path}.{key}")
    found += _secret_inputs(node.get("items"), f"{path}[]")
    return found


def test_no_tool_asks_for_a_third_party_secret() -> None:
    asking = [
        found
        for tool in _tools_for_listing(read_only=False, operator=True)
        for found in _secret_inputs(tool["inputSchema"], tool["name"])
    ]

    assert asking == []

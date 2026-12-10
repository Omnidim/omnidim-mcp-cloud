import json
from collections.abc import Callable
from typing import Any

import httpx
from httpx import AsyncClient

from tests.oauth_flow import mint_access_token
from tests.test_reply_parts import large_agent

MockBackend = Callable[[Callable[[httpx.Request], httpx.Response]], list[httpx.Request]]


async def _rpc(client: AsyncClient, token: str, path: str, params: Any) -> Any:
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}
    res = await client.post(path, headers={"Authorization": f"Bearer {token}"}, json=body)
    return res.json()


async def test_read_part_returns_one_section_in_full(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json=large_agent()))

    body = await _rpc(
        client,
        token,
        "/mcp",
        {
            "name": "readPart",
            "arguments": {
                "tool": "getAgent",
                "arguments": {"agent_id": 291893},
                "part": "/context_breakdown/4/context_body",
            },
        },
    )

    reply = json.loads(body["result"]["content"][0]["text"])
    assert reply["value"] == large_agent()["context_breakdown"][4]["context_body"]
    assert [r.method for r in captured] == ["GET"]


async def test_read_part_refuses_a_tool_that_changes_data(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _rpc(
        client,
        token,
        "/mcp",
        {
            "name": "readPart",
            "arguments": {"tool": "deleteAgent", "arguments": {"agent_id": 1}, "part": ""},
        },
    )

    assert body["error"]["code"] == -32602
    assert "fetch with GET" in body["error"]["message"]
    assert captured == []


async def test_read_part_on_the_read_only_endpoint_refuses_a_write_tool(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _rpc(
        client,
        token,
        "/mcp/readonly",
        {
            "name": "readPart",
            "arguments": {"tool": "updateAgent", "arguments": {"agent_id": 1}, "part": ""},
        },
    )

    assert body["error"]["code"] == -32602
    assert captured == []


async def test_read_part_without_a_part_is_refused(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _rpc(
        client,
        token,
        "/mcp",
        {"name": "readPart", "arguments": {"tool": "getAgent", "arguments": {"agent_id": 1}}},
    )

    assert body["error"]["code"] == -32602
    assert "JSON Pointer" in body["error"]["message"]
    assert captured == []


async def test_read_part_requires_bearer(client: AsyncClient) -> None:
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "readPart"}}
    res = await client.post("/mcp", json=body)
    assert res.status_code == 401


async def test_read_part_refuses_a_tool_that_is_not_an_api_tool(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _rpc(
        client,
        token,
        "/mcp",
        {"name": "readPart", "arguments": {"tool": "readGuide", "arguments": {}, "part": ""}},
    )

    assert body["error"]["code"] == -32602
    assert "API tools only" in body["error"]["message"]
    assert captured == []

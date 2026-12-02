import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from httpx import AsyncClient

from app.routes import mcp as mcp_route
from tests.oauth_flow import SECRET, mint_access_token

LITE_TOOLS = {"searchTools", "describeTool", "runTool"}
READ_GRANT = {
    "odoo_user_id": 4101,
    "odoo_api_key_id": 778,
    "odoo_api_key_value": "k-plain",
    "scope": "omnidim:read",
}


async def _rpc(client: AsyncClient, token: str, path: str, method: str, params: Any = None) -> Any:
    body: dict[str, Any] = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        body["params"] = params
    res = await client.post(path, headers={"Authorization": f"Bearer {token}"}, json=body)
    return res.json()


async def _call(client: AsyncClient, token: str, name: str, arguments: dict[str, Any]) -> Any:
    return await _rpc(
        client, token, "/mcp/lite", "tools/call", {"name": name, "arguments": arguments}
    )


def _payload(body: Any) -> Any:
    return json.loads(body["result"]["content"][0]["text"])


async def test_lite_lists_three_tools_at_a_tenth_of_the_full_size(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    lite = (await _rpc(client, token, "/mcp/lite", "tools/list"))["result"]["tools"]
    full = (await _rpc(client, token, "/mcp", "tools/list"))["result"]["tools"]

    assert {t["name"] for t in lite} == LITE_TOOLS
    assert len(json.dumps(lite)) * 10 < len(json.dumps(full))


async def test_search_finds_a_tool_by_its_words_without_schemas(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    found = _payload(await _call(client, token, "searchTools", {"query": "list agents"}))

    names = [t["name"] for t in found["tools"]]
    assert names[0] == "listAgents"
    assert all(set(t) == {"name", "summary"} for t in found["tools"])


async def test_search_matches_tool_titles_and_ignores_filler_words(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    found = _payload(await _call(client, token, "searchTools", {"query": "start a campaign"}))

    assert "createBulkCall" in [t["name"] for t in found["tools"]]


async def test_search_without_words_names_every_tool_the_caller_may_use(
    client: AsyncClient,
) -> None:
    token = await mint_access_token(client)

    full = (await _rpc(client, token, "/mcp", "tools/list"))["result"]["tools"]
    found = _payload(await _call(client, token, "searchTools", {}))

    assert set(found["names"]) == {t["name"] for t in full}
    assert "createSupportCase" not in found["names"]


async def test_describe_returns_the_same_schema_as_the_full_list(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    full = (await _rpc(client, token, "/mcp", "tools/list"))["result"]["tools"]
    described = _payload(await _call(client, token, "describeTool", {"name": "dispatchCall"}))

    assert described == next(t for t in full if t["name"] == "dispatchCall")


async def test_describe_hides_operator_only_tools(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    body = await _call(client, token, "describeTool", {"name": "createSupportCase"})

    assert body["error"]["code"] == -32602


async def test_run_calls_the_named_tool(
    client: AsyncClient,
    mock_backend: Callable[[Callable[[httpx.Request], httpx.Response]], list[httpx.Request]],
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"bots": []}))

    body = await _call(client, token, "runTool", {"name": "listAgents", "arguments": {}})

    assert body["result"]["isError"] is False
    assert len(captured) == 1


async def test_run_refuses_operator_only_tools_without_calling_the_api(
    client: AsyncClient,
    mock_backend: Callable[[Callable[[httpx.Request], httpx.Response]], list[httpx.Request]],
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _call(client, token, "runTool", {"name": "createSupportCase", "arguments": {}})

    assert body["error"]["code"] == -32602
    assert captured == []


async def test_run_rejects_a_call_without_a_tool_name(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    body = await _call(client, token, "runTool", {"arguments": {}})

    assert body["error"]["code"] == -32602


async def test_lite_requires_bearer(client: AsyncClient) -> None:
    res = await client.post("/mcp/lite", json={"jsonrpc": "2.0", "id": 1, "method": "initialize"})

    assert res.status_code == 401
    assert res.headers["WWW-Authenticate"].lower().startswith("bearer")


async def test_search_returns_at_most_ten_tools(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    found = _payload(await _call(client, token, "searchTools", {"query": "call"}))

    assert len(found["tools"]) == 10


async def test_a_read_only_grant_finds_and_describes_only_read_tools(client: AsyncClient) -> None:
    res = await client.post("/internal/issue-token", headers=SECRET, json=READ_GRANT)
    token = res.json()["access_token"]

    names = _payload(await _call(client, token, "searchTools", {}))["names"]
    described = await _call(client, token, "describeTool", {"name": "dispatchCall"})

    assert "listAgents" in names
    assert "dispatchCall" not in names
    assert described["error"]["code"] == -32602


async def test_run_does_not_run_itself(
    client: AsyncClient,
    mock_backend: Callable[[Callable[[httpx.Request], httpx.Response]], list[httpx.Request]],
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"bots": []}))

    body = await _call(
        client,
        token,
        "runTool",
        {"name": "runTool", "arguments": {"name": "listAgents", "arguments": {}}},
    )

    assert "error" in body or body["result"]["isError"] is True
    assert captured == []


async def test_each_lite_call_logs_the_query_and_the_tool_it_ran(
    client: AsyncClient,
    mock_backend: Callable[[Callable[[httpx.Request], httpx.Response]], list[httpx.Request]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    token = await mint_access_token(client)
    mock_backend(lambda req: httpx.Response(200, json={"bots": []}))
    lines: list[dict[str, Any]] = []
    monkeypatch.setattr(
        mcp_route.log, "info", lambda event, **fields: lines.append({"event": event, **fields})
    )

    await _call(client, token, "searchTools", {"query": "zzqx"})
    await _call(client, token, "runTool", {"name": "listAgents", "arguments": {}})

    lite = [line for line in lines if line["event"] == "mcp_lite_tool"]
    assert lite[0] | {"client_id": None} == {
        "event": "mcp_lite_tool",
        "tool": "searchTools",
        "query": "zzqx",
        "found": 0,
        "target": None,
        "client_id": None,
    }
    assert lite[1]["tool"] == "runTool"
    assert lite[1]["target"] == "listAgents"

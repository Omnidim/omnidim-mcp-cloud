from typing import Any

import httpx
import pytest
from httpx import AsyncClient

from app.config import Settings, get_settings
from app.routes import mcp
from app.routes.mcp import _OPERATOR_ONLY_TOOLS, _tools_for_listing
from tests.oauth_flow import mint_access_token

OPEN = [
    "initialize",
    "ping",
    "tools/list",
    "prompts/list",
    "resources/list",
    "resources/templates/list",
]
CLOSED = [
    ("prompts/get", {"name": "audit_calls"}),
    ("tools/call", {"name": "listAgents", "arguments": {}}),
    ("tools/call", {"name": "searchDocs", "arguments": {"query": "calls"}}),
    ("tools/call", {"name": "readPart", "arguments": {}}),
    ("no/such/method", {}),
]


@pytest.fixture
def public_list(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "public_tool_list", True)


async def _send(
    client: AsyncClient,
    method: str,
    params: dict[str, Any] | None = None,
    *,
    path: str = "/mcp",
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    return await client.post(path, headers=headers or {}, json=body)


@pytest.mark.parametrize("method", OPEN)
async def test_lists_stay_behind_sign_in_until_switched_on(
    client: AsyncClient, method: str
) -> None:
    assert (await _send(client, method)).status_code == 401


@pytest.mark.usefixtures("public_list")
@pytest.mark.parametrize("path", ["/mcp", "/mcp/readonly"])
async def test_an_app_without_a_token_connects_and_is_asked_to_sign_in_at_the_first_tool(
    client: AsyncClient, path: str
) -> None:
    hello = await _send(client, "initialize", path=path)
    ready = await client.post(
        path, json={"jsonrpc": "2.0", "method": "notifications/initialized"}
    )
    tool = await _send(client, "tools/call", {"name": "listAgents"}, path=path)

    assert hello.json()["result"]["serverInfo"]["name"]
    assert ready.status_code == 202
    assert tool.status_code == 401
    assert "resource_metadata=" in tool.headers["WWW-Authenticate"]


@pytest.mark.usefixtures("public_list")
async def test_hello_says_the_same_with_and_without_a_token(client: AsyncClient) -> None:
    token = await mint_access_token(client)
    signed_in = await _send(client, "initialize", headers={"Authorization": f"Bearer {token}"})

    assert signed_in.json() == (await _send(client, "initialize")).json()


@pytest.mark.usefixtures("public_list")
@pytest.mark.parametrize(("path", "read_only"), [("/mcp", False), ("/mcp/readonly", True)])
async def test_anyone_can_list_the_tools_a_full_account_sees(
    client: AsyncClient, path: str, read_only: bool
) -> None:
    res = await _send(client, "tools/list", path=path)

    assert res.status_code == 200
    assert res.json()["result"]["tools"] == _tools_for_listing(read_only)


@pytest.mark.usefixtures("public_list")
async def test_the_public_list_never_names_an_operator_tool(client: AsyncClient) -> None:
    listed = {t["name"] for t in (await _send(client, "tools/list")).json()["result"]["tools"]}

    assert _OPERATOR_ONLY_TOOLS
    assert not listed & _OPERATOR_ONLY_TOOLS


@pytest.mark.usefixtures("public_list")
async def test_anyone_can_open_the_canvas_the_tool_list_points_at(client: AsyncClient) -> None:
    tools = (await _send(client, "tools/list")).json()["result"]["tools"]
    uri = next(t for t in tools if t["name"] == "showWorkflow")["_meta"]["ui"]["resourceUri"]

    listed = (await _send(client, "resources/list")).json()["result"]["resources"]
    opened = await _send(client, "resources/read", {"uri": uri})

    assert uri in {r["uri"] for r in listed}
    assert opened.json()["result"]["contents"][0]["mimeType"] == "text/html;profile=mcp-app"


@pytest.mark.usefixtures("public_list")
@pytest.mark.parametrize("path", ["/mcp", "/mcp/readonly"])
@pytest.mark.parametrize(("method", "params"), CLOSED)
async def test_everything_else_still_asks_for_sign_in(
    client: AsyncClient, path: str, method: str, params: dict[str, Any]
) -> None:
    res = await _send(client, method, params, path=path)

    assert res.status_code == 401
    assert "resource_metadata=" in res.headers["WWW-Authenticate"]
    assert "result" not in res.json()


@pytest.mark.usefixtures("public_list")
@pytest.mark.parametrize("authorization", ["Bearer not-a-real-token", "Basic abc", "Bearer", ""])
async def test_a_bad_token_is_refused_so_the_app_refreshes_it(
    client: AsyncClient, authorization: str
) -> None:
    res = await _send(client, "tools/list", headers={"Authorization": authorization})

    assert res.status_code == 401


@pytest.mark.usefixtures("public_list")
async def test_the_newest_protocol_still_signs_in_first(client: AsyncClient) -> None:
    version = "2026-07-28"
    meta = {"_meta": {"io.modelcontextprotocol/protocolVersion": version}}
    for method in ("server/discover", "tools/list", "ping"):
        headers = {"MCP-Protocol-Version": version, "Mcp-Method": method}
        assert (await _send(client, method, meta, headers=headers)).status_code == 401
        assert (await _send(client, method, headers=headers)).status_code == 401
    note = {"jsonrpc": "2.0", "method": "notifications/initialized", "params": meta}
    assert (await client.post("/mcp", json=note)).status_code == 401


@pytest.mark.usefixtures("public_list")
@pytest.mark.parametrize(
    "raw",
    [
        b"{",
        b"[]",
        b"null",
        b'{"method": ["tools/list"]}',
        b"\xff",
        b"[" * 100_000,
        b'{"method": "ping", "id": NaN}',
        b'{"method": "ping", "id": 1e999}',
        b'{"method": "ping", "id": "\\ud800"}',
        b'{"method": "resources/read", "id": NaN, "params": {"uri": "ui://nope"}}',
        b'{"method": "tools/list", "id": NaN, "params": [1]}',
        b'{"method": "notifications/initialized", "id": 1}',
    ],
)
async def test_a_malformed_body_with_no_token_asks_for_sign_in(
    client: AsyncClient, raw: bytes
) -> None:
    res = await client.post("/mcp", content=raw, headers={"Content-Type": "application/json"})

    assert res.status_code == 401


@pytest.mark.usefixtures("public_list")
async def test_bad_params_with_no_token_get_a_plain_error(client: AsyncClient) -> None:
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": [1]}
    res = await client.post("/mcp", json=body)

    assert res.json()["error"]["code"] == -32602
    missing = await _send(client, "resources/read", {"uri": "ui://nope"})
    assert missing.json()["error"]["code"] == -32602


@pytest.mark.usefixtures("public_list")
async def test_a_signed_in_app_gets_the_same_list_as_before(client: AsyncClient) -> None:
    token = await mint_access_token(client)
    signed_in = await _send(
        client, "tools/list", headers={"Authorization": f"Bearer {token}"}
    )

    assert signed_in.json() == (await _send(client, "tools/list")).json()


@pytest.mark.parametrize(("value", "on"), [("", False), ("  ", False), ("true", True)])
def test_a_blank_setting_means_off(monkeypatch: pytest.MonkeyPatch, value: str, on: bool) -> None:
    monkeypatch.setenv("PUBLIC_TOOL_LIST", value)

    assert Settings.model_validate({}).public_tool_list is on


@pytest.mark.usefixtures("public_list")
@pytest.mark.parametrize("params", [{"uri": "ui://nope"}, {}, {"uri": 1}])
async def test_an_unknown_resource_gets_the_same_error_as_a_signed_in_app(
    client: AsyncClient, params: dict[str, Any]
) -> None:
    token = await mint_access_token(client)
    signed_in = await _send(
        client, "resources/read", params, headers={"Authorization": f"Bearer {token}"}
    )

    assert signed_in.json() == (await _send(client, "resources/read", params)).json()


@pytest.mark.usefixtures("public_list")
async def test_the_log_says_which_app_connected_without_signing_in(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    lines: list[dict[str, Any]] = []

    class Recorder:
        def info(self, event: str, **fields: Any) -> None:
            lines.append({"event": event, **fields})

    monkeypatch.setattr(mcp, "log", Recorder())
    await _send(client, "initialize", {"clientInfo": {"name": "Cursor", "version": "9"}})

    assert lines == [
        {
            "event": "mcp_public_request",
            "method": "initialize",
            "read_only": False,
            "client_app": "Cursor",
            "client_version": "9",
        }
    ]


@pytest.mark.usefixtures("public_list")
async def test_a_deep_request_with_no_token_asks_for_sign_in(client: AsyncClient) -> None:
    deep = "[" * 200 + "1" + "]" * 200
    body = f'{{"jsonrpc": "2.0", "id": {deep}, "method": "tools/list"}}'
    res = await client.post("/mcp", content=body, headers={"Content-Type": "application/json"})

    assert res.status_code == 401

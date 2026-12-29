import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from httpx import AsyncClient

from app._generated.tools import TOOLS
from app.compact_tools import EVERYDAY_TOOLS, find_tools
from app.procedures import EXTRA_TOOLS
from app.routes import mcp
from app.routes.mcp import _tools_for_listing
from app.services import dispatcher
from tests.oauth_flow import mint_access_token
from tests.test_read_only_grant import READ, _connect
from tests.test_tool_call_arg_names import _Recorder

MockBackend = Callable[[Callable[[httpx.Request], httpx.Response]], list[httpx.Request]]
COMPACT = "/mcp/compact"
RUNNERS = {"runReadTool", "runChangeTool", "runSensitiveTool"}
EVERY_TOOL = [t for t in (*TOOLS, *EXTRA_TOOLS) if not t.get("operator_only")]


async def _rpc(client: AsyncClient, token: str, method: str, params: Any = None) -> Any:
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    res = await client.post(COMPACT, headers={"Authorization": f"Bearer {token}"}, json=body)
    return res.json()


async def _call(client: AsyncClient, token: str, name: str, arguments: Any) -> Any:
    return await _rpc(client, token, "tools/call", {"name": name, "arguments": arguments})


async def _listed(client: AsyncClient, token: str) -> dict[str, Any]:
    return {t["name"]: t for t in (await _rpc(client, token, "tools/list"))["result"]["tools"]}


def _reply(body: Any) -> Any:
    return json.loads(body["result"]["content"][0]["text"])


def _choices(tool: Any) -> set[str]:
    return set(tool["inputSchema"]["properties"]["tool"]["enum"])


async def test_every_tool_is_listed_once_directly_or_under_a_runner(client: AsyncClient) -> None:
    tools = await _listed(client, await mint_access_token(client))

    assert set(tools) == EVERYDAY_TOOLS | RUNNERS | {"findTool"}
    reachable = [n for n in tools if n in EVERYDAY_TOOLS]
    for runner in sorted(RUNNERS):
        reachable += _choices(tools[runner])
    assert sorted(reachable) == sorted(t["name"] for t in EVERY_TOOL)


async def test_the_list_is_under_a_sixth_of_the_full_one(client: AsyncClient) -> None:
    tools = await _listed(client, await mint_access_token(client))

    full = len(json.dumps(_tools_for_listing(read_only=False)))
    assert len(json.dumps(list(tools.values()))) * 6 < full


async def test_reads_changes_and_sensitive_tools_never_share_a_runner(client: AsyncClient) -> None:
    tools = await _listed(client, await mint_access_token(client))
    by_name = {t["name"]: t for t in EVERY_TOOL}

    assert all(
        by_name[n]["annotations"]["readOnlyHint"] for n in _choices(tools["runReadTool"])
    )
    assert tools["runReadTool"]["annotations"]["readOnlyHint"] is True
    assert tools["runChangeTool"]["annotations"]["readOnlyHint"] is False
    assert tools["runSensitiveTool"]["annotations"]["destructiveHint"] is True
    assert tools["runSensitiveTool"]["annotations"]["openWorldHint"] is True
    risky = {
        "deleteAgent",
        "deleteKnowledgeBaseFile",
        "purchasePhoneNumber",
        "releasePhoneNumber",
        "createBulkCall",
        "bulkCallActions",
        "sendWhatsappMessage",
        "agentVersionActions",
        "whatsappCampaignActions",
        "liftWhatsappOptOut",
    }
    assert risky <= _choices(tools["runSensitiveTool"])
    for name in _choices(tools["runChangeTool"]):
        assert not name.startswith(("delete", "purchase", "release", "send")) or name in {
            "sendChatMessage"
        }
        assert by_name[name]["annotations"]["openWorldHint"] is False


async def test_a_runner_sends_the_same_request_as_the_tool_itself(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))
    arguments = {"bulk_call_id": 502, "concurrent_call_limit": 5}

    ran = await _call(
        client, token, "runChangeTool", {"tool": "setBulkCallConcurrency", "arguments": arguments}
    )
    direct = await client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "setBulkCallConcurrency", "arguments": arguments},
        },
    )

    assert ran == direct.json()
    first, second = captured
    assert (first.method, first.url, first.content) == (second.method, second.url, second.content)


@pytest.mark.parametrize(
    ("arguments", "problem"),
    [
        ({"concurrent_call_limit": 5}, {"missing": ["bulk_call_id"]}),
        (
            {"bulk_call_id": 502, "concurrent_call_limit": 5, "speed": 5},
            {"not_an_input": ["speed"]},
        ),
        (
            {"bulk_call_id": 502, "concurrent_call_limit": "fast"},
            {"wrong_value": [{"input": "concurrent_call_limit", "problem": "type: integer"}]},
        ),
    ],
)
async def test_a_wrong_input_runs_nothing_and_shows_the_right_ones(
    client: AsyncClient, mock_backend: MockBackend, arguments: Any, problem: Any
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _call(
        client, token, "runChangeTool", {"tool": "setBulkCallConcurrency", "arguments": arguments}
    )

    assert body["result"]["isError"] is True
    reply = _reply(body)
    assert "Nothing was run" in reply["error"]
    assert {k: reply[k] for k in problem} == problem
    assert "bulk_call_id" in reply["inputs"]["properties"]
    assert captured == []


async def test_a_listed_tool_checks_its_inputs_too(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _call(client, token, "listCallLogs", {"agent": 5})

    assert _reply(body)["not_an_input"] == ["agent"]
    assert captured == []


async def test_an_input_of_another_action_is_refused(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _call(
        client,
        token,
        "runSensitiveTool",
        {
            "tool": "bulkCallActions",
            "arguments": {"action": "pause", "bulk_call_id": 1, "auto_retry": True},
        },
    )

    assert _reply(body)["not_an_input"] == ["auto_retry"]
    assert captured == []


@pytest.mark.parametrize(
    ("runner", "tool", "right"),
    [
        ("runReadTool", "updateAgent", "runChangeTool"),
        ("runReadTool", "deleteAgent", "runSensitiveTool"),
        ("runChangeTool", "deleteAgent", "runSensitiveTool"),
        ("runReadTool", "dispatchCall", "dispatchCall"),
    ],
)
async def test_a_runner_refuses_a_riskier_tool_and_names_the_right_one(
    client: AsyncClient, mock_backend: MockBackend, runner: str, tool: str, right: str
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _call(client, token, runner, {"tool": tool, "arguments": {"agent_id": 1}})

    assert body["result"]["isError"] is True
    assert right in _reply(body)["error"]
    assert captured == []


@pytest.mark.parametrize("tool", ["pauseCampaign", "findTool", "runSensitiveTool", 5, None])
async def test_a_runner_refuses_a_name_that_is_not_a_tool(
    client: AsyncClient, mock_backend: MockBackend, tool: Any
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _call(client, token, "runReadTool", {"tool": tool, "arguments": {}})

    assert body["result"]["isError"] is True
    assert "findTool" in _reply(body)["error"]
    assert captured == []


@pytest.mark.parametrize("arguments", ["not json", [], 5])
async def test_a_runner_refuses_arguments_that_are_not_an_object(
    client: AsyncClient, mock_backend: MockBackend, arguments: Any
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"bots": []}))

    body = await _call(client, token, "runReadTool", {"tool": "listVoices", "arguments": arguments})

    assert body["result"]["isError"] is True
    assert captured == []


async def test_arguments_sent_as_json_text_still_run(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"id": 7}))

    body = await _call(
        client, token, "runReadTool", {"tool": "getBulkCall", "arguments": '{"bulk_call_id": 7}'}
    )

    assert body["result"]["isError"] is False
    assert captured[0].url.path.endswith("/7")


async def test_a_tool_name_from_before_the_merge_still_runs(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))
    body = await _call(
        client,
        token,
        "runSensitiveTool",
        {"tool": "cancelBulkCall", "arguments": {"bulk_call_id": 1}},
    )

    assert body["result"]["isError"] is False
    assert [r.method for r in captured] == ["DELETE"]


async def test_a_read_only_connection_cannot_find_list_or_run_a_change(
    client: AsyncClient, mock_backend: MockBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "publish_read_scope", True)
    token = (await _connect(client, READ, READ))["access_token"]
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    tools = await _listed(client, token)
    found = _reply(await _call(client, token, "findTool", {"query": "deleteAgent"}))
    ran = await _call(
        client, token, "runReadTool", {"tool": "deleteAgent", "arguments": {"agent_id": 1}}
    )

    assert not {"runChangeTool", "runSensitiveTool", "dispatchCall"} & set(tools)
    assert "deleteAgent" not in {t["tool"] for t in found["tools"]}
    assert ran["error"]["message"] == "insufficient_scope"
    assert captured == []


async def test_an_operator_tool_stays_unknown(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))
    hidden = next(t["name"] for t in TOOLS if t.get("operator_only"))

    found = _reply(await _call(client, token, "findTool", {"query": hidden}))
    ran = await _call(client, token, "runSensitiveTool", {"tool": hidden, "arguments": {}})

    assert hidden not in {t["tool"] for t in found["tools"]}
    assert ran["error"]["message"] == f"unknown tool: {hidden}"
    assert captured == []


async def test_finding_a_tool_by_its_name_gives_its_whole_input_list(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    found = _reply(await _call(client, token, "findTool", {"query": "createAgent"}))

    by_name = {t["name"]: t for t in _tools_for_listing(read_only=False)}
    assert found["tools"][0]["tool"] == "createAgent"
    assert found["tools"][0]["run_with"] == "runChangeTool"
    assert found["tools"][0]["inputs"] == by_name["createAgent"]["inputSchema"]


@pytest.mark.parametrize(
    ("query", "tool"),
    [
        ("pause a call campaign", "bulkCallActions"),
        ("change the greeting of an agent", "updateAgent"),
        ("buy a phone number", "purchasePhoneNumber"),
        ("stop auto renew on a number", "setPhoneNumberAutoRenew"),
        ("attach a number to an agent", "phoneNumberAgentActions"),
        ("send a webhook after each call", "addPostCallAction"),
        ("who opted out of whatsapp", "listWhatsappOptOuts"),
        ("add a contact to a campaign", "addBulkCallContact"),
        ("upload a pdf to the knowledge base", "uploadKnowledgeBaseFile"),
        ("restore an old version of my agent", "agentVersionActions"),
        ("why did my workflow run fail", "listWorkflowExecutions"),
        ("list voices", "listVoices"),
        ("remove an agent", "deleteAgent"),
        ("launch a whatsapp campaign", "whatsappCampaignActions"),
        ("invoices and payments", "listPayments"),
        ("make more calls at once in a campaign", "setBulkCallConcurrency"),
    ],
)
def test_a_plain_request_finds_its_tool(query: str, tool: str) -> None:
    found = find_tools(query, _tools_for_listing(read_only=False))

    assert tool in [t["tool"] for t in found["tools"]]


async def test_an_empty_search_asks_for_words(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    for arguments in ({}, {"query": ""}, {"query": 5}):
        body = await _call(client, token, "findTool", arguments)
        assert body["result"]["isError"] is True


async def test_logs_name_the_inner_tool_and_no_value(
    client: AsyncClient, mock_backend: MockBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = await mint_access_token(client)
    mock_backend(lambda req: httpx.Response(200, json={"id": 7}))
    logs = _Recorder()
    monkeypatch.setattr(mcp, "log", logs)
    monkeypatch.setattr(dispatcher, "log", logs)

    await _call(
        client, token, "runReadTool", {"tool": "getBulkCall", "arguments": {"bulk_call_id": 7}}
    )
    await _call(
        client,
        token,
        "runReadTool",
        {"tool": "getBulkCall", "arguments": {"bulk_call_id": "x", "+14155550123": "Sam"}},
    )

    called = [e for e in logs.lines if e["event"] == "tool_call"]
    refused = [e for e in logs.lines if e["event"] == "tool_refused"]
    assert [e["tool"] for e in called] == ["getBulkCall"]
    assert [(e["tool"], e["via"], e["not_an_input_count"]) for e in refused] == [
        ("getBulkCall", "runReadTool", 1)
    ]
    assert "4155550123" not in json.dumps(refused, default=str)
    assert "Sam" not in json.dumps(refused, default=str)


async def test_it_needs_a_sign_in(client: AsyncClient) -> None:
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    res = await client.post(COMPACT, json=body)

    assert res.status_code == 401
    assert res.headers["WWW-Authenticate"].lower().startswith("bearer")


async def test_the_instructions_say_how_to_reach_an_unlisted_tool(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    hello = await _rpc(client, token, "initialize")

    assert hello["result"]["instructions"].startswith("Only the most used tools are listed.")

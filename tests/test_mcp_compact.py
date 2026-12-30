import json
import re
import tracemalloc
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
from httpx import AsyncClient

from app._generated.tools import TOOLS
from app.compact_tools import LISTED_TOOLS, find_tools
from app.config import get_settings
from app.procedures import EXTRA_TOOLS
from app.routes import mcp
from app.routes.mcp import _tools_for_listing
from app.services import dispatcher
from app.services.dispatcher import _placeholder_at, coerce_args
from tests.oauth_flow import mint_access_token
from tests.test_read_only_grant import READ, _connect
from tests.test_tool_call_arg_names import _Recorder

MockBackend = Callable[[Callable[[httpx.Request], httpx.Response]], list[httpx.Request]]
COMPACT = "/mcp/compact"
RUNNERS = {"runChangeTool", "runSensitiveTool"}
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

    assert set(tools) == LISTED_TOOLS | RUNNERS | {"findTool"}
    reachable = [n for n in tools if n in LISTED_TOOLS]
    for runner in sorted(RUNNERS):
        reachable += _choices(tools[runner])
    assert sorted(reachable) == sorted(t["name"] for t in EVERY_TOOL)


async def test_the_list_is_under_three_fifths_of_the_full_one(client: AsyncClient) -> None:
    tools = await _listed(client, await mint_access_token(client))

    full = len(json.dumps(_tools_for_listing(read_only=False)))
    assert len(json.dumps(list(tools.values()))) * 5 < full * 3


async def test_reads_changes_and_sensitive_tools_never_share_a_runner(client: AsyncClient) -> None:
    tools = await _listed(client, await mint_access_token(client))
    by_name = {t["name"]: t for t in EVERY_TOOL}

    assert {n for n, t in by_name.items() if t["annotations"]["readOnlyHint"]} <= set(tools)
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
        "activateWorkflow",
        "publishWorkflow",
        "setPhoneNumberAutoRenew",
        "createAgentDemoLink",
        "addPostCallAction",
        "updatePostCallAction",
        "setBulkCallDailyTimeControl",
        "cancelWorkflowExecutions",
        "endChatSession",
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
        ("runChangeTool", "deleteAgent", "runSensitiveTool"),
        ("runChangeTool", "dispatchCall", "dispatchCall"),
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

    body = await _call(client, token, "runChangeTool", {"tool": tool, "arguments": {}})

    assert body["result"]["isError"] is True
    assert "findTool" in _reply(body)["error"]
    assert captured == []


@pytest.mark.parametrize("arguments", ["not json", [], 5])
async def test_a_runner_refuses_arguments_that_are_not_an_object(
    client: AsyncClient, mock_backend: MockBackend, arguments: Any
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"bots": []}))

    call = {"tool": "listVoices", "arguments": arguments}
    body = await _call(client, token, "runChangeTool", call)

    assert body["result"]["isError"] is True
    assert captured == []


async def test_arguments_sent_as_json_text_still_run(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"id": 7}))

    body = await _call(
        client, token, "runChangeTool", {"tool": "getBulkCall", "arguments": '{"bulk_call_id": 7}'}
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
    monkeypatch.setattr(get_settings(), "publish_read_scope", True)
    token = (await _connect(client, READ, READ))["access_token"]
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    tools = await _listed(client, token)
    found = _reply(await _call(client, token, "findTool", {"query": "deleteAgent"}))
    ran = await _call(
        client, token, "runChangeTool", {"tool": "deleteAgent", "arguments": {"agent_id": 1}}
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

    found = _reply(await _call(client, token, "findTool", {"query": "createWhatsappTemplate"}))

    by_name = {t["name"]: t for t in _tools_for_listing(read_only=False)}
    assert found["tools"][0]["tool"] == "createWhatsappTemplate"
    assert found["tools"][0]["run_with"] == "runChangeTool"
    assert found["tools"][0]["inputs"] == by_name["createWhatsappTemplate"]["inputSchema"]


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
        ("make me a new voice bot", "createAgent"),
        ("get rid of this bot", "deleteAgent"),
        ("start a new campaign", "createBulkCall"),
        ("redial the people who did not pick up", "retryBulkCall"),
        ("only call between 9am and 6pm", "setBulkCallDailyTimeControl"),
        ("rotate caller ID", "setBulkCallRotation"),
        ("cancel my phone number", "releasePhoneNumber"),
        ("show my whatsapp conversations", "listWhatsappConversations"),
        ("build an automation", "createWorkflow"),
        ("how much did I spend last month", "getBalanceHistory"),
        ("refer a friend", "getReferrals"),
        ("save call results to a google sheet", "addPostCallAction"),
        ("talk to a human salesperson", "requestDemo"),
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
        client, token, "runChangeTool", {"tool": "getBulkCall", "arguments": {"bulk_call_id": 7}}
    )
    await _call(
        client,
        token,
        "runChangeTool",
        {"tool": "getBulkCall", "arguments": {"bulk_call_id": "x", "+14155550123": "Sam"}},
    )

    for secret in ({"tool": "+14155550123 Sam", "arguments": {}}, {"tool": 5, "arguments": {}}):
        await _call(client, token, "runChangeTool", secret)
    await _call(client, token, "+14155550123 Sam", {})
    await _call(client, token, "+14155550123 Sam", "not an object")
    await _call(client, token, "findTool", {"query": "call Sam on +14155550123"})
    monkeypatch.setattr(get_settings(), "publish_read_scope", True)
    reader = (await _connect(client, READ, READ))["access_token"]
    await _call(client, reader, "+14155550123 Sam", {})
    await _call(client, token, "readPart", {"tool": "+14155550123 Sam", "part": ""})
    await _call(
        client,
        token,
        "runChangeTool",
        {"tool": "readPart", "arguments": {"tool": "+14155550123 Sam", "part": ""}},
    )
    await _call(client, reader, "runChangeTool", {"tool": "+14155550123 Sam", "arguments": {}})

    called = [e for e in logs.lines if e["event"] == "tool_call"]
    refused = [e for e in logs.lines if e["event"] == "tool_refused"]
    assert [e["tool"] for e in called] == ["getBulkCall"]
    assert [(e["tool"], e["via"], e["not_an_input_count"]) for e in refused] == [
        ("getBulkCall", "runChangeTool", 1),
        (None, "runChangeTool", 0),
        (None, "runChangeTool", 0),
        (None, None, 0),
    ]
    assert {"mcp_error", "tool_search", "tool_call_denied"} <= {e["event"] for e in logs.lines}
    failed = {e["tool"] for e in logs.lines if e["event"] == "mcp_error"}
    assert failed == {"unknown", "readPart", "runChangeTool"}
    assert all(e["compact"] is True for e in logs.lines if e["event"] == "mcp_request")
    everything = json.dumps(logs.lines, default=str)
    assert "4155550123" not in everything
    assert "Sam" not in everything


async def test_it_needs_a_sign_in_even_when_the_list_is_public(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "public_tool_list", True)
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    res = await client.post(COMPACT, json=body)

    assert res.status_code == 401
    assert res.headers["WWW-Authenticate"].lower().startswith("bearer")


async def test_the_instructions_say_how_to_reach_an_unlisted_tool(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    hello = await _rpc(client, token, "initialize")

    assert hello["result"]["instructions"].startswith("Every tool that reads is listed")


@pytest.mark.parametrize("misplaced", [{"dry_run": True}, {"bulk_call_id": 502}, {"limit": 1}])
async def test_an_input_beside_arguments_runs_nothing(
    client: AsyncClient, mock_backend: MockBackend, misplaced: Any
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _call(
        client,
        token,
        "runSensitiveTool",
        {"tool": "retryBulkCall", "arguments": {"bulk_call_id": 502}, **misplaced},
    )

    assert body["result"]["isError"] is True
    assert _reply(body)["move_into_arguments"] == list(misplaced)
    assert captured == []


@pytest.mark.parametrize(
    ("tool", "runner"),
    [
        ("setPhoneNumberAutoRenew", "runSensitiveTool"),
        ("deleteAgent", "runSensitiveTool"),
        ("setBulkCallConcurrency", "runChangeTool"),
    ],
)
async def test_an_unlisted_tool_runs_only_through_its_runner(
    client: AsyncClient, mock_backend: MockBackend, tool: str, runner: str
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _call(client, token, tool, {"agent_id": 5})

    assert body["result"]["isError"] is True
    assert runner in _reply(body)["error"]
    assert captured == []


async def test_an_action_is_told_only_its_own_inputs(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _call(
        client,
        token,
        "runSensitiveTool",
        {"tool": "agentVersionActions", "arguments": {"action": "restore", "agent_id": 1}},
    )

    reply = _reply(body)
    assert reply["missing"] == ["version_number"]
    assert "version_number" in reply["inputs"]["properties"]
    assert "name" not in reply["inputs"]["properties"]
    assert captured == []


_DEEP = "[" * 100_000


@pytest.mark.parametrize(
    "body",
    [
        '{"name": "listAgents", "arguments": {"name": "\\ud800"}}',
        '{"name": "\\ud800", "arguments": {}}',
        '{"name": "createAgent", "arguments": {"model": {"temperature": NaN}}}',
        '{"name": "listAgents", "arguments": {"name": ' + _DEEP + "}}",
    ],
)
async def test_a_body_that_cannot_be_sent_on_is_a_parse_error(
    client: AsyncClient, mock_backend: MockBackend, body: str
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    res = await client.post(
        COMPACT,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        content='{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": ' + body + "}",
    )

    assert (res.status_code, res.json()["error"]["code"]) == (400, -32700)
    assert captured == []


@pytest.mark.parametrize(
    ("name", "arguments"),
    [
        ("runChangeTool", {"tool": "listVoices", "arguments": _DEEP}),
        ("createAgent", {"name": "A", "context_breakdown": [], "transcriber": _DEEP}),
        ("runChangeTool", {"tool": "createWorkflow", "arguments": '{"name": "\\ud800"}'}),
        ("createAgent", {"name": "A", "context_breakdown": [], "model": '{"temperature": NaN}'}),
        ("dispatchCall", {"agent_id": 1, "to_number": 9876543210}),
        ("listAgents", {"name": True}),
        ("listAgents", {"pageno": "9" * 5000}),
        ("listAgents", {"pageno": "\u0665"}),
    ],
)
async def test_text_that_is_not_the_right_value_is_refused_not_a_crash(
    client: AsyncClient, mock_backend: MockBackend, name: str, arguments: Any
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _call(client, token, name, arguments)

    assert body["result"]["isError"] is True
    assert captured == []


def test_a_search_reply_stays_small_and_an_exact_name_shows_everything() -> None:
    visible = _tools_for_listing(read_only=False)

    searched = find_tools("create or update an agent", visible)
    named = find_tools("createAgent", visible)

    assert len(json.dumps(searched)) < 25_000
    assert "createAgent" in [t["tool"] for t in searched["tools"]]
    assert "inputs" in named["tools"][0]


async def test_the_workflow_canvas_can_read_check_and_edit(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"workflow": {"id": 7}}))
    html = (Path(mcp.__file__).parents[1] / "views" / "workflow_canvas.html").read_text()
    edit = {"revision": "r1", "ops": [{"op": "delete_node", "id": "a"}]}

    for name in sorted(set(re.findall(r'callTool\("(\w+)"', html))):
        extra = {**edit, "requestBody": edit} if name == "editWorkflow" else {}
        body = await _call(client, token, name, {"workflow_id": 7, **extra})
        assert body["result"]["isError"] is False, name

    assert [r.method for r in captured] == ["PATCH", "GET", "POST"]
    assert json.loads(captured[0].content) == edit


async def test_a_request_body_that_says_something_else_is_refused(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))
    sent = {"workflow_id": 7, "revision": "r1", "ops": [], "requestBody": {"revision": "r2"}}

    body = await _call(client, token, "editWorkflow", sent)

    assert _reply(body)["not_an_input"] == ["requestBody"]
    assert captured == []


async def test_harmless_spellings_of_a_right_value_run(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"bots": []}))

    await _call(client, token, "listAgents", {"pageno": "2", "name": None})
    await _call(client, token, "runChangeTool", {"tool": "listIntegrations", "arguments": None})
    number = {"phone_number": "+14155550110", "auto_renew": "false"}
    await _call(
        client, token, "runSensitiveTool", {"tool": "setPhoneNumberAutoRenew", "arguments": number}
    )

    assert dict(captured[0].url.params) == {"pageno": "2"}
    assert len(captured) == 3
    assert json.loads(captured[2].content)["auto_renew"] is False


async def test_a_null_in_a_change_is_never_dropped_quietly(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))

    body = await _call(
        client,
        token,
        "runChangeTool",
        {
            "tool": "updateClonedVoice",
            "arguments": {"voice_id": 1, "name": "A", "description": None},
        },
    )

    assert body["result"]["isError"] is True
    assert captured == []


def test_an_exact_name_returns_only_that_tool() -> None:
    found = find_tools("getBulkCall", _tools_for_listing(read_only=False))

    assert [t["tool"] for t in found["tools"]] == ["getBulkCall"]


def test_an_exact_name_also_names_the_tools_close_to_it() -> None:
    found = find_tools("requestDemo", _tools_for_listing(read_only=False))

    assert "bookDemo" in found["more_tools"]
    assert "requestDemo" not in found["more_tools"]
    assert len(found["more_tools"]) == 8


def test_a_search_gives_five_tools_and_names_a_few_more() -> None:
    found = find_tools("campaign", _tools_for_listing(read_only=False))

    assert (len(found["tools"]), len(found["more_tools"])) == (5, 8)


async def test_the_agent_tools_show_their_inputs_without_a_search(client: AsyncClient) -> None:
    tools = await _listed(client, await mint_access_token(client))

    for name in ("createAgent", "updateAgent"):
        assert "pre_call" in tools[name]["inputSchema"]["properties"], name


async def test_a_connection_that_can_only_read_needs_no_search(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "publish_read_scope", True)
    token = (await _connect(client, READ, READ))["access_token"]
    tools = await _listed(client, token)
    hello = await _rpc(client, token, "initialize")

    assert "diffAgentVersion" in tools
    assert not {"findTool", *RUNNERS} & set(tools)
    assert "findTool" not in hello["result"]["instructions"]


async def test_a_number_sent_for_a_text_input_runs(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"id": 1}))
    contact = {"phone_number": "+14155550311", "name": "Ann"}
    campaign = {"name": "A", "phone_number_id": 11, "bot_id": 1, "contact_list": [contact]}
    campaign["concurrent_call_limit"] = 1

    await _call(
        client, token, "runSensitiveTool", {"tool": "createBulkCall", "arguments": campaign}
    )

    assert json.loads(captured[0].content)["phone_number_id"] == "11"


@pytest.mark.parametrize("ignored", ["NaN", "1e400", '"\\ud800"'])
async def test_the_other_addresses_still_take_an_odd_value_they_ignore(
    client: AsyncClient, ignored: str
) -> None:
    token = await mint_access_token(client)

    for address in ("/mcp", "/mcp/readonly"):
        res = await client.post(
            address,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            content='{"jsonrpc": "2.0", "id": 1, "method": "ping", "params": {"x": '
            + ignored
            + "}}",
        )
        assert (res.status_code, res.json()["result"]) == (200, {})


async def test_the_other_addresses_log_what_they_always_logged(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = await mint_access_token(client)
    logs = _Recorder()
    monkeypatch.setattr(mcp, "log", logs)

    await client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {token}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "nope"}},
    )

    [asked] = [e for e in logs.lines if e["event"] == "mcp_request"]
    [failed] = [e for e in logs.lines if e["event"] == "mcp_error"]
    assert "compact" not in asked
    assert (failed["tool"], failed["message"]) == ("nope", "unknown tool: nope")


async def test_a_runner_names_the_actions_inside_a_tool(client: AsyncClient) -> None:
    tools = await _listed(client, await mint_access_token(client))

    shown = "".join(
        tools[runner]["inputSchema"]["properties"]["tool"]["description"] for runner in RUNNERS
    )
    behind = {n for runner in RUNNERS for n in _choices(tools[runner])}
    merged = [t for t in TOOLS if t["name"] in behind and "actions" in t]
    assert "set_report_variables" in shown
    assert all(action in shown for tool in merged for action in tool["actions"])
    assert not [t["name"] for t in TOOLS if t["name"] not in behind and f"{t['name']}:" in shown]


@pytest.mark.parametrize("depth", [990, 5000, 9000, 100_000])
async def test_text_that_looks_like_deep_json_is_only_text(
    client: AsyncClient, mock_backend: MockBackend, depth: int
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"id": 1}))
    name = "[" * depth + "]" * depth

    body = await _call(client, token, "createAgent", {"name": name, "context_breakdown": []})

    assert "error" not in body
    assert len(captured) == 1


def test_looking_for_a_placeholder_does_not_copy_a_long_key_per_item() -> None:
    value = {"k" * 100_000: [0] * 2_000}
    tracemalloc.start()
    try:
        assert _placeholder_at(value) is None
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert peak < 5_000_000


@pytest.mark.parametrize("depth", [900, 5000, 35_000])
@pytest.mark.parametrize("field", ["name", "requestBody"])
async def test_a_deep_value_gets_an_answer(
    client: AsyncClient, mock_backend: MockBackend, field: str, depth: int
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"id": 1}))
    deep = "[" * depth + "]" * depth
    arguments = f'{{"context_breakdown": [], "{field}": {deep}}}'
    params = f'{{"name": "createAgent", "arguments": {arguments}}}'

    response = await client.post(
        "/mcp/compact",
        content=f'{{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {params}}}',
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )

    assert response.status_code in (200, 400)
    assert captured == []


@pytest.mark.parametrize(("number_id", "sent"), [("11", True), (11, True), (True, False)])
async def test_an_id_may_be_a_number_but_not_yes_or_no(
    client: AsyncClient, mock_backend: MockBackend, number_id: Any, sent: bool
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json={"id": 1}))
    campaign = {
        "name": "Plan check",
        "bot_id": 102,
        "phone_number_id": number_id,
        "contact_list": [{"phone_number": "+14155550311"}],
    }

    call = {"tool": "createBulkCall", "arguments": campaign}
    await _call(client, token, "runSensitiveTool", call)

    assert len(captured) == sent


ADDRESSES = ["/mcp", "/mcp/readonly", COMPACT]


async def _post_text(client: AsyncClient, path: str, body: str) -> httpx.Response:
    token = await mint_access_token(client)
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    try:
        return await client.post(path, content=body, headers=headers)
    except RecursionError:
        return httpx.Response(500)


@pytest.mark.parametrize("depth", [200, 900, 30_000, 40_000])
@pytest.mark.parametrize("path", ADDRESSES)
@pytest.mark.parametrize("unit", [("[", "]"), ('{"a":', "}")], ids=["lists", "objects"])
@pytest.mark.parametrize(
    "fields",
    [
        '"id": DEEP, "method": "tools/call", "params": {"name": "getAgent", "arguments": {}}',
        '"id": 1, "method": DEEP',
        '"id": 1, "method": "tools/call", "params": {"name": DEEP, "arguments": {}}',
        '"id": 1, "method": "resources/read", "params": {"uri": DEEP}',
        '"id": 1, "method": "tools/list", "params": {"_meta": DEEP}',
    ],
    ids=["id", "method", "tool", "uri", "meta"],
)
async def test_a_request_nested_too_deep_is_refused_before_anything_runs(
    client: AsyncClient,
    mock_backend: MockBackend,
    path: str,
    fields: str,
    unit: tuple[str, str],
    depth: int,
) -> None:
    captured = mock_backend(lambda req: httpx.Response(200, json={"id": 1}))
    deep = unit[0] * depth + "1" + unit[1] * depth

    response = await _post_text(
        client, path, f'{{"jsonrpc": "2.0", {fields}}}'.replace("DEEP", deep)
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == -32700
    assert captured == []


@pytest.mark.parametrize("depth", [150, 990, 5000, 30_000, 40_000])
@pytest.mark.parametrize("path", ["/mcp", COMPACT])
@pytest.mark.parametrize("field", ["name", "transcriber"])
async def test_deep_json_sent_as_text_gets_an_answer(
    client: AsyncClient, mock_backend: MockBackend, path: str, field: str, depth: int
) -> None:
    mock_backend(lambda req: httpx.Response(200, json={"id": 1}))
    text = '{"a":' * depth + "1" + "}" * depth
    arguments = {"name": "A", "context_breakdown": [], field: text}
    params = {"name": "createAgent", "arguments": arguments}
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}

    response = await _post_text(client, path, json.dumps(call))

    assert response.status_code == 200


@pytest.mark.parametrize("path", ["/mcp", COMPACT])
async def test_a_request_at_the_nesting_limit_still_runs(
    client: AsyncClient, mock_backend: MockBackend, path: str
) -> None:
    captured = mock_backend(lambda req: httpx.Response(200, json={"id": 1}))
    levels = 197
    transcriber = '{"a":' * levels + "1" + "}" * levels
    arguments = f'{{"name": "A", "context_breakdown": [], "transcriber": {transcriber}}}'
    params = f'{{"name": "createAgent", "arguments": {arguments}}}'

    response = await _post_text(
        client, path, f'{{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {params}}}'
    )

    assert response.status_code == 200
    assert response.json()["result"]["isError"] is False
    assert len(captured) == 1


async def test_runner_inputs_sent_as_deep_text_are_refused(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    captured = mock_backend(lambda req: httpx.Response(200, json={"id": 1}))
    deep = '{"a":' * 205 + "1" + "}" * 205
    inputs = f'{{"name": "A", "context_breakdown": [], "transcriber": {deep}}}'
    params = {"name": "runSensitiveTool", "arguments": {"tool": "createAgent", "arguments": inputs}}
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}

    response = await _post_text(client, COMPACT, json.dumps(call))

    assert response.json()["result"]["isError"] is True
    assert captured == []


def test_text_past_the_nesting_limit_stays_text() -> None:
    schema = {"properties": {"transcriber": {"type": "object"}}}
    allowed, too_deep = ('{"a":' * n + "1" + "}" * n for n in (200, 201))

    assert isinstance(coerce_args({"transcriber": allowed}, schema)["transcriber"], dict)
    assert coerce_args({"transcriber": too_deep}, schema) == {"transcriber": too_deep}

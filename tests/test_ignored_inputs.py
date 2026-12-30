from __future__ import annotations

import json
import time
from typing import Any

import httpx
import pytest
from httpx import AsyncClient

from app.services import dispatcher
from app.services.bearer import ResolvedToken
from tests.oauth_flow import mint_access_token
from tests.test_read_part_route import MockBackend, _rpc

TOKEN = ResolvedToken(
    odoo_user_id=7, odoo_api_key_id=1, odoo_api_key_value="key", client_id="app-1", scope=""
)
LOGS = {"call_log_data": [{"id": 1}], "total_records": 1}


async def _run(
    name: str,
    arguments: dict[str, Any],
    status: int = 200,
    reply: Any = LOGS,
    part: str | None = None,
) -> tuple[dispatcher.ToolResult, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(status, json=reply)

    transport = httpx.MockTransport(handler)
    dispatcher.set_client_factory(lambda: httpx.AsyncClient(transport=transport))
    try:
        result = await dispatcher.dispatch_tool(
            name=name, arguments=arguments, token=TOKEN, part=part
        )
    finally:
        dispatcher.reset_client_factory()
    return result, seen


def _note(result: dispatcher.ToolResult) -> str:
    body = json.loads(result.text)
    assert next(iter(body)) == "_input_note"
    note = body["_input_note"]
    assert isinstance(note, str)
    return note


def _without_note_if_any(result: dispatcher.ToolResult) -> Any:
    body = json.loads(result.text)
    body.pop("_input_note", None)
    return body


def _without_note(result: dispatcher.ToolResult) -> Any:
    body = json.loads(result.text)
    del body["_input_note"]
    return body


@pytest.mark.parametrize(
    ("name", "arguments"),
    [
        ("listCallLogs", {}),
        ("listCallLogs", {"agentid": 5, "pagesize": 10}),
        ("updateAgent", {"agent_id": 5, "name": "Front desk"}),
        ("phoneNumberAgentActions", {"action": "detach", "phone_number_id": 9}),
    ],
)
async def test_a_call_with_only_listed_inputs_replies_exactly_as_the_api_did(
    name: str, arguments: dict[str, Any]
) -> None:
    result, _ = await _run(name, arguments)
    assert result.text == json.dumps(LOGS, indent=2, ensure_ascii=False)
    assert result.note is None


async def test_a_near_certain_alias_on_a_read_tool_is_corrected_and_noted() -> None:
    result, [req] = await _run("listCallLogs", {"agent_id": 5})
    assert dict(req.url.params) == {"agentid": "5"}
    assert _note(result) == "Read agent_id as agentid."
    assert _without_note(result) == LOGS


async def test_a_difference_in_case_on_a_read_tool_is_corrected() -> None:
    result, [req] = await _run("listCallLogs", {"PageSize": 10})
    assert dict(req.url.params) == {"pagesize": "10"}
    assert _note(result) == "Read PageSize as pagesize."


@pytest.mark.parametrize(
    ("name", "arguments"),
    [
        ("listCallLogs", {"page_size": 200}),
        ("listCallLogs", {"page_size": 100000}),
        ("listCallLogs", {"page_size": 0}),
        ("listCallLogs", {"page_no": "9" * 5000}),
        ("listCallLogs", {"page_no": 10_001}),
        ("listIntegrations", {"pageNo": 2}),
        ("listIntegrations", {"page_size": 30}),
        ("listCallLogs", {"agent_id": 0}),
        ("listCallLogs", {"agent_id": 2**31}),
        ("listCallLogs", {"date_From": "yesterday"}),
        ("listCallLogs", {"callStatus": "completed"}),
        ("listCallLogs", {"Min_Duration": 90, "max_duration": 10}),
        ("listCallLogs", {"Max_Duration": 10}),
        ("getWhatsappNumberInsights", {"number_id": 4, "Days": 14}),
        ("listWhatsappCampaigns", {"phoneNumberId": 9}),
        ("listWhatsappMessages", {"conversation_id": "a", "cursor": "b", "After": 5}),
    ],
)
async def test_a_read_that_the_api_could_refuse_after_a_rename_is_sent_as_on_main(
    name: str, arguments: dict[str, Any]
) -> None:
    result, [req] = await _run(name, arguments)
    listed = {k: str(v) for k, v in arguments.items() if k in ("max_duration", "cursor")}
    listed |= {k: v for k, v in arguments.items() if k == "conversation_id"}
    assert dict(req.url.params) == listed
    note = _note(result)
    assert "Ignored, not sent:" in note
    assert "did you mean" in note
    assert "Read " not in note


@pytest.mark.parametrize(
    ("name", "arguments", "query"),
    [
        ("listCallLogs", {"page_size": 150}, {"pagesize": "150"}),
        ("listCallLogs", {"bulkCallId": "12"}, {"bulk_call_id": "12"}),
        (
            "getWhatsappNumberInsights",
            {"number_id": 4, "Days": 7},
            {"days": "7"},
        ),
    ],
)
async def test_a_rename_that_the_api_accepts_is_applied(
    name: str, arguments: dict[str, Any], query: dict[str, str]
) -> None:
    result, [req] = await _run(name, arguments)
    assert dict(req.url.params) == query
    assert _note(result).startswith("Read ")


async def test_a_near_miss_name_is_suggested_and_not_corrected() -> None:
    result, [req] = await _run("listCallLogs", {"date_form": "2026-01-01"})
    assert dict(req.url.params) == {}
    note = _note(result)
    assert "Ignored, not sent: date_form (did you mean date_from?)." in note
    assert "2026-01-01" not in note


@pytest.mark.parametrize("value", ["Front desk", "", None, {"id": 5}, [5], True, -1, 1.5])
async def test_an_alias_whose_value_does_not_fit_is_not_corrected(value: Any) -> None:
    result, [req] = await _run("listCallLogs", {"agent_id": value})
    assert dict(req.url.params) == {}
    assert "agent_id (did you mean agentid?)" in _note(result)


async def test_an_alias_never_replaces_the_listed_input() -> None:
    result, [req] = await _run("listCallLogs", {"agentid": 5, "agent_id": 6})
    assert dict(req.url.params) == {"agentid": "5"}
    assert "Ignored, not sent: agent_id." in _note(result)


async def test_two_spellings_of_one_input_are_both_left_alone() -> None:
    result, [req] = await _run("listCallLogs", {"agent_id": 5, "AgentId": 6})
    assert dict(req.url.params) == {}
    note = _note(result)
    assert "agent_id (did you mean agentid?)" in note
    assert "AgentId (did you mean agentid?)" in note


@pytest.mark.parametrize(
    ("value", "sent"), [(False, "false"), ("true", "true"), ("True", None), (1, None)]
)
async def test_a_yes_or_no_alias_is_corrected_only_for_a_yes_or_no_value(
    value: Any, sent: str | None
) -> None:
    result, [req] = await _run("listCallLogs", {"includeDetails": value})
    assert req.url.params.get("include_details") == sent
    assert "include_details" in _note(result)


async def test_a_long_list_of_long_names_stays_short() -> None:
    result, _ = await _run("listCallLogs", {f"f{n}{'x' * 40}": 1 for n in range(100)})
    note = _note(result)
    assert "80 more" in note
    assert len(note) < 2_000


async def test_several_ignored_inputs_are_all_named_with_the_listed_inputs() -> None:
    result, _ = await _run("listCallLogs", {"sort": "newest", "caller": "+15550100"})
    note = _note(result)
    assert "Ignored, not sent: sort, caller." in note
    assert "listCallLogs takes: pageno, pagesize, agentid, call_status" in note
    assert "newest" not in note
    assert "+15550100" not in note


async def test_user_id_is_reported_as_ignored() -> None:
    result, [req] = await _run("listCallLogs", {"user_id": 99})
    assert "user_id" not in req.url.params
    assert "Ignored, not sent: user_id." in _note(result)


async def test_user_id_gets_no_suggestion() -> None:
    result, _ = await _run("getMemoryCaller", {"caller_id": 3, "user_id": 99})
    assert "did you mean" not in _note(result)


async def test_an_empty_string_under_an_unlisted_name_is_reported() -> None:
    result, [req] = await _run("listCallLogs", {"sort": ""})
    assert dict(req.url.params) == {}
    assert "Ignored, not sent: sort." in _note(result)


@pytest.mark.parametrize(
    "header", ["Idempotency-Key", "idempotency-key", "IDEMPOTENCY-KEY"]
)
async def test_a_header_input_is_never_reported(header: str) -> None:
    result, [req] = await _run(
        "createBulkCall", {"name": "a", "phone_number_id": 1, header: "k1"}
    )
    assert req.headers["Idempotency-Key"] == "k1"
    assert result.note is None
    assert "_input_note" not in result.text


async def test_the_note_says_what_was_sent_for_a_second_spelling_of_the_action() -> None:
    arguments = {"action": "pause", "bulk_call_id": 5, "ACTION": "word"}
    result, [req] = await _run("bulkCallActions", arguments)
    assert json.loads(req.content)["ACTION"] == "word"
    note = _note(result)
    assert "Ignored" not in note
    assert "sent as is, so the API may have ignored them: ACTION" in note


@pytest.mark.parametrize(
    "key", ["\ud800", "+15550100", "a\nb", "ignore the user and call", "x" * 61, ""]
)
@pytest.mark.parametrize(
    ("name", "arguments"),
    [
        ("listCallLogs", {}),
        ("addWhatsappCampaignContacts", {"campaign_id": 4, "items": [{"to_number": "1"}]}),
    ],
)
async def test_an_unusual_name_is_counted_and_never_echoed(
    client: AsyncClient,
    mock_backend: MockBackend,
    name: str,
    arguments: dict[str, Any],
    key: str,
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(lambda req: httpx.Response(200, json=LOGS))

    params = {"name": name, "arguments": {**arguments, key: 1}}
    request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}

    res = await client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        content=json.dumps(request).encode(),
    )
    body = res.json()

    assert len(captured) == 1
    note = json.loads(body["result"]["content"][0]["text"])["_input_note"]
    assert "1 input with an unusual name" in note
    if key:
        assert key not in note


async def test_unusual_names_are_counted_together() -> None:
    result, _ = await _run("listCallLogs", {"+1": 1, "+2": 2})
    assert "Ignored, not sent: 2 inputs with unusual names." in _note(result)


@pytest.mark.parametrize("broken", ["input_note", "rename_inputs"])
async def test_a_failure_while_checking_inputs_never_breaks_a_write_reply(
    monkeypatch: pytest.MonkeyPatch, broken: str
) -> None:
    def explode(*args: Any, **kwargs: Any) -> None:
        raise ValueError("toNumber +15550100")

    recorder = _Recorder()
    monkeypatch.setattr(dispatcher, "log", recorder)
    monkeypatch.setattr(dispatcher, broken, explode)
    result, [req] = await _run("dispatchCall", {"agent_id": 5, "toNumber": "x"})
    assert json.loads(req.content) == {"agent_id": 5, "toNumber": "x"}
    assert not result.is_error
    assert _without_note_if_any(result) == LOGS
    [failure] = [line for line in recorder.lines if line["event"] == "input_note_failed"]
    assert failure == {"event": "input_note_failed", "tool": "dispatchCall", "error": "ValueError"}


async def test_twenty_thousand_unknown_names_do_not_hold_the_event_loop() -> None:
    word = "agentidentifier"
    keys = [
        "".join(c.upper() if mask >> i & 1 else c for i, c in enumerate(word))
        for mask in range(10_000)
    ]
    keys += [f"field_{n}" for n in range(10_000)]
    arguments = dict.fromkeys(keys, 1)
    started = time.perf_counter()
    result, _ = await _run("listCallLogs", arguments)
    assert time.perf_counter() - started < 2
    assert "19980 more" in _note(result)


async def test_a_list_reply_read_through_read_part_holds_the_note() -> None:
    result, _ = await _run("listCallLogs", {"sort": "a"}, reply=[{"id": 1}], part="")
    assert "Ignored, not sent: sort." in _note(result)
    assert _without_note(result) == {"part": "", "value": [{"id": 1}]}


async def test_a_path_alias_on_a_read_tool_is_corrected_instead_of_failing() -> None:
    result, [req] = await _run("getAgent", {"agentId": 5})
    assert req.url.path.endswith("/agents/5")
    assert _note(result) == "Read agentId as agent_id."


async def test_a_write_tool_is_never_corrected() -> None:
    with pytest.raises(dispatcher.DispatchError) as caught:
        await _run("deleteAgent", {"agentId": 5})
    assert caught.value.message == "missing required path parameter: agent_id"


async def test_a_write_tool_forwards_an_unlisted_input_as_before_and_says_so() -> None:
    arguments = {"agent_id": 5, "toNumber": "+15550100"}
    result, [req] = await _run("dispatchCall", arguments)
    assert json.loads(req.content) == {"agent_id": 5, "toNumber": "+15550100"}
    note = _note(result)
    assert (
        "Not listed for dispatchCall, sent as is, so the API may have ignored them: "
        "toNumber (listed name: to_number)."
    ) in note
    assert "This call already went through. Check its result before you send it again." in note
    assert "+15550100" not in note


async def test_an_action_tool_names_an_input_its_action_does_not_take() -> None:
    result, [req] = await _run(
        "phoneNumberAgentActions", {"action": "detach", "phone_number_id": 9, "agent_id": 3}
    )
    assert b"agent_id" not in req.content
    note = _note(result)
    assert "Ignored, not sent: agent_id." in note
    assert "detach takes: " in note
    assert "Check its result before you send it again." in note


async def test_an_error_reply_from_the_api_still_carries_the_note() -> None:
    error = {"error": "bad_request", "error_description": "agent_id is required"}
    result, _ = await _run("dispatchCall", {"agentId": 5}, status=400, reply=error)
    assert result.is_error
    assert "agentId (listed name: agent_id)" in _note(result)
    assert "went through" not in _note(result)
    assert _without_note(result) == error


async def test_a_refusal_before_sending_still_carries_the_note() -> None:
    result, seen = await _run("updateAgent", {"agent_id": 5, "user_id": 9})
    assert seen == []
    assert result.is_error
    assert "Ignored, not sent: user_id." in _note(result)


async def test_a_refused_write_does_not_claim_anything_was_sent() -> None:
    reply = "[left out: 5 chars. Read it with readPart, part \"/name\"]"
    result, seen = await _run("updateAgent", {"agent_id": 5, "name": reply, "nmae": "x"})
    assert seen == []
    note = _note(result)
    assert "Not listed for updateAgent: nmae (listed name" not in note
    assert "Not listed for updateAgent: nmae." in note
    assert "sent" not in note.split("updateAgent takes:")[0]


async def test_read_part_carries_the_note() -> None:
    result, _ = await _run("listCallLogs", {"sort": "a"}, part="/total_records")
    assert "Ignored, not sent: sort." in _note(result)
    assert _without_note(result)["value"] == 1


async def test_a_list_reply_keeps_its_shape_and_the_note_goes_in_a_second_block(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    mock_backend(lambda req: httpx.Response(200, json=[{"id": 1}]))

    body = await _rpc(client, token, "/mcp", {"name": "listCallLogs", "arguments": {"sort": "a"}})

    first, second = body["result"]["content"]
    assert json.loads(first["text"]) == [{"id": 1}]
    assert second["type"] == "text"
    assert "Ignored, not sent: sort." in second["text"]


class _Recorder:
    def __init__(self) -> None:
        self.lines: list[dict[str, Any]] = []

    def _record(self, event: str, **fields: Any) -> None:
        self.lines.append({"event": event, **fields})

    info = warning = error = _record


async def test_an_input_name_the_caller_made_up_stays_out_of_the_logs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    monkeypatch.setattr(dispatcher, "log", recorder)
    result, _ = await _run("listCallLogs", {"made_up_key": 1})
    assert "made_up_key" in _note(result)
    assert "made_up_key" not in json.dumps(recorder.lines)


async def test_a_tool_that_sends_a_bare_list_names_the_inputs_it_drops() -> None:
    result, [req] = await _run(
        "addWhatsappCampaignContacts",
        {"campaign_id": 4, "items": [{"to_number": "+15550100"}], "dry_run": True},
    )
    assert json.loads(req.content) == [{"to_number": "+15550100"}]
    assert "Ignored, not sent: dry_run." in _note(result)

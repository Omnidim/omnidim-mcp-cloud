import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from httpx import AsyncClient

from app.read_grant import READ_GRANT_TOOLS
from app.services import events
from tests.oauth_flow import mint_access_token
from tests.test_mcp_modern_protocol import _modern

MockBackend = Callable[[Callable[[httpx.Request], httpx.Response]], list[httpx.Request]]
CALLER = "+15557654321"


def _call(call_id: int, **fields: Any) -> dict[str, Any]:
    return {
        "id": call_id,
        "bot_name": "Front desk",
        "time_of_call": datetime.now(UTC).strftime("%m/%d/%Y %H:%M:%S"),
        "from_number": CALLER,
        "to_number": CALLER,
        "call_direction": "outbound",
        "call_status": "completed",
        "channel_type": "Call",
        "call_duration_in_minutes": 1,
        "call_duration_in_seconds": 5,
        "call_request_id": {"id": 900 + call_id, "type_of_request": "Call"},
        "is_simulation": False,
        **fields,
    }


class CallLog:
    def __init__(self, *ids: int) -> None:
        self.rows = {i: _call(i) for i in ids}

    def add(self, *ids: int, **fields: Any) -> None:
        self.rows.update({i: _call(i, **fields) for i in ids})

    def __call__(self, req: httpx.Request) -> httpx.Response:
        assert req.url.path == "/api/v1/calls/logs"
        query = req.url.params
        page, size = int(query["pageno"]), int(query["pagesize"])
        newest_first = sorted(self.rows.values(), key=lambda r: -r["id"])
        rows = newest_first[(page - 1) * size : page * size]
        return httpx.Response(200, json={"call_log_data": rows, "total_records": len(self.rows)})


async def _poll(
    client: AsyncClient, token: str, name: str = "call.finished", **params: Any
) -> dict[str, Any]:
    res = await _modern(client, token, "events/poll", {"name": name, **params})
    payload: dict[str, Any] = res.json()
    return payload


async def _poll_ok(
    client: AsyncClient, token: str, name: str = "call.finished", **params: Any
) -> dict[str, Any]:
    payload = await _poll(client, token, name, **params)
    assert "error" not in payload, payload
    result: dict[str, Any] = payload["result"]
    return result


def _log_lines(caplog: pytest.LogCaptureFixture) -> list[dict[str, Any]]:
    return [record.msg for record in caplog.records if isinstance(record.msg, dict)]


def _call_ids(result: dict[str, Any]) -> list[int]:
    return [e["data"]["call_log_id"] for e in result["events"]]


async def test_list_describes_both_events_as_polled(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    result = (await _modern(client, token, "events/list")).json()["result"]

    by_name = {e["name"]: e for e in result["events"]}
    assert set(by_name) == {"call.finished", "campaign.finished"}
    assert all(e["delivery"] == ["poll"] for e in by_name.values())
    assert by_name["campaign.finished"]["inputSchema"]["required"] == ["bulk_call_id"]
    assert all(e["payloadSchema"]["type"] == "object" for e in by_name.values())


async def test_events_need_a_token(client: AsyncClient) -> None:
    res = await client.post(
        "/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "events/list", "params": {}}
    )

    assert res.status_code == 401


async def test_events_are_only_for_the_modern_protocol(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    res = await client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {token}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "events/list"},
    )

    assert res.json()["error"]["code"] == -32601


async def test_every_event_source_is_a_tool_read_only_connections_may_run() -> None:
    assert {source.tool for source in events.EVENTS.values()} <= READ_GRANT_TOOLS


async def test_first_poll_starts_from_now_then_reports_the_next_call_once(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    calls = CallLog(10, 11)
    mock_backend(calls)

    first = await _poll_ok(client, token)
    calls.add(12)
    second = await _poll_ok(client, token, cursor=first["cursor"])
    third = await _poll_ok(client, token, cursor=second["cursor"])

    assert first["events"] == []
    assert first["nextPollMs"] >= 30_000
    assert _call_ids(second) == [12]
    assert third["events"] == []
    assert (second["truncated"], second["hasMore"]) == (False, False)


async def test_first_call_of_a_new_account_is_reported(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    calls = CallLog()
    mock_backend(calls)

    first = await _poll_ok(client, token)
    calls.add(7)

    assert _call_ids(await _poll_ok(client, token, cursor=first["cursor"])) == [7]


async def test_a_call_event_has_triage_fields_and_no_phone_number(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    calls = CallLog()
    mock_backend(calls)
    cursor = (await _poll_ok(client, token))["cursor"]
    calls.add(7)

    result = await _poll_ok(client, token, cursor=cursor)

    event = result["events"][0]
    assert event["name"] == "call.finished"
    assert event["eventId"] == "call_7"
    assert datetime.fromisoformat(event["timestamp"]).tzinfo is not None
    assert event["data"] == {
        "call_log_id": 7,
        "request_id": 907,
        "agent_name": "Front desk",
        "status": "completed",
        "direction": "outbound",
        "channel": "Call",
        "duration_seconds": 65,
    }
    assert CALLER not in json.dumps(result)


async def test_a_call_saved_late_under_a_lower_id_is_still_reported(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    calls = CallLog(10)
    mock_backend(calls)
    cursor = (await _poll_ok(client, token))["cursor"]
    calls.add(12)
    after_12 = await _poll_ok(client, token, cursor=cursor)
    calls.add(11)

    assert _call_ids(await _poll_ok(client, token, cursor=after_12["cursor"])) == [11]


async def test_a_late_call_is_reported_after_a_hundred_newer_ones(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    calls = CallLog(10)
    mock_backend(calls)
    cursor = (await _poll_ok(client, token))["cursor"]
    calls.add(*range(12, 112))
    newer = await _poll_ok(client, token, cursor=cursor)
    calls.add(11)

    assert len(newer["events"]) == 100
    assert _call_ids(await _poll_ok(client, token, cursor=newer["cursor"])) == [11]


async def test_chats_and_simulations_are_not_calls(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    calls = CallLog()
    mock_backend(calls)
    cursor = (await _poll_ok(client, token))["cursor"]
    calls.add(1, channel_type="Chat")
    calls.add(2, is_simulation=True)
    calls.add(3, channel_type="Web Call")

    assert _call_ids(await _poll_ok(client, token, cursor=cursor)) == [3]


async def test_a_burst_arrives_whole_across_small_batches(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    calls = CallLog(*range(1, 200))
    mock_backend(calls)
    cursor = (await _poll_ok(client, token))["cursor"]
    calls.add(*range(200, 500))

    seen: list[int] = []
    for _ in range(5):
        result = await _poll_ok(client, token, cursor=cursor, maxEvents=70)
        assert len(result["events"]) <= 70
        assert result["truncated"] is False
        seen += _call_ids(result)
        cursor = result["cursor"]

    assert result["hasMore"] is False
    assert seen == list(range(200, 500))


async def test_a_backlog_over_the_read_budget_says_it_skipped_calls(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    calls = CallLog(1)
    captured = mock_backend(calls)
    cursor = (await _poll_ok(client, token))["cursor"]
    calls.add(*range(2, 2000))
    captured.clear()

    result = await _poll_ok(client, token, cursor=cursor)
    after = await _poll_ok(client, token, cursor=result["cursor"])

    assert result["truncated"] is True
    assert result["hasMore"] is True
    assert min(_call_ids(result)) > 2
    assert after["truncated"] is False
    assert min(_call_ids(after)) == max(_call_ids(result)) + 1
    assert len(captured) <= 2 * events.MAX_PAGES


async def test_a_cursor_older_than_the_replay_window_says_it_may_have_gaps(
    client: AsyncClient, mock_backend: MockBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = await mint_access_token(client)
    calls = CallLog(1)
    mock_backend(calls)
    cursor = (await _poll_ok(client, token))["cursor"]
    later = datetime.now(UTC) + timedelta(hours=events.REPLAY_HOURS + 1)
    monkeypatch.setattr(events, "_now", lambda: later)

    assert (await _poll_ok(client, token, cursor=cursor))["truncated"] is True


async def test_max_age_drops_older_calls_and_says_so(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    calls = CallLog()
    mock_backend(calls)
    cursor = (await _poll_ok(client, token))["cursor"]
    an_hour_ago = (datetime.now(UTC) - timedelta(hours=1)).strftime("%m/%d/%Y %H:%M:%S")
    calls.add(1, time_of_call=an_hour_ago)
    calls.add(2)

    result = await _poll_ok(client, token, cursor=cursor, maxAgeMs=600_000)

    assert _call_ids(result) == [2]
    assert result["truncated"] is True


async def test_the_agent_filter_reaches_the_api_and_no_transcript_is_fetched(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(CallLog())

    await _poll_ok(client, token, arguments={"agent_id": 42})

    query = captured[0].url.params
    assert query["agentid"] == "42"
    assert query["include_details"] == "false"
    assert query["date_from"]


def _campaign(status: dict[str, str]) -> Callable[[httpx.Request], httpx.Response]:
    def handler(req: httpx.Request) -> httpx.Response:
        assert req.url.path == "/api/v1/bulk-call/5/live-status"
        return httpx.Response(
            200,
            json={
                "status": "success",
                "bulk_call_id": 5,
                "campaign_status": status["now"],
                "summary": {"total_contacts": 3, "completed": 2, "failed": 1},
            },
        )

    return handler


async def test_a_campaign_is_reported_once_each_time_it_finishes(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    status = {"now": "in_progress"}
    mock_backend(_campaign(status))
    cursor = None
    reported: list[dict[str, Any]] = []
    for now in ("in_progress", "waiting", "completed", "completed", "in_progress", "completed"):
        status["now"] = now
        result = await _poll_ok(
            client, token, "campaign.finished", arguments={"bulk_call_id": 5}, cursor=cursor
        )
        cursor = result["cursor"]
        reported += result["events"]

    assert [e["data"]["status"] for e in reported] == ["completed", "completed"]
    assert reported[0]["data"] == {
        "bulk_call_id": 5,
        "status": "completed",
        "total_contacts": 3,
        "completed": 2,
        "failed": 1,
        "busy": 0,
        "no_answer": 0,
    }
    assert len({e["eventId"] for e in reported}) == 2


@pytest.mark.parametrize("final", ["completed", "failed", "cancelled", "archived"])
async def test_every_way_a_campaign_stops_for_good_is_reported(
    client: AsyncClient, mock_backend: MockBackend, final: str
) -> None:
    token = await mint_access_token(client)
    status = {"now": "in_progress"}
    mock_backend(_campaign(status))
    ask: dict[str, Any] = {"name": "campaign.finished", "arguments": {"bulk_call_id": 5}}
    cursor = (await _poll_ok(client, token, **ask))["cursor"]
    status["now"] = final

    result = await _poll_ok(client, token, **ask, cursor=cursor)

    assert [e["data"]["status"] for e in result["events"]] == [final]


async def test_polling_again_with_the_same_cursor_repeats_the_same_event_id(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    status = {"now": "in_progress"}
    mock_backend(_campaign(status))
    ask: dict[str, Any] = {"name": "campaign.finished", "arguments": {"bulk_call_id": 5}}
    cursor = (await _poll_ok(client, token, **ask))["cursor"]
    status["now"] = "completed"

    first = await _poll_ok(client, token, **ask, cursor=cursor)
    again = await _poll_ok(client, token, **ask, cursor=cursor)

    assert first["events"][0]["eventId"] == again["events"][0]["eventId"]


async def test_a_campaign_already_finished_is_not_news(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    mock_backend(_campaign({"now": "completed"}))
    ask: dict[str, Any] = {"name": "campaign.finished", "arguments": {"bulk_call_id": 5}}

    first = await _poll_ok(client, token, **ask)
    second = await _poll_ok(client, token, **ask, cursor=first["cursor"])

    assert first["events"] == second["events"] == []


@pytest.mark.parametrize(
    ("params", "code"),
    [
        ({"name": "whatsapp.reply"}, -32023),
        ({"name": "campaign.finished"}, -32602),
        ({"name": "campaign.finished", "arguments": {"bulk_call_id": "../5"}}, -32602),
        ({"name": "call.finished", "arguments": {"agent": 1}}, -32602),
        ({"name": "call.finished", "arguments": []}, -32602),
        ({"name": "call.finished", "cursor": "not a cursor"}, -32602),
        ({"name": "call.finished", "cursor": "e30"}, -32602),
        ({"name": "call.finished", "maxEvents": 0}, -32602),
    ],
)
async def test_bad_polls_are_refused_before_the_api_is_asked(
    client: AsyncClient, mock_backend: MockBackend, params: dict[str, Any], code: int
) -> None:
    token = await mint_access_token(client)
    captured = mock_backend(CallLog())

    res = await _modern(client, token, "events/poll", params)

    assert res.json()["error"]["code"] == code
    assert captured == []


async def test_a_cursor_from_another_event_is_refused(
    client: AsyncClient, mock_backend: MockBackend
) -> None:
    token = await mint_access_token(client)
    mock_backend(CallLog(1))
    cursor = (await _poll_ok(client, token))["cursor"]

    payload = await _poll(
        client, token, "campaign.finished", arguments={"bulk_call_id": 5}, cursor=cursor
    )

    assert payload["error"]["code"] == -32602


@pytest.mark.parametrize(
    ("name", "first", "second"),
    [
        ("campaign.finished", {"bulk_call_id": 5}, {"bulk_call_id": 6}),
        ("call.finished", {"agent_id": 1}, {"agent_id": 2}),
        ("call.finished", {"agent_id": 1}, {}),
    ],
)
async def test_a_cursor_works_only_with_the_arguments_it_was_made_for(
    client: AsyncClient,
    mock_backend: MockBackend,
    name: str,
    first: dict[str, int],
    second: dict[str, int],
) -> None:
    token = await mint_access_token(client)
    mock_backend(CallLog(1) if name == "call.finished" else _campaign({"now": "in_progress"}))
    cursor = (await _poll_ok(client, token, name, arguments=first))["cursor"]

    payload = await _poll(client, token, name, arguments=second, cursor=cursor)

    assert payload["error"]["code"] == -32602


@pytest.mark.parametrize(
    ("status", "body", "code"),
    [
        (200, {"status": "No Record Found", "error": "Bulk Call Campaign Doesn't Exist"}, -32602),
        (401, {"error": "unauthorized"}, -32024),
        (403, {"error": "no"}, -32024),
        (404, {"error": "no"}, -32602),
        (500, {"error": "no"}, -32000),
        (200, {"status": "error", "message": "no"}, -32000),
    ],
)
async def test_an_api_failure_is_an_error_and_never_an_empty_answer(
    client: AsyncClient, mock_backend: MockBackend, status: int, body: dict[str, Any], code: int
) -> None:
    token = await mint_access_token(client)
    mock_backend(lambda req: httpx.Response(status, json=body))

    payload = await _poll(client, token, "campaign.finished", arguments={"bulk_call_id": 5})

    assert payload["error"]["code"] == code


async def test_the_event_name_header_must_match(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    res = await _modern(
        client,
        token,
        "events/poll",
        {"name": "call.finished"},
        headers={"Mcp-Name": "campaign.finished"},
    )

    assert res.status_code == 400
    assert res.json()["error"]["code"] == -32020


async def test_a_poll_logs_one_line_without_values(
    client: AsyncClient, mock_backend: MockBackend, caplog: pytest.LogCaptureFixture
) -> None:
    token = await mint_access_token(client)
    calls = CallLog()
    mock_backend(calls)
    watched = {"agent_id": 424242}
    cursor = (await _poll_ok(client, token, arguments=watched))["cursor"]
    calls.add(7)

    caplog.clear()
    await _poll_ok(client, token, cursor=cursor, arguments=watched)
    logs = _log_lines(caplog)

    lines = [line for line in logs if line["event"] == "event_poll"]
    assert len(lines) == 1
    assert lines[0]["event_name"] == "call.finished"
    assert (lines[0]["outcome"], lines[0]["delivered"]) == ("ok", 1)
    assert lines[0]["starting"] is False
    assert CALLER not in str(logs)
    assert "424242" not in str(lines)
    assert not [line for line in logs if line["event"] in ("tool_call", "tool_result")]


async def test_a_refused_poll_is_logged_without_the_name_it_sent(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    token = await mint_access_token(client)

    await _modern(client, token, "events/poll", {"name": "secret.thing"})

    (line,) = [line for line in _log_lines(caplog) if line["event"] == "event_poll"]
    assert (line["outcome"], line["event_name"]) == ("error", None)
    assert line["error_code"] == -32023
    assert "secret.thing" not in str(line)


@pytest.mark.parametrize(
    ("status", "body"), [(500, {"error": CALLER}), (401, {"error": CALLER}), (200, {"odd": CALLER})]
)
async def test_an_api_failure_logs_its_status_and_not_its_body(
    client: AsyncClient,
    mock_backend: MockBackend,
    caplog: pytest.LogCaptureFixture,
    status: int,
    body: dict[str, str],
) -> None:
    token = await mint_access_token(client)
    mock_backend(lambda req: httpx.Response(status, json=body))

    await _poll(client, token)

    (line,) = [line for line in _log_lines(caplog) if line["event"] == "event_upstream_error"]
    assert (line["tool"], line["status"]) == ("listCallLogs", status)
    assert CALLER not in str(_log_lines(caplog))


@pytest.mark.parametrize(("status", "code"), [(401, -32024), (502, -32000)])
async def test_an_html_error_page_counts_by_its_status(
    client: AsyncClient,
    mock_backend: MockBackend,
    caplog: pytest.LogCaptureFixture,
    status: int,
    code: int,
) -> None:
    token = await mint_access_token(client)
    mock_backend(lambda req: httpx.Response(status, text="<html>no</html>"))

    payload = await _poll(client, token)

    assert payload["error"]["code"] == code
    (line,) = [line for line in _log_lines(caplog) if line["event"] == "event_upstream_error"]
    assert line["status"] == status

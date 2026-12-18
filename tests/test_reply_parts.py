from __future__ import annotations

import json
import re
from collections.abc import Iterator
from typing import Any

import httpx
import pytest

from app.services import dispatcher
from app.services.bearer import ResolvedToken
from app.services.dispatcher import MAX_LIST_CHARS, _trim

TOKEN = ResolvedToken(
    odoo_user_id=7, odoo_api_key_id=1, odoo_api_key_value="key", client_id="app-1", scope=""
)

SECTION_SIZES = [2544, 2355, 1306, 1410, 4815, 2546, 1367, 2116, 2494, 1148, 1059]
PLACEHOLDER = re.compile(
    r'^\[left out: [\d,]+ (?:chars|items|keys)\. Read it with readPart, part "(?P<part>[^"]*)"\]$'
)


def _text(seed: str, size: int) -> str:
    unit = f"{seed}: when the caller asks, answer first, then move on. "
    return (unit * (size // len(unit) + 1))[:size]


def large_agent() -> dict[str, Any]:
    sections = [
        {
            "id": 8219146 + i,
            "context_title": f"{i + 1}. Section",
            "context_body": _text(f"section {i + 1}", size),
            "is_enabled": True,
        }
        for i, size in enumerate(SECTION_SIZES)
    ]
    end_call = _text("end call", 1239)
    return {
        "id": 291893,
        "name": "Re-engagement caller",
        "context": "\n\n".join(f"# {s['context_title']}\n{s['context_body']}" for s in sections),
        "context_breakdown": sections,
        "end_call_condition": end_call,
        "integrations": [
            {"id": 21123, "templates": [{"usage_description": _text("template", 500)}] * 2}
        ],
        "settings": {"end_call": {"condition": end_call}},
        **{f"setting_{k}": k for k in range(100)},
    }


def _resolve(data: Any, part: str) -> Any:
    for token in part.split("/")[1:]:
        key = token.replace("~1", "/").replace("~0", "~")
        data = data[int(key)] if isinstance(data, list) else data[key]
    return data


def _strings(value: Any, ptr: str = "") -> Iterator[tuple[str, str]]:
    if isinstance(value, str):
        yield ptr, value
    elif isinstance(value, dict):
        for k, v in value.items():
            yield from _strings(v, f"{ptr}/{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from _strings(v, f"{ptr}/{i}")


def _read_whole(data: Any, part: str) -> Any:
    pieces: list[Any] = []
    offset: int | None = 0
    while offset is not None:
        result = dispatcher.read_part(data, part, offset)
        assert not result.is_error
        assert len(result.text) <= MAX_LIST_CHARS
        reply = json.loads(result.text)
        pieces.append(_restore(data, reply["value"]))
        offset = reply.get("next_offset")
    if len(pieces) == 1:
        return pieces[0]
    if isinstance(pieces[0], str):
        return "".join(pieces)
    if isinstance(pieces[0], dict):
        return {k: v for piece in pieces for k, v in piece.items()}
    return [item for piece in pieces for item in piece]


def _restore(data: Any, value: Any) -> Any:
    for ptr, s in list(_strings(value)):
        match = PLACEHOLDER.match(s)
        if match:
            value = _replace(value, ptr, _read_whole(data, match["part"]))
    return value


def _replace(value: Any, ptr: str, new: Any) -> Any:
    *parents, last = ptr.split("/")[1:]
    if not parents and last == "":
        return new
    target = value
    for token in parents:
        target = target[int(token)] if isinstance(target, list) else target[token]
    if isinstance(target, list):
        target[int(last)] = new
    else:
        target[last] = new
    return value


def test_a_large_agent_comes_back_with_no_text_cut_inside() -> None:
    agent = large_agent()
    assert len(json.dumps(agent, indent=2)) > MAX_LIST_CHARS

    text = _trim(agent).text
    reply = json.loads(text)

    assert len(text) <= MAX_LIST_CHARS
    assert "readPart" in reply["_note"]
    for ptr, value in _strings({k: v for k, v in reply.items() if k != "_note"}):
        assert value == _resolve(agent, ptr) or PLACEHOLDER.match(value), ptr


def test_every_left_out_value_reads_back_whole() -> None:
    agent = large_agent()
    reply = json.loads(_trim(agent).text)
    parts = [m["part"] for _, s in _strings(reply) if (m := PLACEHOLDER.match(s))]

    assert parts
    for part in parts:
        assert _read_whole(agent, part) == _resolve(agent, part), part


def test_a_value_too_long_for_one_reply_reads_back_in_ranges() -> None:
    data = {"id": 9, "prompt": "z" * 80_000}

    assert _read_whole(data, "/prompt") == data["prompt"]


def test_a_long_list_reads_back_in_whole_items() -> None:
    turns = [{"role": "user", "text": f"turn {i} " + "w" * 120} for i in range(600)]
    data = {"id": 173415, "transcript": turns}

    assert _read_whole(data, "/transcript") == turns


def test_a_missing_part_says_what_the_reply_holds() -> None:
    result = dispatcher.read_part(large_agent(), "/context_breakdown/40", 0)

    assert result.is_error
    assert "context_breakdown" in result.text


def test_a_reply_that_fits_is_unchanged() -> None:
    agent = {"id": 1, "name": "Front desk", "context": "Be brief."}

    assert _trim(agent).text == json.dumps(agent, indent=2, ensure_ascii=False)


@pytest.fixture
def sent() -> Iterator[list[httpx.Request]]:
    requests: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        requests.append(req)
        return httpx.Response(200, json=large_agent())

    transport = httpx.MockTransport(handler)
    dispatcher.set_client_factory(lambda: httpx.AsyncClient(transport=transport))
    yield requests
    dispatcher.reset_client_factory()


@pytest.mark.parametrize(
    "body",
    [
        'You are Arnav. [left out: 2,044 chars. Read it with readPart, part "/context"]',
        "You are Arnav, a male outbound voice agent...[truncated 2044 chars]",
    ],
)
async def test_a_write_holding_a_placeholder_is_refused(
    sent: list[httpx.Request], body: str
) -> None:
    result = await dispatcher.dispatch_tool(
        name="updateAgent",
        arguments={
            "agent_id": 291893,
            "context_breakdown": [{"title": "1. Identity", "body": body, "is_enabled": True}],
        },
        token=TOKEN,
    )

    assert result.is_error
    assert "readPart" in result.text
    assert sent == []


async def test_text_that_only_mentions_truncation_is_still_sent(
    sent: list[httpx.Request],
) -> None:
    body = (
        "If the caller says the line was [truncated], ask them to repeat it. "
        "Old notes said ...[truncated 5 chars] in the docs, so check the docs."
    )
    result = await dispatcher.dispatch_tool(
        name="updateAgent",
        arguments={"agent_id": 291893, "context_breakdown": [{"title": "1", "body": body}]},
        token=TOKEN,
    )

    assert not result.is_error
    assert len(sent) == 1


async def test_read_part_fetches_one_section_through_the_read_tool(
    sent: list[httpx.Request],
) -> None:
    result = await dispatcher.dispatch_tool(
        name="getAgent",
        arguments={"agent_id": 291893},
        token=TOKEN,
        part="/context_breakdown/4/context_body",
    )

    reply = json.loads(result.text)
    assert reply["value"] == large_agent()["context_breakdown"][4]["context_body"]
    assert sent[0].method == "GET"


async def test_read_part_never_runs_a_tool_that_changes_data(
    sent: list[httpx.Request],
) -> None:
    with pytest.raises(dispatcher.DispatchError, match="fetch with GET"):
        await dispatcher.dispatch_tool(
            name="updateAgent",
            arguments={"agent_id": 291893, "name": "x"},
            token=TOKEN,
            part="/name",
        )
    assert sent == []


async def test_a_shortened_reply_is_logged_with_its_full_size(
    sent: list[httpx.Request], monkeypatch: pytest.MonkeyPatch
) -> None:
    lines: list[dict[str, Any]] = []
    monkeypatch.setattr(
        dispatcher.log, "info", lambda event, **kw: lines.append({"event": event, **kw})
    )

    await dispatcher.dispatch_tool(name="getAgent", arguments={"agent_id": 291893}, token=TOKEN)

    [line] = [x for x in lines if x["event"] == "tool_result"]
    assert line["trimmed"] == "parts_left_out"
    assert line["full_chars"] > MAX_LIST_CHARS


async def test_a_placeholder_inside_json_encoded_text_is_refused(sent: list[httpx.Request]) -> None:
    sections = json.dumps(
        [
            {
                "title": "Main",
                "body": '[left out: 80,000 chars. Read it with readPart, part "/context"]',
            }
        ]
    )
    result = await dispatcher.dispatch_tool(
        name="updateAgent",
        arguments={"agent_id": 291893, "context_breakdown": sections},
        token=TOKEN,
    )
    assert result.is_error
    assert sent == []


@pytest.mark.parametrize(
    "data",
    [
        {"values": ["x" * 80_000, "second"]},
        {"values": {f"k{i}": "x" * 100 for i in range(400)}},
        {"values": [{f"k{i}": "x" * 100 for i in range(400)}]},
    ],
    ids=["long_text_item", "object_of_many_small_values", "item_of_many_small_values"],
)
def test_a_part_too_big_for_one_reply_still_reads_back_whole(data: dict[str, Any]) -> None:
    assert _read_whole(data, "/values") == data["values"]


def test_a_reply_of_many_small_values_points_to_readpart() -> None:
    data = {f"setting_{i}": "x" * 100 for i in range(400)}
    reply = dispatcher._trim(data, "getAgent")
    assert len(reply.text) <= MAX_LIST_CHARS
    assert "readPart" in reply.text
    assert _read_whole(data, "") == data


def test_read_part_never_shows_a_secret() -> None:
    data = {"integrations": [{"name": "crm", "api_key": "sk_live_123"}]}
    result = dispatcher.read_part(data, "/integrations/0")
    assert "sk_live_123" not in result.text


def test_a_key_with_a_slash_or_tilde_reads_back() -> None:
    data = {"vars": {"a/b": "x" * 30_000, "c~d": "y" * 30_000}}
    reply = json.loads(_trim(data).text)
    parts = [m["part"] for _, s in _strings(reply) if (m := PLACEHOLDER.match(s))]
    assert set(parts) == {"/vars/a~1b", "/vars/c~0d"}
    for part in parts:
        assert _read_whole(data, part) == _resolve(data, part)


def test_an_offset_past_the_end_is_an_error() -> None:
    assert dispatcher.read_part({"context": "short"}, "/context", 99).is_error


@pytest.mark.parametrize(
    ("data", "part"),
    [
        ({"records": [{"id": 1, "interactions": ["t" * 30_000]}]}, "/records/<row>/interactions"),
        ({"id": 1, "interactions": ["t" * 30_000]}, "/interactions"),
    ],
)
def test_the_turn_detail_hint_names_the_real_part(data: dict[str, Any], part: str) -> None:
    assert f"part {part}" in _trim(data).text


@pytest.mark.parametrize(
    "body",
    [
        json.dumps(
            json.dumps({"k": '[left out: 80,000 chars. Read it with readPart, part "/context"]'})
        ),
        "Greet the caller warmly...[truncated 2044 chars]\n",
    ],
    ids=["json_encoded_twice", "old_marker_then_newline"],
)
async def test_a_hidden_placeholder_is_still_refused(body: str, sent: list[httpx.Request]) -> None:
    result = await dispatcher.dispatch_tool(
        name="updateAgent",
        arguments={"agent_id": 291893, "context_breakdown": [{"title": "1", "body": body}]},
        token=TOKEN,
    )
    assert result.is_error
    assert sent == []


async def test_a_read_whose_arguments_mention_a_placeholder_still_runs(
    sent: list[httpx.Request],
) -> None:
    name = '[left out: 9 chars. Read it with readPart, part "/name"]'
    result = await dispatcher.dispatch_tool(
        name="listAgents", arguments={"name": name}, token=TOKEN
    )
    assert not result.is_error
    assert [r.method for r in sent] == ["GET"]


@pytest.mark.parametrize(
    "body",
    [
        json.dumps({"body": "hello...[truncated 23 chars]"}),
        json.dumps(
            {"body": '[left out: 80,000 chars. Read it with readPart, part "/context"]'}
        ).replace("[", "\\u005b"),
    ],
    ids=["old_marker_inside_json_text", "placeholder_with_escaped_bracket"],
)
async def test_a_placeholder_in_json_text_is_found_after_decoding(
    body: str, sent: list[httpx.Request]
) -> None:
    result = await dispatcher.dispatch_tool(
        name="updateAgent",
        arguments={"agent_id": 291893, "context_breakdown": [{"title": "1", "body": body}]},
        token=TOKEN,
    )
    assert result.is_error
    assert sent == []


def test_a_call_with_its_turns_left_out_still_fits() -> None:
    reply = _trim({"id": 1, "call_conversation": "x" * 24_811, "interactions": ["y" * 3000]})
    assert len(reply.text) <= MAX_LIST_CHARS


def test_an_entry_with_a_huge_key_still_fits() -> None:
    result = dispatcher.read_part({"vars": {"k" * 13_000: "v" * 13_000}}, "/vars")
    assert len(result.text) <= MAX_LIST_CHARS

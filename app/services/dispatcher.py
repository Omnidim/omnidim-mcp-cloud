from __future__ import annotations

import copy
import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any, Final, Literal
from urllib.parse import quote

import httpx
import structlog
from opentelemetry import trace
from opentelemetry.trace import StatusCode

from app import __version__
from app._generated.tools import TOOLS
from app.config import get_settings
from app.procedures import EXTRA_TOOLS
from app.read_grant import is_read_grant, read_view
from app.services.bearer import ResolvedToken
from app.services.input_notes import NOTE_KEY, Delivery, Sent, input_note, rename_inputs

log = structlog.get_logger()

USER_AGENT: Final = f"omnidim-mcp-cloud/{__version__}"
TIMEOUT_SECONDS: Final = 60.0
MAX_LIST_CHARS: Final = 25_000

LIST_KEYS: Final = (
    "bots",
    "call_log_data",
    "records",
    "files",
    "phone_numbers",
    "llms",
    "voices",
    "stt",
    "tts",
    "services",
    "organizations",
    "data",
    "results",
    "items",
)

_TOOLS_BY_NAME: Final = {t["name"]: t for t in (*TOOLS, *EXTRA_TOOLS)}
_FOLDED: Final = {
    route["operation"]: (t["name"], t.get("field", "action"), action)
    for t in TOOLS
    for action, route in t.get("actions", {}).items()
    if route["operation"] not in _TOOLS_BY_NAME
}


def unfold(name: str, arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    folded = _FOLDED.get(name)
    if folded is None:
        return name, arguments
    tool, field, action = folded
    return tool, {**arguments, field: action}


def _default_client_factory() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=TIMEOUT_SECONDS)


_client_factory: Callable[[], httpx.AsyncClient] = _default_client_factory


def set_client_factory(factory: Callable[[], httpx.AsyncClient]) -> None:
    global _client_factory
    _client_factory = factory


def reset_client_factory() -> None:
    global _client_factory
    _client_factory = _default_client_factory


class DispatchError(Exception):
    def __init__(self, code: int, message: str, data: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data


Trimmed = Literal["turn_detail", "rows", "parts_left_out", "too_large"]


@dataclass(frozen=True)
class ToolResult:
    text: str
    is_error: bool = False
    trimmed: Trimmed | None = None
    full_chars: int | None = None
    note: str | None = None


_SENSITIVE_KEY_RE = re.compile(
    r"api_key|api_token|access_token|access_key|private_key|refresh_token|password|secret"
    r"|authorization|signature"
    r"|(^|_)token$",
    re.IGNORECASE,
)
_SECRET_QUERY_RE = re.compile(
    r"([?&](?:secret|token|key|api_?key|access_token|sig|signature|auth|password)=)[^&\s\"]+",
    re.IGNORECASE,
)
_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9._~+/=-]+", re.IGNORECASE)


_CARRIER_FIELDS: Final = ("number_provider", "call_service")


def _with_shop_name(row: dict[str, Any]) -> dict[str, Any]:
    if not (label := row.get("carrier_label")):
        return row
    return {k: label if k in _CARRIER_FIELDS else v for k, v in row.items()}


def _redact(value: Any) -> Any:
    if isinstance(value, list):
        return [_redact(v) for v in value]
    if isinstance(value, dict):
        return {
            k: (
                "[redacted]"
                if _SENSITIVE_KEY_RE.search(k) and isinstance(v, str) and v
                else _redact(v)
            )
            for k, v in _with_shop_name(value).items()
        }
    if isinstance(value, str):
        return _BEARER_RE.sub(r"\1[redacted]", _SECRET_QUERY_RE.sub(r"\1[redacted]", value))
    return value


def _find_list(data: Any) -> tuple[list[Any], str | None] | None:
    if isinstance(data, list):
        return data, None
    if isinstance(data, dict):
        for k in LIST_KEYS:
            v = data.get(k)
            if isinstance(v, list):
                return v, k
    return None


def _without_turn_detail(data: Any) -> tuple[Any, str | None]:
    found = _find_list(data)
    rows = found[0] if found else [data]
    if not any(isinstance(r, dict) and "interactions" in r for r in rows):
        return data, None
    slim = [
        {k: v for k, v in r.items() if k != "interactions"} if isinstance(r, dict) else r
        for r in rows
    ]
    if found is None:
        return slim[0], "/interactions"
    key = found[1]
    if key is None:
        return slim, "/<row>/interactions"
    return {**data, key: slim}, f"{_pointer('', key)}/<row>/interactions"


def _pointer(parent: str, key: str | int) -> str:
    return f"{parent}/{str(key).replace('~', '~0').replace('/', '~1')}"


def _tokens(part: str) -> list[str]:
    if part == "":
        return []
    if not part.startswith("/"):
        raise ValueError(part)
    return [t.replace("~1", "/").replace("~0", "~") for t in part.split("/")[1:]]


def _resolve(data: Any, part: str) -> Any:
    for token in _tokens(part):
        if isinstance(data, list):
            if not token.isdigit():
                raise KeyError(token)
            data = data[int(token)]
        elif isinstance(data, dict):
            data = data[token]
        else:
            raise KeyError(token)
    return data


def _assign(data: Any, part: str, value: Any) -> None:
    *parents, last = _tokens(part)
    target = _resolve(data, "".join(_pointer("", t) for t in parents))
    if isinstance(target, list):
        target[int(last)] = value
    else:
        target[last] = value


def _size(value: Any) -> int:
    return len(json.dumps(value, ensure_ascii=False))


def _placeholder(value: Any, part: str) -> str:
    if isinstance(value, str):
        count = f"{len(value):,} chars"
    elif isinstance(value, list):
        count = f"{len(value):,} items"
    else:
        count = f"{len(value):,} keys"
    return f"[left out: {count}. Read it with readPart, part {json.dumps(part)}]"


_PLACEHOLDER_RE: Final = re.compile(
    r"\[left out: [\d,]+ (?:chars|items|keys)\. Read it with readPart, part \\*\""
    r"|\.\.\.\[truncated \d+ chars\]\s*\Z"
    r"|\A\s*\.\.\.\[truncated \d+ more items\]\s*\Z"
)
_FOLD_MIN_CHARS: Final = 200


def _fold_candidates(value: Any, ptr: str, keep: frozenset[str]) -> list[tuple[int, int, str]]:
    found: list[tuple[int, int, str]] = []
    children: Any = ()
    if isinstance(value, dict):
        children = value.items()
    elif isinstance(value, list):
        children = enumerate(value)
    for key, child in children:
        child_ptr = _pointer(ptr, key)
        if isinstance(child, (dict, list)):
            found.extend(_fold_candidates(child, child_ptr, keep))
            if child_ptr not in keep:
                found.append((1, _size(child), child_ptr))
        elif isinstance(child, str) and len(child) >= _FOLD_MIN_CHARS:
            found.append((0, _size(child), child_ptr))
    return found


def _fold(
    data: Any,
    render: Callable[[Any], str],
    base: str = "",
    keep: frozenset[str] = frozenset(),
) -> str | None:
    work = copy.deepcopy(data)
    candidates = sorted(_fold_candidates(work, "", keep), key=lambda c: (c[0], -c[1]))
    estimate = len(render(work))
    folded: list[str] = []
    for _, size, ptr in candidates:
        if estimate <= MAX_LIST_CHARS:
            text = render(work)
            if len(text) <= MAX_LIST_CHARS:
                return text
            estimate = len(text)
        if any(ptr.startswith(f"{done}/") for done in folded):
            continue
        marker = _placeholder(_resolve(work, ptr), f"{base}{ptr}")
        _assign(work, ptr, marker)
        folded.append(ptr)
        estimate -= size - _size(marker)
    text = render(work)
    return text if len(text) <= MAX_LIST_CHARS else None


def _with_note(data: Any, note: str) -> str:
    if isinstance(data, dict):
        return json.dumps({**data, "_note": note}, indent=2, ensure_ascii=False)
    return json.dumps({"items": data, "_note": note}, indent=2, ensure_ascii=False)


def _tool_ref(tool: str | None) -> str:
    return f"tool {tool}" if tool else "the same tool"


def _parts_note(tool: str | None, full_chars: int, extra: str = "") -> str:
    via = _tool_ref(tool)
    return (
        f"Long values were left out whole to fit (full reply: {full_chars:,} chars).{extra} "
        f"Each placeholder names its part: read it with readPart ({via}, the same "
        "arguments, and that part)."
    )


def _trim(data: Any, tool: str | None = None) -> ToolResult:
    redacted = _redact(data)
    full = json.dumps(redacted, indent=2, ensure_ascii=False)
    if len(full) <= MAX_LIST_CHARS:
        return ToolResult(text=full)

    full_chars = len(full)
    slim, turns = _without_turn_detail(redacted)
    if turns is not None:
        note = (
            "Left out per-turn detail (interactions) to fit. call_conversation "
            f"has the transcript, and readPart reads the turns, part {turns}."
        )
        if len(slim_text := _with_note(slim, note)) <= MAX_LIST_CHARS:
            return ToolResult(text=slim_text, trimmed="turn_detail", full_chars=full_chars)
        redacted = slim
    drop_note = (
        " Left out per-turn detail (interactions): read a call's turns with readPart, "
        f"part {turns}."
        if turns is not None
        else ""
    )
    return _fit_rows(redacted, drop_note, full_chars) or _fit_parts(
        redacted, tool, drop_note, full_chars
    )


_PAGE_LINKS: Final = ("next_cursor", "has_more")


def _with_rows(data: Any, key: str | None, rows: list[Any]) -> Any:
    if key is None or not isinstance(data, dict):
        return rows
    return {**{k: v for k, v in data.items() if k not in _PAGE_LINKS}, key: rows}


def _fit_rows(data: Any, drop_note: str, full_chars: int) -> ToolResult | None:
    found = _find_list(data)
    if found is None:
        return None
    arr, key = found
    kept = len(arr)
    while kept > 1:
        note = (
            f"Showing {kept} of {len(arr)} items.{drop_note} The rest were cut to fit, "
            f"and the next page would skip them: ask again with pagesize {kept} to read "
            "every row, filter, or fetch a specific item by ID for full detail."
        )
        candidate = _with_note(_with_rows(data, key, arr[:kept]), note)
        if len(candidate) <= MAX_LIST_CHARS:
            return ToolResult(text=candidate, trimmed="rows", full_chars=full_chars)
        kept = max(1, int(kept * 0.6))
    return None


def _fit_parts(data: Any, tool: str | None, drop_note: str, full_chars: int) -> ToolResult:
    found = _find_list(data)
    keep: frozenset[str] = frozenset()
    if found is not None:
        arr, key = found
        rows_ptr = _pointer("", key) if key is not None else ""
        data = _with_rows(data, key, arr[:1])
        keep = frozenset({rows_ptr, _pointer(rows_ptr, 0)})
        if len(arr) > 1:
            drop_note = f" Showing 1 of {len(arr)} items: ask again with pagesize 1.{drop_note}"
    note = _parts_note(tool, full_chars, drop_note)
    text = _fold(data, lambda work: _with_note(work, note), keep=keep)
    if text is not None:
        return ToolResult(text=text, trimmed="parts_left_out", full_chars=full_chars)
    return ToolResult(
        text=_with_note(
            {},
            f"Result too large to return whole ({full_chars:,} chars). Read it in parts with "
            f'readPart ({_tool_ref(tool)}, the same arguments, part "").',
        ),
        trimmed="too_large",
        full_chars=full_chars,
    )


def _part_reply(part: str, value: Any, **extra: Any) -> str:
    return json.dumps({"part": part, "value": value, **extra}, indent=2, ensure_ascii=False)


def _text_range(part: str, value: str, offset: int) -> str:
    end = min(len(value), offset + MAX_LIST_CHARS)
    while True:
        extra: dict[str, Any] = {"range": {"from": offset, "to": end, "total": len(value)}}
        if end < len(value):
            extra["next_offset"] = end
        text = _part_reply(part, value[offset:end], **extra)
        if len(text) <= MAX_LIST_CHARS or end - offset <= 1:
            return text
        end = offset + max(1, int((end - offset) * MAX_LIST_CHARS / len(text) * 0.95))


def _entries(value: list[Any] | dict[str, Any]) -> list[tuple[Any, Any]]:
    return list(enumerate(value)) if isinstance(value, list) else list(value.items())


def _shaped(value: list[Any] | dict[str, Any], pairs: list[tuple[Any, Any]]) -> Any:
    return [v for _, v in pairs] if isinstance(value, list) else dict(pairs)


def _range_extra(offset: int, end: int, total: int) -> dict[str, Any]:
    extra: dict[str, Any] = {"range": {"from": offset, "to": end, "total": total}}
    if end < total:
        extra["next_offset"] = end
    return extra


def _entry_range(part: str, value: list[Any] | dict[str, Any], offset: int) -> str:
    pairs = _entries(value)
    end, used = offset, 0
    while end < len(pairs) and used + _size(pairs[end][1]) <= MAX_LIST_CHARS:
        used += _size(pairs[end][1])
        end += 1
    end = max(end, offset + 1)
    while True:
        extra = _range_extra(offset, end, len(pairs))
        text = _part_reply(part, _shaped(value, pairs[offset:end]), **extra)
        if len(text) <= MAX_LIST_CHARS:
            return text
        if end - offset == 1:
            break
        end = offset + max(1, int((end - offset) * MAX_LIST_CHARS / len(text) * 0.95))
    key, item = pairs[offset]
    item_ptr = _pointer(part, key)
    extra["_note"] = _INSIDE_NOTE
    folded = None
    if isinstance(item, (dict, list)):
        folded = _fold(
            item,
            lambda work: _part_reply(part, _shaped(value, [(key, work)]), **extra),
            base=item_ptr,
        )
    if folded is not None:
        return folded
    marked = _part_reply(part, _shaped(value, [(key, _placeholder(item, item_ptr))]), **extra)
    if len(marked) <= MAX_LIST_CHARS:
        return marked
    extra["_note"] = f"Entry {offset} has a key of {len(str(key)):,} chars, too long to show."
    return _part_reply(part, _shaped(value, []), **extra)


_INSIDE_NOTE: Final = (
    "Long values inside were left out whole. Read each with readPart and its part."
)


def read_part(data: Any, part: str, offset: int = 0) -> ToolResult:
    redacted = _redact(data)
    try:
        value = _resolve(redacted, part)
    except (KeyError, IndexError, ValueError):
        keys = ", ".join(list(redacted)[:40]) if isinstance(redacted, dict) else "a list"
        missing = f"No part {json.dumps(part)} in this reply. Its top level holds: {keys}."
        return _part_error(missing)
    ranged = isinstance(value, (str, list, dict))
    if offset < 0 or (offset and not ranged):
        return _part_error("offset applies only to text, lists and objects, from 0.")
    if offset and offset >= len(value):
        return _part_error(f"offset {offset} is past the end: this part holds {len(value)}.")
    whole = _part_reply(part, value)
    if offset == 0 and len(whole) <= MAX_LIST_CHARS:
        return ToolResult(text=whole)
    if isinstance(value, str):
        return ToolResult(text=_text_range(part, value, offset))
    if isinstance(value, dict) and offset == 0:
        folded = _fold(value, lambda work: _part_reply(part, work, _note=_INSIDE_NOTE), base=part)
        if folded is not None:
            return ToolResult(text=folded)
    return ToolResult(text=_entry_range(part, value, offset))


def _part_error(message: str) -> ToolResult:
    return ToolResult(text=json.dumps({"error": message}), is_error=True)


def _path_value(name: str, value: Any, declared: Any) -> str:
    if declared not in ("integer", "number"):
        return str(value)
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    if isinstance(value, str) and value.isascii() and value.isdigit():
        return str(int(value))
    raise DispatchError(-32602, f"{name} must be a whole number")


def _substitute_path(
    template: str, args: dict[str, Any], path_params: list[str], schema: dict[str, Any]
) -> str:
    props = schema.get("properties", {})
    path = template
    for p in path_params:
        if p not in args:
            raise DispatchError(-32602, f"missing required path parameter: {p}")
        value = _path_value(p, args[p], props.get(p, {}).get("type"))
        path = path.replace(f"{{{p}}}", quote(value, safe=""))
    return path


def _split_args(
    args: dict[str, Any],
    path_params: list[str],
    query_params: list[str],
    header_params: list[str],
) -> tuple[dict[str, Any], dict[str, str], dict[str, Any]]:
    query = {p: args[p] for p in query_params if p in args}
    by_lower = {p.lower(): p for p in header_params}
    headers: dict[str, str] = {}
    header_args: set[str] = set()
    for k, v in args.items():
        name = by_lower.get(k.lower())
        if name is None:
            continue
        value = str(v)
        if not value.isascii():
            raise DispatchError(-32602, f"{name} must be plain ASCII text")
        headers[name] = value
        header_args.add(k)
    routed = {*path_params, *query_params, *header_args}
    body = {k: v for k, v in args.items() if k not in routed}
    return query, headers, body


MAX_NESTING: Final = 200


def nested_too_deep(value: object) -> bool:
    level: list[object] = [value]
    for _ in range(MAX_NESTING + 1):
        level = [
            child
            for item in level
            if isinstance(item, dict | list)
            for child in (item.values() if isinstance(item, dict) else item)
        ]
        if not level:
            return False
    return True


def coerce_args(args: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    props = schema.get("properties", {})
    out = dict(args)
    for k, v in args.items():
        declared = props.get(k, {}).get("type")
        if declared not in ("object", "array") or not isinstance(v, str):
            continue
        try:
            parsed = json.loads(v)
        except (ValueError, RecursionError):
            continue
        if nested_too_deep(parsed):
            continue
        if (declared == "object" and isinstance(parsed, dict)) or (
            declared == "array" and isinstance(parsed, list)
        ):
            out[k] = parsed
    return out


def _unknown_tool(name: str) -> DispatchError:
    for tool in _TOOLS_BY_NAME.values():
        for action, route in tool.get("actions", {}).items():
            if route["operation"] == name != tool["name"]:
                return DispatchError(
                    -32602,
                    f"unknown tool: {name}. Call {tool['name']} with {tool['field']} {action}.",
                )
    return DispatchError(-32602, f"unknown tool: {name}")


def _pick_action(
    tool: dict[str, Any], arguments: dict[str, Any]
) -> tuple[str, dict[str, Any], dict[str, Any]]:
    field = tool["field"]
    action = arguments.get(field)
    route = tool["actions"].get(action) if isinstance(action, str) else None
    if not isinstance(action, str) or route is None:
        raise DispatchError(-32602, f"{field} must be one of: {', '.join(tool['actions'])}")
    other_inputs = set(tool["input_schema"]["properties"]) - set(route["inputs"]) - {field}
    if not route["sends_field"]:
        other_inputs.add(field)
    other_lower = {name.lower() for name in other_inputs}
    kept = {k: v for k, v in arguments.items() if k.lower() not in other_lower}
    headers_sent = {k.lower() for k in kept}
    header_params = set(route["header_params"])
    missing = [
        r
        for r in route["required"]
        if r not in kept and not (r in header_params and r.lower() in headers_sent)
    ]
    if missing:
        raise DispatchError(-32602, f"{field} {action} needs: {', '.join(missing)}")
    return action, route, kept


Outcome = Literal[
    "ok",
    "client_error",
    "server_error",
    "bad_response",
    "timeout",
    "network_error",
    "no_fields",
    "placeholder_refused",
]
_FAILED_OUTCOMES: Final = frozenset({"server_error", "timeout", "network_error"})


@dataclass(frozen=True)
class _UpstreamCall:
    action: str | None
    method: str
    path: str
    url: str
    headers: dict[str, str]
    query: dict[str, Any]
    body: dict[str, Any]
    body_list_arg: str | None
    template: str
    header_params: frozenset[str]

    @property
    def request_kwargs(self) -> dict[str, Any]:
        kwargs: dict[str, Any] = {"params": self.query} if self.query else {}
        sent: Any = self.body.get(self.body_list_arg) if self.body_list_arg else self.body
        if self.method != "GET" and sent:
            kwargs["json"] = sent
        return kwargs


@dataclass
class _Attempt:
    outcome: Outcome = "network_error"
    status: int | None = None
    trimmed: Trimmed | None = None
    full_chars: int | None = None


def _build_call(
    tool: dict[str, Any], arguments: dict[str, Any], token: ResolvedToken
) -> _UpstreamCall:
    action: str | None = None
    route = tool
    if "actions" in tool:
        action, route, arguments = _pick_action(tool, arguments)
    if "user_id" not in tool["input_schema"].get("properties", {}):
        arguments = {k: v for k, v in arguments.items() if k != "user_id"}
    arguments = coerce_args(arguments, tool["input_schema"])
    path = _substitute_path(route["path"], arguments, route["path_params"], tool["input_schema"])
    query, spec_headers, body = _split_args(
        arguments, route["path_params"], route["query_params"], route["header_params"]
    )
    headers = {
        **spec_headers,
        "Authorization": f"Bearer {token.odoo_api_key_value}",
        "User-Agent": USER_AGENT,
    }
    if request_id := structlog.contextvars.get_contextvars().get("request_id"):
        headers["X-Request-ID"] = request_id
    return _UpstreamCall(
        action=action,
        method=route["method"],
        path=path,
        url=f"{get_settings().backend_base_url.rstrip('/')}{path}",
        headers=headers,
        query=query,
        body=body,
        body_list_arg=route.get("body_list_arg"),
        template=route["path"],
        header_params=frozenset(route["header_params"]),
    )


async def _send(call: _UpstreamCall, name: str, attempt: _Attempt) -> httpx.Response:
    try:
        async with _client_factory() as client:
            return await client.request(
                call.method, call.url, headers=call.headers, **call.request_kwargs
            )
    except httpx.TimeoutException as exc:
        attempt.outcome = "timeout"
        raise DispatchError(-32000, "upstream timeout", {"tool": name}) from exc
    except httpx.HTTPError as exc:
        raise DispatchError(-32000, "upstream network error", {"tool": name}) from exc


def _json_payload(res: httpx.Response, read_grant: bool) -> Any:
    if "application/json" not in res.headers.get("content-type", ""):
        snippet = res.text[:200].strip().replace("\n", " ")
        raise DispatchError(
            -32000,
            f"upstream returned non-JSON ({res.status_code})",
            None if read_grant else {"snippet": snippet},
        )
    try:
        return res.json()
    except ValueError as exc:
        raise DispatchError(-32000, "upstream JSON parse error") from exc


def _server_error_result(
    tool: dict[str, Any], name: str, res: httpx.Response, payload: Any
) -> ToolResult:
    log.warning(
        "tool_upstream_5xx", tool=name, status=res.status_code, body=json.dumps(payload)[:500]
    )
    envelope: dict[str, Any] = {
        "error": "The OmniDimension API could not process this request.",
        "status": res.status_code,
        "hint": (
            "Check that nested fields match the tool's input schema "
            "and retry once. If the error persists, try a smaller request."
        ),
    }
    if tool.get("relay_server_errors") and isinstance(payload, dict):
        envelope = {
            "error": str(payload.get("error_description") or envelope["error"]),
            "code": payload.get("code") or payload.get("error"),
            "status": res.status_code,
        }
    return ToolResult(text=json.dumps(envelope, indent=2, ensure_ascii=False), is_error=True)


def _shape(
    tool: dict[str, Any],
    name: str,
    res: httpx.Response,
    part: str | None,
    offset: int,
    read_grant: bool,
) -> ToolResult:
    payload = _json_payload(res, read_grant)
    if read_grant:
        payload = read_view(payload, name)
    if res.status_code >= 500:
        return _server_error_result(tool, name, res, payload)
    if res.status_code >= 400:
        return ToolResult(text=json.dumps(payload, indent=2, ensure_ascii=False), is_error=True)
    if part is not None:
        return read_part(payload, part, offset)
    return _trim(payload, name)


def _decoded(text: str) -> Any:
    if not text.lstrip().startswith(("{", "[", '"')):
        return None
    try:
        return json.loads(text)
    except (ValueError, RecursionError):
        return None


type _Steps = tuple[_Steps, str | int] | None


def _path_of(steps: _Steps) -> str:
    keys: list[str | int] = []
    while steps is not None:
        steps, key = steps
        keys.append(key)
    return "".join(_pointer("", key) for key in reversed(keys))


def _placeholder_at(value: Any) -> str | None:
    waiting: list[tuple[_Steps, Any]] = [(None, value)]
    while waiting:
        steps, current = waiting.pop()
        if isinstance(current, str):
            if _PLACEHOLDER_RE.search(current):
                return _path_of(steps)
            if (inner := _decoded(current)) is not None:
                waiting.append((steps, inner))
        elif isinstance(current, dict):
            waiting += [((steps, key), child) for key, child in reversed(current.items())]
        elif isinstance(current, list):
            last = len(current) - 1
            waiting += [((steps, last - i), child) for i, child in enumerate(reversed(current))]
    return None


def _refused_placeholder(name: str, where: str) -> ToolResult:
    error = (
        f"{name} was not sent: {where} holds a placeholder from a shortened reply, not the "
        "real text. Read the full value with readPart, put it in place of the placeholder, "
        "then send again. If the saved text itself ends with ...[truncated N chars], an "
        "earlier edit cut it: rewrite that part in full."
    )
    return ToolResult(text=json.dumps({"error": error}), is_error=True)


def _status_outcome(status: int) -> Outcome:
    if status >= 500:
        return "server_error"
    if status >= 400:
        return "client_error"
    return "ok"


def _log_result(
    name: str, action: str | None, attempt: _Attempt, duration_ms: int, token: ResolvedToken
) -> None:
    log.info(
        "tool_result",
        tool=name,
        action=action,
        outcome=attempt.outcome,
        status=attempt.status,
        trimmed=attempt.trimmed,
        full_chars=attempt.full_chars,
        duration_ms=duration_ms,
        client_id=token.client_id,
        client_name=token.client_name,
        odoo_user_id=token.odoo_user_id,
    )


def _arg_names(tool: dict[str, Any], arguments: dict[str, Any]) -> dict[str, Any]:
    known = tool["input_schema"].get("properties", {})
    names = sorted(k for k in arguments if isinstance(k, str) and k in known)
    return {"arg_names": names[:50], "unknown_arg_count": len(arguments) - len(names)}


def _refuse_before_sending(
    name: str, call: _UpstreamCall, token: ResolvedToken, part: str | None
) -> ToolResult | None:
    if part is not None and call.method != "GET":
        raise DispatchError(
            -32602, f"readPart runs only tools that fetch with GET, and {name} sends {call.method}."
        )
    if call.method != "GET" and (where := _placeholder_at({**call.query, **call.body})) is not None:
        _log_result(name, call.action, _Attempt(outcome="placeholder_refused"), 0, token)
        return _refused_placeholder(name, where or "an argument")
    if call.method in ("PUT", "PATCH") and not call.body:
        _log_result(name, call.action, _Attempt(outcome="no_fields"), 0, token)
        error = {"error": f"{name} needs at least one field to change besides the ids."}
        return ToolResult(text=json.dumps(error), is_error=True)
    return None


def _log_note_failure(name: str, exc: Exception) -> None:
    log.warning("input_note_failed", tool=name, error=type(exc).__name__)


def _renamed_inputs(
    tool: dict[str, Any], arguments: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, str]]:
    try:
        return rename_inputs(tool, arguments)
    except Exception as exc:
        _log_note_failure(tool["name"], exc)
        return arguments, {}


def _sent_inputs(call: _UpstreamCall, arguments: dict[str, Any]) -> Sent:
    route_params = re.findall(r"{(\w+)}", call.template)
    body = call.request_kwargs.get("json")
    if call.body_list_arg:
        body = {call.body_list_arg: body} if body else {}
    return Sent(
        in_url=frozenset({*route_params, *call.query}),
        headers=frozenset(h.lower() for h in call.headers if h in call.header_params),
        body=frozenset(body or ()),
        writes=call.method != "GET",
    )


def _with_input_note(
    result: ToolResult,
    tool: dict[str, Any],
    arguments: dict[str, Any],
    renamed: dict[str, str],
    call: _UpstreamCall,
    delivery: Delivery,
) -> ToolResult:
    try:
        sent = _sent_inputs(call, arguments)
        note = input_note(tool, arguments, renamed, sent, delivery)
        if note is None:
            return result
        body = _decoded(result.text)
        if not isinstance(body, dict):
            return replace(result, note=note)
        text = json.dumps({NOTE_KEY: note, **body}, indent=2, ensure_ascii=False)
        return replace(result, text=text)
    except Exception as exc:
        _log_note_failure(tool["name"], exc)
        return result


async def dispatch_tool(
    *,
    name: str,
    arguments: dict[str, Any],
    token: ResolvedToken,
    part: str | None = None,
    offset: int = 0,
) -> ToolResult:
    tool = _TOOLS_BY_NAME.get(name)
    if tool is None:
        raise _unknown_tool(name)
    if not token.odoo_api_key_value:
        raise DispatchError(-32000, "missing upstream credential")

    used, renamed = _renamed_inputs(tool, arguments)
    call = _build_call(tool, used, token)
    if (refused := _refuse_before_sending(name, call, token, part)) is not None:
        return _with_input_note(refused, tool, arguments, renamed, call, "unsent")

    log.info(
        "tool_call",
        tool=name,
        action=call.action,
        method=call.method,
        path=call.path,
        **_arg_names(tool, arguments),
        read_part=part is not None,
        client_id=token.client_id,
        client_name=token.client_name,
        odoo_user_id=token.odoo_user_id,
    )
    read_grant = is_read_grant(token.scope, token.client_id)
    started = time.monotonic()
    attempt = _Attempt()
    try:
        res = await _send(call, name, attempt)
        attempt.outcome, attempt.status = "bad_response", res.status_code
        result = _shape(tool, name, res, part, offset, read_grant)
        attempt.outcome = _status_outcome(res.status_code)
        attempt.trimmed, attempt.full_chars = result.trimmed, result.full_chars
        delivery: Delivery = "failed" if result.is_error else "succeeded"
        return _with_input_note(result, tool, arguments, renamed, call, delivery)
    finally:
        span = trace.get_current_span()
        span.set_attributes(
            {
                "mcp.tool": name,
                "mcp.outcome": attempt.outcome,
                "omni.client_name": token.client_name or "",
            }
        )
        if attempt.outcome in _FAILED_OUTCOMES:
            span.set_status(StatusCode.ERROR)
        _log_result(
            name, call.action, attempt, round((time.monotonic() - started) * 1000), token
        )


def log_event_upstream_error(tool: str, status: int) -> None:
    log.warning("event_upstream_error", tool=tool, status=status)


def _says_no_record(payload: Any) -> bool:
    return isinstance(payload, dict) and payload.get("status") == "No Record Found"


async def fetch_payload(name: str, arguments: dict[str, Any], token: ResolvedToken) -> Any:
    if not token.odoo_api_key_value:
        raise DispatchError(-32000, "missing upstream credential")
    call = _build_call(_TOOLS_BY_NAME[name], arguments, token)
    res = await _send(call, name, _Attempt())
    if res.status_code >= 400:
        log_event_upstream_error(name, res.status_code)
    if res.status_code == 401:
        raise DispatchError(
            -32024, "The OmniDimension API key behind this connection was refused. Connect again."
        )
    if res.status_code == 403:
        raise DispatchError(-32024, "This account may not read what this event reports.")
    unknown_id = DispatchError(-32602, "The id in arguments was not found on this account.")
    if res.status_code == 404:
        raise unknown_id
    if res.status_code >= 400:
        raise DispatchError(-32000, f"The OmniDimension API answered {res.status_code}.")
    read_grant = is_read_grant(token.scope, token.client_id)
    payload = _json_payload(res, read_grant)
    if _says_no_record(payload):
        raise unknown_id
    return read_view(payload, name) if read_grant else payload

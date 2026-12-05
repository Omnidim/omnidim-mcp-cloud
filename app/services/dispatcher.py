from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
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
from app.services.bearer import ResolvedToken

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
_worker_client: httpx.AsyncClient | None = None


def set_client_factory(factory: Callable[[], httpx.AsyncClient]) -> None:
    global _client_factory
    _client_factory = factory


def reset_client_factory() -> None:
    global _client_factory
    _client_factory = _default_client_factory


async def start_worker_client() -> None:
    global _worker_client
    _worker_client = _default_client_factory()


async def close_worker_client() -> None:
    global _worker_client
    client = _worker_client
    _worker_client = None
    if client is not None:
        await client.aclose()


class DispatchError(Exception):
    def __init__(self, code: int, message: str, data: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data


@dataclass(frozen=True)
class ToolResult:
    text: str
    is_error: bool = False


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
            for k, v in value.items()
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


def _without_turn_detail(data: Any) -> tuple[Any, bool]:
    found = _find_list(data)
    rows = found[0] if found else [data]
    if not any(isinstance(r, dict) and "interactions" in r for r in rows):
        return data, False
    slim = [
        {k: v for k, v in r.items() if k != "interactions"} if isinstance(r, dict) else r
        for r in rows
    ]
    if found is None:
        return slim[0], True
    key = found[1]
    return ({**data, key: slim} if key is not None else slim), True


def _shorten(value: Any, limit: int, items: int) -> Any:
    if isinstance(value, str) and len(value) > limit:
        return value[:limit] + f"...[truncated {len(value) - limit} chars]"
    if isinstance(value, dict):
        return {k: _shorten(v, limit, items) for k, v in value.items()}
    if isinstance(value, list):
        kept = [_shorten(v, limit, items) for v in value[:items]]
        if len(value) > items:
            kept.append(f"...[truncated {len(value) - items} more items]")
        return kept
    return value


def _with_note(data: Any, note: str) -> str:
    if isinstance(data, dict):
        return json.dumps({**data, "_note": note}, indent=2, ensure_ascii=False)
    return json.dumps({"items": data, "_note": note}, indent=2, ensure_ascii=False)


def _trim(data: Any) -> ToolResult:
    redacted = _redact(data)
    full = json.dumps(redacted, indent=2, ensure_ascii=False)
    if len(full) <= MAX_LIST_CHARS:
        return ToolResult(text=full)

    slim, dropped = _without_turn_detail(redacted)
    drop_note = " Left out per-turn detail (interactions)." if dropped else ""
    if dropped:
        slim_text = json.dumps(slim, indent=2, ensure_ascii=False)
        if len(slim_text) <= MAX_LIST_CHARS:
            note = (
                "Left out per-turn detail (interactions) to fit. call_conversation "
                "has the transcript."
            )
            return ToolResult(text=_with_note(slim, note))
        redacted, full = slim, slim_text

    found = _find_list(redacted)
    if found is not None:
        arr, key = found
        page_links = ("next_cursor", "has_more")
        kept = len(arr)
        while kept > 1:
            trimmed = arr[:kept]
            body: Any = trimmed
            if key is not None and isinstance(redacted, dict):
                rest = {k: v for k, v in redacted.items() if k not in page_links}
                body = {**rest, key: trimmed}
            note = (
                f"Showing {kept} of {len(arr)} items.{drop_note} The rest were cut to fit, "
                f"and the next page would skip them: ask again with pagesize {kept} to read "
                "every row, filter, or fetch a specific item by ID for full detail."
            )
            candidate = _with_note(body, note)
            if len(candidate) <= MAX_LIST_CHARS:
                return ToolResult(text=candidate)
            kept = max(1, int(kept * 0.6))
        if key is not None and isinstance(redacted, dict):
            rest = {k: v for k, v in redacted.items() if k not in page_links}
            redacted = {**rest, key: arr[:1]}
        else:
            redacted = arr[:1]

    limit, items = 4000, 200
    while limit >= 50:
        candidate = _with_note(
            _shorten(redacted, limit, items),
            f"Long text fields were truncated. Full size: {len(full)} chars.{drop_note}",
        )
        if len(candidate) <= MAX_LIST_CHARS:
            return ToolResult(text=candidate)
        limit, items = limit // 2, max(1, items // 2)
    return ToolResult(
        text=_with_note({}, f"Result too large to return ({len(full)} chars). Fetch by ID.")
    )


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


def _coerce_args(args: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    props = schema.get("properties", {})
    out = dict(args)
    for k, v in args.items():
        declared = props.get(k, {}).get("type")
        if declared not in ("object", "array") or not isinstance(v, str):
            continue
        try:
            parsed = json.loads(v)
        except ValueError:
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
    "ok", "client_error", "server_error", "bad_response", "timeout", "network_error", "no_fields"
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


def _build_call(
    tool: dict[str, Any], arguments: dict[str, Any], token: ResolvedToken
) -> _UpstreamCall:
    action: str | None = None
    route = tool
    if "actions" in tool:
        action, route, arguments = _pick_action(tool, arguments)
    if "user_id" not in tool["input_schema"].get("properties", {}):
        arguments = {k: v for k, v in arguments.items() if k != "user_id"}
    arguments = _coerce_args(arguments, tool["input_schema"])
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
    )


async def _send(call: _UpstreamCall, name: str, attempt: _Attempt) -> httpx.Response:
    try:
        if _client_factory is _default_client_factory and _worker_client is not None:
            return await _worker_client.request(
                call.method, call.url, headers=call.headers, **call.request_kwargs
            )
        async with _client_factory() as client:
            return await client.request(
                call.method, call.url, headers=call.headers, **call.request_kwargs
            )
    except httpx.TimeoutException as exc:
        attempt.outcome = "timeout"
        raise DispatchError(-32000, "upstream timeout", {"tool": name}) from exc
    except httpx.HTTPError as exc:
        raise DispatchError(-32000, "upstream network error", {"tool": name}) from exc


def _json_payload(res: httpx.Response) -> Any:
    if "application/json" not in res.headers.get("content-type", ""):
        snippet = res.text[:200].strip().replace("\n", " ")
        raise DispatchError(
            -32000, f"upstream returned non-JSON ({res.status_code})", {"snippet": snippet}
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


def _shape(tool: dict[str, Any], name: str, res: httpx.Response) -> ToolResult:
    payload = _json_payload(res)
    if res.status_code >= 500:
        return _server_error_result(tool, name, res, payload)
    if res.status_code >= 400:
        return ToolResult(text=json.dumps(payload, indent=2, ensure_ascii=False), is_error=True)
    return _trim(payload)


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
        duration_ms=duration_ms,
        client_id=token.client_id,
        client_name=token.client_name,
        odoo_user_id=token.odoo_user_id,
    )


def _arg_names(tool: dict[str, Any], arguments: dict[str, Any]) -> dict[str, Any]:
    known = tool["input_schema"].get("properties", {})
    names = sorted(k for k in arguments if isinstance(k, str) and k in known)
    return {"arg_names": names[:50], "unknown_arg_count": len(arguments) - len(names)}


async def dispatch_tool(
    *,
    name: str,
    arguments: dict[str, Any],
    token: ResolvedToken,
) -> ToolResult:
    tool = _TOOLS_BY_NAME.get(name)
    if tool is None:
        raise _unknown_tool(name)
    if not token.odoo_api_key_value:
        raise DispatchError(-32000, "missing upstream credential")

    call = _build_call(tool, arguments, token)
    if call.method in ("PUT", "PATCH") and not call.body:
        _log_result(name, call.action, _Attempt(outcome="no_fields"), 0, token)
        error = {"error": f"{name} needs at least one field to change besides the ids."}
        return ToolResult(text=json.dumps(error), is_error=True)

    log.info(
        "tool_call",
        tool=name,
        action=call.action,
        method=call.method,
        path=call.path,
        **_arg_names(tool, arguments),
        client_id=token.client_id,
        client_name=token.client_name,
        odoo_user_id=token.odoo_user_id,
    )
    started = time.monotonic()
    attempt = _Attempt()
    try:
        res = await _send(call, name, attempt)
        attempt.outcome, attempt.status = "bad_response", res.status_code
        result = _shape(tool, name, res)
        attempt.outcome = _status_outcome(res.status_code)
        return result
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

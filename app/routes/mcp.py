from __future__ import annotations

import base64
import json
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated, Any, Final

import structlog
from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import __version__
from app._generated.tools import TOOLS
from app.compact_tools import (
    COMPACT_NOTE,
    FIND_TOOL,
    Picked,
    Refusal,
    checked_inputs,
    compact_listing,
    find_tools,
    inner_call,
    known_name,
    name_to_log,
    refuse_unsendable,
    refuse_wrong_runner,
)
from app.config import get_settings
from app.demo import DEMO_OFFER_RULE
from app.dependencies import get_session_factory
from app.procedures import (
    EXTRA_TOOLS,
    build_prompt,
    prompts_for_listing,
    read_resource,
    resources_for_listing,
)
from app.read_grant import READ_GRANT_TOOLS, is_read_grant
from app.read_part_tool import parse_read_part
from app.routes.icons import server_icons
from app.scopes import DEFAULT_SCOPE, can_write
from app.services.bearer import BearerError, ResolvedToken, resolve_bearer
from app.services.connect import connect_integration, connect_phone_number
from app.services.dispatcher import (
    DispatchError,
    ToolResult,
    dispatch_tool,
    nested_too_deep,
    unfold,
)
from app.services.docs import DOCS_TOOL_NAMES, call_docs_tool
from app.services.events import EVENTS, EVENTS_EXTENSION, events_for_listing, parse_poll
from app.services.guides import read_guide
from app.skills import SKILLS_EXTENSION, read_skill_file, skill_entries, skill_entry
from app.tool_hints import tool_description, tool_meta

router = APIRouter(tags=["mcp"])
log = structlog.get_logger()

PROTOCOL_VERSION = "2025-11-25"
INSTRUCTIONS = (
    "OmniDimension lets you make and take phone calls for the user. You can call a "
    "person or a business and report back, build voice agents that answer or place "
    "calls, call a list of contacts, send WhatsApp messages, and automate what happens "
    "after a call. When the user asks what you can do, answer with these outcomes, "
    "not tool names. "
    "Before the first call or anything else that spends money in a conversation, run "
    "getAccountBalance once. Tell the user their balance and about how many minutes "
    "of calls it buys. Phone calls also pay for the phone line, which depends on the "
    "country, so the real minutes are a little fewer. If it returns 403, the user has "
    "no billing access: say so and go on. New accounts start with a small free "
    "balance, enough for a few short test calls. To add more, send the user to "
    "https://omnidim.io/billing. "
    "Every call runs through a voice agent. If the user has none, build a simple one "
    "with the provision_agent playbook, then call. Offer to call the user's own phone "
    "first so they can hear it. "
    "The user needs no number and no KYC to start calling India or the US: an account "
    "with no numbers calls from OmniDimension's shared numbers. KYC applies only when "
    "the user buys or imports their own number in a country that requires it, such as "
    "India (+91): follow the numbers_kyc playbook then. "
    "Tools cover agents, calls, bulk calls, "
    "phone numbers, knowledge base, and providers. Pagination uses `pageno` "
    "(>=1) and `pagesize` (1-150) on list endpoints. All requests run as the "
    "user who authorized the OAuth grant. "
    "Dispatching calls: before dispatchCall, run listPhoneNumbers. If the "
    "account has numbers, pass the chosen one as from_number_id. If it has "
    "none, omit from_number_id and the platform's default number is used. "
    "Never guess a from_number_id. "
    "Before you design, build or change an agent, launch a call campaign, build a workflow, "
    "review calls or roll an agent back, call `readGuide` with the matching playbook "
    "(design_agent, provision_agent, update_agent, build_outbound_campaign, build_workflow, "
    "audit_calls, restore_agent_version) and follow its steps. If you are unsure which tool "
    "fits, read `omnidim://guide/routing` with `readGuide`. "
    + DEMO_OFFER_RULE
)
READ_ONLY_NOTE = (
    "This connection is read only. You can look up agents, calls and settings. You cannot "
    "make calls, send messages, buy, or change anything. To do those, the user connects "
    "OmniDimension again and allows full access. Links, recordings, and what tools sent and "
    "received are left out. Conversations appear as they happened, so a secret said in a call "
    "can appear. "
)


def server_info() -> dict[str, object]:
    return {"name": "OmniDimension", "version": __version__, "icons": server_icons()}


def _result(req_id: object, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _error(req_id: object, code: int, message: str, data: Any = None) -> dict[str, Any]:
    err: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": err}


_API_TOOL_NAMES: Final = frozenset(t["name"] for t in TOOLS)
_READ_ONLY_TOOLS = frozenset(
    t["name"] for t in (*TOOLS, *EXTRA_TOOLS) if t["annotations"].get("readOnlyHint")
)


_OPERATOR_ONLY_TOOLS = frozenset(t["name"] for t in TOOLS if t.get("operator_only"))


def _is_operator(token: ResolvedToken) -> bool:
    return token.client_id == get_settings().operator_client_id


def _tools_for_listing(
    read_only: bool, operator: bool = False, allowed: frozenset[str] | None = None
) -> list[dict[str, Any]]:
    tools = []
    for t in (*TOOLS, *EXTRA_TOOLS):
        if read_only and t["name"] not in _READ_ONLY_TOOLS:
            continue
        if allowed is not None and t["name"] not in allowed:
            continue
        if not operator and t["name"] in _OPERATOR_ONLY_TOOLS:
            continue
        tool: dict[str, Any] = {
            "name": t["name"],
            "description": tool_description(t["name"], t["description"]),
            "inputSchema": t["input_schema"],
            "annotations": t["annotations"],
        }
        meta = tool_meta(t["name"])
        if meta:
            tool["_meta"] = meta
        tools.append(tool)
    return tools


def _bearer_challenge(exc: BearerError) -> JSONResponse:
    metadata_url = f"{get_settings().issuer}/.well-known/oauth-protected-resource"
    return JSONResponse(
        status_code=401,
        content={"error": "invalid_token", "error_description": exc.description},
        headers={
            "WWW-Authenticate": f'{exc.www_authenticate}, resource_metadata="{metadata_url}"'
        },
    )


@router.post("/mcp")
async def mcp_endpoint(
    request: Request,
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> Response:
    return await _serve(request, factory, authorization, read_only=False)


@router.post("/mcp/readonly")
async def mcp_readonly_endpoint(
    request: Request,
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> Response:
    return await _serve(request, factory, authorization, read_only=True)


@router.post("/mcp/compact")
async def mcp_compact_endpoint(
    request: Request,
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> Response:
    return await _serve(request, factory, authorization, read_only=False, compact=True)


async def _serve(
    request: Request,
    factory: async_sessionmaker[AsyncSession],
    authorization: str | None,
    *,
    read_only: bool,
    compact: bool = False,
) -> Response:
    if authorization is None and get_settings().public_tool_list and not compact:
        public = await _answer_public(request, read_only=read_only)
        if public is not None:
            return public
    try:
        async with factory() as session:
            token: ResolvedToken = await resolve_bearer(session, authorization)
    except BearerError as exc:
        log.info("mcp_auth_failed", reason=exc.description)
        return _bearer_challenge(exc)

    response = await _answer(request, token, read_only=read_only, compact=compact)
    await _log_error(request, response, token, read_only=read_only, compact=compact)
    return response


async def _log_error(
    request: Request, response: Response, token: ResolvedToken, *, read_only: bool, compact: bool
) -> None:
    if not response.body:
        return
    payload = json.loads(bytes(response.body))
    error = payload.get("error") if isinstance(payload, dict) else None
    if not isinstance(error, dict):
        return
    try:
        raw = await _body_of(request)
    except (ValueError, RecursionError):
        raw = None
    body: dict[str, Any] = raw if isinstance(raw, dict) else {}
    method = body.get("method")
    raw_params = body.get("params")
    params: dict[str, Any] = raw_params if isinstance(raw_params, dict) else {}
    name = params.get("name")
    log.warning(
        "mcp_error",
        method=str(method)[:100] if method is not None else None,
        tool=(
            (name_to_log(name, params.get("arguments")) if compact else str(name)[:100])
            if method == "tools/call"
            else None
        ),
        code=error.get("code"),
        message=None if compact else str(error.get("message"))[:200],
        read_only=read_only,
        client_id=token.client_id,
        client_name=token.client_name,
        odoo_user_id=token.odoo_user_id,
    )


MODERN_VERSION = "2026-07-28"
SUPPORTED_VERSIONS = [MODERN_VERSION, PROTOCOL_VERSION]
CACHE_HINTS: dict[str, Any] = {"ttlMs": 3_600_000, "cacheScope": "public"}
_VERSION_KEY = "io.modelcontextprotocol/protocolVersion"
_CLIENT_INFO_KEY = "io.modelcontextprotocol/clientInfo"
_CLIENT_APP_MAX_CHARS, _CLIENT_VERSION_MAX_CHARS = 100, 40
_CACHEABLE = frozenset(
    {
        "server/discover",
        "tools/list",
        "prompts/list",
        "resources/list",
        "resources/read",
        "resources/templates/list",
        "skills/list",
        "skills/get",
    }
)
_MODERN_ONLY = frozenset(
    {"server/discover", "skills/list", "skills/get", "events/list", "events/poll"}
)
_LEGACY_ONLY = frozenset({"initialize", "ping"})
_NAME_FIELD = {
    "tools/call": "name",
    "prompts/get": "name",
    "resources/read": "uri",
    "events/poll": "name",
}
_BASE64_START, _BASE64_END = "=?base64?", "?="
_CAPABILITIES: dict[str, Any] = {
    "tools": {"listChanged": False},
    "prompts": {"listChanged": False},
    "resources": {"listChanged": False},
}


class RpcError(Exception):
    def __init__(self, code: int, message: str, data: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data


class MethodNotFound(RpcError):
    def __init__(self, method: str) -> None:
        super().__init__(-32601, f"method not supported: {method}")


def _requested_version(params: dict[str, Any]) -> str | None:
    meta = params.get("_meta")
    if not isinstance(meta, dict) or meta.get(_VERSION_KEY) is None:
        return None
    return str(meta[_VERSION_KEY])


def _client_app(method: object, params: dict[str, Any]) -> tuple[str | None, str | None]:
    meta = params.get("_meta")
    info = meta.get(_CLIENT_INFO_KEY) if isinstance(meta, dict) else None
    if info is None and method == "initialize":
        info = params.get("clientInfo")
    if not isinstance(info, dict):
        return None, None
    name, version = info.get("name"), info.get("version")
    return (
        name[:_CLIENT_APP_MAX_CHARS] if isinstance(name, str) else None,
        version[:_CLIENT_VERSION_MAX_CHARS] if isinstance(version, str) else None,
    )


def _decoded(value: str | None) -> str | None:
    if value is None or not (value.startswith(_BASE64_START) and value.endswith(_BASE64_END)):
        return value
    try:
        encoded = value[len(_BASE64_START) : -len(_BASE64_END)]
        return base64.b64decode(encoded, validate=True).decode()
    except ValueError:
        return None


def _header_mismatch(
    request: Request, method: str, params: dict[str, Any], version: str
) -> str | None:
    headers = request.headers
    if headers.get("mcp-protocol-version") != version:
        return "the MCP-Protocol-Version header does not match the body"
    if headers.get("mcp-method") != method:
        return "the Mcp-Method header does not match the body"
    field = _NAME_FIELD.get(method)
    if field is not None and _decoded(headers.get("mcp-name")) != params.get(field):
        return "the Mcp-Name header does not match the body"
    return None


@dataclass(frozen=True)
class Call:
    params: dict[str, Any]
    token: ResolvedToken
    read_only: bool
    modern: bool
    compact: bool = False

    @property
    def operator(self) -> bool:
        return _is_operator(self.token)

    @property
    def scope_read_only(self) -> bool:
        return not can_write(self.token.scope)

    @property
    def read_grant(self) -> bool:
        return is_read_grant(self.token.scope, self.token.client_id)

    @property
    def allowed_tools(self) -> frozenset[str] | None:
        return READ_GRANT_TOOLS if self.read_grant else None

    @property
    def sees_read_only(self) -> bool:
        return self.read_only or self.read_grant

    @property
    def instructions(self) -> str:
        searches = self.compact and not self.scope_read_only
        notes = (COMPACT_NOTE if searches else "") + (READ_ONLY_NOTE if self.read_grant else "")
        return notes + INSTRUCTIONS


Handler = Callable[[Call], Awaitable[dict[str, Any]]]


def _hello(instructions: str) -> dict[str, Any]:
    return {
        "protocolVersion": PROTOCOL_VERSION,
        "serverInfo": server_info(),
        "capabilities": _CAPABILITIES,
        "instructions": instructions,
    }


async def _initialize(call: Call) -> dict[str, Any]:
    return _hello(call.instructions)


async def _discover(call: Call) -> dict[str, Any]:
    return {
        "supportedVersions": SUPPORTED_VERSIONS,
        "capabilities": {
            **_CAPABILITIES,
            "extensions": {SKILLS_EXTENSION: {}, EVENTS_EXTENSION: {}},
        },
        "instructions": call.instructions,
    }


async def _ping(call: Call) -> dict[str, Any]:
    return {}


def _visible_tools(call: Call) -> list[dict[str, Any]]:
    read_only = call.read_only or call.scope_read_only
    return _tools_for_listing(read_only, call.operator, call.allowed_tools)


async def _list_tools(call: Call) -> dict[str, Any]:
    visible = _visible_tools(call)
    return {"tools": compact_listing(visible) if call.compact else visible}


def _refuse_tool(tool_name: str, call: Call) -> None:
    if not call.operator and tool_name in _OPERATOR_ONLY_TOOLS:
        raise RpcError(-32602, f"unknown tool: {tool_name}")
    if call.scope_read_only and tool_name not in (call.allowed_tools or _READ_ONLY_TOOLS):
        denied = (known_name(tool_name) or "unknown") if call.compact else tool_name
        log.info("tool_call_denied", tool=denied, client_id=call.token.client_id)
        raise RpcError(
            -32003, "insufficient_scope", {"tool": tool_name, "required_scope": DEFAULT_SCOPE}
        )
    if call.read_only and tool_name not in _READ_ONLY_TOOLS:
        raise RpcError(
            -32602, f"{tool_name} changes data, so the read-only endpoint does not run it"
        )


async def _run_tool(tool_name: str, arguments: dict[str, Any], token: ResolvedToken) -> ToolResult:
    if tool_name == "readGuide":
        return read_guide(arguments, token)
    if tool_name == "connectPhoneNumber":
        return connect_phone_number(arguments, token)
    if tool_name == "connectIntegration":
        return connect_integration(arguments, token)
    if tool_name in DOCS_TOOL_NAMES:
        return await call_docs_tool(tool_name, arguments, token)
    return await dispatch_tool(name=tool_name, arguments=arguments, token=token)


def _tool_reply(result: ToolResult) -> dict[str, Any]:
    texts = [result.text, result.note]
    content = [{"type": "text", "text": text} for text in texts if text is not None]
    return {"content": content, "isError": result.is_error}


async def _call_tool(call: Call) -> dict[str, Any]:
    tool_name = call.params.get("name")
    arguments = call.params.get("arguments") or {}
    if not isinstance(tool_name, str) or not isinstance(arguments, dict):
        raise RpcError(-32602, "tools/call requires name (str) + arguments (object)")
    if call.compact:
        return await _call_compact(call, tool_name, arguments)
    tool_name, arguments = unfold(tool_name, arguments)
    _refuse_tool(tool_name, call)
    return await _run_allowed(call, tool_name, arguments)


async def _run_allowed(call: Call, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if tool_name == "readPart":
        return await _read_part(call, arguments)
    try:
        result = await _run_tool(tool_name, arguments, call.token)
    except DispatchError as exc:
        raise RpcError(exc.code, exc.message, exc.data) from exc
    return _tool_reply(result)


def _json_reply(reply: dict[str, Any], *, is_error: bool = False) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": json.dumps(reply)}], "isError": is_error}


def _find_tool(call: Call, arguments: dict[str, Any]) -> dict[str, Any]:
    query = arguments.get("query")
    if not isinstance(query, str) or not query.strip():
        return _json_reply({"error": "query must say what you want to do."}, is_error=True)
    found = find_tools(query, _visible_tools(call))
    log.info(
        "tool_search",
        found=[t["tool"] for t in found["tools"]],
        client_id=call.token.client_id,
        client_name=call.token.client_name,
        odoo_user_id=call.token.odoo_user_id,
    )
    return _json_reply(found)


def _refused(call: Call, via: str, tool: str, refusal: Refusal) -> dict[str, Any]:
    log.info(
        "tool_refused",
        tool=known_name(tool),
        via=known_name(via),
        missing=refusal.missing,
        not_an_input_count=len(refusal.not_an_input),
        wrong_value_count=len(refusal.wrong_value),
        client_id=call.token.client_id,
        client_name=call.token.client_name,
        odoo_user_id=call.token.odoo_user_id,
    )
    return _json_reply(refusal.reply, is_error=True)


async def _call_compact(call: Call, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == FIND_TOOL:
        return _find_tool(call, arguments)
    inner = inner_call(name, arguments)
    if isinstance(inner, Refusal):
        return _refused(call, name, str(arguments.get("tool")), inner)
    picked = Picked(*unfold(inner.tool, inner.arguments))
    _refuse_tool(picked.tool, call)
    if refusal := refuse_wrong_runner(name, picked.tool):
        return _refused(call, name, picked.tool, refusal)
    checked = checked_inputs(picked)
    if isinstance(checked, Refusal):
        return _refused(call, name, picked.tool, checked)
    return await _run_allowed(call, checked.tool, checked.arguments)


async def _read_part(call: Call, arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        request = parse_read_part(arguments)
    except ValueError as exc:
        raise RpcError(-32602, str(exc)) from exc
    inner, inner_args = unfold(request.tool, request.arguments)
    _refuse_tool(inner, call)
    if inner not in _API_TOOL_NAMES:
        raise RpcError(-32602, f"readPart reads API tools only, and {inner} is not one.")
    try:
        result = await dispatch_tool(
            name=inner,
            arguments=inner_args,
            token=call.token,
            part=request.part,
            offset=request.offset,
        )
    except DispatchError as exc:
        raise RpcError(exc.code, exc.message, exc.data) from exc
    return _tool_reply(result)


async def _list_prompts(call: Call) -> dict[str, Any]:
    return {"prompts": prompts_for_listing()}


async def _get_prompt(call: Call) -> dict[str, Any]:
    prompt_name = call.params.get("name")
    arguments = call.params.get("arguments") or {}
    if not isinstance(prompt_name, str) or not isinstance(arguments, dict):
        raise RpcError(-32602, "prompts/get requires name (str) + arguments (object)")
    prompt = build_prompt(prompt_name, arguments)
    if prompt is None:
        raise RpcError(-32602, f"unknown prompt: {prompt_name}")
    return prompt


async def _list_resources(call: Call) -> dict[str, Any]:
    return {"resources": resources_for_listing()}


async def _list_resource_templates(call: Call) -> dict[str, Any]:
    return {"resourceTemplates": []}


def _resource_uri(params: dict[str, Any]) -> str:
    uri = params.get("uri")
    if not isinstance(uri, str):
        raise RpcError(-32602, "resources/read requires uri (str)")
    return uri


def _unknown_resource(uri: str) -> RpcError:
    return RpcError(-32602, f"unknown resource: {uri}")


async def _read_resource(call: Call) -> dict[str, Any]:
    uri = _resource_uri(call.params)
    skill_file = read_skill_file(uri, read_only=call.sees_read_only) if call.modern else None
    resource = read_resource(uri) or skill_file
    if resource is None:
        raise _unknown_resource(uri)
    return resource


async def _list_skills(call: Call) -> dict[str, Any]:
    return {"skills": skill_entries(read_only=call.sees_read_only), **CACHE_HINTS}


async def _get_skill(call: Call) -> dict[str, Any]:
    uri = call.params.get("uri")
    entry = skill_entry(uri, read_only=call.sees_read_only) if isinstance(uri, str) else None
    if entry is None:
        raise RpcError(-32602, f"No skill is served at {uri}")
    return {"skill": entry, **CACHE_HINTS}


async def _list_events(call: Call) -> dict[str, Any]:
    return {"events": events_for_listing()}


async def _poll_event(call: Call) -> dict[str, Any]:
    started = time.monotonic()
    name = call.params.get("name")
    line: dict[str, Any] = {
        "event_name": name if isinstance(name, str) and name in EVENTS else None,
        "starting": call.params.get("cursor") is None,
        "outcome": "error",
    }
    try:
        params, source = parse_poll(call.params)
        _refuse_tool(source.tool, call)
        result = await source.poll(params, call.token)
        line |= {
            "outcome": "ok",
            "delivered": len(result.events),
            "truncated": result.truncated,
            "has_more": result.has_more,
        }
        return result.as_reply()
    except DispatchError as exc:
        line["error_code"] = exc.code
        raise RpcError(exc.code, exc.message, exc.data) from exc
    except RpcError as exc:
        line["error_code"] = exc.code
        raise
    finally:
        log.info(
            "event_poll",
            **line,
            duration_ms=round((time.monotonic() - started) * 1000),
            client_id=call.token.client_id,
            client_name=call.token.client_name,
            odoo_user_id=call.token.odoo_user_id,
        )


_HANDLERS: dict[str, Handler] = {
    "initialize": _initialize,
    "server/discover": _discover,
    "ping": _ping,
    "tools/list": _list_tools,
    "tools/call": _call_tool,
    "prompts/list": _list_prompts,
    "prompts/get": _get_prompt,
    "resources/list": _list_resources,
    "resources/templates/list": _list_resource_templates,
    "resources/read": _read_resource,
    "skills/list": _list_skills,
    "skills/get": _get_skill,
    "events/list": _list_events,
    "events/poll": _poll_event,
}


def _public_resource(params: dict[str, Any]) -> dict[str, Any]:
    uri = _resource_uri(params)
    resource = read_resource(uri)
    if resource is None:
        raise _unknown_resource(uri)
    return resource


PublicAnswer = Callable[[dict[str, Any], bool], dict[str, Any]]
PUBLIC_ANSWERS: Final[dict[str, PublicAnswer]] = {
    "initialize": lambda params, read_only: _hello(INSTRUCTIONS),
    "ping": lambda params, read_only: {},
    "tools/list": lambda params, read_only: {"tools": _tools_for_listing(read_only)},
    "prompts/list": lambda params, read_only: {"prompts": prompts_for_listing()},
    "resources/list": lambda params, read_only: {"resources": resources_for_listing()},
    "resources/templates/list": lambda params, read_only: {"resourceTemplates": []},
    "resources/read": lambda params, read_only: _public_resource(params),
}


async def _body_of(request: Request) -> Any:
    body = await request.json()
    if nested_too_deep(body):
        raise ValueError("the request is nested too deep")
    return body


async def _answer_public(request: Request, *, read_only: bool) -> Response | None:
    if request.headers.get("mcp-protocol-version") == MODERN_VERSION:
        return None
    try:
        return _public_reply(await _body_of(request), read_only=read_only)
    except (ValueError, RecursionError):
        return None


def _public_reply(body: object, *, read_only: bool) -> Response | None:
    if not isinstance(body, dict) or not isinstance(body.get("method"), str):
        return None
    method, req_id, params = body["method"], body.get("id"), body.get("params") or {}
    ready = method == "notifications/initialized" and req_id is None
    answer = PUBLIC_ANSWERS.get(method)
    if answer is None and not ready:
        return None
    if isinstance(params, dict) and _requested_version(params) is not None:
        return None
    client_app, client_version = _client_app(method, params if isinstance(params, dict) else {})
    reply = _public_response(answer, req_id, params, read_only)
    log.info(
        "mcp_public_request",
        method=method,
        read_only=read_only,
        client_app=client_app,
        client_version=client_version,
    )
    return reply


def _public_response(
    answer: PublicAnswer | None, req_id: object, params: object, read_only: bool
) -> Response:
    if answer is None:
        return Response(status_code=202)
    if not isinstance(params, dict):
        return JSONResponse(content=_error(req_id, -32602, "params must be an object"))
    try:
        return JSONResponse(content=_result(req_id, answer(params, read_only)))
    except RpcError as exc:
        return _rpc_failure(req_id, exc, not_found_status=400)


async def _call(method: str, call: Call) -> dict[str, Any]:
    handler = _HANDLERS.get(method)
    if handler is None or method in (_LEGACY_ONLY if call.modern else _MODERN_ONLY):
        raise MethodNotFound(method)
    return await handler(call)


def _rpc_failure(req_id: object, exc: RpcError, *, not_found_status: int) -> JSONResponse:
    status = not_found_status if isinstance(exc, MethodNotFound) else 200
    return JSONResponse(status_code=status, content=_error(req_id, exc.code, exc.message, exc.data))


async def _answer_legacy(method: str, req_id: object, call: Call) -> Response:
    try:
        result = await _call(method, call)
    except RpcError as exc:
        return _rpc_failure(req_id, exc, not_found_status=400)
    return JSONResponse(content=_result(req_id, result))


async def _answer_modern(
    request: Request, method: str, req_id: object, version: str, call: Call
) -> Response:
    if version != MODERN_VERSION:
        return JSONResponse(
            status_code=400,
            content=_error(
                req_id,
                -32022,
                "Unsupported protocol version",
                {"supported": SUPPORTED_VERSIONS, "requested": version},
            ),
        )
    mismatch = _header_mismatch(request, method, call.params, version)
    if mismatch:
        return JSONResponse(
            status_code=400, content=_error(req_id, -32020, f"Header mismatch: {mismatch}")
        )
    try:
        result = await _call(method, call)
    except RpcError as exc:
        return _rpc_failure(req_id, exc, not_found_status=404)
    meta = {**result.get("_meta", {}), "io.modelcontextprotocol/serverInfo": server_info()}
    shaped = {**result, "resultType": "complete", "_meta": meta}
    if method in _CACHEABLE:
        shaped.update(CACHE_HINTS)
    if method in _CACHEABLE and call.read_grant:
        shaped["cacheScope"] = "private"
    return JSONResponse(content=_result(req_id, shaped))


async def _answer(
    request: Request, token: ResolvedToken, *, read_only: bool, compact: bool = False
) -> Response:
    try:
        body = await _body_of(request)
        if compact:
            refuse_unsendable(body)
    except (ValueError, RecursionError):
        return JSONResponse(
            status_code=400,
            content=_error(None, -32700, "parse error"),
        )
    if not isinstance(body, dict):
        return JSONResponse(
            status_code=400,
            content=_error(None, -32600, "the body must be one JSON-RPC request object"),
        )

    method = body.get("method")
    req_id = body.get("id")
    params = body.get("params") or {}

    if method is None:
        return JSONResponse(
            status_code=400,
            content=_error(req_id, -32600, "missing method"),
        )
    is_notification = (
        isinstance(method, str) and method.startswith("notifications/") and req_id is None
    )
    if not isinstance(params, dict):
        if is_notification:
            return Response(status_code=202)
        return JSONResponse(content=_error(req_id, -32602, "params must be an object"))

    version = _requested_version(params)
    uri = params.get("uri") if method in ("resources/read", "skills/get") else None
    client_app, client_version = _client_app(method, params)
    log.info(
        "mcp_request",
        method=method,
        protocol_version=version,
        uri=str(uri)[:200] if uri is not None else None,
        read_only=read_only,
        **({"compact": True} if compact else {}),
        client_id=token.client_id,
        client_name=token.client_name,
        client_app=client_app,
        client_version=client_version,
        odoo_user_id=token.odoo_user_id,
    )

    if is_notification:
        return Response(status_code=202)

    call = Call(params, token, read_only, modern=version is not None, compact=compact)
    if version is None:
        return await _answer_legacy(str(method), req_id, call)
    return await _answer_modern(request, str(method), req_id, version, call)

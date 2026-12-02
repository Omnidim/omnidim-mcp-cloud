from __future__ import annotations

import base64
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from enum import Enum
from typing import Annotated, Any

import structlog
from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import __version__
from app._generated.tools import TOOLS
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
from app.scopes import DEFAULT_SCOPE, can_write
from app.services.bearer import BearerError, ResolvedToken, resolve_bearer
from app.services.dispatcher import DispatchError, ToolResult, dispatch_tool, unfold
from app.services.docs import DOCS_TOOL_NAMES, call_docs_tool
from app.services.guides import read_guide
from app.skills import SKILLS_EXTENSION, read_skill_file, skill_entries, skill_entry
from app.tool_hints import tool_description, tool_meta
from app.tool_search import LITE_TOOL_NAMES, LITE_TOOLS, describe, search

router = APIRouter(tags=["mcp"])
log = structlog.get_logger()

PROTOCOL_VERSION = "2025-11-25"
SERVER_INFO = {"name": "OmniDimension", "version": __version__}
INSTRUCTIONS = (
    "OmniDimension voice AI platform. Tools cover agents, calls, bulk calls, "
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


LITE_INSTRUCTIONS = (
    "This endpoint shows three tools: searchTools, describeTool and runTool. Every tool "
    "named below runs through runTool. "
)


class Surface(Enum):
    FULL = "full"
    READ_ONLY = "read_only"
    LITE = "lite"


def _result(req_id: object, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _error(req_id: object, code: int, message: str, data: Any = None) -> dict[str, Any]:
    err: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": err}


_READ_ONLY_TOOLS = frozenset(
    t["name"] for t in (*TOOLS, *EXTRA_TOOLS) if t["annotations"].get("readOnlyHint")
)


_OPERATOR_ONLY_TOOLS = frozenset(t["name"] for t in TOOLS if t.get("operator_only"))


def _is_operator(token: ResolvedToken) -> bool:
    return token.client_id == get_settings().operator_client_id


def _tools_for_listing(read_only: bool, operator: bool = False) -> list[dict[str, Any]]:
    tools = []
    for t in (*TOOLS, *EXTRA_TOOLS):
        if read_only and t["name"] not in _READ_ONLY_TOOLS:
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
    return JSONResponse(
        status_code=401,
        content={"error": "invalid_token", "error_description": exc.description},
        headers={"WWW-Authenticate": exc.www_authenticate},
    )


@router.post("/mcp")
async def mcp_endpoint(
    request: Request,
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> Response:
    return await _serve(request, factory, authorization, Surface.FULL)


@router.post("/mcp/readonly")
async def mcp_readonly_endpoint(
    request: Request,
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> Response:
    return await _serve(request, factory, authorization, Surface.READ_ONLY)


@router.post("/mcp/lite")
async def mcp_lite_endpoint(
    request: Request,
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> Response:
    return await _serve(request, factory, authorization, Surface.LITE)


async def _serve(
    request: Request,
    factory: async_sessionmaker[AsyncSession],
    authorization: str | None,
    surface: Surface,
) -> Response:
    try:
        async with factory() as session:
            token: ResolvedToken = await resolve_bearer(session, authorization)
    except BearerError as exc:
        log.info("mcp_auth_failed", reason=exc.description)
        return _bearer_challenge(exc)

    response = await _answer(request, token, surface)
    await _log_error(request, response, token, surface)
    return response


async def _log_error(
    request: Request, response: Response, token: ResolvedToken, surface: Surface
) -> None:
    if not response.body:
        return
    payload = json.loads(bytes(response.body))
    error = payload.get("error") if isinstance(payload, dict) else None
    if not isinstance(error, dict):
        return
    try:
        raw = await request.json()
    except ValueError:
        raw = None
    body: dict[str, Any] = raw if isinstance(raw, dict) else {}
    method = body.get("method")
    raw_params = body.get("params")
    params: dict[str, Any] = raw_params if isinstance(raw_params, dict) else {}
    log.warning(
        "mcp_error",
        method=str(method)[:100] if method is not None else None,
        tool=str(params.get("name"))[:100] if method == "tools/call" else None,
        code=error.get("code"),
        message=str(error.get("message"))[:200],
        read_only=surface is Surface.READ_ONLY,
        surface=surface.value,
        client_id=token.client_id,
        client_name=token.client_name,
        odoo_user_id=token.odoo_user_id,
    )


MODERN_VERSION = "2026-07-28"
SUPPORTED_VERSIONS = [MODERN_VERSION, PROTOCOL_VERSION]
CACHE_HINTS: dict[str, Any] = {"ttlMs": 3_600_000, "cacheScope": "public"}
_VERSION_KEY = "io.modelcontextprotocol/protocolVersion"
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
_MODERN_ONLY = frozenset({"server/discover", "skills/list", "skills/get"})
_LEGACY_ONLY = frozenset({"initialize", "ping"})
_NAME_FIELD = {"tools/call": "name", "prompts/get": "name", "resources/read": "uri"}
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
    surface: Surface
    modern: bool

    @property
    def read_only(self) -> bool:
        return self.surface is Surface.READ_ONLY

    @property
    def operator(self) -> bool:
        return _is_operator(self.token)

    @property
    def scope_read_only(self) -> bool:
        return not can_write(self.token.scope)


Handler = Callable[[Call], Awaitable[dict[str, Any]]]


async def _initialize(call: Call) -> dict[str, Any]:
    return {
        "protocolVersion": PROTOCOL_VERSION,
        "serverInfo": SERVER_INFO,
        "capabilities": _CAPABILITIES,
        "instructions": _instructions(call),
    }


async def _discover(call: Call) -> dict[str, Any]:
    return {
        "supportedVersions": SUPPORTED_VERSIONS,
        "capabilities": {**_CAPABILITIES, "extensions": {SKILLS_EXTENSION: {}}},
        "instructions": _instructions(call),
    }


def _instructions(call: Call) -> str:
    return LITE_INSTRUCTIONS + INSTRUCTIONS if call.surface is Surface.LITE else INSTRUCTIONS


async def _ping(call: Call) -> dict[str, Any]:
    return {}


def _usable_tools(call: Call) -> list[dict[str, Any]]:
    return _tools_for_listing(call.read_only or call.scope_read_only, call.operator)


async def _list_tools(call: Call) -> dict[str, Any]:
    if call.surface is Surface.LITE:
        return {"tools": LITE_TOOLS}
    return {"tools": _usable_tools(call)}


def _text_result(payload: dict[str, Any]) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": json.dumps(payload)}], "isError": False}


def _log_lite(
    call: Call,
    tool: str,
    *,
    query: str | None = None,
    found: int | None = None,
    target: object = None,
) -> None:
    log.info(
        "mcp_lite_tool",
        tool=tool,
        query=query[:200] if query is not None else None,
        found=found,
        target=str(target)[:100] if target is not None else None,
        client_id=call.token.client_id,
    )


async def _call_lite_tool(tool_name: str, arguments: dict[str, Any], call: Call) -> dict[str, Any]:
    if tool_name == "searchTools":
        raw = arguments.get("query")
        query = raw if isinstance(raw, str) else ""
        result = search(_usable_tools(call), query)
        matches = result.get("tools", result.get("names", []))
        _log_lite(call, tool_name, query=query, found=len(matches))
        return _text_result(result)
    name = arguments.get("name")
    _log_lite(call, tool_name, target=name)
    if tool_name == "describeTool":
        found = describe(_usable_tools(call), name) if isinstance(name, str) else None
        if found is None:
            raise RpcError(-32602, f"unknown tool: {name}")
        return _text_result(found)
    inner = {"name": name, "arguments": arguments.get("arguments")}
    return await _call_tool(replace(call, params=inner, surface=Surface.FULL))


def _refuse_tool(tool_name: str, call: Call) -> None:
    if not call.operator and tool_name in _OPERATOR_ONLY_TOOLS:
        raise RpcError(-32602, f"unknown tool: {tool_name}")
    if call.scope_read_only and tool_name not in _READ_ONLY_TOOLS:
        log.info("tool_call_denied", tool=tool_name, client_id=call.token.client_id)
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
    if tool_name in DOCS_TOOL_NAMES:
        return await call_docs_tool(tool_name, arguments, token)
    return await dispatch_tool(name=tool_name, arguments=arguments, token=token)


async def _call_tool(call: Call) -> dict[str, Any]:
    tool_name = call.params.get("name")
    arguments = call.params.get("arguments") or {}
    if not isinstance(tool_name, str) or not isinstance(arguments, dict):
        raise RpcError(-32602, "tools/call requires name (str) + arguments (object)")
    if call.surface is Surface.LITE and tool_name in LITE_TOOL_NAMES:
        return await _call_lite_tool(tool_name, arguments, call)
    tool_name, arguments = unfold(tool_name, arguments)
    _refuse_tool(tool_name, call)
    try:
        result = await _run_tool(tool_name, arguments, call.token)
    except DispatchError as exc:
        raise RpcError(exc.code, exc.message, exc.data) from exc
    return {"content": [{"type": "text", "text": result.text}], "isError": result.is_error}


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


async def _read_resource(call: Call) -> dict[str, Any]:
    uri = call.params.get("uri")
    if not isinstance(uri, str):
        raise RpcError(-32602, "resources/read requires uri (str)")
    skill_file = read_skill_file(uri, read_only=call.read_only) if call.modern else None
    resource = read_resource(uri) or skill_file
    if resource is None:
        raise RpcError(-32602, f"unknown resource: {uri}")
    return resource


async def _list_skills(call: Call) -> dict[str, Any]:
    return {"skills": skill_entries(read_only=call.read_only), **CACHE_HINTS}


async def _get_skill(call: Call) -> dict[str, Any]:
    uri = call.params.get("uri")
    entry = skill_entry(uri, read_only=call.read_only) if isinstance(uri, str) else None
    if entry is None:
        raise RpcError(-32602, f"No skill is served at {uri}")
    return {"skill": entry, **CACHE_HINTS}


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
}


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
    meta = {**result.get("_meta", {}), "io.modelcontextprotocol/serverInfo": SERVER_INFO}
    shaped = {**result, "resultType": "complete", "_meta": meta}
    if method in _CACHEABLE:
        shaped.update(CACHE_HINTS)
    return JSONResponse(content=_result(req_id, shaped))


async def _answer(request: Request, token: ResolvedToken, surface: Surface) -> Response:
    try:
        body = await request.json()
    except ValueError:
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
    log.info(
        "mcp_request",
        method=method,
        protocol_version=version,
        uri=str(uri)[:200] if uri is not None else None,
        read_only=surface is Surface.READ_ONLY,
        surface=surface.value,
        client_id=token.client_id,
        client_name=token.client_name,
        odoo_user_id=token.odoo_user_id,
    )

    if is_notification:
        return Response(status_code=202)

    call = Call(params=params, token=token, surface=surface, modern=version is not None)
    if version is None:
        return await _answer_legacy(str(method), req_id, call)
    return await _answer_modern(request, str(method), req_id, version, call)

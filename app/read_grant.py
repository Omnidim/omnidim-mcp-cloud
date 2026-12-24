import json
import re
import string
from typing import Any, Final
from urllib.parse import urlsplit

from app.config import get_settings
from app.scopes import can_write

READ_GRANT_TOOLS: Final = frozenset(
    {
        "connectPhoneNumber",
        "diffAgentVersion",
        "fetchBulkCalls",
        "getAccountBalance",
        "getAgent",
        "getBalanceHistory",
        "getBulkCallLiveStatus",
        "getCallEvents",
        "getCallLog",
        "getChatSession",
        "getClonedVoice",
        "getDemoQuestions",
        "getMemoryCaller",
        "getPlanAndAddons",
        "getSupportCase",
        "getVoice",
        "getWhatsappCalling",
        "getWhatsappCampaign",
        "getWhatsappConversation",
        "getWhatsappMessage",
        "getWhatsappNumber",
        "getWhatsappNumberInsights",
        "getWhatsappNumberSettings",
        "getWorkflow",
        "getWorkflowExecution",
        "getWorkflowNodeType",
        "listAgentIntegrations",
        "listAgentVersions",
        "listAgents",
        "listBulkCallLines",
        "listBulkCallNumbers",
        "listCallLogs",
        "listClonedVoices",
        "listKnowledgeBaseFiles",
        "listMemoryCallers",
        "listPayments",
        "listPhoneNumbers",
        "listPostCallActions",
        "listProviders",
        "listReleasedPhoneNumbers",
        "listSupportCases",
        "listVoices",
        "listWhatsappBlockedContacts",
        "listWhatsappCampaignContacts",
        "listWhatsappCampaigns",
        "listWhatsappConversations",
        "listWhatsappMessages",
        "listWhatsappNumbers",
        "listWhatsappOptOuts",
        "listWhatsappTemplates",
        "listWorkflowExecutions",
        "listWorkflowFieldOptions",
        "listWorkflowNodeTypes",
        "listWorkflows",
        "readDoc",
        "readGuide",
        "readPart",
        "searchDocs",
        "showWorkflow",
        "validateWorkflow",
    }
)

_WITHHELD: Final = "[redacted]"
_PUBLIC_HOSTS: Final = frozenset({"docs.omnidim.io", "omnidim.io", "www.omnidim.io"})
_TOOL_RECORD_LISTS: Final = frozenset({"functioncalldata", "toolcalls"})
_TOOL_RECORD_KEPT: Final = frozenset(
    {"functionname", "name", "status", "success", "timetaken", "toolcallid"}
)
_TOOL_RECORD_KEYS: Final = frozenset(
    {
        "args",
        "arguments",
        "ctx",
        "details",
        "input",
        "output",
        "outputdata",
        "payload",
        "requestbody",
        "response",
        "responsebody",
        "responsedata",
        "result",
        "results",
        "toolinput",
        "toolresult",
    }
)
_RUN_TOOLS: Final = frozenset({"getWorkflowExecution", "listWorkflowExecutions"})
_RUN_LISTS: Final = frozenset({"executions", "runs", "steps"})
_RUN_TEXT_KEYS: Final = frozenset({"error", "errormessage", "warning"})
_SECRET_NAME_RE: Final = re.compile(
    r"accesskey|apikey|apitoken|authkey|authorization|bodyparams|bodyraw|clientkey|cookie"
    r"|credential|headers|passw|privatekey|queryparams|secret|signature|token(?!s)"
    r"|(?:access|api|auth|bearer|refresh)tokens|transformationtemplate|webhook"
)
_SECRET_WORDS: Final = frozenset({"auth", "otp", "pwd"})
_WORD_RE: Final = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+")
_PAIR_NAME_KEYS: Final = frozenset({"header", "headername", "key", "name"})
_LINK_NAME_RE: Final = re.compile(r"(endpoint|href|link|uri|url)s?$")
_TOKEN_RE: Final = re.compile(r"""[^\s"'<>]+""")
_HOST_CHARS: Final = frozenset(string.ascii_letters + string.digits + ".-_:")
_SCHEME_CHARS: Final = frozenset(string.ascii_letters + string.digits + "+.-")
_MAX_HOST_CHARS: Final = 260
_PUBLIC_PATH_RE: Final = re.compile(r"[A-Za-z0-9/_.#-]*")
_PRIVATE_PATHS: Final = ("/demo", "/web/content", "recording", "webhook")


def _folded_name(name: object) -> str:
    return re.sub(r"[-_.\s]", "", str(name)).lower()


def _names_a_secret(name: object) -> bool:
    return bool(_SECRET_NAME_RE.search(_folded_name(name))) or any(
        word.lower() in _SECRET_WORDS for word in _WORD_RE.findall(str(name))
    )


def _is_public(url: str) -> bool:
    bare = url.rstrip(".,;:!?)]}")
    try:
        parts = urlsplit(bare if "://" in bare else f"https://{bare.removeprefix('//')}")
    except ValueError:
        return False
    path = f"{parts.path}#{parts.fragment}".lower()
    return (
        parts.scheme in ("http", "https")
        and parts.netloc.lower() in _PUBLIC_HOSTS
        and not parts.query
        and _PUBLIC_PATH_RE.fullmatch(path) is not None
        and not any(private in path for private in _PRIVATE_PATHS)
    )


def _host_start(token: str, begin: int, end: int) -> int | None:
    start = end
    floor = max(begin, end - _MAX_HOST_CHARS)
    while start > floor and token[start - 1] in _HOST_CHARS:
        start -= 1
    host = token[start:end]
    head, colon, port = host.rpartition(":")
    if colon and port.isdigit():
        host = head
    start += host.rfind(":") + 1
    host = host[host.rfind(":") + 1 :]
    name, dot, suffix = host.rpartition(".")
    is_name = bool(name and dot) and len(suffix) >= 2 and suffix.isalpha()
    is_address = host.count(".") == 3 and host.replace(".", "").isdigit()
    return start if is_name or is_address or host == "localhost" else None


def _url_start(token: str) -> int | None:
    scheme = token.find("://")
    begin, end = 0, token.find("/")
    while end >= 0 and (scheme < 0 or end < scheme):
        if (start := _host_start(token, begin, end)) is not None:
            return start
        begin, end = end + 1, token.find("/", end + 1)
    if scheme < 0:
        return None
    while scheme and token[scheme - 1] in _SCHEME_CHARS:
        scheme -= 1
    return scheme


def _scrubbed_token(token: str) -> str:
    if "/" not in token:
        return token
    flat = token.replace("\\/", "/")
    start = _url_start(flat)
    if start is None or _is_public(flat[start:]):
        return token
    return flat[:start] + _WITHHELD


def _without_private_urls(text: str) -> str:
    if "/" not in text:
        return text
    return _TOKEN_RE.sub(lambda m: _scrubbed_token(m[0]), text)


def _withheld(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, float)) or not value:
        return value
    return _WITHHELD


def _withheld_secret(value: Any) -> Any:
    if isinstance(value, bool) or value in (None, "", [], {}):
        return value
    return _WITHHELD


def _is_public_link(value: Any) -> bool:
    return isinstance(value, str) and value.split() == [value] and _is_public(value)


def _text(value: str, in_run: bool) -> str:
    if not value.lstrip().startswith(("{", "[")):
        return _without_private_urls(value)
    try:
        inner = json.loads(value)
        seen = _view(inner, in_run)
        return value if seen == inner else json.dumps(seen, ensure_ascii=False)
    except json.JSONDecodeError:
        return _without_private_urls(value)
    except (ValueError, RecursionError):
        return _WITHHELD


def _field(key: str, value: Any, in_run: bool, run_tool: bool) -> Any:
    name = _folded_name(key)
    if _names_a_secret(key):
        return _withheld_secret(value)
    if name in _TOOL_RECORD_KEYS:
        return _withheld(value)
    if in_run and name in _RUN_TEXT_KEYS:
        return _withheld(value)
    if _LINK_NAME_RE.search(name) and not _is_public_link(value):
        return _withheld(value)
    if name in _TOOL_RECORD_LISTS and isinstance(value, list):
        return [
            {k: v for k, v in row.items() if _folded_name(k) in _TOOL_RECORD_KEPT}
            if isinstance(row, dict)
            else _WITHHELD
            for row in value
        ]
    return _view(value, in_run or (run_tool and name in _RUN_LISTS), run_tool)


def _view(value: Any, in_run: bool, run_tool: bool = False) -> Any:
    if isinstance(value, list):
        return [_view(v, in_run, run_tool) for v in value]
    if isinstance(value, dict):
        if any(
            isinstance(v, str) and _folded_name(k) in _PAIR_NAME_KEYS and _names_a_secret(v)
            for k, v in value.items()
        ):
            value = {
                k: _withheld_secret(v) if _folded_name(k) == "value" else v
                for k, v in value.items()
            }
        return {k: _field(k, v, in_run, run_tool) for k, v in value.items()}
    if isinstance(value, str):
        return _text(value, in_run)
    return value


def read_view(payload: Any, tool: str) -> Any:
    return _view(payload, False, tool in _RUN_TOOLS)


def is_read_grant(scope: str, client_id: str) -> bool:
    return not can_write(scope) and client_id != get_settings().operator_client_id

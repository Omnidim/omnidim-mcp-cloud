from __future__ import annotations

import difflib
import re
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Final, Literal

NOTE_KEY: Final = "_input_note"
_MAX_NAMES: Final = 20
_USUAL_NAME: Final = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,59}")
_MAX_ID: Final = 2**31 - 1
_MAX_PAGE_NUMBER: Final = 10_000
_PAGE_NUMBERS: Final = frozenset({"page", "pageno"})
_PAGED: Final = frozenset({"pageno", "pagesize"})
_LIMIT: Final = frozenset({"limit"})

_RENAMABLE: Final[Mapping[str, frozenset[str]]] = {
    "fetchBulkCalls": _PAGED,
    "getBalanceHistory": _PAGED,
    "getBulkCall": frozenset({"include_history"}),
    "getWhatsappNumberInsights": frozenset({"days"}),
    "listAgentVersions": _PAGED,
    "listAgents": _PAGED,
    "listBulkCallLines": frozenset({"pagesize", "include_total"}),
    "listCallLogs": _PAGED | {"agentid", "bulk_call_id", "transferred", "include_details"},
    "listClonedVoices": _LIMIT,
    "listIntegrations": _PAGED,
    "listMemoryCallers": frozenset({"offset"}),
    "listPayments": _PAGED,
    "listPhoneNumbers": _PAGED | {"include_whatsapp_only"},
    "listReleasedPhoneNumbers": _PAGED | {"days"},
    "listSupportCases": _PAGED,
    "listVoices": frozenset({"page", "page_size"}),
    "listWhatsappCampaignContacts": _LIMIT,
    "listWhatsappCampaigns": _LIMIT,
    "listWhatsappConversations": _LIMIT,
    "listWhatsappMessages": _LIMIT,
    "listWhatsappNumbers": _LIMIT,
    "listWhatsappOptOuts": _LIMIT,
    "listWhatsappTemplates": _LIMIT,
    "listWorkflowExecutions": _LIMIT,
    "listWorkflows": _LIMIT,
    "searchPhoneNumbers": frozenset({"page", "limit"}),
}

Delivery = Literal["unsent", "failed", "succeeded"]
Unmatched = tuple[list[str], int]


@dataclass(frozen=True)
class Sent:
    in_url: frozenset[str]
    headers: frozenset[str]
    body: frozenset[str]
    writes: bool


@dataclass(frozen=True)
class _Route:
    spec: dict[str, Any]
    label: str
    field: str | None
    listed: tuple[str, ...]

    @property
    def writes(self) -> bool:
        return bool(self.spec["method"] != "GET")

    @property
    def accepted(self) -> tuple[str, ...]:
        if self.writes:
            return self.listed
        return (*self.spec["path_params"], *self.spec["query_params"])


def _route(tool: dict[str, Any], arguments: dict[str, Any]) -> _Route | None:
    properties: dict[str, Any] = tool["input_schema"].get("properties", {})
    if "actions" not in tool:
        return _Route(tool, tool["name"], None, tuple(properties))
    field: str = tool["field"]
    action = arguments.get(field)
    spec = tool["actions"].get(action) if isinstance(action, str) else None
    if spec is None:
        return None
    listed = tuple(p for p in spec["inputs"] if p != field)
    return _Route(spec, str(action), field, listed)


def _plain(name: str) -> str:
    return name.lower().replace("_", "").replace("-", "")


def _fits(name: str, value: Any, schema: dict[str, Any]) -> bool:
    declared = schema.get("type")
    if declared == "boolean":
        return isinstance(value, bool) or value in ("true", "false")
    if declared != "integer" or isinstance(value, bool):
        return False
    if isinstance(value, str) and value.isascii() and value.isdigit() and len(value) <= 10:
        value = int(value)
    if not isinstance(value, int):
        return False
    low = schema.get("minimum", 1)
    high = schema.get("maximum", _MAX_PAGE_NUMBER if name in _PAGE_NUMBERS else _MAX_ID)
    return bool(low <= value <= high) and value in schema.get("enum", (value,))


def rename_inputs(
    tool: dict[str, Any], arguments: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, str]]:
    route = _route(tool, arguments)
    if route is None or route.writes:
        return arguments, {}
    headers = {p.lower() for p in route.spec["header_params"]}
    accepted = set(route.accepted)
    unlisted = [
        k for k in arguments if k != route.field and k not in accepted and k.lower() not in headers
    ]
    spellings = Counter(_plain(k) for k in unlisted)
    renamable = _RENAMABLE.get(tool["name"], frozenset()) | set(route.spec["path_params"])
    targets = {_plain(p): p for p in route.accepted if p in renamable and p not in arguments}
    properties = tool["input_schema"].get("properties", {})
    renamed: dict[str, str] = {}
    for key in unlisted:
        target = targets.get(_plain(key))
        if (
            target is not None
            and spellings[_plain(key)] == 1
            and _USUAL_NAME.fullmatch(key)
            and _fits(target, arguments[key], properties.get(target, {}))
        ):
            renamed[key] = target
    return {renamed.get(k, k): v for k, v in arguments.items()}, renamed


def _split_by_name(names: Iterable[str]) -> Unmatched:
    usual: list[str] = []
    unusual = 0
    for name in names:
        if _USUAL_NAME.fullmatch(name):
            usual.append(name)
        else:
            unusual += 1
    return usual, unusual


def _closest(sent: str, free: Mapping[str, str]) -> str | None:
    if sent == "user_id":
        return None
    if exact := free.get(_plain(sent)):
        return exact
    close = difflib.get_close_matches(_plain(sent), free, n=1, cutoff=0.75)
    return free[close[0]] if close else None


def _listing(names: Unmatched, free: Mapping[str, str], hint: str) -> tuple[str, bool]:
    usual, unusual = names
    shown: list[str] = []
    unmatched = unusual > 0
    for name in usual[:_MAX_NAMES]:
        listed = _closest(name, free)
        unmatched = unmatched or listed is None
        shown.append(f"{name} ({hint.format(listed)})" if listed else name)
    if len(usual) > _MAX_NAMES:
        shown.append(f"{len(usual) - _MAX_NAMES} more")
    if unusual == 1:
        shown.append("1 input with an unusual name")
    elif unusual:
        shown.append(f"{unusual} inputs with unusual names")
    return ", ".join(shown), unmatched


def input_note(
    tool: dict[str, Any],
    arguments: dict[str, Any],
    renamed: dict[str, str],
    sent: Sent,
    delivery: Delivery,
) -> str | None:
    route = _route(tool, arguments)
    if route is None:
        return None
    listed = set(route.listed)
    ignored: list[str] = []
    forwarded: list[str] = []
    for key in arguments:
        if key == route.field or key in renamed or key in sent.in_url:
            continue
        if key.lower() in sent.headers:
            continue
        if key not in sent.body:
            ignored.append(key)
        elif key not in listed:
            forwarded.append(key)

    lines = [f"Read {name} as {target}." for name, target in renamed.items()]
    taken = {*arguments, *renamed.values()}
    free = {_plain(p): p for p in route.accepted if p not in taken}
    unmatched = False
    if ignored:
        names, missing = _listing(_split_by_name(ignored), free, "did you mean {}?")
        lines.append(f"Ignored, not sent: {names}.")
        unmatched = missing
    if forwarded:
        names, missing = _listing(_split_by_name(forwarded), free, "listed name: {}")
        reached = "" if delivery == "unsent" else ", sent as is, so the API may have ignored them"
        lines.append(f"Not listed for {route.label}{reached}: {names}.")
        unmatched = unmatched or missing
    if not lines:
        return None
    if unmatched:
        lines.append(f"{route.label} takes: {', '.join(route.accepted) or 'no inputs'}.")
    if sent.writes and delivery == "succeeded":
        lines.append("This call already went through. Check its result before you send it again.")
    return " ".join(lines)

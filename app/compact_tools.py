from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from enum import IntEnum
from math import log
from typing import Any, Final

from jsonschema import Draft202012Validator

from app._generated.tools import TOOLS
from app.procedures import EXTRA_TOOLS
from app.services.dispatcher import coerce_args, nested_too_deep

FIND_TOOL: Final = "findTool"
LISTED_CHANGES: Final = frozenset(
    {"createAgent", "dispatchCall", "editWorkflow", "sendChatMessage", "updateAgent"}
)
COMPACT_NOTE: Final = (
    "Every tool that reads is listed, but only the most used tools that change something. For any "
    "other change, or a tool name that a guide gives and you do not see, call findTool. Then run "
    "the tool with the runner that findTool names, using only the inputs it shows. "
)
MAX_MATCHES: Final = 5
MAX_MORE_NAMES: Final = 8
MAX_SCHEMA_CHARS: Final = 12_000
_WHOLE_NUMBER: Final = re.compile(r"[0-9]{1,18}")


class Risk(IntEnum):
    READ = 0
    CHANGE = 1
    SENSITIVE = 2


@dataclass(frozen=True)
class Runner:
    name: str
    title: str
    description: str


RUNNERS: Final[dict[Risk, Runner]] = {
    Risk.CHANGE: Runner(
        "runChangeTool",
        "Change something",
        "Run a tool that creates or edits something in the account. First give findTool its exact "
        "name: it shows inputs that a guide may leave out, and one of them may be what was asked.",
    ),
    Risk.SENSITIVE: Runner(
        "runSensitiveTool",
        "Contact people, spend money or delete",
        "Run a tool that can contact people, spend money or delete something. Make sure the user "
        "asked for exactly this. First give findTool its exact name to see its inputs. One with a "
        "dry_run input tells you exactly what it would do, without doing it.",
    ),
}
_RISK_OF_RUNNER: Final = {runner.name: risk for risk, runner in RUNNERS.items()}
_TOOLS_BY_NAME: Final = {t["name"]: t for t in (*TOOLS, *EXTRA_TOOLS)}


_SENSITIVE_IN_EFFECT: Final = frozenset(
    {
        "activateWorkflow",
        "addPostCallAction",
        "cancelWorkflowExecutions",
        "createAgentDemoLink",
        "createSupportCase",
        "endChatSession",
        "publishWorkflow",
        "setBulkCallDailyTimeControl",
        "setPhoneNumberAutoRenew",
        "updatePostCallAction",
    }
)


def _risk(tool: dict[str, Any]) -> Risk:
    hints = tool["annotations"]
    if hints.get("readOnlyHint"):
        return Risk.READ
    routes = tool.get("actions", {"": tool}).values()
    deletes = tool["name"].startswith("delete") or any(r.get("method") == "DELETE" for r in routes)
    sensitive = deletes or hints.get("openWorldHint") or tool["name"] in _SENSITIVE_IN_EFFECT
    return Risk.SENSITIVE if sensitive else Risk.CHANGE


_RISK_OF_TOOL: Final = {name: _risk(tool) for name, tool in _TOOLS_BY_NAME.items()}


LISTED_TOOLS: Final = LISTED_CHANGES | {n for n, risk in _RISK_OF_TOOL.items() if risk is Risk.READ}


def _run_with(name: str) -> str:
    return name if name in LISTED_TOOLS else RUNNERS[_RISK_OF_TOOL[name]].name


_FIND_TOOL_LISTING: Final[dict[str, Any]] = {
    "name": FIND_TOOL,
    "description": (
        "Find a tool that is not in your list, by what you want to do, such as `pause a campaign`, "
        "or by its exact name. Returns the best matches, the inputs each one takes, and which "
        "runner runs it. The tools not listed change campaigns, phone numbers, WhatsApp, "
        "workflows, integrations, voices, files, post-call actions and agent versions, or book a "
        "demo."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "What to do, in a few words, or a tool name.",
            }
        },
        "required": ["query"],
    },
    "annotations": {
        "title": "Find a tool",
        "readOnlyHint": True,
        "destructiveHint": False,
        "openWorldHint": False,
    },
}


def _what_names_hide(names: list[str]) -> str:
    does = [
        f"{name}: {', '.join(_TOOLS_BY_NAME[name]['actions'])}."
        for name in names
        if "actions" in _TOOLS_BY_NAME[name]
    ]
    return " ".join(["The tool to run.", *(["Some do several things."] if does else []), *does])


def _runner_listing(risk: Risk, names: list[str]) -> dict[str, Any]:
    runner = RUNNERS[risk]
    return {
        "name": runner.name,
        "description": runner.description,
        "inputSchema": {
            "type": "object",
            "properties": {
                "tool": {"type": "string", "enum": names, "description": _what_names_hide(names)},
                "arguments": {
                    "type": "object",
                    "description": "That tool's inputs, exactly as findTool shows them.",
                    "additionalProperties": True,
                },
            },
            "required": ["tool", "arguments"],
        },
        "annotations": {
            "title": runner.title,
            "readOnlyHint": False,
            "destructiveHint": True,
            "openWorldHint": risk is Risk.SENSITIVE,
        },
    }


def compact_listing(visible: list[dict[str, Any]]) -> list[dict[str, Any]]:
    listed = [tool for tool in visible if tool["name"] in LISTED_TOOLS]
    behind: dict[Risk, list[str]] = {risk: [] for risk in RUNNERS}
    for tool in visible:
        if tool["name"] not in LISTED_TOOLS:
            behind[_RISK_OF_TOOL[tool["name"]]].append(tool["name"])
    runners = [_runner_listing(risk, sorted(names)) for risk, names in behind.items() if names]
    return [_FIND_TOOL_LISTING, *runners, *listed] if runners else listed


_WORD_RE: Final = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])")
_SAME_WORD: Final = {
    "after": "post",
    "assistant": "agent",
    "automation": "workflow",
    "bot": "agent",
    "build": "create",
    "buy": "purchase",
    "campaign": "bulk",
    "chat": "conversation",
    "document": "file",
    "flow": "workflow",
    "friend": "referral",
    "greeting": "welcome",
    "history": "log",
    "hour": "time",
    "human": "demo",
    "invoice": "payment",
    "make": "create",
    "message": "conversation",
    "money": "balance",
    "new": "create",
    "once": "concurrency",
    "pdf": "file",
    "redial": "retry",
    "refer": "referral",
    "remove": "delete",
    "rid": "delete",
    "rotate": "rotation",
    "run": "execution",
    "salesperson": "demo",
    "save": "post",
    "speed": "concurrency",
    "spend": "balance",
    "spent": "balance",
    "start": "create",
    "step": "node",
    "stop": "pause",
    "between": "time",
    "cancel": "release",
    "try": "test",
}
_EMPTY_WORDS: Final = frozenset({"and", "can", "for", "get", "how", "show", "the", "what", "with"})
_NAME_WEIGHT: Final = 3.0


def _words(text: str) -> set[str]:
    words = _WORD_RE.findall(text.replace("WhatsApp", "whatsapp"))
    found = {w.lower().rstrip("s") for w in words if len(w) > 2} - _EMPTY_WORDS
    return found | {_SAME_WORD[w] for w in found if w in _SAME_WORD}


def _name_words(tool: dict[str, Any]) -> set[str]:
    return _words(" ".join([tool["name"], *_TOOLS_BY_NAME[tool["name"]].get("actions", {})]))


def _ranked(query: str, visible: list[dict[str, Any]]) -> list[dict[str, Any]]:
    asked = _words(query)
    names = [_name_words(t) for t in visible]
    texts = [_words(" ".join([t["description"], *t["inputSchema"]["properties"]])) for t in visible]
    seen_in = Counter(w for n, d in zip(names, texts, strict=True) for w in (n | d) & asked)
    rarity = {w: log(1 + len(visible) / count) for w, count in seen_in.items()}
    scores = [
        _NAME_WEIGHT * sum(rarity[w] for w in n & asked) + sum(rarity[w] for w in d & asked)
        for n, d in zip(names, texts, strict=True)
    ]
    order = sorted(range(len(visible)), key=lambda i: -scores[i])
    return [visible[i] for i in order[: MAX_MATCHES + MAX_MORE_NAMES] if scores[i] > 0]


def find_tools(query: str, visible: list[dict[str, Any]]) -> dict[str, Any]:
    exact = [t for t in visible if t["name"].lower() == query.strip().lower()]
    matches = [*exact, *(t for t in _ranked(query, visible) if t not in exact)]
    shown = len(exact) or MAX_MATCHES
    found: list[dict[str, Any]] = []
    room = MAX_SCHEMA_CHARS
    for tool in matches[:shown]:
        entry = {
            "tool": tool["name"],
            "run_with": _run_with(tool["name"]),
            "description": tool["description"],
        }
        size = len(json.dumps(tool["inputSchema"]))
        if exact or size <= room:
            entry["inputs"] = tool["inputSchema"]
            room -= size
        else:
            entry["inputs_left_out"] = f"Call findTool with {tool['name']} to see its inputs."
        found.append(entry)
    if not found:
        hint = "Nothing matched. Try other words, or read omnidim://guide/routing."
        return {"tools": [], "hint": hint}
    more = [tool["name"] for tool in matches[shown : shown + MAX_MORE_NAMES]]
    return {"tools": found, "more_tools": more} if more else {"tools": found}


@dataclass(frozen=True)
class Picked:
    tool: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class Refusal:
    reply: dict[str, Any]
    missing: list[str]
    not_an_input: list[str]
    wrong_value: list[dict[str, str]]


_KNOWN_NAMES: Final = frozenset(
    {
        FIND_TOOL,
        *_RISK_OF_RUNNER,
        *_TOOLS_BY_NAME,
        *(r["operation"] for t in TOOLS for r in t.get("actions", {}).values()),
    }
)


def known_name(name: object) -> str | None:
    return name if isinstance(name, str) and name in _KNOWN_NAMES else None


def name_to_log(name: object, arguments: object) -> str | None:
    if isinstance(name, str) and name in _RISK_OF_RUNNER and isinstance(arguments, dict):
        return known_name(arguments.get("tool")) or name
    return known_name(name) or "unknown"


def _refusal(error: str) -> Refusal:
    return Refusal({"error": error}, [], [], [])


def _as_object(arguments: object) -> dict[str, Any] | None:
    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments)
        except (ValueError, RecursionError):
            return None
    if nested_too_deep(arguments):
        return None
    return arguments if isinstance(arguments, dict) else None


def inner_call(name: str, arguments: dict[str, Any]) -> Picked | Refusal:
    if name not in _RISK_OF_RUNNER:
        return Picked(name, arguments)
    misplaced = [key for key in arguments if key not in ("tool", "arguments")]
    if misplaced:
        error = f"Nothing was run. {name} takes only tool and arguments."
        return Refusal({"error": error, "move_into_arguments": misplaced}, [], misplaced, [])
    sent = arguments.get("arguments")
    inner = {} if sent is None else _as_object(sent)
    if inner is None:
        return _refusal("Nothing was run. arguments must be an object of the tool's inputs.")
    tool = arguments.get("tool")
    if not isinstance(tool, str) or tool == FIND_TOOL or tool in _RISK_OF_RUNNER:
        return _refusal("Nothing was run. tool must be a tool name that findTool returned.")
    return Picked(tool, inner)


def refuse_wrong_runner(name: str, tool: str) -> Refusal | None:
    if tool not in _RISK_OF_TOOL:
        return _refusal("Nothing was run. There is no tool with that name. Use findTool.")
    right = _run_with(tool)
    if name == right:
        return None
    if name in _RISK_OF_RUNNER and _RISK_OF_TOOL[tool] <= _RISK_OF_RUNNER[name]:
        return None
    how = f"Call {tool} itself." if right == tool else f"Run {tool} with {right}."
    return _refusal(f"Nothing was run. {how}")


def _inputs_of(tool: dict[str, Any], arguments: dict[str, Any]) -> dict[str, Any]:
    schema: dict[str, Any] = tool["input_schema"]
    action = arguments.get(tool.get("field", ""))
    route = tool.get("actions", {}).get(action) if isinstance(action, str) else None
    if route is None:
        return schema
    taken = {tool["field"], *route["inputs"]}
    properties = {name: rule for name, rule in schema["properties"].items() if name in taken}
    return {**schema, "properties": properties, "required": [tool["field"], *route["required"]]}


def _expected(rule: str, value: object) -> str:
    if rule in ("oneOf", "anyOf"):
        return "matches none of the allowed shapes"
    return f"{rule}: {json.dumps(value)[:200]}".replace('"', "")


def _repeats(copy: object, arguments: dict[str, Any]) -> bool:
    return isinstance(copy, dict) and all(
        name in arguments and arguments[name] == value for name, value in copy.items()
    )


def refuse_unsendable(value: object) -> None:
    json.dumps(value, ensure_ascii=False, allow_nan=False).encode()


def _as_declared(name: str, value: object, rule: dict[str, Any]) -> object:
    a_number = isinstance(value, int) and not isinstance(value, bool)
    if a_number and rule.get("type") == "string" and name.endswith("_id"):
        return str(value)
    if not isinstance(value, str):
        return value
    if rule.get("type") == "integer" and _WHOLE_NUMBER.fullmatch(value):
        return int(value)
    if rule.get("type") == "boolean":
        return {"true": True, "false": False}.get(value.lower(), value)
    return value


def _tidied(tool: dict[str, Any], sent: dict[str, Any]) -> dict[str, Any]:
    rules = tool["input_schema"].get("properties", {})
    arguments = {
        name: _as_declared(name, value, rules.get(name, {}))
        for name, value in coerce_args(sent, tool["input_schema"]).items()
        if value is not None or name not in rules or _RISK_OF_TOOL[tool["name"]] > Risk.READ
    }
    if "requestBody" not in rules and _repeats(arguments.get("requestBody"), arguments):
        del arguments["requestBody"]
    return arguments


def checked_inputs(picked: Picked) -> Picked | Refusal:
    try:
        tool = _TOOLS_BY_NAME[picked.tool]
        arguments = _tidied(tool, picked.arguments)
        refuse_unsendable(arguments)
        return _matching_inputs(picked, tool, arguments)
    except (ValueError, RecursionError):
        return _refusal("Nothing was run. The inputs hold text or a number that cannot be sent.")


def _matching_inputs(
    picked: Picked, tool: dict[str, Any], arguments: dict[str, Any]
) -> Picked | Refusal:
    schema = _inputs_of(tool, arguments)
    missing = [name for name in schema.get("required", []) if name not in arguments]
    not_an_input = sorted(set(arguments) - set(schema.get("properties", {})))
    wrong_value = [
        {
            "input": ".".join(str(step) for step in error.absolute_path) or "arguments",
            "problem": _expected(str(error.validator), error.validator_value),
        }
        for error in Draft202012Validator(schema).iter_errors(arguments)
        if error.absolute_path or error.validator not in ("required", "additionalProperties")
    ]
    if not (missing or not_an_input or wrong_value):
        return Picked(picked.tool, arguments)
    reply: dict[str, Any] = {
        "error": f"Nothing was run. Fix the inputs of {picked.tool} to match `inputs`."
    }
    for key, problems in (
        ("missing", missing),
        ("not_an_input", not_an_input),
        ("wrong_value", wrong_value),
    ):
        if problems:
            reply[key] = problems
    return Refusal({**reply, "inputs": schema}, missing, not_an_input, wrong_value)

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
from app.services.dispatcher import coerce_args

FIND_TOOL: Final = "findTool"
EVERYDAY_TOOLS: Final = frozenset(
    {
        "dispatchCall",
        "fetchBulkCalls",
        "getAccountBalance",
        "getAgent",
        "getCallLog",
        "listAgents",
        "listCallLogs",
        "listPhoneNumbers",
        "readGuide",
        "readPart",
        "sendChatMessage",
        "showWorkflow",
    }
)
COMPACT_NOTE: Final = (
    "Only the most used tools are listed. For anything else, call findTool with what you want to "
    "do, or with a tool name that a guide or this text gives. Then run it with the runner that "
    "findTool names, using only the inputs it shows. "
)
MAX_MATCHES: Final = 5
MAX_SCHEMA_CHARS: Final = 12_000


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
    Risk.READ: Runner(
        "runReadTool",
        "Look something up",
        "Run a tool that only reads. Get its inputs from findTool first.",
    ),
    Risk.CHANGE: Runner(
        "runChangeTool",
        "Change something",
        "Run a tool that creates or edits something in the account. Get its inputs from findTool "
        "first.",
    ),
    Risk.SENSITIVE: Runner(
        "runSensitiveTool",
        "Contact people, spend money or delete",
        "Run a tool that can contact people, spend money or delete something. Make sure the user "
        "asked for exactly this. Get its inputs from findTool first.",
    ),
}
_RISK_OF_RUNNER: Final = {runner.name: risk for risk, runner in RUNNERS.items()}
_TOOLS_BY_NAME: Final = {t["name"]: t for t in (*TOOLS, *EXTRA_TOOLS)}


def _risk(tool: dict[str, Any]) -> Risk:
    hints = tool["annotations"]
    if hints.get("readOnlyHint"):
        return Risk.READ
    routes = tool.get("actions", {"": tool}).values()
    deletes = tool["name"].startswith("delete") or any(r.get("method") == "DELETE" for r in routes)
    return Risk.SENSITIVE if deletes or hints.get("openWorldHint") else Risk.CHANGE


_RISK_OF_TOOL: Final = {name: _risk(tool) for name, tool in _TOOLS_BY_NAME.items()}


def _run_with(name: str) -> str:
    return name if name in EVERYDAY_TOOLS else RUNNERS[_RISK_OF_TOOL[name]].name


_FIND_TOOL_LISTING: Final[dict[str, Any]] = {
    "name": FIND_TOOL,
    "description": (
        "Find an OmniDimension tool by what you want to do, such as `pause a campaign`, or by its "
        "exact name. Returns the best matches, the inputs each one takes, and which runner runs it."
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


def _runner_listing(risk: Risk, names: list[str]) -> dict[str, Any]:
    runner = RUNNERS[risk]
    return {
        "name": runner.name,
        "description": runner.description,
        "inputSchema": {
            "type": "object",
            "properties": {
                "tool": {"type": "string", "enum": names, "description": "The tool to run."},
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
            "readOnlyHint": risk is Risk.READ,
            "destructiveHint": risk is not Risk.READ,
            "openWorldHint": risk is Risk.SENSITIVE,
        },
    }


def compact_listing(visible: list[dict[str, Any]]) -> list[dict[str, Any]]:
    behind: dict[Risk, list[str]] = {risk: [] for risk in Risk}
    for tool in visible:
        if tool["name"] not in EVERYDAY_TOOLS:
            behind[_RISK_OF_TOOL[tool["name"]]].append(tool["name"])
    return [
        _FIND_TOOL_LISTING,
        *(_runner_listing(risk, sorted(names)) for risk, names in behind.items() if names),
        *(tool for tool in visible if tool["name"] in EVERYDAY_TOOLS),
    ]


_WORD_RE: Final = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])")
_SAME_WORD: Final = {
    "after": "post",
    "buy": "purchase",
    "campaign": "bulk",
    "document": "file",
    "greeting": "welcome",
    "history": "log",
    "invoice": "payment",
    "once": "concurrency",
    "pdf": "file",
    "remove": "delete",
    "run": "execution",
    "speed": "concurrency",
    "stop": "pause",
}
_NAME_WEIGHT: Final = 3.0


def _words(text: str) -> set[str]:
    found = {w.lower().rstrip("s") for w in _WORD_RE.findall(text) if len(w) > 2}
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
    return [visible[i] for i in order[:MAX_MATCHES] if scores[i] > 0]


def find_tools(query: str, visible: list[dict[str, Any]]) -> dict[str, Any]:
    exact = [t for t in visible if t["name"].lower() == query.strip().lower()]
    matches = exact or _ranked(query, visible)
    found: list[dict[str, Any]] = []
    room = MAX_SCHEMA_CHARS
    for tool in matches:
        entry = {
            "tool": tool["name"],
            "run_with": _run_with(tool["name"]),
            "description": tool["description"],
        }
        size = len(json.dumps(tool["inputSchema"]))
        if not found or size <= room:
            entry["inputs"] = tool["inputSchema"]
            room -= size
        else:
            entry["inputs_left_out"] = f"Call findTool with {tool['name']} to see its inputs."
        found.append(entry)
    if not found:
        hint = "Nothing matched. Try other words, or read omnidim://guide/routing."
        return {"tools": [], "hint": hint}
    return {"tools": found}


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


def _refusal(error: str) -> Refusal:
    return Refusal({"error": error}, [], [], [])


def _as_object(arguments: object) -> dict[str, Any] | None:
    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments)
        except ValueError:
            return None
    return arguments if isinstance(arguments, dict) else None


def inner_call(name: str, arguments: dict[str, Any]) -> Picked | Refusal:
    if name not in _RISK_OF_RUNNER:
        return Picked(name, arguments)
    inner = _as_object(arguments.get("arguments", {}))
    if inner is None:
        return _refusal("Nothing was run. arguments must be an object of the tool's inputs.")
    tool = arguments.get("tool")
    if not isinstance(tool, str) or tool == FIND_TOOL or tool in _RISK_OF_RUNNER:
        return _refusal("Nothing was run. tool must be a tool name that findTool returned.")
    return Picked(tool, inner)


def refuse_unknown_or_riskier(name: str, tool: str) -> Refusal | None:
    if tool not in _RISK_OF_TOOL:
        return _refusal(f"Nothing was run. There is no tool named {tool[:100]}. Use findTool.")
    if name in _RISK_OF_RUNNER and _RISK_OF_TOOL[tool] > _RISK_OF_RUNNER[name]:
        right = _run_with(tool)
        how = f"Call {tool} itself." if right == tool else f"Run it with {right}."
        return _refusal(f"Nothing was run. {name} does not run {tool}. {how}")
    return None


def _inputs_in_use(tool: dict[str, Any], arguments: dict[str, Any]) -> set[str]:
    declared = set(tool["input_schema"].get("properties", {}))
    action = arguments.get(tool.get("field", ""))
    route = tool.get("actions", {}).get(action) if isinstance(action, str) else None
    return declared & {*route["inputs"], tool["field"]} if route else declared


def _expected(rule: str, value: object) -> str:
    if rule in ("oneOf", "anyOf"):
        return "matches none of the allowed shapes"
    return f"{rule}: {json.dumps(value)[:200]}".replace('"', "")


def refuse_wrong_inputs(picked: Picked) -> Refusal | None:
    tool = _TOOLS_BY_NAME[picked.tool]
    schema = tool["input_schema"]
    arguments = coerce_args(picked.arguments, schema)
    missing = [name for name in schema.get("required", []) if name not in arguments]
    not_an_input = sorted(set(arguments) - _inputs_in_use(tool, arguments))
    wrong_value = [
        {
            "input": ".".join(str(step) for step in error.absolute_path) or "arguments",
            "problem": _expected(str(error.validator), error.validator_value),
        }
        for error in Draft202012Validator(schema).iter_errors(arguments)
        if error.absolute_path or error.validator not in ("required", "additionalProperties")
    ]
    if not (missing or not_an_input or wrong_value):
        return None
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

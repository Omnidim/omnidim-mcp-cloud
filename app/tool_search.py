from __future__ import annotations

import re
from typing import Any

SEARCH_LIMIT = 10
SUMMARY_LENGTH = 160

LITE_TOOLS: list[dict[str, Any]] = [
    {
        "name": "searchTools",
        "description": (
            "Find OmniDimension tools by what you want to do, such as 'dispatch a call' or "
            "'list phone numbers'. Returns up to 10 tool names, each with a one-line summary. "
            "Call it with no query to get every tool name. Then call describeTool for a "
            "tool's inputs, and runTool to run it."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "What you want to do, in a few words."}
            },
        },
        "annotations": {"title": "Search tools", "readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "describeTool",
        "description": (
            "Get one tool's full description and input schema, by the name searchTools gave."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "The tool name."}},
            "required": ["name"],
        },
        "annotations": {"title": "Describe a tool", "readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "runTool",
        "description": (
            "Run a tool by name, with arguments that match the input schema describeTool gave. "
            "The result and the permissions are the same as calling that tool directly."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "The tool name."},
                "arguments": {"type": "object", "description": "The tool's arguments."},
            },
            "required": ["name", "arguments"],
        },
        "annotations": {
            "title": "Run a tool",
            "readOnlyHint": False,
            "destructiveHint": True,
            "openWorldHint": False,
        },
    },
]

LITE_TOOL_NAMES = frozenset(t["name"] for t in LITE_TOOLS)


def _words(text: str) -> list[str]:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    return re.findall(r"[a-z0-9]+", spaced.lower())


def _summary(description: str) -> str:
    first = description.strip().split("\n", 1)[0].split(". ", 1)[0].rstrip(".")
    return first[:SUMMARY_LENGTH]


FILLER_WORDS = frozenset(
    {"a", "an", "the", "to", "of", "for", "and", "or", "in", "on", "my", "me", "i", "with"}
)


def _score(tool: dict[str, Any], query: list[str]) -> tuple[int, int]:
    name_words = _words(tool["name"])
    title_words = _words(tool["annotations"].get("title", ""))
    description = tool["description"].lower()
    strong = weak = 0
    for word in query:
        if word in name_words:
            strong += 2
        elif word in title_words or any(
            n.startswith(word) or word.startswith(n) for n in name_words
        ):
            strong += 1
        elif word in description:
            weak += 1
    return strong, weak


def search(tools: list[dict[str, Any]], query: str) -> dict[str, Any]:
    words = [w for w in _words(query) if w not in FILLER_WORDS]
    if not words:
        return {"names": [t["name"] for t in tools]}
    scored = [(_score(t, words), i, t) for i, t in enumerate(tools)]
    best = sorted((s for s in scored if s[0] != (0, 0)), key=lambda s: (-s[0][0], -s[0][1], s[1]))
    return {
        "tools": [
            {"name": t["name"], "summary": _summary(t["description"])}
            for _, _, t in best[:SEARCH_LIMIT]
        ]
    }


def describe(tools: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    return next((t for t in tools if t["name"] == name), None)

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final

READ_PART_TOOL: Final[dict[str, Any]] = {
    "name": "readPart",
    "description": (
        "Read one value from a read tool's reply in full. Use it when a reply says a value was "
        "left out to fit, or to read only the part you need, such as one prompt section or one "
        "call's turns. Give the read tool, the same arguments you called it with, and the part. "
        "A value too long for one reply comes in ranges: call again with next_offset until "
        "there is none. It runs read tools only."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "tool": {
                "type": "string",
                "description": "The read tool whose reply holds the value, such as getAgent.",
            },
            "arguments": {
                "type": "object",
                "description": "The same arguments you called that tool with.",
            },
            "part": {
                "type": "string",
                "description": (
                    "Where the value sits in that reply, as a JSON Pointer such as "
                    '"/context_breakdown/4/context_body". A left-out placeholder names it. '
                    '"" is the whole reply.'
                ),
            },
            "offset": {
                "type": "integer",
                "minimum": 0,
                "description": "Where to start in long text or a long list: the next_offset "
                "of the previous readPart reply.",
            },
        },
        "required": ["tool", "part"],
    },
    "annotations": {
        "title": "Read part of a reply in full",
        "readOnlyHint": True,
        "destructiveHint": False,
        "openWorldHint": False,
    },
}


@dataclass(frozen=True)
class PartRequest:
    tool: str
    arguments: dict[str, Any]
    part: str
    offset: int


def parse_read_part(arguments: dict[str, Any]) -> PartRequest:
    tool = arguments.get("tool")
    inner = arguments.get("arguments", {})
    part = arguments.get("part")
    offset = arguments.get("offset", 0)
    if not isinstance(tool, str) or not tool:
        raise ValueError("readPart needs tool: the name of a read tool, such as getAgent.")
    if not isinstance(inner, dict):
        raise ValueError("readPart arguments must be an object: the read tool's arguments.")
    if not isinstance(part, str) or (part and not part.startswith("/")):
        raise ValueError('readPart part must be a JSON Pointer such as "/context", or "".')
    if not isinstance(offset, int) or isinstance(offset, bool) or offset < 0:
        raise ValueError("readPart offset must be a whole number from 0.")
    return PartRequest(tool=tool, arguments=inner, part=part, offset=offset)

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from app._generated.tools import TOOLS

_WORKFLOW_CANVAS_HTML = (Path(__file__).parent / "views" / "workflow_canvas.html").read_text()
LEGACY_CANVAS_URI = "ui://omnidim/workflow-canvas"
WORKFLOW_CANVAS_URI = (
    f"{LEGACY_CANVAS_URI}/{hashlib.sha256(_WORKFLOW_CANVAS_HTML.encode()).hexdigest()[:12]}"
)

_SHOW_WORKFLOW_DESCRIPTION = (
    "Show a workflow to the user as an interactive canvas in the chat, where they can move, "
    "rename, edit and delete nodes. Call it when the user asks to see a workflow, and once "
    "after you finish building or changing one. Do not call it before every edit: use "
    "`getWorkflow` to read the draft.\n\n(Tags: Workflows)"
)


def show_workflow_tool() -> dict[str, Any]:
    get = next(t for t in TOOLS if t["name"] == "getWorkflow")
    return {
        "name": "showWorkflow",
        "description": _SHOW_WORKFLOW_DESCRIPTION,
        "input_schema": {
            "type": "object",
            "properties": {"workflow_id": get["input_schema"]["properties"]["workflow_id"]},
            "required": ["workflow_id"],
        },
        "method": get["method"],
        "path": get["path"],
        "path_params": get["path_params"],
        "query_params": [],
        "header_params": [],
        "annotations": {**get["annotations"], "title": "Show workflow canvas"},
    }


CANVAS_RESOURCE = {
    "uri": WORKFLOW_CANVAS_URI,
    "name": "Workflow canvas",
    "description": "Interactive view of a workflow draft, shown by clients that support MCP Apps.",
    "mimeType": "text/html;profile=mcp-app",
}


def tool_meta(name: str) -> dict[str, Any] | None:
    if name == "showWorkflow":
        return {"ui": {"resourceUri": WORKFLOW_CANVAS_URI}}
    return None


def canvas_contents(uri: str) -> dict[str, Any] | None:
    if uri not in (WORKFLOW_CANVAS_URI, LEGACY_CANVAS_URI):
        return None
    return {
        "contents": [
            {"uri": uri, "mimeType": CANVAS_RESOURCE["mimeType"], "text": _WORKFLOW_CANVAS_HTML}
        ]
    }

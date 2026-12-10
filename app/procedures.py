from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.canvas import CANVAS_RESOURCE, canvas_contents, show_workflow_tool
from app.connect_tools import CONNECT_INTEGRATION_TOOL, CONNECT_PHONE_NUMBER_TOOL
from app.demo import BOOK_DEMO_STEPS, DEMO_OFFER_RULE, DEMO_TOOLS
from app.docs_tools import DOCS_TOOLS
from app.read_part_tool import READ_PART_TOOL
from app.skills import VENDOR_DIR, split_frontmatter


@dataclass(frozen=True)
class Playbook:
    name: str
    description: str
    arguments: list[dict[str, Any]]
    steps: str


@dataclass(frozen=True)
class Guide:
    uri: str
    name: str
    description: str
    text: str


def _playbook_file(path: Path) -> Playbook | None:
    if path.read_text(encoding="utf-8-sig").split("\n", 1)[0] != "---":
        return None
    meta, body = split_frontmatter(path)
    if "name" not in meta:
        raise ValueError(f"{path}: the header must give the playbook a name")
    title, steps = body.split("\n", 1)
    return Playbook(
        meta["name"], title.removeprefix("# "), meta.get("arguments", []), steps.strip()
    )


def load_playbooks(root: Path, reserved: frozenset[str] = frozenset()) -> dict[str, Playbook]:
    found: dict[str, Playbook] = {}
    for path in sorted(root.glob("skills/*/*.md")):
        playbook = None if path.name == "SKILL.md" else _playbook_file(path)
        if playbook is None:
            continue
        if playbook.name in found or playbook.name in reserved:
            raise ValueError(f"{path}: the playbook name {playbook.name} is already taken")
        found[playbook.name] = playbook
    return found


_BOOK_DEMO = Playbook(
    "book_demo",
    "Book a demo call with the OmniDimension team: ask every booking question, route by "
    "call volume, offer free times, book the picked one, and show the meeting details.",
    [],
    BOOK_DEMO_STEPS,
)
_PLAYBOOKS: dict[str, Playbook] = {
    _BOOK_DEMO.name: _BOOK_DEMO,
    **load_playbooks(VENDOR_DIR, reserved=frozenset({_BOOK_DEMO.name})),
}

_SERVER_ADDITIONS = {
    "omnidim://guide/routing": f"\n\n## Offering a demo call\n\n{DEMO_OFFER_RULE}",
}


def _guide_file(path: Path) -> Guide:
    meta, body = split_frontmatter(path)
    uri = f"omnidim://{path.parent.name}/{path.stem}"
    return Guide(
        uri, meta["name"], meta["description"], body.rstrip() + _SERVER_ADDITIONS.get(uri, "")
    )


_GUIDES: dict[str, Guide] = {
    g.uri: g
    for g in sorted(
        map(_guide_file, (VENDOR_DIR / "guides").glob("*/*.md")),
        key=lambda g: (g.uri != "omnidim://guide/routing", g.uri),
    )
}

PLAYBOOK_NAMES: list[str] = list(_PLAYBOOKS)
GUIDE_NAMES: list[str] = PLAYBOOK_NAMES + list(_GUIDES)

_READ_GUIDE_TOOL: dict[str, Any] = {
    "name": "readGuide",
    "description": (
        "Read an OmniDimension playbook or guide. A playbook ("
        + ", ".join(PLAYBOOK_NAMES)
        + ") gives the steps for one task: read it before you start that task, then follow it. "
        "A guide is an `omnidim://` link that explains one topic: read it when a playbook or "
        "another guide points to it. It reads no account data.\n\n(Tags: Docs)"
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "name": {
                "type": "string",
                "enum": GUIDE_NAMES,
                "description": "A playbook name, or a guide's omnidim:// link.",
            }
        },
        "required": ["name"],
    },
    "annotations": {
        "title": "Read a playbook or guide",
        "readOnlyHint": True,
        "destructiveHint": False,
        "openWorldHint": False,
    },
}

EXTRA_TOOLS: list[dict[str, Any]] = [
    READ_PART_TOOL,
    show_workflow_tool(),
    *DEMO_TOOLS,
    *DOCS_TOOLS,
    _READ_GUIDE_TOOL,
    CONNECT_PHONE_NUMBER_TOOL,
    CONNECT_INTEGRATION_TOOL,
]


_LINKS_NOTE = (
    "Where this text names a playbook or an `omnidim://` resource, read it with `readGuide`."
)
_PLAYBOOK_NOTE = (
    "Fill each placeholder in quotes, parentheses or angle brackets from the user's request. "
    + _LINKS_NOTE
)


def guide_text(name: str) -> str | None:
    if playbook := _PLAYBOOKS.get(name):
        return f"# {playbook.description}\n\n{_PLAYBOOK_NOTE}\n\n{playbook.steps}"
    if guide := _GUIDES.get(name):
        return f"{_LINKS_NOTE}\n\n{guide.text}"
    return None


def prompts_for_listing() -> list[dict[str, Any]]:
    return [
        {"name": p.name, "description": p.description, "arguments": p.arguments}
        for p in _PLAYBOOKS.values()
    ]


def build_prompt(name: str, arguments: dict[str, Any]) -> dict[str, Any] | None:
    playbook = _PLAYBOOKS.get(name)
    if playbook is None:
        return None
    values = {
        a["name"]: " ".join(str(arguments.get(a["name"]) or "").split()) for a in playbook.arguments
    }
    given = [f"- {name}: {value}" for name, value in values.items() if value]
    text = playbook.steps
    if given:
        text += "\n\nThe user gave:\n" + "\n".join(given)
    return {
        "description": playbook.description,
        "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
    }


def resources_for_listing() -> list[dict[str, str]]:
    guides = [
        {"uri": g.uri, "name": g.name, "description": g.description, "mimeType": "text/markdown"}
        for g in _GUIDES.values()
    ]
    return [*guides, CANVAS_RESOURCE]


def read_resource(uri: str) -> dict[str, Any] | None:
    if guide := _GUIDES.get(uri):
        return {"contents": [{"uri": uri, "mimeType": "text/markdown", "text": guide.text}]}
    return canvas_contents(uri)

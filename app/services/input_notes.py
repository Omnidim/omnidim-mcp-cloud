from __future__ import annotations

import difflib
from dataclasses import dataclass
from typing import Any, Final, Literal

NOTE_KEY: Final = "_input_note"
_MAX_NAMES: Final = 20
_MAX_NAME_CHARS: Final = 60


Delivery = Literal["unsent", "failed", "succeeded"]


@dataclass(frozen=True)
class CheckedInputs:
    tool: str
    arguments: dict[str, Any]
    writes: bool
    corrected: tuple[tuple[str, str], ...] = ()
    ignored: tuple[tuple[str, str | None], ...] = ()
    forwarded: tuple[tuple[str, str | None], ...] = ()
    accepted: tuple[str, ...] = ()

    def note(self, delivery: Delivery) -> str | None:
        if not (self.corrected or self.ignored or self.forwarded):
            return None
        lines = [f"Read {_shown(sent)} as {listed}." for sent, listed in self.corrected]
        if self.ignored:
            lines.append(f"Ignored, not sent: {_listing(self.ignored, 'did you mean {}?')}.")
        if self.forwarded:
            sent = "" if delivery == "unsent" else ", sent as is, so the API may have ignored them"
            names = _listing(self.forwarded, "listed name: {}")
            lines.append(f"Not listed for {self.tool}{sent}: {names}.")
        if any(listed is None for _, listed in (*self.ignored, *self.forwarded)):
            lines.append(f"{self.tool} takes: {', '.join(self.accepted) or 'no inputs'}.")
        if self.writes and delivery == "succeeded":
            lines.append(
                "The call was already sent. Do not send it again only because of this note."
            )
        return " ".join(lines)


def _shown(name: str) -> str:
    return name if len(name) <= _MAX_NAME_CHARS else f"{name[:_MAX_NAME_CHARS]}..."


def _listing(names: tuple[tuple[str, str | None], ...], hint: str) -> str:
    shown = [
        f"{_shown(sent)} ({hint.format(listed)})" if listed else _shown(sent)
        for sent, listed in names[:_MAX_NAMES]
    ]
    if len(names) > _MAX_NAMES:
        shown.append(f"{len(names) - _MAX_NAMES} more")
    return ", ".join(shown)


def _plain(name: str) -> str:
    return name.lower().replace("_", "").replace("-", "")


def _closest(sent: str, free: list[str]) -> str | None:
    for name in free:
        if _plain(name) == _plain(sent):
            return name
    by_plain = {_plain(name): name for name in free}
    close = difflib.get_close_matches(_plain(sent), by_plain, n=1, cutoff=0.75)
    return by_plain[close[0]] if close else None


def _fits(value: Any, declared: Any) -> bool:
    if isinstance(value, bool):
        return bool(declared == "boolean")
    if declared == "integer":
        return isinstance(value, int) or (
            isinstance(value, str) and value.isascii() and value.isdigit()
        )
    if declared == "number":
        return isinstance(value, (int, float))
    if declared == "string":
        return isinstance(value, int) or (isinstance(value, str) and value != "")
    return False


def check_inputs(tool: dict[str, Any], arguments: dict[str, Any]) -> CheckedInputs:
    name = tool["name"]
    properties: dict[str, Any] = tool["input_schema"].get("properties", {})
    route = tool
    field = None
    label = name
    if "actions" in tool:
        field = tool["field"]
        action = arguments.get(field)
        chosen = tool["actions"].get(action) if isinstance(action, str) else None
        if chosen is None:
            return CheckedInputs(tool=name, arguments=arguments, writes=False)
        route, label = chosen, str(action)

    writes = route["method"] != "GET"
    in_url = {*route["path_params"], *route["query_params"]}
    headers = {p.lower() for p in route["header_params"]}
    listed = [p for p in route.get("inputs", properties) if p != field]
    accepted = listed if writes else [*route["path_params"], *route["query_params"]]
    other_actions = {p.lower() for p in properties} - {p.lower() for p in listed}

    unused: list[str] = []
    unlisted: list[str] = []
    for key in arguments:
        if key == field or key in in_url or key.lower() in headers:
            continue
        if writes and (list_arg := route.get("body_list_arg")):
            if key != list_arg:
                unused.append(key)
        elif not writes or key.lower() in other_actions:
            unused.append(key)
        elif key not in listed:
            (unused if key == "user_id" else unlisted).append(key)

    free = [p for p in accepted if p not in arguments]
    suggested = {k: None if k == "user_id" else _closest(k, free) for k in (*unused, *unlisted)}
    corrected: dict[str, str] = {}
    if not writes:
        aliases = {
            k: target
            for k, target in suggested.items()
            if target is not None
            and _plain(k) == _plain(target)
            and _fits(arguments[k], properties.get(target, {}).get("type"))
        }
        spellings = [_plain(k) for k in suggested]
        corrected = {k: t for k, t in aliases.items() if spellings.count(_plain(k)) == 1}

    return CheckedInputs(
        tool=label,
        arguments={corrected.get(k, k): v for k, v in arguments.items()},
        writes=writes,
        corrected=tuple(corrected.items()),
        ignored=tuple((k, suggested[k]) for k in unused if k not in corrected),
        forwarded=tuple((k, suggested[k]) for k in unlisted),
        accepted=tuple(accepted),
    )

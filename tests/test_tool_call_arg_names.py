from __future__ import annotations

from typing import Any

import httpx
import pytest

from app.services import dispatcher
from app.services.bearer import ResolvedToken

TOKEN = ResolvedToken(
    odoo_user_id=7, odoo_api_key_id=1, odoo_api_key_value="key", client_id="app-1", scope=""
)


class _Recorder:
    def __init__(self) -> None:
        self.lines: list[dict[str, Any]] = []

    def _record(self, event: str, **fields: Any) -> None:
        self.lines.append({"event": event, **fields})

    info = warning = error = _record


@pytest.fixture
def recorder(monkeypatch: pytest.MonkeyPatch) -> _Recorder:
    transport = httpx.MockTransport(lambda req: httpx.Response(200, json={"agents": []}))
    dispatcher.set_client_factory(lambda: httpx.AsyncClient(transport=transport))
    rec = _Recorder()
    monkeypatch.setattr(dispatcher, "log", rec)
    yield rec
    dispatcher.reset_client_factory()


async def test_tool_call_logs_sorted_names_never_values(recorder: _Recorder) -> None:
    await dispatcher.dispatch_tool(
        name="listAgents",
        arguments={"pagesize": 5, "name": "Ravi Kumar +919876543210", "+919876543210": "x"},
        token=TOKEN,
    )

    [line] = [x for x in recorder.lines if x["event"] == "tool_call"]
    assert line["arg_names"] == ["name", "pagesize"]
    assert line["unknown_arg_count"] == 1
    assert "919876543210" not in repr(line)
    assert "Ravi" not in repr(line)


async def test_tool_call_with_no_arguments(recorder: _Recorder) -> None:
    await dispatcher.dispatch_tool(name="listAgents", arguments={}, token=TOKEN)

    [line] = [x for x in recorder.lines if x["event"] == "tool_call"]
    assert line["arg_names"] == []
    assert line["unknown_arg_count"] == 0


def test_arg_names_cap_at_50() -> None:
    props = {f"field_{i:03}": {} for i in range(80)}
    tool = {"input_schema": {"properties": props}}

    out = dispatcher._arg_names(tool, dict.fromkeys(props, 1))

    assert out["arg_names"] == sorted(props)[:50]
    assert out["unknown_arg_count"] == 0

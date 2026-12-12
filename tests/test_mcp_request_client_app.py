from __future__ import annotations

from typing import Any

import pytest
from httpx import AsyncClient

from app.routes import mcp
from tests.oauth_flow import mint_access_token

MODERN = "2026-07-28"
LEGACY = "2025-11-25"


class _Recorder:
    def __init__(self) -> None:
        self.lines: list[dict[str, Any]] = []

    def _record(self, event: str, **fields: Any) -> None:
        self.lines.append({"event": event, **fields})

    info = warning = error = exception = _record


@pytest.fixture
def recorder(monkeypatch: pytest.MonkeyPatch) -> _Recorder:
    rec = _Recorder()
    monkeypatch.setattr(mcp, "log", rec)
    return rec


def _request_line(recorder: _Recorder) -> dict[str, Any]:
    [line] = [x for x in recorder.lines if x["event"] == "mcp_request"]
    return line


async def _legacy(client: AsyncClient, token: str, method: str, params: dict[str, Any]) -> int:
    res = await client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        headers={"Authorization": f"Bearer {token}"},
    )
    return res.status_code


async def _modern(client: AsyncClient, token: str, client_info: Any) -> int:
    res = await client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "server/discover",
            "params": {
                "_meta": {
                    "io.modelcontextprotocol/protocolVersion": MODERN,
                    "io.modelcontextprotocol/clientInfo": client_info,
                    "io.modelcontextprotocol/clientCapabilities": {},
                }
            },
        },
        headers={
            "Authorization": f"Bearer {token}",
            "MCP-Protocol-Version": MODERN,
            "Mcp-Method": "server/discover",
        },
    )
    return res.status_code


async def test_legacy_initialize_logs_the_client_app_and_version(
    client: AsyncClient, recorder: _Recorder
) -> None:
    token = await mint_access_token(client)
    recorder.lines.clear()

    status = await _legacy(
        client,
        token,
        "initialize",
        {
            "protocolVersion": LEGACY,
            "capabilities": {},
            "clientInfo": {"name": "claude-ai", "version": "0.1.0"},
        },
    )

    assert status == 200
    line = _request_line(recorder)
    assert line["client_app"] == "claude-ai"
    assert line["client_version"] == "0.1.0"


async def test_modern_request_logs_the_client_app_from_meta(
    client: AsyncClient, recorder: _Recorder
) -> None:
    token = await mint_access_token(client)
    recorder.lines.clear()

    status = await _modern(client, token, {"name": "Claude Code", "version": "2.1.331"})

    assert status == 200
    line = _request_line(recorder)
    assert line["client_app"] == "Claude Code"
    assert line["client_version"] == "2.1.331"


async def test_a_request_without_client_info_logs_none(
    client: AsyncClient, recorder: _Recorder
) -> None:
    token = await mint_access_token(client)
    recorder.lines.clear()

    status = await _legacy(client, token, "tools/list", {})

    assert status == 200
    line = _request_line(recorder)
    assert line["client_app"] is None
    assert line["client_version"] is None


@pytest.mark.parametrize(
    ("client_info", "expected"),
    [
        ("claude-ai", (None, None)),
        (["claude-ai"], (None, None)),
        ({"name": 42, "version": {"major": 1}}, (None, None)),
        ({"version": "1.0"}, (None, "1.0")),
        (None, (None, None)),
    ],
)
async def test_malformed_client_info_logs_none_and_still_connects(
    client: AsyncClient,
    recorder: _Recorder,
    client_info: Any,
    expected: tuple[str | None, str | None],
) -> None:
    token = await mint_access_token(client)
    recorder.lines.clear()

    status = await _modern(client, token, client_info)

    assert status == 200
    line = _request_line(recorder)
    assert (line["client_app"], line["client_version"]) == expected


async def test_meta_that_is_not_an_object_still_connects(
    client: AsyncClient, recorder: _Recorder
) -> None:
    token = await mint_access_token(client)
    recorder.lines.clear()

    status = await _legacy(client, token, "tools/list", {"_meta": "claude-ai"})

    assert status == 200
    line = _request_line(recorder)
    assert line["client_app"] is None


async def test_long_client_info_is_cut_to_a_safe_length(
    client: AsyncClient, recorder: _Recorder
) -> None:
    token = await mint_access_token(client)
    recorder.lines.clear()

    status = await _modern(client, token, {"name": "a" * 5000, "version": "9" * 5000})

    assert status == 200
    line = _request_line(recorder)
    assert line["client_app"] == "a" * 100
    assert line["client_version"] == "9" * 40

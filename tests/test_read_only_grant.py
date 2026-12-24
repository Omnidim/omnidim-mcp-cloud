import json
import time
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from httpx import AsyncClient

from app._generated.tools import TOOLS
from app.config import get_settings
from app.procedures import EXTRA_TOOLS
from tests.oauth_flow import REDIRECT, SECRET, new_user_id, pkce

Backend = Callable[[Callable[[httpx.Request], httpx.Response]], list[httpx.Request]]

FULL = "omnidim:all"
READ = "omnidim:read"
EVERY_TOOL = {t["name"] for t in (*TOOLS, *EXTRA_TOOLS) if not t.get("operator_only")}


@pytest.fixture(autouse=True)
def _read_scope_is_published(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "publish_read_scope", True)


async def _request_access(
    client: AsyncClient, scope: str | None, registered: str | None = None
) -> dict[str, str]:
    body = {"redirect_uris": [REDIRECT], "client_name": "ScopeTest"}
    if registered is not None:
        body["scope"] = registered
    res = await client.post("/register", json=body)
    client_id = res.json()["client_id"]
    verifier, challenge = pkce()
    params = {
        "client_id": client_id,
        "redirect_uri": REDIRECT,
        "response_type": "code",
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": "s",
    }
    if scope is not None:
        params["scope"] = scope
    res = await client.get("/authorize", params=params, follow_redirects=False)
    location = res.headers["location"]
    assert "request_id=" in location, location
    request_id = location.rsplit("=", 1)[1]
    consent = await client.get(f"/internal/authorization-request/{request_id}", headers=SECRET)
    return {
        "client_id": client_id,
        "verifier": verifier,
        "request_id": request_id,
        "consent_scope": consent.json()["scope"],
    }


async def _approve(client: AsyncClient, asked: dict[str, str], scope: str) -> httpx.Response:
    return await client.post(
        "/internal/issue-code",
        headers=SECRET,
        json={
            "request_id": asked["request_id"],
            "odoo_user_id": new_user_id(),
            "odoo_api_key_id": 1,
            "odoo_api_key_value": "upstream-key",
            "approved_scope": scope,
        },
    )


async def _connect(client: AsyncClient, asked: str | None, approved: str) -> dict[str, str]:
    request = await _request_access(client, asked)
    res = await _approve(client, request, approved)
    assert res.status_code == 200, res.text
    res = await client.post(
        "/token",
        data={
            "grant_type": "authorization_code",
            "client_id": request["client_id"],
            "code": res.json()["code"],
            "redirect_uri": REDIRECT,
            "code_verifier": request["verifier"],
        },
    )
    assert res.status_code == 200, res.text
    return {"client_id": request["client_id"], **res.json()}


async def _refresh(client: AsyncClient, grant: dict[str, str], **extra: str) -> dict[str, str]:
    res = await client.post(
        "/token",
        data={
            "grant_type": "refresh_token",
            "client_id": grant["client_id"],
            "refresh_token": grant["refresh_token"],
            **extra,
        },
    )
    assert res.status_code == 200, res.text
    return {"client_id": grant["client_id"], **res.json()}


async def _rpc(
    client: AsyncClient,
    grant: dict[str, str],
    method: str,
    params: dict[str, Any] | None = None,
    path: str = "/mcp",
) -> Any:
    res = await client.post(
        path,
        headers={"Authorization": f"Bearer {grant['access_token']}"},
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
    )
    return res.json()


async def _tool_names(client: AsyncClient, grant: dict[str, str]) -> set[str]:
    return {t["name"] for t in (await _rpc(client, grant, "tools/list"))["result"]["tools"]}


async def _delete_agent(client: AsyncClient, grant: dict[str, str]) -> Any:
    return await _rpc(
        client, grant, "tools/call", {"name": "deleteAgent", "arguments": {"agent_id": 1}}
    )


@pytest.mark.parametrize("asked", [None, "", FULL, f"{FULL} {READ}", f"{READ} {FULL}"])
async def test_a_full_request_approved_as_asked_can_do_everything(
    client: AsyncClient, mock_backend: Backend, asked: str | None
) -> None:
    sent = mock_backend(lambda req: httpx.Response(200, json={"ok": True}))
    request = await _request_access(client, asked)
    assert request["consent_scope"] == FULL

    grant = await _connect(client, asked, request["consent_scope"])

    assert grant["scope"] == FULL
    assert await _tool_names(client, grant) == EVERY_TOOL
    assert (await _delete_agent(client, grant))["result"]["isError"] is False
    assert [r.method for r in sent] == ["DELETE"]
    assert (await _refresh(client, grant))["scope"] == FULL


@pytest.mark.parametrize("asked", [None, FULL, f"{FULL} {READ}", READ])
async def test_a_read_only_approval_holds_through_refresh(
    client: AsyncClient, mock_backend: Backend, asked: str | None
) -> None:
    sent = mock_backend(lambda req: httpx.Response(200, json={"bots": []}))

    grant = await _connect(client, asked, READ)
    renewed = await _refresh(client, grant, scope=FULL)
    again = await _refresh(client, renewed)

    for held in (grant, renewed, again):
        assert held["scope"] == READ
        names = await _tool_names(client, held)
        assert "listAgents" in names and "deleteAgent" not in names
        assert (await _delete_agent(client, held))["error"]["code"] == -32003
    assert sent == []


async def test_an_app_that_asked_to_read_cannot_be_given_more(client: AsyncClient) -> None:
    request = await _request_access(client, READ)
    assert request["consent_scope"] == READ

    for more in (FULL, f"{FULL} {READ}"):
        res = await _approve(client, request, more)
        assert res.status_code == 400, res.text
        assert res.json()["detail"]["error"] == "invalid_scope"


async def test_a_scope_nobody_published_is_refused(client: AsyncClient) -> None:
    res = await client.post(
        "/register", json={"redirect_uris": [REDIRECT], "client_name": "ScopeTest"}
    )
    _, challenge = pkce()
    res = await client.get(
        "/authorize",
        params={
            "client_id": res.json()["client_id"],
            "redirect_uri": REDIRECT,
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "scope": f"{READ} omnidim:admin",
        },
        follow_redirects=False,
    )
    assert res.status_code == 400
    assert res.json()["error"] == "invalid_scope"


async def test_revoking_a_read_only_connection_ends_it(
    client: AsyncClient, revoked_key_ids: list[int]
) -> None:
    grant = await _connect(client, READ, READ)

    res = await client.post(
        "/revoke", data={"client_id": grant["client_id"], "token": grant["refresh_token"]}
    )

    assert res.status_code == 200
    assert (await _rpc(client, grant, "tools/list"))["error"] == "invalid_token"


@pytest.mark.parametrize(
    "path", ["/.well-known/oauth-authorization-server", "/.well-known/oauth-protected-resource"]
)
async def test_metadata_offers_full_first_then_read_only(
    client: AsyncClient, path: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "publish_read_scope", True)
    assert (await client.get(path)).json()["scopes_supported"] == [FULL, READ]


async def test_a_read_only_connection_is_told_so(client: AsyncClient) -> None:
    read = await _connect(client, READ, READ)
    full = await _connect(client, FULL, FULL)

    read_text = (await _rpc(client, read, "initialize"))["result"]["instructions"]
    full_text = (await _rpc(client, full, "initialize"))["result"]["instructions"]

    assert read_text.startswith("This connection is read only.")
    assert "read only" not in full_text


async def test_a_read_only_connection_is_not_offered_skills_that_change_things(
    client: AsyncClient,
) -> None:
    read = await _connect(client, READ, READ)
    meta = {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28"}}

    async def skills(grant: dict[str, str]) -> set[str]:
        res = await client.post(
            "/mcp",
            headers={
                "Authorization": f"Bearer {grant['access_token']}",
                "MCP-Protocol-Version": "2026-07-28",
                "Mcp-Method": "skills/list",
            },
            json={"jsonrpc": "2.0", "id": 1, "method": "skills/list", "params": meta},
        )
        return {s["uri"] for s in res.json()["result"]["skills"]}

    full = await _connect(client, FULL, FULL)
    assert len(await skills(read)) < len(await skills(full))


@pytest.mark.parametrize(("scope", "shared"), [(FULL, "public"), (READ, "private")])
async def test_a_read_only_tool_list_is_never_shared_between_connections(
    client: AsyncClient, scope: str, shared: str
) -> None:
    grant = await _connect(client, scope, scope)

    res = await client.post(
        "/mcp",
        headers={
            "Authorization": f"Bearer {grant['access_token']}",
            "MCP-Protocol-Version": "2026-07-28",
            "Mcp-Method": "tools/list",
        },
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list",
            "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28"}},
        },
    )

    assert res.json()["result"]["cacheScope"] == shared


REPLY = {
    "name": "Front desk",
    "secret_key": "s3cr3t-agent",
    "webhook_url": "https://mcp.example/trigger/7/path-token",
    "post_call_config_ids": [
        {"webhook_url": "https://hooks.example/in/abc", "payload_transformation_template": "t-1"}
    ],
    "integrations": [
        {
            "description": "Look up a booking",
            "method": "GET",
            "url": "https://user:pw@api.example/bookings",
            "headers": [{"key": "Authorization", "value": "Basic aGVsbG8="}],
            "query_params": [{"key": "who", "value": "q-9"}],
            "body_params": [{"key": "who", "value": "b-9"}],
            "body_raw": "raw-9",
            "crm_webhook_url": "https://crm.example/abc",
            "google_sheets_url": "https://sheets.example/abc",
        }
    ],
    "nodes": [{"config": {"apiKey": "node-key", "slack_webhook_url": "https://slack.example/x"}}],
    "files": [{"download_url": "https://s3.example/f?X-Amz-Signature=abc"}],
    "call_recording_webhook_ids": [{"name": "Webhook https://hooks.example/in/abc"}],
    "pairs": [{"name": "x-api-key", "value": "pair-key"}, {"key": "city", "value": "Pune"}],
    "cookies": [
        {"key": "Cookie", "value": "pair-cookie"},
        {"key": "X-Signature", "value": "sig-9"},
    ],
    "custom": {"headers": [{"key": "X-Client", "value": "header-9"}]},
    "whatsapp_crm_webhook_url": "https://wa.example/abc",
    "whatsapp_payload_transformation_template": "wa-template-9",
}
HIDDEN = (
    "s3cr3t-agent", "path-token", "hooks.example", "t-1", "api.example", "aGVsbG8=", "q-9",
    "b-9", "raw-9", "crm.example", "sheets.example", "node-key", "slack.example", "s3.example",
    "pair-key", "pair-cookie", "sig-9", "header-9", "wa.example", "wa-template-9",
)


async def _call(
    client: AsyncClient, grant: dict[str, str], tool: str, arguments: dict[str, Any]
) -> str:
    body = await _rpc(client, grant, "tools/call", {"name": tool, "arguments": arguments})
    return str(body["result"]["content"][0]["text"])


async def test_a_read_only_connection_never_receives_a_credential(
    client: AsyncClient, mock_backend: Backend
) -> None:
    mock_backend(lambda req: httpx.Response(200, json=REPLY))
    grant = await _connect(client, READ, READ)

    text = await _call(client, grant, "getAgent", {"agent_id": 1})

    for secret in HIDDEN:
        assert secret not in text, secret
    for kept in ("Front desk", "Look up a booking", "Pune"):
        assert kept in text, kept


async def test_readpart_hides_the_same_values(client: AsyncClient, mock_backend: Backend) -> None:
    mock_backend(lambda req: httpx.Response(200, json=REPLY))
    grant = await _connect(client, READ, READ)

    for part in ("/integrations", "/integrations/0/url", "/pairs", "/webhook_url"):
        arguments = {"tool": "getAgent", "arguments": {"agent_id": 1}, "part": part}
        text = await _call(client, grant, "readPart", arguments)
        for secret in HIDDEN:
            assert secret not in text, (part, secret)


async def test_a_full_connection_sees_what_it_saw_before(
    client: AsyncClient, mock_backend: Backend
) -> None:
    mock_backend(lambda req: httpx.Response(200, json=REPLY))
    grant = await _connect(client, FULL, FULL)

    text = await _call(client, grant, "getAgent", {"agent_id": 1})

    assert json.loads(text) == {**REPLY, "secret_key": "[redacted]"}


async def test_step_output_of_a_workflow_run_is_hidden_from_a_read_only_connection(
    client: AsyncClient, mock_backend: Backend
) -> None:
    run = {"execution": {"steps": [{"status": "done", "output": {"body": "their-token"}}]}}
    mock_backend(lambda req: httpx.Response(200, json=run))
    arguments = {"workflow_id": 1, "execution_id": 2}

    read = await _call(
        client, await _connect(client, READ, READ), "getWorkflowExecution", arguments
    )
    full = await _call(
        client, await _connect(client, FULL, FULL), "getWorkflowExecution", arguments
    )

    assert "their-token" not in read and "done" in read
    assert "their-token" in full


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("getBulkCall", {"bulk_call_id": 1}),
        ("getReferrals", {}),
        ("searchPhoneNumbers", {}),
        ("getIntegration", {"integration_id": 1}),
        ("listIntegrations", {}),
        ("listCalendlyEventTypes", {"integration_id": 1}),
        ("connectIntegration", {"integration_type": "slack"}),
    ],
)
async def test_a_read_that_changes_or_spends_is_not_run_for_a_read_only_connection(
    client: AsyncClient, mock_backend: Backend, tool: str, arguments: dict[str, Any]
) -> None:
    sent = mock_backend(lambda req: httpx.Response(200, json={}))
    grant = await _connect(client, READ, READ)

    assert tool not in await _tool_names(client, grant)
    params = {"name": tool, "arguments": arguments}
    assert (await _rpc(client, grant, "tools/call", params))["error"]["code"] == -32003
    part = {"name": "readPart", "arguments": {"tool": tool, "arguments": arguments, "part": ""}}
    assert (await _rpc(client, grant, "tools/call", part))["error"]["code"] == -32003
    assert sent == []


def test_every_tool_a_read_only_connection_gets_is_marked_as_a_read() -> None:
    from app.read_grant import READ_GRANT_TOOLS

    marked = {
        t["name"] for t in (*TOOLS, *EXTRA_TOOLS) if t["annotations"].get("readOnlyHint")
    }
    assert READ_GRANT_TOOLS <= marked


async def _modern(
    client: AsyncClient, grant: dict[str, str], method: str, **params: str
) -> dict[str, Any]:
    name = params.get("uri")
    headers = {
        "Authorization": f"Bearer {grant['access_token']}",
        "MCP-Protocol-Version": "2026-07-28",
        "Mcp-Method": method,
        **({"Mcp-Name": name} if name and method == "resources/read" else {}),
    }
    meta = {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28"}}
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": {**meta, **params}}
    res = await client.post("/mcp", headers=headers, json=body)
    answer: dict[str, Any] = res.json()
    return answer


async def test_a_skill_that_changes_things_cannot_be_opened_read_only(client: AsyncClient) -> None:
    read = await _connect(client, READ, READ)
    full = await _connect(client, FULL, FULL)

    def uris(listing: dict[str, Any]) -> set[str]:
        return {s["uri"] for s in listing["result"]["skills"]}

    held_back = uris(await _modern(client, full, "skills/list")) - uris(
        await _modern(client, read, "skills/list")
    )
    uri = sorted(held_back)[0]

    for method in ("skills/get", "resources/read"):
        assert "result" in await _modern(client, full, method, uri=uri), method
        assert "error" in await _modern(client, read, method, uri=uri), method
    discovered = await _modern(client, read, "server/discover")
    assert discovered["result"]["instructions"].startswith("This connection is read only.")


async def test_an_error_reply_hides_the_same_values(
    client: AsyncClient, mock_backend: Backend
) -> None:
    mock_backend(lambda req: httpx.Response(400, json={"error": "bad", **REPLY}))

    read = await _call(client, await _connect(client, READ, READ), "getAgent", {"agent_id": 1})
    full = await _call(client, await _connect(client, FULL, FULL), "getAgent", {"agent_id": 1})

    for secret in HIDDEN:
        assert secret not in read, secret
    assert json.loads(full) == {"error": "bad", **REPLY}


CALL_LOG = {
    "call_log_data": [
        {
            "call_status": "completed",
            "cancel_url": "https://calendly.com/cancellations/tok-cancel",
            "reschedule_url": "https://calendly.com/reschedulings/tok-resched",
            "Join-URL": "https://meet.example/tok-join",
            "payment_link": "https://pay.example/tok-pay",
            "recording_url": "https://recordings.exotel.example/tok-exo.mp3",
            "x-api-key": "tok-dash-key",
            "ApiKey": "tok-camel-key",
            "extracted_variables": json.dumps(
                {"Access-Token": "tok-in-json", "city": "Pune", "note": "https://a.example/tok-n"}
            ),
            "call_conversation": "Pay at https://pay.example/tok-free or hooks.slack.com/tok-bare",
            "help": "https://docs.omnidim.io/docs/mcp",
            "prompt_tokens": "12",
            "interactions": [
                {
                    "function_call_data": [
                        {
                            "function_name": "lookup_booking",
                            "time_taken": 1.5,
                            "success": True,
                            "args": {"who": "tok-args"},
                            "result": "tok-result",
                            "error": "Max retries exceeded with url: /services/tok-path",
                            "details": {
                                "endpoint": "https://api.example/tok-path-secret",
                                "response": {"apikey": "tok-response-key"},
                            },
                        }
                    ]
                }
            ],
        }
    ]
}
LEAKS = (
    "tok-cancel", "tok-resched", "tok-join", "tok-pay", "tok-exo", "tok-dash-key",
    "tok-camel-key", "tok-in-json", "tok-n", "tok-free", "tok-bare", "tok-args", "tok-result",
    "tok-path", "tok-path-secret", "tok-response-key",
)


async def test_a_read_only_connection_gets_no_tool_record_or_private_link(
    client: AsyncClient, mock_backend: Backend
) -> None:
    mock_backend(lambda req: httpx.Response(200, json=CALL_LOG))
    grant = await _connect(client, READ, READ)

    text = await _call(client, grant, "getCallLog", {"call_log_id": 1})

    for secret in LEAKS:
        assert secret not in text, secret
    for kept in ("lookup_booking", "1.5", "true", "completed", "Pune", '"12"',
                 "https://docs.omnidim.io/docs/mcp", "Pay at"):
        assert kept in text, kept


async def test_a_full_connection_gets_the_call_log_unchanged(
    client: AsyncClient, mock_backend: Backend
) -> None:
    mock_backend(lambda req: httpx.Response(200, json=CALL_LOG))
    grant = await _connect(client, FULL, FULL)

    text = await _call(client, grant, "getCallLog", {"call_log_id": 1})

    assert text == json.dumps(
        {**CALL_LOG, "call_log_data": [
            {**CALL_LOG["call_log_data"][0], "x-api-key": "tok-dash-key"}
        ]},
        indent=2,
        ensure_ascii=False,
    )


async def test_turns_of_a_call_hide_what_a_tool_was_sent_and_said(
    client: AsyncClient, mock_backend: Backend
) -> None:
    turn = {"kind": "tool_call", "text": "book", "input": "tok-in", "result": "tok-out"}
    turns = {"turns": [turn]}
    mock_backend(lambda req: httpx.Response(200, json=turns))
    grant = await _connect(client, READ, READ)

    text = await _call(client, grant, "getCallEvents", {"call_log_id": 1})

    assert "tok-" not in text and "book" in text


@pytest.mark.parametrize(
    ("tool", "arguments", "rows"),
    [
        ("getWorkflowExecution", {"workflow_id": 1, "execution_id": 2}, "steps"),
        ("listWorkflowExecutions", {"workflow_id": 1}, "executions"),
    ],
)
async def test_run_errors_are_hidden_from_a_read_only_connection(
    client: AsyncClient,
    mock_backend: Backend,
    tool: str,
    arguments: dict[str, Any],
    rows: str,
) -> None:
    row = {"status": "failed", "error": "url: /services/tok-a", "warning": "tok-b"}
    mock_backend(lambda req: httpx.Response(200, json={"execution": {rows: [row]}}))
    grant = await _connect(client, READ, READ)

    text = await _call(client, grant, tool, arguments)

    assert "tok-" not in text and "failed" in text


@pytest.mark.parametrize("status", [200, 404, 500])
async def test_a_reply_that_is_not_json_is_not_quoted_to_a_read_only_connection(
    client: AsyncClient, mock_backend: Backend, status: int
) -> None:
    mock_backend(lambda req: httpx.Response(status, text="<html>tok-page</html>"))
    read = await _connect(client, READ, READ)
    full = await _connect(client, FULL, FULL)
    params = {"name": "getAgent", "arguments": {"agent_id": 1}}

    hidden = json.dumps(await _rpc(client, read, "tools/call", params))
    shown = json.dumps(await _rpc(client, full, "tools/call", params))

    assert "tok-page" not in hidden and "non-JSON" in hidden
    assert "tok-page" in shown


@pytest.mark.parametrize("approved", [f"{FULL} {READ}", f"{READ} {FULL}", f"{FULL} {FULL}"])
async def test_an_approved_list_is_stored_as_one_scope(client: AsyncClient, approved: str) -> None:
    grant = await _connect(client, FULL, approved)

    assert grant["scope"] == FULL


@pytest.mark.parametrize(
    ("registered", "offered"),
    [
        (READ, READ),
        (f"{READ} offline_access", READ),
        (FULL, FULL),
        (f"{READ} {FULL}", FULL),
        ("", FULL),
        (None, FULL),
        ("claudeai", FULL),
    ],
)
async def test_an_app_that_names_no_scope_is_offered_what_it_registered_with(
    client: AsyncClient, registered: str | None, offered: str
) -> None:
    request = await _request_access(client, None, registered=registered)

    assert request["consent_scope"] == offered


@pytest.mark.parametrize(
    "path", ["/.well-known/oauth-authorization-server", "/.well-known/oauth-protected-resource"]
)
async def test_metadata_offers_only_full_until_read_only_is_published(
    client: AsyncClient, path: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "publish_read_scope", False)

    assert (await client.get(path)).json()["scopes_supported"] == [FULL]


@pytest.mark.parametrize("asked", [READ, f"{FULL} {READ}"])
async def test_a_read_only_request_is_refused_until_it_is_published(
    client: AsyncClient, asked: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "publish_read_scope", False)
    res = await client.post(
        "/register", json={"redirect_uris": [REDIRECT], "client_name": "ScopeTest"}
    )
    params = {
        "client_id": res.json()["client_id"],
        "redirect_uri": REDIRECT,
        "response_type": "code",
        "code_challenge": pkce()[1],
        "code_challenge_method": "S256",
        "scope": asked,
    }

    res = await client.get("/authorize", params=params, follow_redirects=False)

    assert res.status_code == 400
    assert res.json()["error"] == "invalid_scope"


async def test_a_read_only_registration_changes_nothing_until_it_is_published(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "publish_read_scope", False)

    request = await _request_access(client, None, registered=READ)

    assert request["consent_scope"] == FULL


HOSTILE = {
    "dots": "a." * 100_000,
    "dashes": "a-" * 100_000,
    "slashes": "/" * 200_000,
    "hosts": "a.co/" * 40_000,
    "open-brackets": "[" * 200_000,
    "closed-brackets": "[" * 100_000 + "]" * 100_000,
    "braces": "{" * 200_000,
    "named-objects": '{"name":' * 9_000 + "1" + "}" * 9_000,
    "named-objects-mid": '{"name":' * 2_000 + "1" + "}" * 2_000,
    "http": "http" * 50_000,
    "schemes": "http://" * 28_000,
    "scheme-chars": "a+" * 100_000 + "://",
    "digits": "1" * 200_000,
    "digits-in-a-list": "[" + "1" * 200_000 + "]",
    "bearer": "Bearer " + " " * 200_000,
    "queries": "?key=" * 40_000,
    "escapes": "\\/" * 100_000,
}


@pytest.mark.parametrize("shape", HOSTILE)
async def test_hostile_text_does_not_stall_a_read_only_reply(
    client: AsyncClient, mock_backend: Backend, shape: str
) -> None:
    text = HOSTILE[shape]
    mock_backend(lambda req: httpx.Response(200, json={"note": text, text: "v"}))
    grant = await _connect(client, READ, READ)
    params = {"name": "getAgent", "arguments": {"agent_id": 1}}

    started = time.perf_counter()
    body = await _rpc(client, grant, "tools/call", params)

    assert body["result"]["isError"] is False
    assert time.perf_counter() - started < 3


@pytest.mark.parametrize(
    "deep", ["[" * 200_000, '{"a":' * 50_000, "[" * 3_000 + '"tok-deep"' + "]" * 3_000]
)
def test_text_nested_too_deep_to_check_is_withheld(deep: str) -> None:
    from app.read_grant import read_view

    assert read_view({"note": deep}, "getAgent") == {"note": "[redacted]"}


@pytest.mark.parametrize(
    "row",
    [
        {"pwd": "tok-1"},
        {"auth": "tok-1"},
        {"otp": 482913},
        {"x-auth-key": "tok-1"},
        {"xAuthKey": "tok-1"},
        {"client_key": "tok-1"},
        {"api.key": "tok-1"},
        {"access_tokens": ["tok-1"]},
        {"password": 482913},
        {"header": "X-Api-Key", "value": "tok-1"},
        {"name": "pwd", "value": 482913},
        {"note": "open https://omnidim.io/demo/tok-1 now"},
        {"note": "x.co/tok-1?next=https://omnidim.io/"},
        {"link": "x.co/tok-1?next=https://omnidim.io/"},
        {"demo": "omnidim.io/demo/tok-1"},
        {"note": "https:\\/\\/a.example\\/tok-1"},
        {"note": "see //a.example/tok-1"},
        {"note": "url:a.example:8443/tok-1"},
        {"note": "https://docs.omnidim.io/docs,https://a.example/tok-1"},
        {"note": "https://omnidim.io/api/v1/recording/7?token=tok-1"},
        {"detail": [{"msg": "bad", "ctx": {"given": "tok-1"}}]},
    ],
)
async def test_common_spellings_of_a_secret_are_withheld(
    client: AsyncClient, mock_backend: Backend, row: dict[str, Any]
) -> None:
    mock_backend(lambda req: httpx.Response(422, json=row))
    grant = await _connect(client, READ, READ)

    text = await _call(client, grant, "getAgent", {"agent_id": 1})

    assert "tok-1" not in text and "482913" not in text


def test_ordinary_values_survive_a_read_only_reply() -> None:
    from app.read_grant import read_view

    row = {
        "author": "Asha",
        "prompt_tokens": 12,
        "max_tokens": 300,
        "requires_auth": True,
        "note": "Yes and/or no, 1.5/2, see https://docs.omnidim.io/docs/mcp.",
        "also": "(omnidim.io/pricing)",
    }

    assert read_view(row, "getAgent") == row


@pytest.mark.parametrize(("raw", "on"), [("", False), (" ", False), (" true", True)])
def test_the_publish_setting_tolerates_stray_blanks(
    raw: str, on: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.config import Settings

    monkeypatch.setenv("PUBLISH_READ_SCOPE", raw)

    assert Settings.model_validate({}).publish_read_scope is on

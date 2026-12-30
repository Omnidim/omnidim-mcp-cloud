# MCP usage logs

> **Read this when:** The structured log lines omnidim-mcp-cloud writes for every MCP request and tool call (mcp_request, tool_call, tool_result, mcp_error, OAuth events, npm telemetry) and how to read them in Grafana Loki. Use when asked what MCP users do, which tools or arguments they use, MCP usage, tracking, analytics, "arg_names", "which fields do users send", a failing tool, or when adding or changing a log field in app/services/dispatcher.py or app/routes/mcp.py.
>
> Was the Claude Code skill: `mcp-usage-logs`. All guides: [README.md](README.md).

Every line is JSON (structlog) and lands in Loki under `{service="omni-mcp-cloud"}`. Loki keeps these lines 90 days (omni-observability PR #105; 30 days before it) and a
query spans at most 31 days. The Grafana board is "MCP cloud" (`/d/mcp-overview`).

## Events

| event | written by | fields |
|---|---|---|
| `mcp_request` | `app/routes/mcp.py` | method, protocol_version, uri (resources/read, skills/get), read_only, compact (true on `/mcp/compact`), client_id, client_name, **client_app**, **client_version**, odoo_user_id |
| `mcp_public_request` | `app/routes/mcp.py` | method, read_only, client_app, client_version. A request with no token, answered because `PUBLIC_TOOL_LIST` is on |
| `tool_call` | `dispatch_tool` in `app/services/dispatcher.py`, before the upstream request | tool, action, method, path, **arg_names**, **unknown_arg_count**, read_part (true when the call came through `readPart`), client_id, client_name, odoo_user_id |
| `tool_result` | `_log_result` (dispatcher) and `app/services/docs.py` | tool, action, outcome (ok, client_error, server_error, bad_response, timeout, network_error, no_fields, placeholder_refused, bad_arguments), status, **trimmed** (turn_detail, rows, parts_left_out, too_large or null: how a reply over 25,000 chars was fitted, see [long replies](long-replies-left-out-parts-and-readpart.md)), **full_chars**, duration_ms, ids |
| `tool_search` | `_find_tool` in `app/routes/mcp.py`, `/mcp/compact` only | found (tool names), ids. The words searched are not logged |
| `tool_refused` | `_refused` in `app/routes/mcp.py`, `/mcp/compact` only | tool, via (the runner or the tool itself), missing, not_an_input_count, wrong_value_count, ids |
| `input_note_failed` | dispatcher | tool, error (exception type only). The reply went back without its [input note](inputs-a-tool-does-not-list-and-the-note-in-the-reply.md) |
| `tool_upstream_5xx` | dispatcher | tool, status, body (first 500 chars of the API's error) |
| `event_poll` | `_poll_event` in `app/routes/mcp.py`, once per `events/poll`, failed ones included | event_name (null when unknown), starting (true for a first poll), outcome (ok, error), error_code, delivered, truncated, has_more, duration_ms, ids. See [events](events-tell-an-ai-app-when-a-call-or-campaign-finishes.md) |
| `event_upstream_error` | `fetch_payload` (dispatcher) and `app/services/events.py`, when the API answers an event poll with an error status or with JSON we cannot use. A timeout or a network error shows only in `mcp_error` | tool, status (200 means an unreadable reply). Never the body |
| `mcp_error` | `app/routes/mcp.py` | method, tool, code, message, read_only, ids |
| `mcp_auth_failed`, `tool_call_denied` | `app/routes/mcp.py` | reason / tool |
| OAuth: `oauth_client_registered`, `authorization_request_created`, `authorization_code_issued`, `tokens_issued`, `token_revoked`, `grant_replaced`, `authorization_request_denied` | `app/services/` | client_id, grant_id |
| npm package telemetry: `install`, `session_start`, `session_end` (with `tools_called`), `session_crash`, `setup_*` | `app/routes/telemetry.py` | install_id, package_version, os, node |

`tool_call` is not written for `readGuide` and the docs tools (`searchDocs`, `readDoc`); they write only `tool_result`.

## client_app: which AI app sent the request

- `client_app` and `client_version` are the name and version the client declares about itself, not the name it
  registered with at sign-in (`client_name`). Only these carry a version, so count AI apps and versions by them.
- Modern requests (2026-07-28) carry them in `_meta["io.modelcontextprotocol/clientInfo"]` on every request.
  Older clients send them only in `initialize` `params.clientInfo`, so their other lines log `null`.
- Anything that is not a string logs `null`, and the request goes on. Names are cut to 100 characters and
  versions to 40.
- Code: `_client_app` in `app/routes/mcp.py`; tests: `tests/test_mcp_request_client_app.py`.

```logql
# requests per AI app and version
sum by (client_app, client_version) (count_over_time({service="omni-mcp-cloud"} |= "\"mcp_request\"" | json event, client_app, client_version | event="mcp_request" | client_app!="" [7d]))
```

## arg_names: what users send, never the values

- `arg_names` is the sorted list of top-level argument names the call sent that the tool's input schema declares
  (e.g. `["language", "name", "voice"]`), at most 50. Values are never logged.
- `unknown_arg_count` counts top-level keys the schema does not declare. They are counted, not named, because a key
  the caller made up can itself carry customer data (a phone number, a name).
- Nested objects contribute only their top-level key name.
- Code: `_arg_names` in `app/services/dispatcher.py`; tests: `tests/test_tool_call_arg_names.py`.

## Queries

```logql
# how often each tool is called with each argument
sum by (tool, arg_names) (count_over_time({service="omni-mcp-cloud"} |= "\"tool_call\"" | json event, tool, arg_names | event="tool_call" [7d]))

# calls of one tool that set one field
{service="omni-mcp-cloud"} |= "\"tool_call\"" | json | event="tool_call" | tool="updateAgent" |= "\"voice\""

# calls that sent keys the schema does not know
{service="omni-mcp-cloud"} |= "\"tool_call\"" | json | event="tool_call" | unknown_arg_count > 0
```

`arg_names` arrives as a JSON array; Loki's `json` parser flattens it to `arg_names_0`, `arg_names_1`, so to count
by single field use a line filter on the name (`|= "\"voice\""`) as above.

## Operate

- Verify in prod after a release: run the second query for the last hour and check a line has `arg_names` and
  no values.
- Revert: remove `**_arg_names(tool, arguments)` from the `tool_call` call in `dispatch_tool` and delete
  `_arg_names` and its test file; release as a `fix:`.
- Adding a field to any line: names and ids only, never tokens, API keys, prompts, phone numbers or request bodies
  (security baseline). Add a test that the value is absent from the logged line.

## Decisions

- 2026-12-12: log the client's declared app name and version on `mcp_request`, from `_meta` or `initialize`.
  Only a log field, no table, so a bad value can never fail a connection. `client_name` has no version, so
  it can't tell which app release a user runs.

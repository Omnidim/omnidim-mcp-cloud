# Public tool list

> **Read this when:** you change what `/mcp` answers without a token, add an MCP method, or a
> directory or scanner says it cannot see the tools.

## What it does

With `PUBLIC_TOOL_LIST=true`, a request with no `Authorization` header gets an answer for the
methods in `PUBLIC_ANSWERS` (`app/routes/mcp.py`): `initialize`, `ping`, the lists of tools,
prompts and resources, and the text of a resource. The server card and the docs already publish
the tools. Operator tools are never listed.

| Request with no token | Answer |
|---|---|
| `initialize`, `ping`, a list, `resources/read` | 200, the same for everyone |
| `tools/call`, the docs tools included | 401 with the sign-in challenge |
| Any request in the newest protocol (2026-07-28) | 401 with the sign-in challenge |

A token that is wrong, expired or revoked gets 401 on every method, so the app refreshes it.

The answer comes from `_answer_public`, which has no account and no database session. A new MCP
method stays behind sign-in until it is added to `PUBLIC_ANSWERS`. Add only a
method whose reply is the same for everyone.

## Verify

`uv run pytest tests/test_public_tool_list.py`. In prod, each answer logs `mcp_public_request`
with the method. It carries no person or app, and `mcp_request` does not count it.

## Turning it on and off

`PUBLIC_TOOL_LIST` is off by default. Set it to `true` and restart. Set it to `false` and restart
to put the lists back behind sign-in.

## Decisions

- 2026-12-25: the newest protocol signs in first. Claude, Claude Code and ChatGPT use it, and its
  401 is what makes them show the sign-in page when a person adds the server.
- 2026-12-25: `initialize` is open. Scanners stop when it answers 401 and never ask for the tools.
  An app on the older protocol, such as Cursor, connects first and signs in at its first tool.
- 2026-12-25: the sign-in server's metadata lists `protected_resources` (RFC 9728 section 4) with
  the one resource its tokens open. The REST API is not in it, because it takes API keys.

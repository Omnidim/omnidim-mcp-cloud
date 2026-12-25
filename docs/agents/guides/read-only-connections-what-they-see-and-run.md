# Read only connections

> **Read this when:** you touch OAuth scopes, the consent flow, the tools or fields a
> read only connection gets, or a regen adds a tool marked read only.

## What it does

A connection holds one scope: `omnidim:all` or `omnidim:read`. Two things keep an `omnidim:read`
connection read only:

- This server allows only the tools and fields below.
- The API refuses a change made with the connection's upstream key, because consent makes that
  key read only too. A connection approved before 2026-12-25 keeps its full access key until the
  person connects again, so for those this server is the only guard.

| App asks for | Consent offers | Person can grant |
|---|---|---|
| nothing, `omnidim:all`, or both scopes | full access, preselected | `omnidim:all` or `omnidim:read` |
| `omnidim:read` | read only | `omnidim:read` |
| nothing, registered with `omnidim:read` and not `omnidim:all` | read only | `omnidim:read` |

The token reply states the scope granted. Refresh copies it and ignores a `scope` parameter.
To change it, the person connects again.

For a read only connection:

- Only the tools in `READ_GRANT_TOOLS` (`app/read_grant.py`) are listed and run.
- `read_view` (`app/read_grant.py`) rewrites every API reply first, errors and `readPart` included:

| In the reply | Sent as |
|---|---|
| A tool call record (`function_call_data`, `tool_calls`) | its name, time, success and status only |
| `args`, `result`, `details`, `response`, `output`, `input`, `payload`, `ctx` and similar | `[redacted]` |
| A key that names a credential, headers or a webhook, in any spelling | `[redacted]` |
| A URL not on `docs.omnidim.io` or `omnidim.io`, also inside text or JSON in a string | `[redacted]` |
| On those hosts, a URL with a query, or a demo, recording, file or webhook path | `[redacted]` |
| Text nested too deep to check | `[redacted]` |
| `error` and `warning` of workflow runs and steps | `[redacted]` |
| A reply that is not JSON | the status code only |

Links, recordings, and what tools sent and received are left out, and so is the reason a workflow
run failed. Conversations appear as they happened, so a secret said in a call can appear. The same
holds for a secret written in a prompt. Encoded or disguised values are not detected.

Every pattern in `read_view` must stay linear: it runs on the shared event loop. Add the shape of
any new pattern to `HOSTILE` in `tests/test_read_only_grant.py`.

## When a tool or field is added

A new tool stays hidden from read only connections until it is in `READ_GRANT_TOOLS`. Before you
add it, confirm that the API answers it as a pure read: it changes nothing, spends nothing and
starts nothing. Then check its reply for credentials that `read_view` would pass: a
secret under a plain key name, or free text that carries one.

## Verify

`uv run pytest tests/test_read_only_grant.py`. In prod, a refused call logs `tool_call_denied`.

## Turning it on

`PUBLISH_READ_SCOPE` is off by default. While it is off, the metadata lists `omnidim:all` only
and a request for `omnidim:read` gets `invalid_scope`, so apps behave as before. Set it to
`true` and restart to offer the read only scope.

## Decisions

- 2026-12-25: a read only connection gets a read only upstream key, so a missed tool or field here
  cannot change an account. If consent cannot get such a key, it refuses the connection.
- 2026-12-23: `scopes_supported` lists `omnidim:all` first and `omnidim:read` second. Clients that
  get no `scope` in the 401 challenge ask for every listed scope, so a request for both counts
  as a full request.
- 2026-12-23: an allow list, not the `readOnlyHint` flag, so a regenerated tool fails closed.
- 2026-12-23: tool records are withheld whole and every unknown URL is withheld, because a list of
  exact key names is easy to leave incomplete.
- 2026-12-23: the new scope is published only when `PUBLISH_READ_SCOPE` is true, so this server
  can be released before the consent page.

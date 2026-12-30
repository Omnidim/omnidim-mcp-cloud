# Events: tell an AI app when a call or campaign finishes

> **Read this when:** you add or change an event, touch `app/services/events.py`, or an AI app missed a
> finished call, got one twice, or does not see our events.

## What it does

An AI app asks "anything new since last time?" and gets each finished call once. Before this, it had to read
the call log again and again and work out the new rows itself.

```mermaid
sequenceDiagram
    participant App as AI app
    participant MCP as mcp.omnidim.io
    participant API as OmniDimension API
    App->>MCP: events/poll, no cursor
    MCP-->>App: no events, cursor A
    Note over API: a call ends
    App->>MCP: events/poll, cursor A
    MCP->>API: listCallLogs
    MCP-->>App: call.finished, cursor B
```

This is the MCP Events extension, `io.modelcontextprotocol/events`. It is in Beta. `server/discover`
advertises it, so only clients on protocol 2026-07-28 or later see it. Our `delivery` is `poll` only.
Clients that take only webhooks (ChatGPT, for example) cannot use it yet.

| Event | Arguments | Read from |
|---|---|---|
| `call.finished` | `agent_id` (optional) | `listCallLogs` |
| `campaign.finished` | `bulk_call_id` | `getBulkCallLiveStatus` |

No payload carries a phone number or a transcript. The app reads those with `getCallLog`, which applies the
connection's own access rules.

## How a poll works

- **No state on the server.** The cursor holds it: a low mark, the call ids already handled above that mark,
  and the time of the poll. For a campaign, the cursor holds when it was first seen open.
- **A cursor works only with the arguments it was made for.** Another agent or campaign gets -32602.
- **A call saved late is still reported, within the last 100 ids.** Calls are not always saved in id order. The
  cursor remembers the last 100 handled ids, so a lower id that appears later still counts as new.
- **One poll reads at most 5 pages of 120 rows** and returns at most 100 events. `hasMore: true` means poll again now.
- **`truncated: true` means calls may be missing.** It is set when the backlog is over 600 rows, when the
  cursor is over 24 hours old, or when `maxAgeMs` dropped calls. The app then reads the call log itself.
- **`nextPollMs` is 30 seconds.**
- Chats and simulations are not calls, so they are left out.
- The same finish has the same `eventId`, so an app can drop a repeat after a retry.

## Limits to know

- A call can appear a few seconds before its details are saved. An event read in that gap can show
  duration 0 and an early status, and no second event corrects it. `getCallLog` has the final values.
- A call saved after more than 100 newer rows were already handled is not reported, and `truncated` stays
  false. Chats and simulations count as rows here. How often prod does this is not measured.
- An `agent_id` that this account does not have gives no events and no error, because the API only filters by it.
- A finish that starts and ends between two polls is not seen. A campaign already reported as finished, then
  restarted and finished again inside one interval, sends no second event.
- A small `maxEvents` costs more reads: each `hasMore` poll reads the waiting pages again.
- A campaign that had already finished at the first poll is not reported.

## Errors

| Code | Meaning |
|---|---|
| -32023 | No event has this name |
| -32602 | Bad arguments, a bad cursor, or a campaign that this account does not have |
| -32024 | The API answered 401 (the key was refused, so connect again) or 403 |
| -32000 | The API failed or sent a reply we cannot read |

## Add an event

1. Add its argument and payload models and an entry in `EVENTS` (`app/services/events.py`).
2. Set `tool` to the tool it reads from. The poll is refused when the connection may not run that tool.
3. If read only connections need it, check that the tool is in `READ_GRANT_TOOLS`.
4. Add tests in `tests/test_mcp_events.py`, then a row in the table above.

## Verify and revert

- Tests: `uv run pytest tests/test_mcp_events.py`.
- In prod, each poll writes one `event_poll` line, and an error status from the API adds `event_upstream_error`. See
  [the log guide](mcp-usage-logs-request-and-tool-call-log-lines-and-how-to-read-them.md).
- To turn it off, remove `EVENTS_EXTENSION` from `_discover` and the two methods from `_HANDLERS` in
  `app/routes/mcp.py`. Nothing is stored, so there is no data to clean up.

## Decisions

- 2026-12-30: the cursor remembers 100 ids, not more. A longer memory makes every quiet poll read more pages.
- 2026-12-30: an unknown campaign is -32602, not "poll again later". The API answers it with HTTP 200 and
  `"status": "No Record Found"`, so `fetch_payload` checks that text too.
- 2026-12-30: `event_upstream_error` logs the status and never the body, because call rows hold phone numbers.
- 2026-12-30: polling first, webhooks later. Polling needs no table, no stored secret and no outgoing requests.
- 2026-12-30: the cursor carries the state, because app servers here are stateless.
- 2026-12-30: payloads leave out phone numbers and transcripts, so an event never shows more than the tools do.
- 2026-12-30: events stay behind sign-in and out of `PUBLIC_ANSWERS`.
- 2026-12-30: an event poll writes `event_poll`, not `tool_call`, so background polling does not count as tool use.

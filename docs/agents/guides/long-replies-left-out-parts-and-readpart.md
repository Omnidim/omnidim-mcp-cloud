# Long replies: left-out parts and readPart

> **Read this when:** a tool reply is over the size limit, a reply shows `[left out: ...]`, you change `_trim`, `read_part` or the `readPart` tool, or someone asks why an agent saw only part of a prompt, transcript or list.

All guides: [README.md](README.md).

## What a client gets

A tool reply goes back whole when its JSON is at most `MAX_LIST_CHARS` (25,000 characters). Nothing below runs for those replies, so they are byte for byte what the API returned, after secret redaction and the carrier name swap (a row with a `carrier_label` shows it in `number_provider` and `call_service` too).

A reply over the limit is fitted in this order, in `_trim` (`app/services/dispatcher.py`):

1. **Turn detail.** Call logs drop `interactions` first. The note says `call_conversation` holds the transcript and names the part `readPart` reads the turns from (`/call_log_data/<row>/interactions`, `/records/<row>/interactions` or `/interactions`).
2. **Rows.** A list reply keeps fewer rows and says which `pagesize` reads every row. It drops the `next_cursor`, so the next page cannot skip the cut rows.
3. **Values left out whole.** When one record (or one row) is still too big, the longest text values are swapped, one at a time, for a placeholder until the reply fits. Then, if needed, the largest lists and objects. A placeholder looks like this:

   ```
   [left out: 4,815 chars. Read it with readPart, part "/context_breakdown/4/context_body"]
   ```

   No text is ever cut inside. Each value is either whole or left out with its JSON Pointer. A reply made of many small values that still does not fit says so and points to `readPart` with part `""`.

## readPart

`readPart { tool, arguments, part, offset }` calls the named read tool again with the same arguments and returns only the value at `part` (a JSON Pointer, `""` for the whole reply):

- A value that fits comes back whole: `{"part", "value"}`.
- Long text comes in ranges: `{"part", "value", "range": {"from", "to", "total"}, "next_offset"}`. Call again with `next_offset` until it is absent.
- A long list comes in whole items, the same way. An item too big for a reply on its own comes back with its long values left out, or as one placeholder.
- A large object comes back with its own long values left out, each with its full pointer. If that still does not fit (many small values), it comes in key ranges.
- An offset past the end is an error, not an empty value.

It runs API read tools only: the router refuses a tool that is not generated from the spec (`readGuide`, `readDoc`, the connect tools, `readPart` itself), the read-only endpoint applies its own rules to the inner tool, and the dispatcher refuses any method other than GET. `validateWorkflow` is read-only but sends POST, so `readPart` does not run it.

## Writes that carry a placeholder are refused

Every non-GET tool call is scanned after its arguments are decoded (a JSON string for an object or list field is decoded first), just before it is sent. Text that is itself JSON is decoded and scanned too, at any depth, so an escaped bracket or a marker inside encoded text is caught. If any value holds a placeholder (`[left out: ...`), ends with the old cut marker (`...[truncated N chars]`), or is the old list marker, the call is not sent, and the agent is told to read the full value with `readPart` first. This stops an agent from saving a shortened copy over a real prompt. Plain text such as "the line was [truncated]", or the old marker in the middle of a sentence, still goes through.

## Logs

`tool_result` carries `trimmed` (`turn_detail`, `rows`, `parts_left_out`, `too_large`, or null) and `full_chars`. `tool_call` carries `read_part` (true when the call came through `readPart`). A refused write logs outcome `placeholder_refused`. Fields are in [the logs guide](mcp-usage-logs-request-and-tool-call-log-lines-and-how-to-read-them.md).

## Verify in prod

1. Call `getAgent` on an agent whose prompt is over 25,000 characters. The reply holds placeholders, and no value ends in `...[truncated`.
2. Call `readPart` with one placeholder's part. The value matches the agent's section in the dashboard.
3. In Loki: `{service="omni-mcp-cloud"} | json | event="tool_result" | trimmed!=""` counts shortened replies per tool.

Revert: roll back the release. Clients then get cut text again, and the write check goes with it.

## Decisions

- 2026-12-17: A row with a `carrier_label` shows that name in `number_provider` and `call_service`, so an assistant uses the same carrier name as the number shop. The swap sits in `_redact`, so full replies and `readPart` agree. A row with no label keeps its provider. Revert: remove `_with_shop_name`.
- 2026-12-10: The refusal also tells the agent that saved text already ending in the old marker was cut by an earlier edit, so the agent rewrites that part instead of resending it. Prompts damaged before this change hit this.
- 2026-12-10: The old cut marker is refused only at the end of a value, where the old code put it, so a prompt that quotes it mid-sentence still saves. The new placeholder is refused anywhere, because no real prompt holds that exact text.
- 2026-12-10: When even leaving values out cannot fit a part, it comes in ranges (characters, items or keys) instead of an empty value, so every byte stays reachable.
- 2026-12-10: Values are left out whole with a pointer, never cut inside. A cut prompt section was saved back over a real agent (omni-odoo #3027), and a value that is either whole or clearly absent cannot be mistaken for the real text.
- 2026-12-10: One `readPart` tool reads any part of any read tool's reply, instead of a new argument on every read tool. It keeps the tool list short (#54) and works for agents, call logs and every future read tool with no per-tool code.
- 2026-12-10: Text values are left out before lists and objects, largest first, so a reply keeps as many whole small values (ids, settings, short sections) as it can.
- 2026-12-10: The write check matches only the exact placeholder and old cut-marker formats, so no real prompt text is refused.
- 2026-12-10: The 25,000-character limit stays. AI clients cap tool replies, and the API's own reply shape (views and parts) comes from omni-odoo #3027 with the generated spec.

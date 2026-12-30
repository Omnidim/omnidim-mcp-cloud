# Compact tool list

> **Read this when:** you change `/mcp/compact`, `app/compact_tools.py`, which tools are listed
> directly, or a tool's hints, or someone asks why an app shows only a few tools.

## What it does

`/mcp/compact` serves the same tools, account and permissions as `/mcp`, with a short list. `/mcp`
and `/mcp/readonly` are unchanged.

| Listed | What it is for |
|---|---|
| Every tool that only reads, and the changes in `LISTED_CHANGES` | Called directly. Wrong inputs are refused, as below |
| `findTool` | Finds any other tool by what the user wants, or by exact name, and returns its inputs |
| `runChangeTool` | Runs a tool that creates or edits |
| `runSensitiveTool` | Runs a tool that can contact people, spend money or delete |

- `_risk` picks the runner from the tool's own hints and HTTP methods: open world, a `DELETE` in any
  action, or a name that starts with `delete` makes it sensitive. So does a place in
  `_SENSITIVE_IN_EFFECT`, for a tool whose hints do not show that it can contact people, spend
  money or lose something later. A runner refuses a tool with more risk than its own and names the
  right one.
- A tool that is not listed runs only through its runner, so the app always asks for the right risk.
- A missing, unlisted, misplaced or wrong input runs nothing. The reply names the problem and shows
  the inputs. For a tool with an `action`, it shows the inputs of that action only.
- `readPart` is the exception. It only reads, and the inputs it repeats for the inner tool are
  renamed or left out with a [note](inputs-a-tool-does-not-list-and-the-note-in-the-reply.md), as on `/mcp`.
- A whole number or a true or false sent as text is converted, and so is a number sent for a text
  id. A number sent for a phone number is refused, because it may lack the country code. A value
  inside another input is not converted.
- An empty (`null`) input of a read is left out. In a change it is refused, because it may mean
  "clear this".
- `findTool` and the runners see only what the connection may use: read only connections and operator
  tools follow the same checks as `/mcp`.
- Tool names from before a merge still run through a runner.
- It needs a sign-in for every method, also when `PUBLIC_TOOL_LIST` is on.

## When a tool is added

Nothing to do: a tool that reads is listed, and a change joins the runner that its hints give. Check
that its hints are right, because they decide what an "always allow" in the app covers.
`editWorkflow` must stay in `LISTED_CHANGES`: the workflow canvas calls it by name.

`findTool` returns five matches and the names of the next eight. It leaves out inputs that do not fit
in `MAX_SCHEMA_CHARS`; an exact name always returns them, with
the names of tools close to it.

`createAgent` and `updateAgent` are the longest tools and must stay in the list. When they were
behind a runner, a small model skipped the search, left out the caller lookup and said it was set.

If `findTool` misses a common phrase, add the phrase to `test_a_plain_request_finds_its_tool`, then
a word pair to `_SAME_WORD`.

## Verify

`uv run pytest tests/test_mcp_compact.py`. In prod, `mcp_request` carries `compact: true`. A search logs
`tool_search` with the tools found, never the words searched. A refused call logs `tool_refused`.
An error on this address logs its code without its message, because the message can repeat what the
caller typed.

## Turning it off

Nobody is moved to this address. An app that connected it goes back by connecting `/mcp`.

## Decisions

- 2026-12-30: a separate address, not a switch on `/mcp`, so no connected app changes.
- 2026-12-30: two runners, because one "always allow" must not cover both an edit and a purchase,
  a call or a delete.
- 2026-12-30: every read is listed. With reads behind a runner, the list was half as long, but a
  small model answered from the reads it saw and never looked for the better one.
- 2026-12-30: tool names go in the runner's `enum`, not in a description, because some apps cut
  long descriptions. The description of `tool` adds the actions inside tools such as
  `bulkCallActions`: without them, models did not find the report fields of a campaign.
- 2026-12-30: wrong inputs are refused here. `/mcp` still runs the call and says in a
  [note](inputs-a-tool-does-not-list-and-the-note-in-the-reply.md) what it renamed, left out or
  sent as is. This address has no users yet, so refusing breaks nobody.

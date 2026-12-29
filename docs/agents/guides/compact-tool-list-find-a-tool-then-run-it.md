# Compact tool list

> **Read this when:** you change `/mcp/compact`, `app/compact_tools.py`, which tools are listed
> directly, or a tool's hints, or someone asks why an app shows only a few tools.

## What it does

`/mcp/compact` serves the same tools, account and permissions as `/mcp`, with a short list. `/mcp`
and `/mcp/readonly` are unchanged.

| Listed | What it is for |
|---|---|
| The tools in `EVERYDAY_TOOLS` | Called directly, the same as on `/mcp` |
| `findTool` | Finds a tool by what the user wants, or by exact name, and returns its inputs |
| `runReadTool` | Runs a tool that only reads |
| `runChangeTool` | Runs a tool that creates or edits |
| `runSensitiveTool` | Runs a tool that can contact people, spend money or delete |

- `_risk` picks the runner from the tool's own hints and HTTP methods: open world, a `DELETE` in any
  action, or a name that starts with `delete` makes it sensitive. So does a place in
  `_SENSITIVE_IN_EFFECT`, for a tool whose hints do not show that it can contact people, spend
  money or lose something later. A runner refuses
  a tool with more risk than its own and names the right one.
- A tool that is not listed runs only through its runner, so the app always asks for the right risk.
- A missing, unlisted, misplaced or wrong input runs nothing. The reply names the problem and shows
  the inputs. For a tool with an `action`, it shows the inputs of that action only.
- A whole number or a true or false sent as text is converted, but not one inside another input. An empty (`null`) input of a read is left
  out. In a change it is refused, because it may mean "clear this".
- `findTool` and the runners see only what the connection may use: read only connections and operator
  tools follow the same checks as `/mcp`.
- Tool names from before a merge still run through a runner.
- It needs a sign-in for every method, also when `PUBLIC_TOOL_LIST` is on.

## When a tool is added

Nothing to do: it joins the runner that its hints give. Check that its hints are right, because
they decide what an "always allow" in the app covers. `CANVAS_TOOLS` must stay listed: the
workflow canvas calls them by name. `readPart` must stay there too,
because shortened replies name it.

`findTool` returns five matches and the names of the next eight. It leaves out inputs that do not fit
in `MAX_SCHEMA_CHARS`; an exact name always returns them.

`createAgent` and `updateAgent` make up more than half of the list and must stay in it. When they
were behind a runner, a small model skipped the search, left out the caller lookup and said it was
set.

If `findTool` misses a common phrase, add the phrase to `test_a_plain_request_finds_its_tool`, then
a word pair to `_SAME_WORD`.

## Verify

`uv run pytest tests/test_mcp_compact.py`. In prod, `mcp_request` carries `compact: true`. A search logs
`tool_search` with the tools found, never the words searched. A refused call logs `tool_refused`.

## Turning it off

Nobody is moved to this address. An app that connected it goes back by connecting `/mcp`.

## Decisions

- 2026-12-30: a separate address, not a switch on `/mcp`, so no connected app changes.
- 2026-12-30: three runners, because one "always allow" must not cover both an edit and a purchase,
  a call or a delete.
- 2026-12-30: tool names go in the runner's `enum`, not in a description, because some apps cut
  long descriptions.
- 2026-12-30: wrong inputs are refused here, while `/mcp` still passes unlisted ones on. This
  address has no users yet, so refusing breaks nobody.

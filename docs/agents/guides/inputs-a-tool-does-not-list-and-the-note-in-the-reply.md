# Inputs a tool does not list, and the note in the reply

> **Read this when:** a reply holds `_input_note`, an agent says a filter did nothing, you change `check_inputs` in `app/services/input_notes.py`, or you change how `_split_args` or `_pick_action` route arguments.

All guides: [README.md](README.md).

## What happens to each input

| Call | Input the tool does not list | Note |
|---|---|---|
| Read (GET), a different spelling of a listed name (`agent_id` for `agentid`, `PageSize` for `pagesize`) | Renamed and sent | `Read agent_id as agentid.` |
| Read (GET), any other name | Not sent | `Ignored, not sent: date_form (did you mean date_from?).` |
| Write | Sent in the body as it came. The API may accept or ignore it | `Not listed for dispatchCall, sent as is, ...` |
| Action tool, an input that belongs to another action | Not sent | `Ignored, not sent: agent_id.` |
| A tool whose body is a bare list | Not sent | `Ignored, not sent: ...` |
| `user_id` on a tool that does not list it | Not sent | `Ignored, not sent: user_id.` |

A different spelling means the two names match after removing case, `_` and `-`. It is renamed only when all of these hold:

- the tool call is a GET;
- the listed name was not also sent;
- only one sent name maps to it;
- the value fits the listed type. A name such as `"Front desk"` for a numeric id is not renamed, so the call does not start failing.

Header inputs match in any case, as before.

## Where the note goes

- The reply is a JSON object: `_input_note` is its first key. The rest of the object is unchanged.
- The reply is a JSON list: the list is unchanged and the note is a second text block.
- No input was ignored or renamed: the reply is unchanged.
- The call raises a JSON-RPC error before it is sent (a missing required input, an unknown action): no note. The error already names the listed input.

When a note on a write comes with a successful reply, it also says not to send the call again.

The note holds input names and never values. It is not logged: `tool_call` still counts unknown names in `unknown_arg_count` and does not name them.

No tool declares an `outputSchema`, so an added key does not break reply validation.

`readGuide`, `searchDocs`, `readDoc`, the connect tools and `readPart`'s own arguments do not get a note.

## Verify in prod

Call `listCallLogs` with `agent_id`. The reply starts with `_input_note` and holds only that agent's calls.

Revert: remove the `_with_input_note` and `check_inputs` calls in `dispatch_tool`, then release as a `fix:`.

## Decisions

- 2026-12-29: A raised error gets no note, because `mcp_error` logs the error message and a name the caller made up can carry personal data.
- 2026-12-29: Only reads rename an input. A renamed input on a write could change what the call does.
- 2026-12-29: Writes keep sending unlisted inputs. The API can accept names the tool does not list, so removing them would break calls that work.
- 2026-12-29: The note is a key in the reply, not only a second block, because some clients show the model the first block alone.

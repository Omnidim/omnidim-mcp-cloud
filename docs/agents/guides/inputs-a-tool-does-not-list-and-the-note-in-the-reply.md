# Inputs a tool does not list, and the note in the reply

> **Read this when:** a reply holds `_input_note`, an agent says a filter did nothing, you change `rename_inputs` or `input_note` in `app/services/input_notes.py`, or you change how `_split_args` or `_pick_action` route arguments.

All guides: [README.md](README.md).

## What happens to each input

This is for `/mcp` and `/mcp/readonly`. [`/mcp/compact`](compact-tool-list-find-a-tool-then-run-it.md) refuses an input the tool does not list and sends nothing, so its replies carry a note only through `readPart`.

| Call | Input the tool does not list | Note |
|---|---|---|
| Read (GET), a different spelling of a number or yes/no input the API cannot refuse | Renamed and sent | `Read agent_id as agentid.` |
| Read (GET), anything else | Not sent | `Ignored, not sent: date_form (did you mean date_from?).` |
| Write | Sent in the body as it came. The API may accept or ignore it | `Not listed for dispatchCall, sent as is, ...` |
| Action tool, an input that belongs to another action | Not sent | `Ignored, not sent: agent_id.` |
| A tool whose body is a bare list | Not sent | `Ignored, not sent: ...` |
| `user_id` on a tool that does not list it | Not sent, never gets a suggestion | `Ignored, not sent: user_id.` |

What counts as sent comes from the built request (path, query, headers, body), not from a second set of rules. A header input in any case counts as sent and is never reported.

## When a read renames an input

The two names match after removing case, `_` and `-`, and all of these hold:

- the tool call is a GET;
- the target is a path id, or is listed for this tool in `_RENAMABLE`;
- the listed name was not also sent, and only one sent name maps to it;
- the value is a whole number (or digits) for a number input, or `true`/`false` for a yes/no input;
- a number is within the spec's `minimum`, `maximum` and `enum`. Without a `minimum` it must be at least 1. Without a `maximum`, `page` and `pageno` stop at 10,000 and other numbers at 2,147,483,647.

Text, dates, lists and objects are never renamed.

`_RENAMABLE` is an allow list. A new tool or input gets suggestions only until someone reads its API handler and adds it. Left out on purpose, because the API can refuse them next to other inputs or for an unknown id: `min_duration`, `max_duration` (`listCallLogs`), `after` (`listWhatsappMessages`), `phone_number_id` (`listWhatsappCampaigns`), `depends` (`listWorkflowFieldOptions`). Also left out: `pageno` and `pagesize` on `listIntegrations`, because that API returns every row when neither is sent, so a rename would hide rows.

A renamed id that does not exist is not refused: `listCallLogs` answers with an empty `call_log_data` and `total_records` 0.

## What the note shows

- A sent name is shown only when it starts with a letter or `_`, holds letters, digits, `_`, `.` and `-`, and is at most 60 characters. Other names are counted: `2 inputs with unusual names`.
- At most 20 names are shown, then `N more`.
- The tool's inputs are listed when a name has no suggestion.
- No values.

## Where the note goes

- The reply is a JSON object: `_input_note` is its first key. The rest of the object is unchanged.
- The reply is a JSON list: the list is unchanged and the note is a second text block.
- No input was ignored or renamed: the reply is unchanged.
- The call raises a JSON-RPC error before it is sent (a missing required input, an unknown action): no note.

When a note on a write comes with a successful reply, it also says: `This call already went through. Check its result before you send it again.`

If building or adding the note raises, the reply goes back without it, and the log line `input_note_failed` holds the tool and the error type, with no message and no names.

The note is not logged: `tool_call` still counts unknown names in `unknown_arg_count` and does not name them.

No tool declares an `outputSchema`, so an added key does not break reply validation.

`readGuide`, `searchDocs`, `readDoc`, the connect tools and `readPart`'s own arguments do not get a note.

## Verify in prod

On `/mcp`, call `listCallLogs` with `agent_id`. The reply starts with `_input_note` and holds only that agent's calls.

Revert: remove the `_with_input_note` and `_renamed_inputs` calls in `dispatch_tool`, then release as a `fix:`.

## Decisions

- 2026-12-29: Renaming is limited to an allow list of numbers and yes/no inputs. Renaming text, dates or large page sizes turned working calls into API errors.
- 2026-12-29: Only usual names are echoed, so a name cannot break the reply or carry text or a phone number into it.
- 2026-12-29: A raised error gets no note, because `mcp_error` logs the error message and a name the caller made up can carry personal data.
- 2026-12-29: Only reads rename an input. A renamed input on a write could change what the call does.
- 2026-12-29: Writes keep sending unlisted inputs. The API can accept names the tool does not list, so removing them would break calls that work.
- 2026-12-29: The note is a key in the reply, not only a second block, because some clients show the model the first block alone.

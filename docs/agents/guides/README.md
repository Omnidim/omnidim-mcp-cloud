# Guides

How-it-works guides for this repo, one file per area. The file name says what each covers. They
used to be Claude Code skills under `.claude/skills/`; as plain docs they are read when a task
needs them instead of loading into every session, and people can read them too.

**Before you change code or answer a question about this repo, scan this table and read every
guide whose "Read it when" matches the task.** A guide with a folder of the same name keeps its
longer references and scripts there.

Each guide also keeps the decisions for its area in a `## Decisions` section. When code
changes, its guide changes in the same PR; the full rule is in AGENTS.md ("Guides").

| Guide | Read it when |
|---|---|
| [mcp-usage-logs-request-and-tool-call-log-lines-and-how-to-read-them](mcp-usage-logs-request-and-tool-call-log-lines-and-how-to-read-them.md) | The structured log lines omnidim-mcp-cloud writes for every MCP request and tool call (mcp_request, tool_call, tool_result, mcp_error, OAuth events, npm telemetry) and how to read them in Grafana Loki. Use when asked what MCP users do, which tools or arguments they use, MCP usage, tracking, analytics, "arg_names", "which fields do users send", a failing tool, or when adding or changing a log field in app/services/dispatcher.py or app/routes/mcp.py. |
| [long-replies-left-out-parts-and-readpart](long-replies-left-out-parts-and-readpart.md) | A tool reply is over 25,000 characters or shows `[left out: ...]`, you change `_trim`, `read_part` or the `readPart` tool, or someone asks why an agent saw only part of a prompt, transcript or list. Also why a write was refused for holding a placeholder. |
| [server-icon-and-favicon](server-icon-and-favicon.md) | An MCP client shows no logo or an old logo for OmniDimension, or you change `app/routes/icons.py`, `app/static/` or `serverInfo`. Says which clients read what, and why Claude uses the favicon of omnidim.io instead. |
| [read-only-connections-what-they-see-and-run](read-only-connections-what-they-see-and-run.md) | You touch OAuth scopes, the consent flow, what a read only connection lists or receives, or a regen adds a tool marked read only. |
| [public-tool-list-what-opens-without-sign-in](public-tool-list-what-opens-without-sign-in.md) | You change what `/mcp` answers without a token, add an MCP method, or a directory or scanner says it cannot see the tools. |
| [compact-tool-list-find-a-tool-then-run-it](compact-tool-list-find-a-tool-then-run-it.md) | You change `/mcp/compact`, `app/compact_tools.py`, which tools are listed directly or a tool's hints, or someone asks why an app shows only a few tools. |
| [inputs-a-tool-does-not-list-and-the-note-in-the-reply](inputs-a-tool-does-not-list-and-the-note-in-the-reply.md) | A reply holds `_input_note`, an agent says a filter did nothing, or you change how tool arguments are routed. |
| [events-tell-an-ai-app-when-a-call-or-campaign-finishes](events-tell-an-ai-app-when-a-call-or-campaign-finishes.md) | You add or change an MCP event, touch `app/services/events.py`, or an AI app missed a finished call, got one twice, or does not see our events. |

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

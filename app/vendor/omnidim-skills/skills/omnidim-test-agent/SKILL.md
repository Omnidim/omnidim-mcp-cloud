---
name: omnidim-test-agent
description: "Test an OmniDimension agent by text chat before it takes calls: plan scenarios from the agent's own tools, play the caller, make tools succeed or fail on purpose, judge each chat on what the agent did, and fix the agent only with the user's approval. Use when the user asks to test, QA, check or stress-test an OmniDimension agent, its guardrails, its tone, or how it handles a failing tool."
---

# Test an OmniDimension agent by chat

If the OmniDimension tools are missing, connect the server: https://docs.omnidim.io/docs/mcp. If a field, error or feature is unclear, call `searchDocs` before guessing.

Read the playbook for the task and follow its steps in order. Fill each placeholder in quotes, parentheses or angle brackets from the user's request. Where a playbook names a playbook in the table below, open its file. Where it names any other playbook or an `omnidim://` guide, read it with the `readGuide` tool.

| Task | Playbook | Name |
|---|---|---|
| Test an agent with scripted chats, judge them, and fix it with the user's approval | [test-agent.md](test-agent.md) | `test_agent` |

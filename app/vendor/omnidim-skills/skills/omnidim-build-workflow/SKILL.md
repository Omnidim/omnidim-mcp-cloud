---
name: omnidim-build-workflow
description: "Build an OmniDimension automation workflow from a plain-language goal: pick the trigger and nodes, wire them, validate, test with consent, then publish. Use when the user wants an OmniDimension workflow to act after a call or another OmniDimension event."
---

# Build an OmniDimension workflow

If the OmniDimension tools are missing, connect the server: https://docs.omnidim.io/docs/mcp. If a field, error or feature is unclear, call `searchDocs` before guessing.

Read the playbook for the task and follow its steps in order. Fill each placeholder in quotes, parentheses or angle brackets from the user's request. Where a playbook names a playbook in the table below, open its file. Where it names any other playbook or an `omnidim://` guide, read it with the `readGuide` tool.

| Task | Playbook | Name |
|---|---|---|
| Build, test and publish an automation workflow | [build-workflow.md](build-workflow.md) | `build_workflow` |

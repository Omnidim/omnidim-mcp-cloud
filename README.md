# OmniDimension hosted MCP server

[![Release](https://img.shields.io/github/v/release/Omnidim/omnidim-mcp-cloud)](https://github.com/Omnidim/omnidim-mcp-cloud/releases)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache_2.0-blue)](./LICENSE)
[![OmniDimension MCP connector on Glama](https://glama.ai/mcp/connectors/io.github.Omnidim/omnidim-mcp-server/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.Omnidim/omnidim-mcp-server)

The hosted [Model Context Protocol](https://modelcontextprotocol.io) server for [OmniDimension](https://omnidim.io), at `https://mcp.omnidim.io/mcp`. Connect Claude, ChatGPT, Grok Build or any MCP client to build and deploy voice AI agents, make calls, and run call campaigns, workflows and WhatsApp in your account.

You sign in with your OmniDimension account in the browser, so you need no API key.

## Connect

[![Install in Grok Build](https://cursor.com/deeplink/mcp-install-dark.svg)](https://cursor.com/en/install-mcp?name=omnidim&config=eyJ1cmwiOiJodHRwczovL21jcC5vbW5pZGltLmlvL21jcCJ9)
[![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_omnidim-0098FF?logo=visualstudiocode&logoColor=white)](https://insiders.vscode.dev/redirect/mcp/install?name=omnidim&config=%7B%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A%2F%2Fmcp.omnidim.io%2Fmcp%22%7D)

Claude Code, with the server and the [OmniDimension skills](https://github.com/Omnidim/skills) in one step:

```bash
claude plugin install omnidim --marketplace Omnidim/skills
```

Codex:

```bash
codex mcp add omnidim --url https://mcp.omnidim.io/mcp
```

| Client | Setup |
|---|---|
| Claude Desktop, Claude.ai | Settings, Connectors, Add custom connector, then paste `https://mcp.omnidim.io/mcp`. [Claude guide](https://docs.omnidim.io/docs/mcp/connect/claude-desktop) |
| ChatGPT | Add `https://mcp.omnidim.io/mcp` as a custom connector. [MCP overview](https://docs.omnidim.io/docs/mcp) |
| Claude Code | Run the command above, then `/mcp` to sign in. [Claude Code guide](https://docs.omnidim.io/docs/mcp/connect/claude-code) |
| Codex | Install OmniDimension from the [plugin directory](https://chatgpt.com/plugins/plugin_asdk_app_6b06efbef0008191886ffe2fec7d1d86): type `/plugins` in the CLI, or open Plugins in the app. For the server only, run the command above, then `codex mcp login omnidim`. [Codex guide](https://docs.omnidim.io/docs/mcp/connect/codex) |
| Grok Build (formerly Cursor) | The button above, or the [Grok Build guide](https://docs.omnidim.io/docs/mcp/connect/grok-build) |
| VS Code | The button above, or the [VS Code guide](https://docs.omnidim.io/docs/mcp/connect/vscode) |
| Windsurf | [Windsurf guide](https://docs.omnidim.io/docs/mcp/connect/windsurf) |
| Any other MCP client | Add `https://mcp.omnidim.io/mcp` as a remote server |

To give an agent read access only, connect `https://mcp.omnidim.io/mcp/readonly` instead. It lists only the tools that read data (agents, call logs, campaigns, numbers) and refuses any tool that changes data or places a call.

On the first tool call, your client opens the OmniDimension sign-in in your browser. Approve it, and the client stores its own token. To revoke access, remove the connector in your client or at [omnidim.io/api-management](https://omnidim.io/api-management).

Want a local server that runs with an API key instead? Use [`@omnidim-ai/mcp-server`](https://github.com/Omnidim/omnidim-mcp-server). It has the same tools.

## Let your coding assistant read the docs

To answer questions from the docs with no sign-in, add Docs MCP too. It lets a coding assistant search the OmniDimension docs and API reference and find the right API call.

```bash
claude mcp add --transport http omnidim-docs https://docs.omnidim.io/mcp --scope user
```

For every other client, see the [Docs MCP guide](https://docs.omnidim.io/docs/mcp/docs-server).

## Try these prompts

- "What agents do I have, and which phone numbers are attached to them?"
- "Build a receptionist agent for a plumbing company that books repair visits, then give it a phone number."
- "Call +15550100 with my receptionist agent and show me the transcript when the call ends."
- "Start a campaign that calls the contacts in this CSV, 5 calls at a time, between 10 AM and 6 PM."
- "After each call, sort it into booked, callback or not interested, and post the booked ones to Slack."
- "Which calls failed yesterday, and why?"

The server also ships prompts for common jobs (`provision_agent`, `build_outbound_campaign`, `build_workflow`, `audit_calls`, `restore_agent_version`, `book_demo`) and guide resources under `omnidim://guide/` and `omnidim://reference/`.

## Tools

Your client asks you to confirm before a tool that places a call, sends a message, spends money or deletes something.

| Area | What your agent can do | Tools |
|---|---|---|
| Agents | Build, edit, version and publish voice agents, share demo links, read what they remember about callers, and set what happens after each call | 16 |
| Calls | Place a call, read call logs, transcripts and call events | 4 |
| Call campaigns | Create, start, pace and retry bulk call campaigns | 15 |
| Phone numbers | Search, buy and attach numbers, link you to connect your own (Twilio, Exotel, SIP, WhatsApp), and see released ones | 8 |
| Workflows | Build, test and publish post-call workflows, and cancel their runs | 17 |
| Knowledge base | Upload files and attach them to agents | 4 |
| Voices and providers | Pick voices, models and providers, and manage cloned voices | 8 |
| Integrations | Connect agents to your APIs and apps, link you to sign in to Calendly, Google Sheets and other apps, and pick the Calendly event type the agent books | 8 |
| WhatsApp | Numbers and their settings, templates, conversations, campaigns and insights | 27 |
| Test chats | Chat with an agent by text to test it: tools answer with results you script, and you get the transcript and extracted variables back | 4 |
| Docs | Search and read [docs.omnidim.io](https://docs.omnidim.io) and the step-by-step playbooks, with no access to your account | 3 |
| Account and demo | Check your balance, its history, payments, plan, referrals and support cases, start a web call session and book a demo | 11 |
| Long replies | Read any value of a long reply in full, such as one prompt section or one call's turns | 1 |

<details>
<summary>All tool names</summary>

| Group | Tools |
|---|---|
| Agents | `listAgents`, `createAgent`, `getAgent`, `updateAgent`, `deleteAgent`, `listPostCallActions`, `addPostCallAction`, `deletePostCallAction`, `updatePostCallAction`, `listAgentVersions`, `createAgentVersion`, `diffAgentVersion`, `agentVersionActions`, `createAgentDemoLink`, `listMemoryCallers`, `getMemoryCaller` |
| Calls | `dispatchCall`, `listCallLogs`, `getCallLog`, `getCallEvents` |
| Bulk calls | `fetchBulkCalls`, `createBulkCall`, `addBulkCallContact`, `getBulkCall`, `bulkCallActions`, `listBulkCallLines`, `listBulkCallNumbers`, `addBulkCallNumber`, `setBulkCallNumberActive`, `addBulkCallContacts`, `setBulkCallConcurrency`, `setBulkCallRotation`, `retryBulkCall`, `setBulkCallDailyTimeControl`, `getBulkCallLiveStatus` |
| Phone numbers | `listPhoneNumbers`, `searchPhoneNumbers`, `purchasePhoneNumber`, `releasePhoneNumber`, `setPhoneNumberAutoRenew`, `phoneNumberAgentActions`, `connectPhoneNumber`, `listReleasedPhoneNumbers` |
| WhatsApp | `listWhatsappNumbers`, `getWhatsappNumber`, `getWhatsappNumberSettings`, `whatsappNumberActions`, `listWhatsappBlockedContacts`, `getWhatsappNumberInsights`, `listWhatsappTemplates`, `syncWhatsappTemplates`, `createWhatsappTemplate`, `deleteWhatsappTemplate`, `getWhatsappCalling`, `setWhatsappCalling`, `listWhatsappConversations`, `getWhatsappConversation`, `whatsappConversationActions`, `listWhatsappMessages`, `sendWhatsappMessage`, `getWhatsappMessage`, `listWhatsappOptOuts`, `addWhatsappOptOut`, `liftWhatsappOptOut`, `listWhatsappCampaigns`, `createWhatsappCampaign`, `getWhatsappCampaign`, `listWhatsappCampaignContacts`, `addWhatsappCampaignContacts`, `whatsappCampaignActions` |
| Knowledge base | `listKnowledgeBaseFiles`, `uploadKnowledgeBaseFile`, `agentKnowledgeBaseActions`, `deleteKnowledgeBaseFile` |
| Workflows | `listWorkflows`, `createWorkflow`, `getWorkflow`, `editWorkflow`, `validateWorkflow`, `publishWorkflow`, `activateWorkflow`, `deactivateWorkflow`, `testWorkflow`, `listWorkflowExecutions`, `getWorkflowExecution`, `listWorkflowNodeTypes`, `getWorkflowNodeType`, `listWorkflowFieldOptions`, `deleteWorkflow`, `showWorkflow`, `cancelWorkflowExecutions` |
| Voice cloning | `listClonedVoices`, `getClonedVoice`, `deleteClonedVoice`, `updateClonedVoice`, `regenerateClonedVoiceSample` |
| Integrations | `listIntegrations`, `getIntegration`, `createCustomApiIntegration`, `listAgentIntegrations`, `agentIntegrationActions`, `connectIntegration`, `listCalendlyEventTypes`, `updateCalendlyIntegration` |
| Providers | `listProviders`, `listVoices`, `getVoice` |
| Account | `getAccountBalance`, `getBalanceHistory`, `listPayments`, `getPlanAndAddons`, `getReferrals` |
| Support | `listSupportCases`, `getSupportCase` |
| Sessions | `createSession` |
| Test chats | `createChatSession`, `sendChatMessage`, `endChatSession`, `getChatSession` |
| Demo | `getDemoQuestions`, `requestDemo`, `bookDemo` |
| Docs | `searchDocs`, `readDoc`, `readGuide` |
| Long replies | `readPart` |

</details>

## Privacy

What the server stores and how to disconnect: [MCP privacy](https://docs.omnidim.io/docs/mcp/privacy).

## Troubleshooting

| What you see | What to do |
|---|---|
| The sign-in page does not open | In Claude Code, run `/mcp`, pick `omnidim` and choose Authenticate. In other clients, remove the connector and add it again. |
| Tools stopped working after you removed access at omnidim.io | Remove the connector in your client and add it again to sign in. |
| A tool says the read-only endpoint does not run it | You connected `https://mcp.omnidim.io/mcp/readonly`. Connect `https://mcp.omnidim.io/mcp` to change data or place calls. |
| Every tool fails | Check [status.omnidim.io](https://status.omnidim.io), or run `curl https://mcp.omnidim.io/readyz`. A healthy server answers `{"status":"ok"}`. |

## Reporting issues

Open an issue in this repo. Say which client you use, the time it happened, and the tool name. To report a security vulnerability, see [SECURITY.md](./SECURITY.md).

## License

[Apache 2.0](./LICENSE)

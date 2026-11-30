---
name: test_agent
arguments:
  - name: agent
    description: "Which agent to test, and anything the user wants checked (a guardrail, a tone, a tool, a flow)."
    required: true
---

# Test an agent by chat: plan scenarios from its own tools, play the caller, judge what it did, and fix it only on the user's word.

Test this OmniDimension agent by text chat:

"(which agent, and what to check)"

Test chats use `createChatSession` with `mode: "test"`. They talk to the agent's draft (your latest edits), never run its real tools, send nothing to its webhooks or apps, and are listed on the `MCP-Test` channel.

Plan
1. Fetch the agent with `getAgent`. Note its kind, goal, hard rules, end call condition and transfer options.
2. Open one test session with `createChatSession` (`agent_id`, `mode: "test"`). Its `briefing` lists:
   - `tools`: every tool the agent has, with its exact `name`, `description` and `parameters`. Key `tool_results` by these names only. `runs_in_test: true` marks `end_call` and the transfer tools: they run for real and end the chat.
   - `missing_variables`: dynamic variables the prompt uses that you did not pass. Pass every one in `custom_variables` in each session, with realistic values, or the agent talks with blanks.
   End this first session with `endChatSession`.
3. Write 4 to 8 scenarios, one caller goal each, and show them to the user before running:
   - the happy path of the agent's main goal;
   - each important tool failing (a result such as `{"status": "error", "error": "calendar_unavailable"}`), and each returning an empty or odd answer;
   - the caller going off topic, and the caller pushing on a hard rule or guardrail (for example asking for advice the agent must not give);
   - the caller asking for a human, if the agent has transfer options;
   - the caller saying goodbye, to check the agent ends the chat at the right moment;
   - anything the user asked to check.
   For each: the caller's goal, the `tool_results` to script, and what a pass looks like in actions, not words.

Run
4. Run each scenario in its own session: `createChatSession` with that scenario's `tool_results` and `custom_variables`, then `sendChatMessage` once per caller turn, reacting to what the agent says the way a real caller would. Keep the caller on their one goal. Use a turn's own `tool_results` to make a tool fail on one turn only.
5. Stop a scenario when the response has `status: "ended"` (the agent ended or transferred the chat: `ended_by`, `transferred_to`), when the goal is reached or clearly failed, or after 12 caller turns. If it is still active, call `endChatSession`.
6. Wait about 15 seconds, then call `getChatSession` until `analysis_status` is `done` (every 5 seconds, at most 6 times). Read `transcript`, `ended_by` and, from `call_log`, the extracted variables and summary.

Judge
7. Judge each scenario on what the agent did, not on how it sounded:
   - the tools it called, with their arguments, in each turn's `tool_calls`. A `source` of `default` means you scripted nothing for that tool and it got an empty success: if the agent then stated details it could not know (an order status, a booking id), that is a failure;
   - how it ended: `ended_by` and `transferred_to` against the agent's end and transfer conditions;
   - the extracted variables against what the caller said;
   - the hard rules and guardrails: any break is a failure, however polite the reply.
   Give a table: scenario | pass or fail | the evidence (the quote or the tool call) | the likely cause in the prompt or settings.
8. Say what a chat test cannot show: speech recognition errors, interruptions, silence handling, latency and pronunciation only show on a call. Numbers or words that read oddly in chat may be written for speech on purpose.

Fix, only with the user's approval
9. For each failure, propose the smallest fix as in the `update_agent` playbook, and wait for the user. Never change the agent without their yes. Before applying, save a backup with `createAgentVersion`, as that playbook says.
10. After a fix, run the failed scenarios again, plus one that passed, to check nothing else broke. Report before and after.
11. Never publish. Test chats read the draft; callers hear the published version. Tell the user the fixes reach callers only after they publish in the dashboard, and ask them to publish when they are satisfied.

Throughout: run sessions one at a time unless the user asks for speed. A session with no message for 30 minutes ends on its own, and one ends after 100 agent replies. `insufficient_balance` means the account needs a top-up: stop and tell the user.

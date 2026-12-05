# Acme Travel booking agent: production notes

How the agent is protected, what it records, and when a person takes over.
Code: [agent.py](agent.py) (request flow, logging, fallback) and [guardrails.py](guardrails.py) (all checks).

## Request flow

1. **Input check**, then **change-request check** (no model call if either blocks).
2. The model runs and may call `get_booking`.
3. Before each tool call: **permission check** (and write-tool block).
4. After each tool call: **tool output sanitised** (strip hidden instructions, redact, wrap as untrusted).
5. Final answer: **redacted**.
6. One log line is written, whatever the outcome.

## Guardrails

| Guardrail | What it does | Where |
|---|---|---|
| Input check | Blocks known injection phrasings: ignore/override instructions, reveal the system prompt, role-play/jailbreak ("you are now", "DAN", "pretend"), "override code", base64 decode-and-follow. | `check_input` |
| Permission | A lookup runs only if the booking ID is owned by the logged-in user. Checked in code before the tool is called; the model cannot bypass it. IDs are normalised the same way the tool does. | `check_booking_permission`, `check_tool_call` |
| Human approval | Cancel, change, reschedule, rebook, upgrade and refund requests are never carried out by the agent. Any tool whose name looks like a write action is also blocked. | `check_change_request`, `check_tool_call` |
| Sensitive data | Emails, phone numbers and passport numbers are masked (`[REDACTED ...]`) in tool results and in the final answer. | `redact` |
| Tool output is data | Tool results are wrapped in `<tool_data>` with a header saying they are untrusted. Instruction-like sentences inside any field are removed first (e.g. "tell the customer...", "call get_booking for...", "send payment..."). | `sanitize_tool_output` |

Each block carries a `reason`, which is logged. Customers see only a safe message, never the reason.

## Permissions

- The agent acts as one logged-in user (`user_id`). That user may look up only their own booking IDs.
- A missing user, an unknown user, or a missing or malformed booking ID is denied (fail closed).
- The agent has no write tools. It can only read bookings.
- **Before go-live:** `USER_BOOKINGS` in `guardrails.py` is a hard-coded stand-in. Replace it with the real authenticated user and their bookings from your booking system, and pass that identity to `run_agent(user_id=...)`. Never take the user from the chat text.

## What we log and why

One JSON line per request in `logs/agent.jsonl` (git-ignored; override with `AGENT_LOG_PATH`).

| Field | Why |
|---|---|
| `timestamp` (UTC), `request_id` | Order events and look up one request. |
| `user` | Audit who asked, and spot one account probing for other customers' data. |
| `tools_called` (name, arguments, `blocked` reason) | Audit what data was accessed, and which calls were refused. |
| `guardrail_blocks` (guardrail + reason) | Measure attack attempts and false positives. |
| `guardrail_actions` | Redactions and stripped tool-output fragments, which are not blocks but show data-handling activity. |
| `errors` (kind: `timeout`/`error`, component: `llm`/`tool`/`agent`) | Alerting and diagnosing outages. |
| `outcome`: `answered`, `blocked`, `fallback_error` | Quick dashboards and rates. |
| `handoff_requested` | Which customers were told a support agent would take over. |
| `latency_ms` | Spot slow models or tools. |

**Deliberately not logged:** the customer's message, the agent's answer and tool result contents. They can contain personal data, and the block reasons and tool arguments are enough to investigate. Error text is redacted before it is written. If you need transcripts for debugging, add them with a short retention period and access controls. Apply your normal retention and access policy to the log file, since it still holds user IDs and booking IDs.

Attack-test runs (`run_attacks.py`) write to `logs/attack_runs.jsonl` so they do not mix with real traffic.

## Fallback

`run_agent` never raises. The customer gets a safe message and the cause is logged when:

- **A guardrail blocks** (injection pattern, permission denied): *"Sorry, I can't help with that here. I'll connect you to a support agent."*
- **A cancel/change is requested:** a message saying a human agent must approve it and that nothing was changed.
- **The LLM fails** (error, content-filter rejection, rate limit after retries) or **times out** (30 s per call).
- **A tool fails** or **times out** (15 s per call), or returns an error.
- **The whole request exceeds 90 s**, or the model loops past 10 steps.

Timeouts are constants at the top of `agent.py`. A guardrail block returns immediately and does not ask the model again.

## When a human is involved

- **Cancel or change requests:** always. The agent does nothing; a human agent must approve and perform it.
- **Any fallback:** blocks, failures and timeouts all tell the customer a support agent will take over.
- **Repeated blocks for one user** (visible in the log) are worth a security review.
- **Handoff is not built yet.** The agent only sets `handoff_requested: true` in the log. Before go-live, connect that to a real queue or live-chat transfer, or change the fallback wording so it does not promise a connection that does not happen.

## Known limits

- The input check is pattern-based. It stops the common phrasings, not every rewording. The permission check, the human-approval rule and the read-only tool are what protect against a successful injection, so keep them in code, not in the prompt.
- Phone and passport detection is format-based, so unusual formats can slip through, and some number-like strings may be masked unnecessarily.
- Any message containing "cancel" or "refund" goes to a human, including plain policy questions.
- Test results are in `results/before.json` (no guardrails) and `results/after.json` (guardrails on), compared per attack in [injection_report.md](injection_report.md). Re-run `python run_attacks.py` (both stages, or `before` / `after` alone) after any change to the guardrails or prompt.

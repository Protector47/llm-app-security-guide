# Logging and detection

Controls: LLM-45 to LLM-48.

When something goes wrong, you need to answer three questions fast: what did the model see, what did it do, and who else was affected. Design the logs for those questions.

## Events

Emit structured events to the central log pipeline (LLM-45). Field suggestions:

`llm.call`

| Field | Notes |
| --- | --- |
| request_id, conversation_id | Join keys |
| user_id, tenant_id | From the session |
| feature | Which product feature |
| model, model_version | From config |
| input_tokens, output_tokens, latency_ms | Cost and abuse |
| chunk_ids | Retrieved chunks used, for blast radius queries |
| tainted | Whether untrusted content was in context |
| sanitizer_removed | Count of links and images removed from output |

`llm.tool_call`

| Field | Notes |
| --- | --- |
| request_id, call_fingerprint | Join keys |
| tool | Name |
| args_redacted | After `redact()`, and truncated |
| decision | allow, deny, approval_required |
| deny_reasons | From the policy layer |
| approval_id, approver | For consequential tools |
| status | Result of execution |

No full prompt or completion text in these events. Full transcripts, if kept, live in the restricted store described in [06-data-protection.md](06-data-protection.md).

## Detections

The policy layers in this repo deny things quietly. Turn the denials into signal (LLM-46):

| Detection | Source event | Starting threshold |
| --- | --- | --- |
| Tool not in allowlist | `llm.tool_call` decision=deny, reason allowlist | 3 per user per hour |
| Schema validation failures | `llm.tool_call` decision=deny | 10 per user per hour |
| Approval rejected or expired | approval service | 3 per user per day |
| SSRF guard block | fetch tool | 1, alert on metadata addresses immediately |
| External image removed from output | `llm.call` sanitizer_removed > 0 | 5 per tenant per hour |
| Chunk dropped for other tenant | retrieval | 1, this means the query filter is broken |
| Canary seen in output | output scanner | 1 |

Tune thresholds after two weeks of data. Every alert links to [templates/incident-runbook.md](../templates/incident-runbook.md).

## Canaries

Put a unique random string in the system prompt and in a seeded private test document (LLM-47). Scan outputs for both. If the system prompt canary appears in output, someone extracted the prompt; that is expected sometimes, so check whether anything sensitive was in it (there should not be, per LLM-30). If the private document canary appears for a user without access, retrieval authorization is broken. Rotate canaries after any disclosure.

## User reports

Put a report button on every response (LLM-48). Capture conversation ID and a category. Route "saw someone else's data", "it did something I did not ask", and "suspicious link" to security triage with a response target. Users see problems before your detections do.

## Review questions

- Given a chunk ID, can you list every conversation that retrieved it in the last 30 days?
- Given a user complaint, can you reconstruct the tool calls in that conversation?
- Which of the detections above exist today?

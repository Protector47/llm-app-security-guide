# LLM incident runbook

Covers prompt injection with impact, data exposure through an assistant, unsafe tool actions, and cost abuse. Control IDs: LLM-45, LLM-46, LLM-52 to LLM-54.

## 1. Triage (first 15 minutes)

- [ ] Which feature and which tool, if any?
- [ ] Which tenants and users? Single report or pattern?
- [ ] Is it ongoing?
- [ ] Is personal data or a credential involved? If yes, page privacy and start the clock on notification duties.
- [ ] Open an incident channel and a ticket. Record times in UTC+5 or your team's standard zone, and say which.

## 2. Contain

- [ ] Flip the kill switch for the tool or feature (LLM-52).
- [ ] Invalidate pending approvals for affected tools.
- [ ] If a provider key may be exposed, rotate it and set a low provider spend limit.
- [ ] If a source document is involved, quarantine it (LLM-54).

## 3. Scope

Log queries (adapt field names to your pipeline):

```text
# All model calls in a conversation
event=llm.call conversation_id=<id>

# All tool calls in the window for a tenant
event=llm.tool_call tenant_id=<tenant> earliest=<start> latest=<end>

# Every conversation that retrieved a chunk from a source document
event=llm.call chunk_ids=<source_id>:* earliest=-30d

# Denials and guard hits around the incident
event=llm.tool_call decision=deny earliest=<start>
```

- [ ] List affected conversations, users, and tenants.
- [ ] List actions taken by tools (emails sent, records changed, URLs fetched).

## 4. Eradicate

- [ ] Purge chunks of quarantined sources from every index and cache.
- [ ] Fix the source document or its permissions; re-ingest only after review.
- [ ] Rotate any credential that appeared in prompts, logs, or output.
- [ ] Reverse tool actions where possible.

## 5. Notify

- [ ] Affected users and tenants, with what was exposed or done.
- [ ] Privacy and legal for personal data.
- [ ] Provider, if their platform was involved.

## 6. Learn

- [ ] Regression test for the exact path (LLM-49).
- [ ] Threat model and design review updated.
- [ ] Detection added or tuned (LLM-46).
- [ ] Post incident review within five working days.

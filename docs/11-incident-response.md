# Incident response

Controls: LLM-52 to LLM-54.

LLM incidents look like other incidents with two differences: the "attacker input" may be sitting in a document you indexed months ago, and the fastest containment is usually turning a capability off.

## Kill switches

Feature flags that disable, independently and without a deploy (LLM-52):

- each tool,
- each LLM feature,
- each model provider (with a fallback or a clean "unavailable" message).

On call has access. Test the switches every quarter and record the date.

## Runbook

Start from [templates/incident-runbook.md](../templates/incident-runbook.md) (LLM-53). It covers:

1. Triage: which feature, which tenants, is it ongoing, is a tool involved.
2. Contain: kill switch for the tool or feature, revoke approvals in flight.
3. Scope: log queries by request ID, conversation ID, and chunk ID.
4. Eradicate: quarantine the source document, purge chunks, rotate any exposed keys.
5. Notify: affected users and tenants, privacy team if personal data was exposed.
6. Learn: regression test for the exact path, update the threat model.

Run a tabletop at least once a year using one of the scenarios below.

## Quarantine and purge

When a document is poisoned or was indexed with the wrong permissions, you need to remove it everywhere in minutes (LLM-54). Build one command that takes a source ID and:

- deletes all its chunks from every index, replica, and cache,
- blocks re-ingestion until someone clears it,
- lists conversations that retrieved its chunks in the last 30 days (needs chunk ID logging from LLM-45).

The `quarantined` flag on `Chunk` in the reference package shows the read side: quarantined chunks are dropped even if they still exist in the store.

## Tabletop scenarios

- A shared wiki page contains instructions that made the assistant include a link to an external site in answers for a week.
- A tenant reports seeing another company's document cited in an answer.
- Provider spend tripled overnight and the key is used from an unknown IP.
- The system prompt, including an internal hostname, is posted publicly.

# Release checklist

Use this before a new LLM feature, a new tool, a new data source, or a model or provider change goes to production. Each line points at the control that explains it. A "no" is either fixed or written up as an accepted risk with an owner and an expiry date.

## Design

- [ ] Data flow diagram updated with every prompt input labelled trusted or untrusted (LLM-01)
- [ ] For each consequential outcome, the code control that holds when the model is fully steered is named (LLM-02)
- [ ] Retrieval and tool calls run as the end user (LLM-03)
- [ ] Abuse cases mapped to controls or accepted risks (LLM-04)

## Prompt and input

- [ ] No user or retrieved text in the system message; untrusted content wrapped (LLM-05)
- [ ] Indirect injection question answered for every external content source (LLM-06)
- [ ] Outbound tools disabled or approval gated after untrusted content enters the session (LLM-07)
- [ ] Input length limits and Unicode normalization in place (LLM-09)

## Retrieval

- [ ] Code side ACL filter, fail closed (LLM-10), tenant isolation (LLM-11)
- [ ] ACL sync SLA and alert (LLM-12)
- [ ] New sources added to the ingestion inventory with write population and trust label (LLM-13)

## Tools

- [ ] Tool allowlist and permission matrix updated (LLM-17)
- [ ] Strict schemas for every new tool (LLM-18), scoped credential (LLM-19)
- [ ] Consequential tools flagged and approval tested end to end (LLM-20)
- [ ] Budgets configured (LLM-21); code execution sandboxed if present (LLM-22)

## Output

- [ ] New render channels sanitize output and allowlist image and link hosts (LLM-24, LLM-25)
- [ ] No new eval, shell, or template sinks (LLM-26); generated SQL gated (LLM-27)
- [ ] Fetch tools go through the URL guard (LLM-28)

## Data

- [ ] System prompt reviewed as if public, secret scan clean (LLM-30)
- [ ] Prompt fields justified; redaction on prompts and logs (LLM-31, LLM-32)
- [ ] Provider terms recorded and approved (LLM-33)

## Supply chain and cost

- [ ] Model inventory updated, versions pinned, hashes recorded (LLM-36, LLM-38)
- [ ] No pickle loading of third party weights, no trust_remote_code (LLM-37, LLM-39)
- [ ] Rate limits, token caps, and budget alerts set (LLM-41, LLM-42)

## Operations

- [ ] Events and detections live (LLM-45, LLM-46), canaries rotated in (LLM-47)
- [ ] Security regression tests pass; model in the loop suite run if model or prompt changed (LLM-49, LLM-50)
- [ ] Red team done for features in scope (LLM-51)
- [ ] Kill switch for the feature and each new tool tested (LLM-52)
- [ ] Runbook updated (LLM-53)

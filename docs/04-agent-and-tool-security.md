# Agent and tool security

Controls: LLM-17 to LLM-23.

A tool is an API endpoint whose caller is a text generator that anyone can talk to. Design tool permissions with that caller in mind.

## Allowlist per feature and role

Each feature declares the tools it needs and nothing else (LLM-17). The router enforces the list in code. A support assistant that only needs `lookup_order` and `create_ticket` should not have `issue_refund` registered "for later".

Keep the mapping in a reviewed file and in [templates/tool-permission-matrix.md](../templates/tool-permission-matrix.md). Example policy used by `llmguardref.tool_policy`:

```yaml
feature: support-assistant
tools:
  - name: lookup_order
    roles: [customer, agent]
    schema:
      type: object
      required: [order_id]
      properties:
        order_id: {type: string, pattern: "ORD-[0-9]{8}"}
  - name: issue_refund
    roles: [agent]
    consequential: true
    max_calls_per_task: 1
    schema:
      type: object
      required: [order_id, amount_cents, reason]
      properties:
        order_id: {type: string, pattern: "ORD-[0-9]{8}"}
        amount_cents: {type: integer, minimum: 1, maximum: 50000}
        reason: {type: string, enum: [damaged, late, wrong_item]}
```

## Validate arguments like internet input

Model generated arguments are untrusted (LLM-18). Validate against a strict schema before the handler runs: types, required fields, enums, lengths, patterns, and no unknown fields. The reference validator defaults `additionalProperties` to false and refuses to load a policy that turns it on.

After validation, the handler still does its normal job: parameterized queries, path canonicalization against a base directory, no shell, outbound URLs through the SSRF guard (LLM-28).

## One credential per tool

Every tool gets its own credential scoped to what that tool does (LLM-19). Better still, exchange the user's token for a downscoped token per call so the downstream API sees the real user. Credentials come from the secret store at call time. They never appear in the system prompt or tool descriptions, which you should assume leak (LLM-30).

## Human approval for consequential actions

Flag tools that send, pay, delete, change permissions, or publish (LLM-20). For those:

1. The router returns `approval_required` with a fingerprint of the exact validated arguments.
2. The UI shows the user the tool name and the raw arguments. Not a model written summary; the summary can lie.
3. Approval produces a signed, single use token bound to that fingerprint, with a short expiry.
4. The router checks the token and the fingerprint before executing.

If the model changes any argument after approval, the fingerprint no longer matches and the call is denied. `ApprovalStore` in the reference package implements this with HMAC.

## Budgets

Agents loop (LLM-21). Put hard caps in the orchestrator: iterations, total tool calls, calls per tool, tokens, and wall clock time per task. When a cap is hit, stop, log the reason, and tell the user. `TaskBudget` shows the shape.

## Code execution

A code interpreter tool is RCE on purpose (LLM-22). Run it somewhere you would be comfortable running a stranger's script:

- Separate VM or microVM, or a hardened sandbox like gVisor. Not the app container.
- No outbound network by default. If needed, an egress proxy with a host allowlist.
- No cloud credentials, no metadata access, no app secrets in the environment.
- CPU, memory, disk, and time limits. Fresh instance per session.

Verify from inside: try to reach 169.254.169.254 and an external host. Both should fail.

## Memory and scratchpads

Persistent memory turns a one time injection into a standing one (LLM-23). Scope memory per user and tenant, validate writes like any other tool call, and treat memory read back into context as untrusted. Give users a way to see and clear it.

## Review questions

- Which tools are registered for this feature, and why each one?
- Which tools are consequential? Where is the approval check, and what does the user see?
- What credential does each tool hold, and what else can that credential do?
- What stops the agent after 50 tool calls?

# LLM feature design review

Copy this file into the feature's design folder and fill it in before the review meeting. Control IDs refer to [controls/](../controls/).

## Summary

| Field | Value |
| --- | --- |
| Feature | |
| Owner | |
| Reviewers | |
| Date | |
| Model and provider | |
| Users (internal, customers, anonymous) | |
| Tenancy (single, multi) | |

## Data flow (LLM-01)

Paste or link the diagram. List every input that reaches the prompt.

| Input | Who can write to it | Trusted or untrusted | Notes |
| --- | --- | --- | --- |
| System prompt | | | |
| User message | | | |
| Retrieved content | | | |
| Tool results | | | |
| Memory | | | |
| File uploads | | | |

## Worst case if the model is fully steered (LLM-02)

For each outcome, name the code control that stops it.

| Outcome | Control in code | Control ID |
| --- | --- | --- |
| Reads another user's data | | |
| Sends data outside the company | | |
| Takes an irreversible action | | |
| Renders attacker content in the UI | | |
| Runs up cost | | |

## Identity (LLM-03)

- Identity passed to retrieval:
- Identity passed to each tool:
- Service account scope:

## Tools (LLM-17 to LLM-23)

Link the completed [tool permission matrix](tool-permission-matrix.md).

## Data (LLM-30 to LLM-35)

- Fields sent to the model and why:
- Redaction applied:
- Where prompts and completions are stored, retention, access:
- Provider terms reference:

## Output channels (LLM-24, LLM-25)

| Channel | Renderer | Raw HTML | Image host allowlist | Link host allowlist |
| --- | --- | --- | --- | --- |
| | | | | |

## Abuse cases (LLM-04)

| Abuse case | Control IDs | Gap or accepted risk | Owner | Expiry |
| --- | --- | --- | --- | --- |
| Direct injection | | | | |
| Indirect injection | | | | |
| Exfiltration through output | | | | |
| Cross tenant retrieval | | | | |
| Unsafe tool action | | | | |
| Sensitive data in logs | | | | |
| Supply chain tampering | | | | |
| Cost exhaustion | | | | |

## Decision

- [ ] Approved
- [ ] Approved with conditions:
- [ ] Not approved, revisit after:

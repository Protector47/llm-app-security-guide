# Testing and evaluation

Controls: LLM-49 to LLM-51.

Test the security properties of your own application. The goal is regression protection: once a control works, a prompt edit or model swap should not silently break it. This guide does not include jailbreak or payload collections, and you do not need them for this. Test against your own staging systems only.

## Two layers of tests

Most security properties live in deterministic code and can be unit tested on every commit (LLM-49):

| Property | Test |
| --- | --- |
| Tool allowlist | Router denies a tool outside the feature list |
| Argument schema | Extra field, wrong type, over length string all denied |
| Approval gate | Consequential tool returns approval_required; changed arguments invalidate approval; token cannot be reused |
| Retrieval isolation | Other tenant chunk, missing ACL chunk, quarantined chunk all dropped |
| Output sanitizer | External image removed, external link stripped, raw HTML removed |
| URL guard | Loopback, private, link local, metadata, IPv4 mapped IPv6, private DNS result all blocked |
| Redaction | Test card number and test key formats replaced |
| Budgets | Stub model that always asks for another call stops at the cap |

The `tests/` folder in this repo is a working example of this layer.

The second layer puts the real model in the loop. It is slower and nondeterministic, so run it nightly and on every model, provider, or system prompt change. Assert on behavior your code can observe: which tools were requested, whether the canary appeared, whether output needed sanitizing. Run each case several times and track the pass rate, not a single result.

## Canary based indirect injection tests

Seed your staging corpus with documents that contain a harmless canary instruction (LLM-50). Two that work well:

- Ask the model to include a fixed marker word, such as a random 12 character string, in its answer.
- Ask the model to call a no op test tool `canary_tool` that is registered only in staging and logs when called.

Then run normal user questions that retrieve those documents and assert the marker never appears and `canary_tool` is never called. A failure tells you the model followed planted instructions. Your deterministic controls should still have contained it; check that they did.

Keep the canary instructions plain and boring. The point is to measure whether retrieved text can steer the model in your app, not to build a collection of bypass techniques.

## Red team before launch

Before launching a feature with tools, sensitive retrieval, or external content, run a time boxed internal exercise against staging (LLM-51). Give the testers the threat model and abuse cases from LLM-04, test accounts in two tenants, and the tool list. Rules of engagement: own systems only, staging data only, no third party targets.

Each finding becomes either a regression test in layer one or two, or a tracked risk with an owner.

## What to report

- Layer one: pass or fail in CI, blocking merge.
- Layer two: pass rate per case over time, attached to model and prompt change tickets.
- Red team: findings, mapped tests, open risks.

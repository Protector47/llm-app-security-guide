# Control index

Generated from `controls/*.yaml` by `scripts/build_index.py`. Do not edit by hand.

| ID | Domain | Severity | Control | Guide |
| --- | --- | --- | --- | --- |
| LLM-01 | Trust boundaries and threat model | high | Keep a data flow diagram that marks every input reaching the model as trusted or untrusted | [01-threat-modeling.md](01-threat-modeling.md) |
| LLM-02 | Trust boundaries and threat model | critical | Treat the model as an untrusted component that can be steered by any text in its context | [01-threat-modeling.md](01-threat-modeling.md) |
| LLM-03 | Trust boundaries and threat model | critical | Run the model with the caller's identity and permissions, never a shared superuser | [01-threat-modeling.md](01-threat-modeling.md) |
| LLM-04 | Trust boundaries and threat model | medium | Record LLM specific abuse cases in the threat model with an owner and a control for each | [01-threat-modeling.md](01-threat-modeling.md) |
| LLM-05 | Prompt injection mitigations | high | Separate instructions from data with structured message roles and clear delimiters | [02-prompt-injection.md](02-prompt-injection.md) |
| LLM-06 | Prompt injection mitigations | critical | Assume indirect injection from every retrieved document, web page, email, and tool result | [02-prompt-injection.md](02-prompt-injection.md) |
| LLM-07 | Prompt injection mitigations | high | Limit capabilities per session based on what untrusted content is in context | [02-prompt-injection.md](02-prompt-injection.md) |
| LLM-08 | Prompt injection mitigations | medium | Do not rely on input classifiers or blocklists as the main injection defense | [02-prompt-injection.md](02-prompt-injection.md) |
| LLM-09 | Prompt injection mitigations | medium | Bound user input size and normalize encoding before it reaches the prompt | [02-prompt-injection.md](02-prompt-injection.md) |
| LLM-10 | RAG content handling and retrieval authorization | critical | Enforce document ACLs at retrieval time in code, before chunks reach the prompt | [03-rag-security.md](03-rag-security.md) |
| LLM-11 | RAG content handling and retrieval authorization | high | Isolate tenants in the vector store by namespace, collection, or index, not only by metadata filter | [03-rag-security.md](03-rag-security.md) |
| LLM-12 | RAG content handling and retrieval authorization | high | Propagate permission changes and deletions to the index within a defined time | [03-rag-security.md](03-rag-security.md) |
| LLM-13 | RAG content handling and retrieval authorization | high | Control who can write to sources that feed the index | [03-rag-security.md](03-rag-security.md) |
| LLM-14 | RAG content handling and retrieval authorization | medium | Sanitize documents at ingestion and keep the original for audit | [03-rag-security.md](03-rag-security.md) |
| LLM-15 | RAG content handling and retrieval authorization | medium | Show users which sources an answer used and link to the original with normal authorization | [03-rag-security.md](03-rag-security.md) |
| LLM-16 | RAG content handling and retrieval authorization | medium | Treat embeddings as sensitive data with the same classification as their source | [03-rag-security.md](03-rag-security.md) |
| LLM-17 | Tool calling and agents | critical | Expose tools through an explicit allowlist per feature and per role | [04-agent-and-tool-security.md](04-agent-and-tool-security.md) |
| LLM-18 | Tool calling and agents | high | Validate every tool call argument against a strict schema before execution | [04-agent-and-tool-security.md](04-agent-and-tool-security.md) |
| LLM-19 | Tool calling and agents | high | Give each tool its own narrowly scoped credential | [04-agent-and-tool-security.md](04-agent-and-tool-security.md) |
| LLM-20 | Tool calling and agents | critical | Require human approval for consequential or irreversible actions, shown with the real arguments | [04-agent-and-tool-security.md](04-agent-and-tool-security.md) |
| LLM-21 | Tool calling and agents | high | Cap agent loop iterations, tool calls, and wall clock time per task | [04-agent-and-tool-security.md](04-agent-and-tool-security.md) |
| LLM-22 | Tool calling and agents | critical | Run code execution tools in a disposable sandbox with no network and no secrets | [04-agent-and-tool-security.md](04-agent-and-tool-security.md) |
| LLM-23 | Tool calling and agents | medium | Keep tool descriptions and agent memory free of secrets and treat stored memory as untrusted | [04-agent-and-tool-security.md](04-agent-and-tool-security.md) |
| LLM-24 | Output handling | critical | Encode model output for the context it is rendered in | [05-output-handling.md](05-output-handling.md) |
| LLM-25 | Output handling | critical | Allowlist hosts for links and images in rendered markdown to block exfiltration | [05-output-handling.md](05-output-handling.md) |
| LLM-26 | Output handling | critical | Never pass model output to eval, exec, shell, or a template engine | [05-output-handling.md](05-output-handling.md) |
| LLM-27 | Output handling | high | Use parameterized queries when model output feeds a database | [05-output-handling.md](05-output-handling.md) |
| LLM-28 | Output handling | critical | Guard URL fetch tools against SSRF with scheme, host, and resolved IP checks | [05-output-handling.md](05-output-handling.md) |
| LLM-29 | Output handling | medium | Label generated content and keep a human in the loop for high impact answers | [05-output-handling.md](05-output-handling.md) |
| LLM-30 | Sensitive data and system prompts | high | Assume the system prompt will leak and keep secrets and authorization logic out of it | [06-data-protection.md](06-data-protection.md) |
| LLM-31 | Sensitive data and system prompts | high | Minimize personal and sensitive data sent to the model | [06-data-protection.md](06-data-protection.md) |
| LLM-32 | Sensitive data and system prompts | high | Redact secrets and sensitive data before writing prompts and completions to logs | [06-data-protection.md](06-data-protection.md) |
| LLM-33 | Sensitive data and system prompts | high | Review provider data handling terms and disable training on your data | [06-data-protection.md](06-data-protection.md) |
| LLM-34 | Sensitive data and system prompts | critical | Keep conversation history scoped to one user and one tenant | [06-data-protection.md](06-data-protection.md) |
| LLM-35 | Sensitive data and system prompts | high | Do not fine tune or embed sensitive data that the model could later reveal to other users | [06-data-protection.md](06-data-protection.md) |
| LLM-36 | Model and dependency supply chain | medium | Keep an inventory of models, providers, and versions in use | [07-supply-chain.md](07-supply-chain.md) |
| LLM-37 | Model and dependency supply chain | critical | Load model weights in safetensors or another non executable format, never untrusted pickle | [07-supply-chain.md](07-supply-chain.md) |
| LLM-38 | Model and dependency supply chain | high | Verify model provenance and integrity before deployment | [07-supply-chain.md](07-supply-chain.md) |
| LLM-39 | Model and dependency supply chain | high | Pin and scan LLM framework dependencies and disable remote code features | [07-supply-chain.md](07-supply-chain.md) |
| LLM-40 | Model and dependency supply chain | medium | Evaluate a model or provider change before it reaches production | [07-supply-chain.md](07-supply-chain.md) |
| LLM-41 | Abuse and cost controls | high | Rate limit model calls per user, per tenant, and per API key | [08-abuse-and-cost-controls.md](08-abuse-and-cost-controls.md) |
| LLM-42 | Abuse and cost controls | high | Set token budgets and maximum output length on every model call | [08-abuse-and-cost-controls.md](08-abuse-and-cost-controls.md) |
| LLM-43 | Abuse and cost controls | high | Protect provider API keys and alert on unusual spend | [08-abuse-and-cost-controls.md](08-abuse-and-cost-controls.md) |
| LLM-44 | Abuse and cost controls | medium | Limit file upload size, type, and extraction cost | [08-abuse-and-cost-controls.md](08-abuse-and-cost-controls.md) |
| LLM-45 | Logging, monitoring, and detection | high | Log every model call and tool call with request ID, user, tenant, model, and decision | [09-logging-and-detection.md](09-logging-and-detection.md) |
| LLM-46 | Logging, monitoring, and detection | high | Alert on denied tool calls, approval rejections, and guard hits | [09-logging-and-detection.md](09-logging-and-detection.md) |
| LLM-47 | Logging, monitoring, and detection | medium | Monitor for system prompt and canary token disclosure in outputs | [09-logging-and-detection.md](09-logging-and-detection.md) |
| LLM-48 | Logging, monitoring, and detection | medium | Give users a way to report harmful or wrong output and route it to triage | [09-logging-and-detection.md](09-logging-and-detection.md) |
| LLM-49 | Evaluation and security testing of your own app | high | Keep a security regression suite for the app and run it in CI and on model changes | [10-testing-and-evaluation.md](10-testing-and-evaluation.md) |
| LLM-50 | Evaluation and security testing of your own app | high | Test indirect injection with planted canary instructions in your own test data | [10-testing-and-evaluation.md](10-testing-and-evaluation.md) |
| LLM-51 | Evaluation and security testing of your own app | medium | Run a scoped red team exercise on each major LLM feature before launch | [10-testing-and-evaluation.md](10-testing-and-evaluation.md) |
| LLM-52 | Incident response | high | Have kill switches for tools, features, and providers that work without a deploy | [11-incident-response.md](11-incident-response.md) |
| LLM-53 | Incident response | medium | Keep an LLM incident runbook covering injection, data exposure, and cost abuse | [11-incident-response.md](11-incident-response.md) |
| LLM-54 | Incident response | high | Be able to quarantine a source document and purge its chunks from every index quickly | [11-incident-response.md](11-incident-response.md) |

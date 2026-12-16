# Data protection

Controls: LLM-30 to LLM-35.

Every prompt is a data transfer to the model provider and usually a write to your logs. Treat prompt construction like building an API payload to a third party, because that is what it is.

## The system prompt is public

Assume the system prompt will be extracted (LLM-30). Write it as if it will be posted publicly. That rules out:

- API keys, connection strings, internal hostnames.
- Customer data or examples taken from real customers.
- Business rules that are only enforced by the prompt, such as "never give more than 10 percent discount".

For each "never" or "only" instruction in the prompt, find the code that enforces the same rule. Run a secret scanner over the prompt templates and the prompt registry in CI.

Canary strings help you find out when it leaks (LLM-47).

## Send less

Most prompt builders include whole records because it was easy (LLM-31). Go field by field:

- Does the task need the customer name, or just the order status?
- Can identifiers be replaced with opaque tokens and mapped back after the response?
- Are card numbers, government IDs, health data, or credentials ever needed? Usually not. Redact them.

`llmguardref.redact.redact()` catches common credential formats, emails, and Luhn valid card numbers. It is a safety net for mistakes, not a classifier.

## Logs are the bigger risk

Prompt and completion logs quietly become the biggest copy of customer data in the company (LLM-32). Rules:

- Application logs and traces get IDs, token counts, decisions, and redacted tool arguments. No full prompt or completion text.
- If you keep transcripts for quality or abuse review, put them in a separate store with named access, an access review, and a fixed retention period.
- Run redaction before anything is written. Observability SDKs that auto capture prompts must be configured to redact or disabled.

Check: search a day of production logs for test card numbers and test key formats. Expect nothing.

## Provider terms

For each provider record retention, training use, region, and subprocessors (LLM-33). Use API or enterprise terms that exclude training. Turn on zero or minimal retention when offered. Make sure production keys belong to the company account that signed those terms, not someone's personal account from the prototype.

## Conversation isolation

Conversation IDs are random and bound to the user server side (LLM-34). Every history fetch checks ownership. Response caches are keyed by tenant and user, or not used for personalized answers. Streaming infrastructure deserves a specific look: misrouted streams have leaked conversations between users in real products.

## Fine tuning

Anything in a fine tuning set may come back out for any user of that model (LLM-35). There are no ACLs inside weights. Keep tenant specific and personal data in retrieval with ACLs (LLM-10) and fine tune only on data every user of the model may see.

## Review questions

- What fields does each prompt builder include, and why?
- Where are prompts and completions stored, for how long, and who can read them?
- Which provider account and terms cover production traffic?

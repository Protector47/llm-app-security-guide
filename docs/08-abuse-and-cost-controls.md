# Abuse and cost controls

Controls: LLM-41 to LLM-44.

Every request to an LLM endpoint costs real money and shares a provider quota with every other customer. Unbounded consumption is a denial of service and a billing incident at the same time.

## Rate limits at three levels

Limit requests and tokens per minute and per day at the user, tenant, and API key level (LLM-41). Global limits alone let one tenant starve the rest. Count tokens, not just requests, because one request with a 100k token context costs as much as hundreds of short ones.

Unauthenticated endpoints (marketing chat widgets, public demos) get much tighter limits, a CAPTCHA or proof of work, and no tools.

Return 429 with `Retry-After`. Log limit hits with user and tenant.

## Token budgets

Every model call sets a max output tokens value (LLM-42). Cap the input context. For long conversations, summarize or truncate history past a threshold instead of resending everything each turn. Agents make this worse because each step resends the whole transcript; LLM-21 caps the number of steps.

Track spend per tenant and per feature. Monthly budget alerts at 50, 80, and 100 percent. Decide in advance what happens at 100: hard stop, degrade to a cheaper model, or page someone.

## Provider keys

Leaked LLM API keys are found and abused fast, often for resale (LLM-43). Keep them in the secret manager, one key per environment and service, restricted by project or IP where the provider supports it. Set a hard spend limit at the provider. Alert on spend anomalies within an hour; a daily invoice email is too slow.

## File uploads

Uploads drive extraction cost and expose document parsers, which have a long CVE history (LLM-44):

- Size, page count, and image dimension limits.
- Allow only the types you need, checked by content, not extension.
- Extraction in an isolated worker with CPU, memory, and time limits.
- No archives or nested documents unless the feature needs them. If it does, limit depth and total expanded size.

## Review questions

- What does one user's worst case cost per day?
- What stops a leaked key from spending the monthly budget overnight?
- Which endpoints are reachable without authentication, and what can they call?

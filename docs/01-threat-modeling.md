# Threat modeling an LLM application

Controls: LLM-01 to LLM-04.

Threat model the app, not the model. The model is one component with a strange property: any text in its context can change what it does. Everything below follows from that.

## Start with the data flow

Draw the request path for one feature (LLM-01). For a typical assistant it looks like this:

```text
user --> API gateway --> app backend --> prompt builder --> model provider
                              |               ^    ^
                              |               |    +-- system prompt (repo)
                              |               +-- retriever --> vector store <-- ingestion <-- sources
                              +-- tool router --> internal APIs, email, HTTP fetch, DB
```

For every arrow into the prompt builder, write down who can write to that source. Label it:

| Source | Who can write | Label |
| --- | --- | --- |
| System prompt | Engineers through code review | Trusted |
| User message | The signed in user | Untrusted |
| Retrieved chunks from public web crawl | Anyone on the internet | Untrusted |
| Retrieved chunks from company wiki | Every employee | Untrusted |
| Retrieved chunks from signed policy docs | Policy team only | Trusted for content, still not instructions |
| Tool results (HTTP fetch, email read) | Whoever controls the remote content | Untrusted |
| Long term memory | Previous model turns | Untrusted |

If you are not sure, it is untrusted.

## The assumption that drives the design

Write this sentence in the design doc (LLM-02):

> When any untrusted input is in context, the model output is attacker controlled.

Now look at each thing the model can cause: a tool call, a rendered link, a database query, a message to another user. For each one, name the code that stops it if the model is fully steered. If the answer is "the system prompt tells it not to", that is a finding.

## Identity and blast radius

The model backend must act as the user, not as itself (LLM-03). Check:

- Retrieval queries carry the user and tenant and filter on them.
- Tool calls pass the user identity downstream, ideally as a token exchanged for the user, and the downstream API authorizes it.
- The backend service account cannot read other tenants' data even if asked.

A quick test: log in as a low privilege test user and ask for something only an admin test user owns. The denial must come from the API, visible in its logs, not from the model choosing to refuse.

## Abuse cases to cover

Generic STRIDE misses most of these. List them explicitly with a control or a signed risk acceptance (LLM-04):

| Abuse case | Typical controls |
| --- | --- |
| Direct prompt injection by the user | LLM-02, LLM-05, LLM-17, LLM-20 |
| Indirect injection through documents, pages, email, tool output | LLM-06, LLM-07, LLM-13, LLM-14 |
| Data exfiltration through rendered images and links | LLM-25 |
| Cross tenant or cross user retrieval | LLM-10, LLM-11, LLM-34 |
| Unsafe or unintended tool actions | LLM-17 to LLM-22 |
| XSS, SQLi, SSRF through model output | LLM-24, LLM-26, LLM-27, LLM-28 |
| Sensitive data in prompts and logs | LLM-31, LLM-32 |
| System prompt disclosure | LLM-30, LLM-47 |
| Model or dependency tampering | LLM-37, LLM-38, LLM-39 |
| Cost exhaustion and quota abuse | LLM-41 to LLM-44 |

MITRE ATLAS is useful to check coverage once you have your own list.

## Running the session

Keep it to 90 minutes per feature. Bring the diagram, the tool list, and the data classification of every source. Use [templates/design-review.md](../templates/design-review.md) as the agenda. Output is a list of control IDs that apply, gaps with owners, and accepted risks with expiry dates.

Redo the threat model when a tool is added, a new data source is indexed, the output channel changes (for example adding Slack rendering), or the model or provider changes.

# Output handling

Controls: LLM-24 to LLM-29.

Model output is user input that arrived by a longer route. Every classic injection class applies: XSS, SQL injection, command injection, SSRF, template injection. The only new one is exfiltration through rendered markdown.

## Encode for the sink

Pick the sink, then the encoding (LLM-24):

| Sink | Do this |
| --- | --- |
| HTML element body | HTML escape, or render markdown with raw HTML disabled plus a sanitizer |
| HTML attribute | Escape with quotes, and validate URLs by scheme and host |
| Markdown renderer | Disable raw HTML, allowlist elements, run `sanitize_markdown` |
| JSON API response | Serialize with a JSON library, set `Content-Type: application/json` |
| Logs | Strip control characters and newlines to prevent log forging |

Frontend rules: no `innerHTML`, `dangerouslySetInnerHTML`, or `v-html` with model output unless it went through a sanitizer such as DOMPurify configured with an allowlist. Add a CSP with no `unsafe-inline` for scripts.

## Stop exfiltration through images and links

The attack: injected text tells the model to output something like an image whose URL is `https://collector.example/x?d=` followed by data from the conversation. A markdown renderer turns that into an `img` tag, the browser fetches it, and the data is gone. No click required.

Fix it in the renderer (LLM-25):

- Images render only from hosts you control. Everything else is removed.
- Links to hosts outside an allowlist render as plain text, or behind a "you are leaving" confirmation.
- Reference style link definitions are removed, since they are an easy way around a naive regex.
- CSP `img-src` matches the image allowlist, so the browser enforces it even if the sanitizer misses.
- Same rules for every channel that renders output: Slack, Teams, email.

```python
from llmguardref.output import sanitize_markdown

result = sanitize_markdown(
    model_text,
    image_hosts=frozenset({"cdn.example.com"}),
    link_hosts=frozenset({".example.com", "docs.python.org"}),
)
if result.removed:
    log.warning("output_sanitized", removed=len(result.removed))
render(result.text)
```

## No eval, no shell, no templates

Model output never reaches `eval`, `exec`, `compile`, `os.system`, `subprocess(..., shell=True)`, `pickle.loads`, `yaml.load` with a full loader, or a server side template engine as the template string (LLM-26). If you need structured output, ask for JSON, parse it with `json.loads`, and validate it against a schema. If you need code to run, use the sandbox from LLM-22.

A Semgrep rule set that flags these sinks with a taint source of "model client response" is worth the afternoon it takes.

## Text to SQL

Best: the model picks from a set of parameterized queries and fills typed parameters (LLM-27). If you must run model written SQL:

- Read only replica.
- A role with SELECT on approved views only.
- Row level security keyed to the user.
- Statement timeout and row limit.
- A gate that parses the statement and rejects anything except a single SELECT.

## URL fetch tools and SSRF

A fetch or browse tool is an SSRF primitive with a natural language interface (LLM-28). The guard must:

1. Allow only `http` and `https`, and only ports 80 and 443 unless you have a reason.
2. Reject credentials in the URL and hostnames like `localhost` and `metadata.google.internal`.
3. Resolve the hostname and reject if any address is private, loopback, link local, CGNAT, multicast, reserved, or a cloud metadata address. Unwrap IPv4 mapped IPv6 first.
4. Connect to the vetted IP, sending the original Host header and SNI, so a second DNS lookup cannot rebind.
5. Disable redirects, or run every redirect target through the guard again.
6. Cap response size and time.

```python
from llmguardref.url_guard import URLBlocked, check_url

try:
    target = check_url(url)
except URLBlocked as exc:
    return tool_error(f"blocked: {exc}")
# connect to target.addresses[0] with Host: target.host
```

Also turn on IMDSv2 with a hop limit of 1 on AWS. It is not a substitute for the guard but it removes the worst outcome.

## Overreliance

Users act on wrong answers delivered confidently (LLM-29). Label generated content. For topics where a wrong answer causes real harm, require citations and route to a human or show a clear warning. Never let generated text silently become a record of decision.

## Review questions

- Where does model output get rendered or executed? List every sink.
- Can the chat UI render an image from any host?
- What does the fetch tool do with `http://169.254.169.254/` and a redirect to it?

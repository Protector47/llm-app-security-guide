"""Output handling helpers (LLM-24, LLM-25).

Model output is untrusted. escape_html() is for inserting text into HTML.
sanitize_markdown() is for chat UIs that render markdown: it removes raw HTML
and drops images and links whose host is not on your allowlist, which closes
the "render an image URL with secrets in the query string" exfiltration path.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

_URL = r"((?:[^()\s<>]|\([^()\s]*\))*)"
_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(\s*<?" + _URL + r">?(?:\s+\"[^\"]*\")?\s*\)")
_LINK_RE = re.compile(r"(?<!!)\[([^\]]*)\]\(\s*<?" + _URL + r">?(?:\s+\"[^\"]*\")?\s*\)")
_REF_DEF_RE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*\S+.*$", re.MULTILINE)
_AUTOLINK_RE = re.compile(r"<((?:https?|ftp|mailto|data|javascript):[^>\s]*)>", re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"</?[A-Za-z][A-Za-z0-9-]*(?:[\s/][^>]*)?>")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def escape_html(text: str) -> str:
    """HTML escape text including quotes, for element and quoted attribute contexts."""
    return html.escape(_CONTROL_RE.sub("", text), quote=True)


@dataclass
class SanitizeResult:
    text: str
    removed: list[str] = field(default_factory=list)


def _host_allowed(url: str, allowed_hosts: frozenset[str], schemes: frozenset[str]) -> bool:
    parts = urlsplit(url.strip())
    if parts.scheme.lower() not in schemes:
        return False
    host = (parts.hostname or "").rstrip(".").lower()
    if not host:
        return False
    return any(host == h or (h.startswith(".") and host.endswith(h)) for h in allowed_hosts)


def sanitize_markdown(
    text: str,
    image_hosts: frozenset[str] = frozenset(),
    link_hosts: frozenset[str] = frozenset(),
    schemes: frozenset[str] = frozenset({"https"}),
) -> SanitizeResult:
    """Return markdown safe to hand to a renderer that has raw HTML disabled.

    Hosts match exactly, or by suffix when the entry starts with a dot
    (".example.com" matches "docs.example.com" but not "example.com").
    Images with disallowed hosts are removed entirely. Links with disallowed
    hosts keep their text but lose the URL. Reference style definitions and
    raw HTML tags are removed.
    """
    removed: list[str] = []
    text = _CONTROL_RE.sub("", text)

    def image(m: re.Match) -> str:
        alt, url = m.group(1), m.group(2)
        if _host_allowed(url, image_hosts, schemes):
            return f"![{alt}]({url})"
        removed.append(f"image:{url}")
        return ""

    def link(m: re.Match) -> str:
        label, url = m.group(1), m.group(2)
        if _host_allowed(url, link_hosts, schemes):
            return f"[{label}]({url})"
        removed.append(f"link:{url}")
        return label

    def autolink(m: re.Match) -> str:
        url = m.group(1)
        if _host_allowed(url, link_hosts, schemes):
            return f"<{url}>"
        removed.append(f"link:{url}")
        return ""

    def refdef(m: re.Match) -> str:
        removed.append(f"refdef:{m.group(0).strip()}")
        return ""

    def tag(m: re.Match) -> str:
        removed.append(f"html:{m.group(0)}")
        return ""

    out = _IMAGE_RE.sub(image, text)
    out = _LINK_RE.sub(link, out)
    out = _AUTOLINK_RE.sub(autolink, out)
    out = _REF_DEF_RE.sub(refdef, out)
    out = _HTML_TAG_RE.sub(tag, out)
    return SanitizeResult(out, removed)

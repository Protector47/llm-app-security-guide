"""Retrieval authorization and untrusted content wrapping (LLM-05, LLM-10, LLM-13).

filter_chunks() is the last check before chunks enter the prompt. It fails
closed: a chunk without tenant or ACL metadata is dropped. wrap_untrusted()
labels retrieved text as data and neutralizes attempts to close the wrapper.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

_INVISIBLE_RE = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]")


@dataclass(frozen=True)
class Principal:
    user_id: str
    tenant_id: str
    groups: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    text: str
    tenant_id: str | None
    allowed_users: frozenset[str] = frozenset()
    allowed_groups: frozenset[str] = frozenset()
    trust: str = "untrusted"
    quarantined: bool = False


@dataclass
class FilterResult:
    kept: list[Chunk] = field(default_factory=list)
    dropped: list[tuple[str, str]] = field(default_factory=list)


def can_read(principal: Principal, chunk: Chunk) -> tuple[bool, str]:
    if chunk.quarantined:
        return False, "quarantined"
    if not chunk.tenant_id:
        return False, "missing tenant"
    if chunk.tenant_id != principal.tenant_id:
        return False, "other tenant"
    if not chunk.allowed_users and not chunk.allowed_groups:
        return False, "missing acl"
    if principal.user_id in chunk.allowed_users:
        return True, "user"
    if principal.groups & chunk.allowed_groups:
        return True, "group"
    return False, "not in acl"


def filter_chunks(principal: Principal, chunks: list[Chunk], limit: int | None = None) -> FilterResult:
    """Keep only chunks the principal may read, preserving rank order."""
    result = FilterResult()
    for chunk in chunks:
        ok, reason = can_read(principal, chunk)
        if ok:
            if limit is None or len(result.kept) < limit:
                result.kept.append(chunk)
        else:
            result.dropped.append((chunk.chunk_id, reason))
    return result


def normalize_text(text: str, max_chars: int | None = None) -> str:
    """NFC normalize, strip invisible and bidi control characters, optionally truncate (LLM-09)."""
    text = unicodedata.normalize("NFC", text)
    text = _INVISIBLE_RE.sub("", text)
    text = "".join(c for c in text if c in "\n\t" or unicodedata.category(c) != "Cc")
    if max_chars is not None:
        text = text[:max_chars]
    return text


def wrap_untrusted(chunk: Chunk, max_chars: int = 4000) -> str:
    """Wrap chunk text in labelled delimiters the content cannot forge."""
    body = normalize_text(chunk.text, max_chars)
    body = re.sub(r"</?\s*untrusted[^>]*>", "[removed delimiter]", body, flags=re.IGNORECASE)
    safe_id = re.sub(r"[^A-Za-z0-9_.:-]", "_", chunk.chunk_id)
    return (
        f'<untrusted source="{safe_id}" trust="{chunk.trust}">\n'
        f"{body}\n"
        "</untrusted>"
    )

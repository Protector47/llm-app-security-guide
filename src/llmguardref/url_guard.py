"""SSRF guard for URL fetch tools (LLM-28).

check_url() parses a URL, resolves the host, and rejects it if any resolved
address is not a public unicast address. Pass the returned IPs to your HTTP
client and connect to them directly so a second DNS lookup cannot rebind.
"""

from __future__ import annotations

import ipaddress
import socket
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from urllib.parse import urlsplit

Resolver = Callable[[str], Iterable[str]]

METADATA_ADDRESSES = {
    ipaddress.ip_address("169.254.169.254"),  # AWS, GCP, Azure, OpenStack
    ipaddress.ip_address("169.254.170.2"),  # AWS ECS task metadata
    ipaddress.ip_address("100.100.100.200"),  # Alibaba Cloud
    ipaddress.ip_address("fd00:ec2::254"),  # AWS IMDS over IPv6
}
METADATA_HOSTNAMES = {"metadata.google.internal", "metadata", "instance-data"}


class URLBlocked(ValueError):
    """Raised when a URL fails the guard."""


@dataclass
class URLCheck:
    url: str
    host: str
    port: int
    addresses: list[str] = field(default_factory=list)


def default_resolver(host: str) -> list[str]:
    infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    return sorted({info[4][0] for info in infos})


def is_public_ip(value: str) -> bool:
    ip = ipaddress.ip_address(value.split("%", 1)[0])
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        elif ip.sixtofour is not None:
            ip = ip.sixtofour
    if ip in METADATA_ADDRESSES:
        return False
    if isinstance(ip, ipaddress.IPv4Address) and ip in ipaddress.ip_network("100.64.0.0/10"):
        return False  # carrier grade NAT, often internal
    return ip.is_global and not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def check_url(
    url: str,
    resolver: Resolver = default_resolver,
    allowed_schemes: frozenset[str] = frozenset({"https", "http"}),
    allowed_ports: frozenset[int] = frozenset({80, 443}),
    allowed_hosts: frozenset[str] | None = None,
) -> URLCheck:
    """Return a URLCheck for a safe URL or raise URLBlocked with the reason."""
    if not isinstance(url, str) or len(url) > 2048:
        raise URLBlocked("url missing or too long")
    if any(ord(c) < 0x21 for c in url):
        raise URLBlocked("url contains whitespace or control characters")
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    if scheme not in allowed_schemes:
        raise URLBlocked(f"scheme {scheme!r} not allowed")
    if parts.username is not None or parts.password is not None:
        raise URLBlocked("credentials in url not allowed")
    host = (parts.hostname or "").rstrip(".").lower()
    if not host:
        raise URLBlocked("no host")
    try:
        port = parts.port or (443 if scheme == "https" else 80)
    except ValueError as exc:
        raise URLBlocked("invalid port") from exc
    if port not in allowed_ports:
        raise URLBlocked(f"port {port} not allowed")
    if host in METADATA_HOSTNAMES or host == "localhost" or host.endswith(".localhost"):
        raise URLBlocked(f"host {host!r} is internal")
    if allowed_hosts is not None and host not in allowed_hosts:
        raise URLBlocked(f"host {host!r} not in allowlist")

    try:
        literal = ipaddress.ip_address(host)
        addresses = [str(literal)]
    except ValueError:
        try:
            addresses = list(resolver(host))
        except OSError as exc:
            raise URLBlocked(f"cannot resolve {host!r}") from exc
    if not addresses:
        raise URLBlocked(f"no addresses for {host!r}")
    for addr in addresses:
        try:
            public = is_public_ip(addr)
        except ValueError as exc:
            raise URLBlocked(f"bad address {addr!r}") from exc
        if not public:
            raise URLBlocked(f"{host!r} resolves to non public address {addr}")
    return URLCheck(url=url, host=host, port=port, addresses=addresses)

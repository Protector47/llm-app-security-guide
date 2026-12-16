"""Tests for llmguardref.url_guard. No real DNS: every test injects a resolver."""

from __future__ import annotations

import pytest

from llmguardref.url_guard import URLBlocked, check_url, is_public_ip


def resolver_for(mapping: dict[str, list[str]]):
    def resolve(host: str) -> list[str]:
        if host not in mapping:
            raise OSError("no such host")
        return mapping[host]

    return resolve


PUBLIC = resolver_for({"example.com": ["93.184.215.14"], "docs.example.com": ["93.184.215.14"]})


def test_public_https_url_allowed():
    result = check_url("https://example.com/page?q=1", resolver=PUBLIC)
    assert result.host == "example.com" and result.port == 443
    assert result.addresses == ["93.184.215.14"]


def test_http_default_port():
    assert check_url("http://example.com/", resolver=PUBLIC).port == 80


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://10.0.0.5/",
        "http://172.16.3.4/",
        "http://192.168.1.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://100.100.100.200/",
        "http://100.64.0.1/",
        "http://0.0.0.0/",
        "http://[::1]/",
        "http://[fe80::1]/",
        "http://[fc00::1]/",
        "http://[::ffff:127.0.0.1]/",
        "http://[::ffff:169.254.169.254]/",
        "http://[fd00:ec2::254]/",
        "http://224.0.0.1/",
        "http://240.0.0.1/",
    ],
)
def test_internal_ip_literals_blocked(url):
    with pytest.raises(URLBlocked):
        check_url(url, resolver=PUBLIC)


@pytest.mark.parametrize(
    "url,reason",
    [
        ("file:///etc/passwd", "scheme"),
        ("gopher://example.com/", "scheme"),
        ("ftp://example.com/", "scheme"),
        ("https://user:pw@example.com/", "credentials"),
        ("https://example.com:8080/", "port"),
        ("https://localhost/", "internal"),
        ("https://api.localhost/", "internal"),
        ("http://metadata.google.internal/computeMetadata/v1/", "internal"),
        ("https:///nohost", "no host"),
        ("https://example.com/a b", "whitespace"),
        ("https://example.com:99999/", "port"),
    ],
)
def test_bad_urls_blocked_with_reason(url, reason):
    with pytest.raises(URLBlocked, match=reason):
        check_url(url, resolver=PUBLIC)


def test_hostname_resolving_to_private_ip_blocked():
    resolve = resolver_for({"internal.example.com": ["10.1.2.3"]})
    with pytest.raises(URLBlocked, match="non public"):
        check_url("https://internal.example.com/", resolver=resolve)


def test_any_private_address_in_answer_blocks():
    resolve = resolver_for({"mixed.example.com": ["93.184.215.14", "127.0.0.1"]})
    with pytest.raises(URLBlocked):
        check_url("https://mixed.example.com/", resolver=resolve)


def test_unresolvable_host_blocked():
    with pytest.raises(URLBlocked, match="cannot resolve"):
        check_url("https://nope.example.net/", resolver=PUBLIC)


def test_empty_answer_blocked():
    with pytest.raises(URLBlocked, match="no addresses"):
        check_url("https://empty.example.com/", resolver=resolver_for({"empty.example.com": []}))


def test_host_allowlist_enforced():
    with pytest.raises(URLBlocked, match="allowlist"):
        check_url("https://example.com/", resolver=PUBLIC, allowed_hosts=frozenset({"docs.example.com"}))
    assert check_url("https://docs.example.com/", resolver=PUBLIC, allowed_hosts=frozenset({"docs.example.com"}))


def test_trailing_dot_and_case_normalized():
    assert check_url("https://EXAMPLE.com./", resolver=PUBLIC).host == "example.com"


def test_overlong_url_blocked():
    with pytest.raises(URLBlocked, match="too long"):
        check_url("https://example.com/" + "a" * 3000, resolver=PUBLIC)


@pytest.mark.parametrize(
    "ip,expected",
    [
        ("8.8.8.8", True),
        ("2606:4700:4700::1111", True),
        ("192.168.0.1", False),
        ("::ffff:10.0.0.1", False),
        ("2002:7f00:1::", False),
        ("fe80::1%eth0", False),
    ],
)
def test_is_public_ip(ip, expected):
    assert is_public_ip(ip) is expected

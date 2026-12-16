"""Tests for llmguardref.redact. Every value here is a well known test value or fake."""

from __future__ import annotations

import pytest

from llmguardref.redact import luhn_ok, redact


@pytest.mark.parametrize(
    "text,label",
    [
        ("key AKIAIOSFODNN7EXAMPLE here", "AWS_ACCESS_KEY"),
        ("token ghp_" + "a" * 36, "GITHUB_TOKEN"),
        ("sk-" + "x" * 32, "API_KEY"),
        ("Authorization: Bearer abcdefghijklmnop1234", "BEARER"),
        (".".join(["eyJhbGciOiJIUzI1NiJ9", "eyJzdWIiOiIxMjM0NTY3ODkwIn0", "c2lnbmF0dXJlLXZhbHVl"]), "JWT"),
        ("mail jane.doe@example.com now", "EMAIL"),
        ("-----BEGIN PRIVATE KEY-----\nMIIabc\n-----END PRIVATE KEY-----", "PRIVATE_KEY"),
    ],
)
def test_redacts_known_formats(text, label):
    out, counts = redact(text)
    assert f"[REDACTED:{label}]" in out and counts[label] == 1


@pytest.mark.parametrize("card", ["4111 1111 1111 1111", "4111-1111-1111-1111", "5555555555554444"])
def test_redacts_luhn_valid_cards(card):
    out, counts = redact(f"card {card} exp 12/30")
    assert "[REDACTED:CARD]" in out and counts == {"CARD": 1}


def test_keeps_non_luhn_numbers():
    text = "order 1234 5678 9012 3456 shipped"
    assert redact(text) == (text, {})


def test_luhn():
    assert luhn_ok("4111111111111111") and not luhn_ok("4111111111111112")


def test_clean_text_unchanged():
    text = "The deploy finished at 10:42 with 3 warnings."
    assert redact(text) == (text, {})

"""Tests for llmguardref.tool_policy."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from llmguardref.tool_policy import (
    ALLOW,
    APPROVAL_REQUIRED,
    DENY,
    ApprovalStore,
    PolicyError,
    TaskBudget,
    ToolPolicy,
    call_fingerprint,
    lint_policy,
    main,
    validate_args,
)

ROOT = Path(__file__).resolve().parent.parent
SECRET = b"test-secret-0123456789abcdef"
REFUND = {"order_id": "ORD-12345678", "amount_cents": 1500, "reason": "damaged"}


def load_policy(name: str = "support-assistant", approvals: ApprovalStore | None = None) -> ToolPolicy:
    data = yaml.safe_load((ROOT / "examples" / "tool-policies" / f"{name}.yaml").read_text())
    return ToolPolicy.from_dict(data, approvals)


class FakeClock:
    def __init__(self, now: float = 1_000_000.0):
        self.now = now

    def __call__(self) -> float:
        return self.now


# validate_args


@pytest.mark.parametrize(
    "schema,value",
    [
        ({"type": "string"}, "x"),
        ({"type": "integer"}, 3),
        ({"type": "number"}, 2.5),
        ({"type": "boolean"}, True),
        ({"type": "array", "items": {"type": "integer"}}, [1, 2]),
        ({"type": "object", "properties": {"a": {"type": "string"}}}, {"a": "b"}),
    ],
)
def test_validate_args_accepts_valid(schema, value):
    assert validate_args(schema, value) == []


@pytest.mark.parametrize(
    "schema,value,needle",
    [
        ({"type": "string"}, 5, "expected string"),
        ({"type": "integer"}, True, "expected integer"),
        ({"type": "integer"}, 1.5, "expected integer"),
        ({"type": "string", "maxLength": 3}, "abcd", "longer than"),
        ({"type": "string", "minLength": 3}, "ab", "shorter than"),
        ({"type": "string", "pattern": "[a-z]+"}, "abc1", "pattern"),
        ({"type": "string", "enum": ["a"]}, "b", "allowed set"),
        ({"type": "integer", "minimum": 1}, 0, "below minimum"),
        ({"type": "integer", "maximum": 10}, 11, "above maximum"),
        ({"type": "array", "maxItems": 1}, [1, 2], "more than"),
        ({"type": "array", "items": {"type": "string"}}, ["a", 1], "$[1]"),
        ({"type": "object", "required": ["a"]}, {}, "required"),
        ({"type": "object", "properties": {}}, {"x": 1}, "unexpected field"),
        ({"type": "uuid"}, "x", "unsupported"),
    ],
)
def test_validate_args_rejects(schema, value, needle):
    errors = validate_args(schema, value)
    assert errors and any(needle in e for e in errors)


def test_pattern_is_full_match_not_search():
    assert validate_args({"type": "string", "pattern": "ORD-[0-9]{8}"}, "xORD-12345678y")


def test_additional_properties_allowed_only_when_explicit():
    schema = {"type": "object", "additionalProperties": True}
    assert validate_args(schema, {"x": 1}) == []


# policy loading


def test_from_dict_requires_feature_and_tools():
    with pytest.raises(PolicyError):
        ToolPolicy.from_dict({"tools": []})


def test_from_dict_requires_tool_name_and_schema():
    with pytest.raises(PolicyError):
        ToolPolicy.from_dict({"feature": "f", "tools": [{"name": "t"}]})


def test_from_dict_rejects_open_schema():
    data = {"feature": "f", "tools": [{"name": "t", "schema": {"type": "object", "additionalProperties": True}}]}
    with pytest.raises(PolicyError, match="additionalProperties"):
        ToolPolicy.from_dict(data)


# evaluate


def test_allowlisted_call_is_allowed():
    d = load_policy().evaluate("lookup_order", {"order_id": "ORD-12345678"}, role="customer")
    assert d.action == ALLOW and d.allowed and d.call_id


def test_unknown_tool_denied():
    d = load_policy().evaluate("delete_account", {}, role="agent")
    assert d.action == DENY and "not allowlisted" in d.reasons[0]


def test_tool_from_other_feature_denied():
    d = load_policy().evaluate("fetch_url", {"url": "https://example.com"}, role="agent")
    assert d.action == DENY


def test_role_not_permitted():
    d = load_policy().evaluate("issue_refund", REFUND, role="customer")
    assert d.action == DENY and "role" in d.reasons[0]


def test_non_object_args_denied():
    d = load_policy().evaluate("lookup_order", ["ORD-12345678"], role="agent")
    assert d.action == DENY


def test_extra_argument_denied():
    d = load_policy().evaluate("lookup_order", {"order_id": "ORD-12345678", "tenant": "other"}, role="agent")
    assert d.action == DENY and any("unexpected field" in r for r in d.reasons)


def test_bad_argument_value_denied():
    d = load_policy().evaluate("lookup_order", {"order_id": "1 OR 1=1"}, role="agent")
    assert d.action == DENY


def test_consequential_requires_approval():
    d = load_policy().evaluate("issue_refund", REFUND, role="agent")
    assert d.action == APPROVAL_REQUIRED
    assert d.call_id == call_fingerprint("issue_refund", REFUND)


def test_consequential_validates_before_asking_for_approval():
    bad = dict(REFUND, amount_cents=10_000_000)
    d = load_policy().evaluate("issue_refund", bad, role="agent")
    assert d.action == DENY


def test_approval_flow_allows_once():
    store = ApprovalStore(SECRET)
    policy = load_policy(approvals=store)
    pending = policy.evaluate("issue_refund", REFUND, role="agent")
    token = store.issue(pending.call_id, "alice")
    assert policy.evaluate("issue_refund", REFUND, role="agent", approval_token=token).allowed
    replay = policy.evaluate("issue_refund", REFUND, role="agent", approval_token=token)
    assert replay.action == DENY and "already used" in replay.reasons[0]


def test_approval_bound_to_arguments():
    store = ApprovalStore(SECRET)
    policy = load_policy(approvals=store)
    token = store.issue(call_fingerprint("issue_refund", REFUND), "alice")
    changed = dict(REFUND, amount_cents=49_999)
    d = policy.evaluate("issue_refund", changed, role="agent", approval_token=token)
    assert d.action == DENY and "does not match" in d.reasons[0]


def test_approval_expires():
    clock = FakeClock()
    store = ApprovalStore(SECRET, ttl_seconds=60, clock=clock)
    fp = call_fingerprint("issue_refund", REFUND)
    token = store.issue(fp, "alice")
    clock.now += 61
    assert store.consume(token, fp) == (False, "approval expired")


def test_approval_signature_checked():
    store = ApprovalStore(SECRET)
    fp = call_fingerprint("issue_refund", REFUND)
    token = store.issue(fp, "alice")
    forged = token.replace("alice", "mallory")
    assert store.consume(forged, fp)[0] is False


def test_approval_from_other_secret_rejected():
    fp = call_fingerprint("issue_refund", REFUND)
    token = ApprovalStore(b"another-secret-0123456789").issue(fp, "alice")
    assert ApprovalStore(SECRET).consume(token, fp)[0] is False


def test_malformed_approval_rejected():
    assert ApprovalStore(SECRET).consume("garbage", "fp") == (False, "malformed approval")


def test_short_approval_secret_refused():
    with pytest.raises(ValueError):
        ApprovalStore(b"short")


def test_approval_without_store_denied():
    d = load_policy().evaluate("issue_refund", REFUND, role="agent", approval_token="x.y.z.w")
    assert d.action == DENY and "no approval store" in d.reasons[0]


def test_fingerprint_is_key_order_independent():
    a = call_fingerprint("t", {"a": 1, "b": 2})
    b = call_fingerprint("t", {"b": 2, "a": 1})
    assert a == b and a != call_fingerprint("t", {"a": 1, "b": 3})


# budgets


def test_budget_caps_total_calls():
    policy = load_policy()
    budget = TaskBudget(max_tool_calls=3)
    args = {"order_id": "ORD-12345678"}
    results = [policy.evaluate("lookup_order", args, role="agent", budget=budget).action for _ in range(4)]
    assert results == [ALLOW, ALLOW, ALLOW, DENY]


def test_budget_caps_per_tool_calls():
    policy = load_policy()
    budget = TaskBudget(max_tool_calls=100)
    args = {"order_id": "ORD-12345678"}
    actions = [policy.evaluate("lookup_order", args, role="agent", budget=budget).action for _ in range(6)]
    assert actions.count(ALLOW) == 5 and actions[-1] == DENY


def test_budget_caps_time():
    clock = FakeClock(0.0)
    policy = load_policy()
    budget = TaskBudget(max_seconds=10, started=0.0)
    clock.now = 11.0
    d = policy.evaluate("lookup_order", {"order_id": "ORD-12345678"}, role="agent", budget=budget, clock=clock)
    assert d.action == DENY and "time" in d.reasons[0]


def test_denied_calls_do_not_consume_budget():
    policy = load_policy()
    budget = TaskBudget(max_tool_calls=1)
    policy.evaluate("lookup_order", {"order_id": "bad"}, role="agent", budget=budget)
    assert budget.calls == 0


# lint


def test_example_policies_lint_clean():
    for path in sorted((ROOT / "examples" / "tool-policies").glob("*.yaml")):
        assert lint_policy(yaml.safe_load(path.read_text())) == [], path


def test_lint_flags_weak_policy():
    data = {
        "feature": "f",
        "tools": [
            {"name": "pay", "consequential": True, "schema": {"type": "object", "properties": {"note": {"type": "string"}}}},
            {"name": "raw", "roles": ["a"], "schema": {"type": "string"}},
        ],
    }
    problems = lint_policy(data)
    joined = "\n".join(problems)
    assert "no roles" in joined
    assert "max_calls_per_task" in joined
    assert "unbounded string" in joined
    assert "must be object" in joined


def test_lint_reports_malformed():
    assert lint_policy({"feature": "f"})
    assert lint_policy({"feature": "f", "tools": "nope"})


def test_main_exit_codes(tmp_path, capsys):
    good = ROOT / "examples" / "tool-policies" / "support-assistant.yaml"
    assert main([str(good)]) == 0
    bad = tmp_path / "bad.yaml"
    bad.write_text("feature: f\ntools:\n  - name: t\n    schema: {type: object, additionalProperties: true}\n")
    assert main([str(bad)]) == 1
    assert "additionalProperties" in capsys.readouterr().out

"""Tool call policy enforcement (LLM-17, LLM-18, LLM-20, LLM-21).

The model proposes a tool call. This module decides, in plain code, whether the
call may run. It checks the tool allowlist for the feature and role, validates
arguments against a strict schema, and holds consequential tools until a human
approves that exact call.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import time
from dataclasses import dataclass, field
from typing import Any

ALLOW = "allow"
DENY = "deny"
APPROVAL_REQUIRED = "approval_required"

_TYPES: dict[str, tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
    "array": (list,),
    "object": (dict,),
}


class PolicyError(ValueError):
    """Raised when a policy file is malformed."""


def validate_args(schema: dict, value: Any, path: str = "$") -> list[str]:
    """Validate value against a small, strict subset of JSON Schema.

    Supported keywords: type, properties, required, additionalProperties
    (defaults to False, which is the point), enum, maxLength, minLength,
    pattern (full match), minimum, maximum, items, maxItems.
    Returns a list of error strings. Empty means valid.
    """
    errors: list[str] = []
    expected = schema.get("type")
    if expected:
        types = _TYPES.get(expected)
        if types is None:
            return [f"{path}: unsupported schema type {expected!r}"]
        is_bool = isinstance(value, bool)
        if not isinstance(value, types) or (is_bool and expected in ("integer", "number")):
            return [f"{path}: expected {expected}"]

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: value not in allowed set")

    if isinstance(value, str):
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append(f"{path}: longer than {schema['maxLength']}")
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append(f"{path}: shorter than {schema['minLength']}")
        if "pattern" in schema and not re.fullmatch(schema["pattern"], value):
            errors.append(f"{path}: does not match pattern")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: above maximum {schema['maximum']}")

    if isinstance(value, list):
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: more than {schema['maxItems']} items")
        item_schema = schema.get("items")
        if item_schema:
            for i, item in enumerate(value):
                errors.extend(validate_args(item_schema, item, f"{path}[{i}]"))

    if isinstance(value, dict):
        props = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                errors.append(f"{path}.{name}: required")
        if not schema.get("additionalProperties", False):
            for name in value:
                if name not in props:
                    errors.append(f"{path}.{name}: unexpected field")
        for name, sub in props.items():
            if name in value:
                errors.extend(validate_args(sub, value[name], f"{path}.{name}"))

    return errors


@dataclass(frozen=True)
class Tool:
    name: str
    schema: dict
    consequential: bool = False
    roles: frozenset[str] = frozenset()
    max_calls_per_task: int | None = None


@dataclass
class Decision:
    action: str
    tool: str
    reasons: list[str] = field(default_factory=list)
    call_id: str | None = None

    @property
    def allowed(self) -> bool:
        return self.action == ALLOW


@dataclass
class TaskBudget:
    """Hard per task limits enforced by the orchestrator (LLM-21)."""

    max_tool_calls: int = 20
    max_seconds: float = 120.0
    started: float = field(default_factory=time.monotonic)
    calls: int = 0
    per_tool: dict[str, int] = field(default_factory=dict)


def call_fingerprint(tool: str, args: dict) -> str:
    """Stable hash of a tool call, used to bind an approval to exact arguments."""
    canonical = json.dumps({"tool": tool, "args": args}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class ApprovalStore:
    """Issues and checks single use approvals bound to one call fingerprint."""

    def __init__(self, secret: bytes, ttl_seconds: int = 300, clock=time.time):
        if len(secret) < 16:
            raise ValueError("approval secret must be at least 16 bytes")
        self._secret = secret
        self._ttl = ttl_seconds
        self._clock = clock
        self._used: set[str] = set()

    def issue(self, fingerprint: str, approver: str) -> str:
        issued = int(self._clock())
        payload = f"{fingerprint}.{approver}.{issued}"
        sig = hmac.new(self._secret, payload.encode(), hashlib.sha256).hexdigest()
        return f"{payload}.{sig}"

    def consume(self, token: str, fingerprint: str) -> tuple[bool, str]:
        parts = token.split(".")
        if len(parts) != 4:
            return False, "malformed approval"
        fp, approver, issued, sig = parts
        payload = f"{fp}.{approver}.{issued}"
        expected = hmac.new(self._secret, payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return False, "bad approval signature"
        if not hmac.compare_digest(fp, fingerprint):
            return False, "approval does not match these arguments"
        if not issued.isdigit() or self._clock() - int(issued) > self._ttl:
            return False, "approval expired"
        if token in self._used:
            return False, "approval already used"
        self._used.add(token)
        return True, f"approved by {approver}"


class ToolPolicy:
    """Allowlist and schema gate for model proposed tool calls."""

    def __init__(self, feature: str, tools: list[Tool], approvals: ApprovalStore | None = None):
        self.feature = feature
        self.tools = {t.name: t for t in tools}
        self.approvals = approvals

    @classmethod
    def from_dict(cls, data: dict, approvals: ApprovalStore | None = None) -> ToolPolicy:
        if not isinstance(data, dict) or "feature" not in data or "tools" not in data:
            raise PolicyError("policy needs 'feature' and 'tools'")
        tools = []
        for raw in data["tools"]:
            if "name" not in raw or "schema" not in raw:
                raise PolicyError("each tool needs 'name' and 'schema'")
            schema = raw["schema"]
            if schema.get("type") == "object" and schema.get("additionalProperties", False):
                raise PolicyError(f"tool {raw['name']}: additionalProperties must be false")
            tools.append(
                Tool(
                    name=raw["name"],
                    schema=schema,
                    consequential=bool(raw.get("consequential", False)),
                    roles=frozenset(raw.get("roles", [])),
                    max_calls_per_task=raw.get("max_calls_per_task"),
                )
            )
        return cls(data["feature"], tools, approvals)

    def evaluate(
        self,
        tool_name: str,
        args: Any,
        role: str,
        approval_token: str | None = None,
        budget: TaskBudget | None = None,
        clock=time.monotonic,
    ) -> Decision:
        tool = self.tools.get(tool_name)
        if tool is None:
            return Decision(DENY, tool_name, [f"tool not allowlisted for feature {self.feature}"])
        if tool.roles and role not in tool.roles:
            return Decision(DENY, tool_name, [f"role {role!r} may not call this tool"])
        if not isinstance(args, dict):
            return Decision(DENY, tool_name, ["arguments must be an object"])

        if budget is not None:
            if budget.calls >= budget.max_tool_calls:
                return Decision(DENY, tool_name, ["task tool call budget exhausted"])
            if clock() - budget.started > budget.max_seconds:
                return Decision(DENY, tool_name, ["task time budget exhausted"])
            used = budget.per_tool.get(tool_name, 0)
            if tool.max_calls_per_task is not None and used >= tool.max_calls_per_task:
                return Decision(DENY, tool_name, ["per tool call limit reached"])

        errors = validate_args(tool.schema, args)
        if errors:
            return Decision(DENY, tool_name, errors)

        fingerprint = call_fingerprint(tool_name, args)
        if tool.consequential:
            if approval_token is None:
                return Decision(APPROVAL_REQUIRED, tool_name, ["consequential tool"], fingerprint)
            if self.approvals is None:
                return Decision(DENY, tool_name, ["no approval store configured"], fingerprint)
            ok, why = self.approvals.consume(approval_token, fingerprint)
            if not ok:
                return Decision(DENY, tool_name, [why], fingerprint)

        if budget is not None:
            budget.calls += 1
            budget.per_tool[tool_name] = budget.per_tool.get(tool_name, 0) + 1
        return Decision(ALLOW, tool_name, [], fingerprint)


def lint_policy(data: Any) -> list[str]:
    """Check a policy document for the mistakes this module guards against."""
    try:
        policy = ToolPolicy.from_dict(data)
    except PolicyError as exc:
        return [str(exc)]
    except (TypeError, AttributeError) as exc:
        return [f"malformed policy: {exc}"]
    problems = []
    for tool in policy.tools.values():
        if tool.schema.get("type") != "object":
            problems.append(f"{tool.name}: top level schema type must be object")
        if not tool.roles:
            problems.append(f"{tool.name}: no roles listed, every role could call it")
        if tool.consequential and tool.max_calls_per_task is None:
            problems.append(f"{tool.name}: consequential tool without max_calls_per_task")
        for name, prop in tool.schema.get("properties", {}).items():
            if prop.get("type") == "string" and not (
                "maxLength" in prop or "enum" in prop or "pattern" in prop
            ):
                problems.append(f"{tool.name}.{name}: unbounded string, add maxLength, enum, or pattern")
    return problems


def main(argv: list[str] | None = None) -> int:
    import argparse

    import yaml

    parser = argparse.ArgumentParser(description="Lint tool policy files.")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args(argv)
    failed = False
    for path in args.files:
        with open(path, encoding="utf-8") as handle:
            problems = lint_policy(yaml.safe_load(handle))
        for problem in problems:
            print(f"{path}: {problem}")
        failed = failed or bool(problems)
        if not problems:
            print(f"{path}: ok")
    return 1 if failed else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

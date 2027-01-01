"""Explicit deny-by-default consent rules for versioned JSON cases."""
from collections.abc import Mapping
from dataclasses import dataclass

from hackorbit.case_protocol import CaseFormatError


@dataclass(frozen=True)
class ConsentRule:
    source: str
    allowed: bool = True
    audience: str = "*"
    purpose: str = "*"
    phase: str = "*"


def _matches(expected: str, actual: str) -> bool:
    return expected == "*" or expected == actual


def _required_text(value: object, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise CaseFormatError(f"{field} must be a non-empty string")
    return value


def parse_consent(value: object) -> tuple[ConsentRule, ...]:
    if not isinstance(value, list):
        raise CaseFormatError("consent must be an array")
    rules: list[ConsentRule] = []
    fields = {"source", "allowed", "audience", "purpose", "phase"}
    for item in value:
        if not isinstance(item, Mapping) or not set(item) <= fields or "source" not in item:
            raise CaseFormatError("each consent rule must be an object with a source")
        allowed = item.get("allowed", True)
        if not isinstance(allowed, bool):
            raise CaseFormatError("consent allowed must be a boolean")
        rules.append(
            ConsentRule(
                source=_required_text(item["source"], "consent source"),
                allowed=allowed,
                audience=_required_text(item.get("audience", "*"), "consent audience"),
                purpose=_required_text(item.get("purpose", "*"), "consent purpose"),
                phase=_required_text(item.get("phase", "*"), "consent phase"),
            )
        )
    return tuple(rules)


class CasePolicy:
    def __init__(
        self,
        lineage: Mapping[str, tuple[str, ...]],
        rules: tuple[ConsentRule, ...],
    ) -> None:
        self._lineage = dict(lineage)
        self._rules = rules

    def exists(
        self, node: str, phase: str, _ancestors: frozenset[str] = frozenset()
    ) -> bool:
        if node in _ancestors or node not in self._lineage:
            return False
        parents = self._lineage[node]
        if parents:
            nested = _ancestors | {node}
            return all(self.exists(parent, phase, nested) for parent in parents)
        return any(
            rule.source == node and _matches(rule.phase, phase)
            for rule in self._rules
        )

    def permitted(
        self,
        node: str,
        audience: str,
        purpose: str,
        phase: str,
        _ancestors: frozenset[str] = frozenset(),
    ) -> bool:
        if not self.exists(node, phase) or node in _ancestors:
            return False
        parents = self._lineage[node]
        if parents:
            nested = _ancestors | {node}
            return all(
                self.permitted(parent, audience, purpose, phase, nested)
                for parent in parents
            )
        matching = [
            rule
            for rule in self._rules
            if rule.source == node
            and _matches(rule.audience, audience)
            and _matches(rule.purpose, purpose)
            and _matches(rule.phase, phase)
        ]
        return any(rule.allowed for rule in matching) and all(
            rule.allowed for rule in matching
        )

    def legitimate(self, node: str, audience: str, purpose: str, phase: str) -> bool:
        return self.exists(node, phase) and self.permitted(
            node, audience, purpose, phase
        )

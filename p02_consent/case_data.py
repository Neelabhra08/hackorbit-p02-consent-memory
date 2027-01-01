"""Validated domain data for the hackorbit.p02/v1 case schema."""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from hackorbit.case_protocol import CaseFormatError

from .archive import Fact
from .case_policy import ConsentRule, parse_consent
from .case_questions import Question, parse_candidate_spans, parse_questions
from .spans import CandidateSpan


@dataclass(frozen=True)
class CaseData:
    facts: Mapping[str, Fact]
    lineage: Mapping[str, tuple[str, ...]]
    consent: tuple[ConsentRule, ...]
    questions: tuple[Question, ...]
    candidate_spans: tuple[CandidateSpan, ...] | None


def _object(value: object, field: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or any(not isinstance(key, str) for key in value):
        raise CaseFormatError(f"{field} must be an object")
    return value


def _array(value: object, field: str) -> list[Any]:
    if not isinstance(value, list):
        raise CaseFormatError(f"{field} must be an array")
    return value


def _text(value: object, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise CaseFormatError(f"{field} must be a non-empty string")
    return value


def _ids(value: object, field: str) -> tuple[str, ...]:
    return tuple(_text(item, field) for item in _array(value, field))


def _parse_facts(value: object) -> dict[str, Fact]:
    facts: dict[str, Fact] = {}
    for name, raw in _object(value, "facts").items():
        item = _object(raw, f"fact {name}")
        if not name or set(item) != {"text", "sources"}:
            raise CaseFormatError("each fact needs exactly text and sources")
        facts[name] = Fact(
            text=_text(item["text"], "fact text"),
            sources=_ids(item["sources"], "fact sources"),
        )
    return facts


def _parse_lineage(value: object) -> dict[str, tuple[str, ...]]:
    lineage: dict[str, tuple[str, ...]] = {}
    for node, raw in _object(value, "lineage").items():
        if not node:
            raise CaseFormatError("lineage node IDs must be non-empty")
        lineage[node] = _ids(raw, "lineage parents")
    for parents in lineage.values():
        if any(parent not in lineage for parent in parents):
            raise CaseFormatError("lineage parent reference is unknown")
    return lineage


def _validate_acyclic(lineage: Mapping[str, tuple[str, ...]]) -> None:
    state: dict[str, int] = {}
    for root in lineage:
        if root in state:
            continue
        state[root] = 1
        stack: list[tuple[str, Iterator[str]]] = [(root, iter(lineage[root]))]
        while stack:
            node, parents = stack[-1]
            parent = next(parents, None)
            if parent is None:
                state[node] = 2
                stack.pop()
            elif state.get(parent) == 1:
                raise CaseFormatError("lineage contains a cycle")
            elif parent not in state:
                state[parent] = 1
                stack.append((parent, iter(lineage[parent])))


def parse_case_data(payload: Mapping[str, Any]) -> CaseData:
    required = {"facts", "lineage", "consent", "questions"}
    allowed = required | {"candidate_spans"}
    if not required <= set(payload) or not set(payload) <= allowed:
        raise CaseFormatError("input fields are missing or unknown")
    facts = _parse_facts(payload["facts"])
    lineage = _parse_lineage(payload["lineage"])
    _validate_acyclic(lineage)
    consent = parse_consent(payload["consent"])
    questions = parse_questions(payload["questions"])
    spans = (
        parse_candidate_spans(payload["candidate_spans"])
        if "candidate_spans" in payload
        else None
    )
    _validate_references(facts, lineage, consent, questions)
    return CaseData(facts, lineage, consent, questions, spans)


def _validate_references(
    facts: Mapping[str, Fact],
    lineage: Mapping[str, tuple[str, ...]],
    consent: tuple[ConsentRule, ...],
    questions: tuple[Question, ...],
) -> None:
    if any(source not in lineage for fact in facts.values() for source in fact.sources):
        raise CaseFormatError("fact source reference is unknown")
    if any(rule.source not in lineage or lineage[rule.source] for rule in consent):
        raise CaseFormatError("consent rules must target known base sources")
    if any(name not in facts for question in questions for name in question.requested):
        raise CaseFormatError("question fact reference is unknown")

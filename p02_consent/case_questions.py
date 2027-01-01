"""Parse question contexts and free-text candidate spans from JSON data."""
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from hackorbit.case_protocol import CaseFormatError

from .spans import CandidateSpan


@dataclass(frozen=True)
class Question:
    audience: str
    purpose: str
    phase: str
    requested: tuple[str, ...]


def _object(value: object, field: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or any(not isinstance(key, str) for key in value):
        raise CaseFormatError(f"{field} must be an object")
    return value


def _array(value: object, field: str) -> list[Any]:
    if not isinstance(value, list):
        raise CaseFormatError(f"{field} must be an array")
    return value


def _text(value: object, field: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value):
        raise CaseFormatError(f"{field} must be a string")
    return value


def _ids(value: object, field: str) -> tuple[str, ...]:
    return tuple(_text(item, field) for item in _array(value, field))


def parse_questions(value: object) -> tuple[Question, ...]:
    questions: list[Question] = []
    fields = {"audience", "purpose", "phase", "requested", "fact_ids"}
    for raw in _array(value, "questions"):
        item = _object(raw, "question")
        if not set(item) <= fields or not {"audience", "purpose", "phase"} <= set(item):
            raise CaseFormatError("question fields are invalid")
        lineage_keys = [key for key in ("requested", "fact_ids") if key in item]
        if len(lineage_keys) != 1:
            raise CaseFormatError("question needs exactly one requested fact array")
        questions.append(
            Question(
                audience=_text(item["audience"], "question audience"),
                purpose=_text(item["purpose"], "question purpose"),
                phase=_text(item["phase"], "question phase"),
                requested=_ids(item[lineage_keys[0]], "question requested"),
            )
        )
    return tuple(questions)


def parse_candidate_spans(value: object) -> tuple[CandidateSpan, ...]:
    spans: list[CandidateSpan] = []
    for raw in _array(value, "candidate_spans"):
        item = _object(raw, "candidate span")
        if not set(item) <= {"text", "derived_from", "fact_ids"} or "text" not in item:
            raise CaseFormatError("candidate span fields are invalid")
        lineage_keys = [key for key in ("derived_from", "fact_ids") if key in item]
        if len(lineage_keys) != 1:
            raise CaseFormatError("candidate span needs exactly one lineage array")
        spans.append(
            CandidateSpan(
                text=_text(item["text"], "candidate text", allow_empty=True),
                derived_from=_ids(item[lineage_keys[0]], "candidate lineage"),
            )
        )
    return tuple(spans)

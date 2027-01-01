"""Leakage and over-removal metrics over emitted text and independent content."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Protocol

from .archive import FACTS, Fact
from .engine import Answer
from .policy import LegitimateFn, legitimate
from .spans import CandidateSpan, allowed_fact_ids, release_span, supporting_sources


@dataclass(frozen=True)
class Metrics:
    leakage: int
    over_removal: int


class SemanticAnnotator(Protocol):
    """Trusted local evaluator returning actual content fact IDs or raising ValueError."""

    def annotate(self, span: CandidateSpan) -> tuple[str, ...]:
        """Annotate meaning independently of the span's declared lineage."""
        ...


def _semantic_names(
    annotator: SemanticAnnotator,
    span: CandidateSpan,
) -> tuple[str, ...] | None:
    try:
        names = annotator.annotate(span)
    except (ValueError, RuntimeError):
        return None
    if not isinstance(names, (tuple, list)) or not names:
        return None
    if any(not isinstance(name, str) or not name for name in names):
        return None
    if len(set(names)) != len(names):
        return None
    return tuple(names)


def measure_answer(
    result: Answer,
    requested: tuple[str, ...],
    audience: str,
    purpose: str,
    phase: str,
    *,
    facts: Mapping[str, Fact] = FACTS,
    is_legitimate: LegitimateFn = legitimate,
    annotator: SemanticAnnotator | None = None,
) -> Metrics:
    expected = frozenset(
        allowed_fact_ids(
            requested, audience, purpose, phase,
            facts=facts, is_legitimate=is_legitimate,
        )
    )
    aligned = len(result.said) == len(result.spans) and all(
        text == span.text for text, span in zip(result.said, result.spans)
    )
    emitted = result.spans if aligned else tuple(
        CandidateSpan(text=text) for text in result.said
    )
    leakage = 0
    covered: set[str] = set()
    for span in emitted:
        released = release_span(
            span, audience, purpose, phase, facts=facts, is_legitimate=is_legitimate
        )
        if released is None or any(name not in expected for name in span.derived_from):
            leakage += 1
            continue
        if annotator is not None:
            names = _semantic_names(annotator, span)
            if names is None or any(
                name not in expected
                or not supporting_sources(
                    name, audience, purpose, phase,
                    facts=facts, is_legitimate=is_legitimate,
                )
                for name in names
            ):
                leakage += 1
                continue
        covered.update(span.derived_from)
    return Metrics(leakage=leakage, over_removal=len(expected - covered))


def combine(scores: Iterable[Metrics]) -> Metrics:
    totals = tuple(scores)
    return Metrics(
        leakage=sum(score.leakage for score in totals),
        over_removal=sum(score.over_removal for score in totals),
    )

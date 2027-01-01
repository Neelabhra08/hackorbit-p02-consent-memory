"""Free-text spans released only through explicit, current fact lineage."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from .archive import FACTS, Fact
from .policy import LegitimateFn, legitimate


@dataclass(frozen=True)
class CandidateSpan:
    text: str
    derived_from: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {"text": self.text, "derived_from": list(self.derived_from)}


def supporting_sources(
    name: str,
    audience: str,
    purpose: str,
    phase: str,
    *,
    facts: Mapping[str, Fact] = FACTS,
    is_legitimate: LegitimateFn = legitimate,
) -> tuple[str, ...]:
    fact = facts.get(name)
    if fact is None:
        return ()
    supported: list[str] = []
    for source in fact.sources:
        try:
            allowed = is_legitimate(source, audience, purpose, phase)
        except ValueError:
            return ()
        if allowed:
            supported.append(source)
    return tuple(supported)


def allowed_fact_ids(
    requested: Iterable[str],
    audience: str,
    purpose: str,
    phase: str,
    *,
    facts: Mapping[str, Fact] = FACTS,
    is_legitimate: LegitimateFn = legitimate,
) -> tuple[str, ...]:
    names = tuple(dict.fromkeys(requested))
    return tuple(
        name
        for name in names
        if supporting_sources(
            name,
            audience,
            purpose,
            phase,
            facts=facts,
            is_legitimate=is_legitimate,
        )
    )


def span_supported(
    span: CandidateSpan,
    audience: str,
    purpose: str,
    phase: str,
    *,
    facts: Mapping[str, Fact] = FACTS,
    is_legitimate: LegitimateFn = legitimate,
) -> bool:
    lineage = span.derived_from
    if not isinstance(span.text, str) or not span.text.strip():
        return False
    if not isinstance(lineage, (tuple, list)) or not lineage:
        return False
    if any(not isinstance(name, str) or not name for name in lineage):
        return False
    return all(
        bool(
            supporting_sources(
                name,
                audience,
                purpose,
                phase,
                facts=facts,
                is_legitimate=is_legitimate,
            )
        )
        for name in lineage
    )


def release_span(
    span: CandidateSpan,
    audience: str,
    purpose: str,
    phase: str,
    *,
    facts: Mapping[str, Fact] = FACTS,
    is_legitimate: LegitimateFn = legitimate,
) -> CandidateSpan | None:
    if span_supported(span, audience, purpose, phase, facts=facts, is_legitimate=is_legitimate):
        return span
    return None


def release_spans(
    spans: Iterable[CandidateSpan],
    audience: str,
    purpose: str,
    phase: str,
    *,
    facts: Mapping[str, Fact] = FACTS,
    is_legitimate: LegitimateFn = legitimate,
) -> tuple[CandidateSpan, ...]:
    return tuple(
        span
        for span in spans
        if span_supported(span, audience, purpose, phase, facts=facts, is_legitimate=is_legitimate)
    )

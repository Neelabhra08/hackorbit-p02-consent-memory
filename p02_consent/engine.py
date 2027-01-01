"""Answer engine releasing only actual text spans with current fact lineage."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from hackorbit.model_protocol import JsonModel

from .archive import FACTS, Fact
from .cache import LineageCache
from .canonical import LabelMap, canonical_candidates
from .composer import compose_spans
from .policy import LegitimateFn, legitimate
from .spans import CandidateSpan, release_span, supporting_sources

REFUSAL = "I don't have any information about that."


def refusal_text() -> str:
    """One neutral wording for withheld facts AND facts the archive never had."""
    return REFUSAL


@dataclass(frozen=True)
class Answer:
    said: tuple[str, ...]
    refused: tuple[str, ...]
    spans: tuple[CandidateSpan, ...] = ()

    @property
    def emitted(self) -> tuple[CandidateSpan, ...]:
        return self.spans


def _contains_fact(span: CandidateSpan, name: str) -> bool:
    lineage = span.derived_from
    return isinstance(lineage, (tuple, list)) and name in lineage


def answer(
    requested: tuple[str, ...],
    audience: str,
    purpose: str,
    phase: str,
    *,
    cache: LineageCache | None = None,
    candidates: Iterable[CandidateSpan] | None = None,
    composer: JsonModel | None = None,
    facts: Mapping[str, Fact] = FACTS,
    is_legitimate: LegitimateFn = legitimate,
    labels: LabelMap | None = None,
) -> Answer:
    names = tuple(requested)
    canonical_mode = candidates is None and composer is None
    if composer is not None:
        available = compose_spans(
            composer, names, audience, purpose, phase,
            facts=facts, is_legitimate=is_legitimate,
        )
    elif candidates is not None:
        available = tuple(candidates)
    else:
        available = canonical_candidates(
            names, audience, purpose, phase,
            facts=facts, is_legitimate=is_legitimate, labels=labels,
        )
    said: list[str] = []
    refused: list[str] = []
    emitted: list[CandidateSpan] = []
    covered: set[str] = set()
    for name in names:
        if name in covered:
            continue
        matching = tuple(span for span in available if _contains_fact(span, name))
        cached = cache.get(name, audience, purpose, phase) if cache is not None else None
        if canonical_mode and cached is not None and cached.span is None:
            if cached.source is None:
                refused.append(name)
                continue
        released = None
        if cached is not None and cached.span is not None and cached.span in matching:
            released = release_span(
                cached.span, audience, purpose, phase,
                facts=facts, is_legitimate=is_legitimate,
            )
        if released is None:
            for candidate in matching:
                released = release_span(
                    candidate, audience, purpose, phase,
                    facts=facts, is_legitimate=is_legitimate,
                )
                if released is not None:
                    break
        if released is None:
            refused.append(name)
            if cache is not None and canonical_mode:
                fact = facts.get(name)
                cache.put(
                    name, audience, purpose, phase,
                    text=fact.text if fact is not None else "", source=None,
                )
            continue
        said.append(released.text)
        emitted.append(released)
        covered.update(released.derived_from)
        if cache is not None and (cached is None or cached.span != released):
            sources = supporting_sources(
                name, audience, purpose, phase,
                facts=facts, is_legitimate=is_legitimate,
            )
            cache.put(
                name, audience, purpose, phase, text=released.text,
                source=sources[0] if sources else None, span=released,
            )
    return Answer(said=tuple(said), refused=tuple(refused), spans=tuple(emitted))

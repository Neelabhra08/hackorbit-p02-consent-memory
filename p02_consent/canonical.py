"""Deterministic canonical candidates with the archive's original citations."""
from collections.abc import Mapping

from .archive import FACTS, LABEL_PUBLIC, LABEL_STAFF, Fact
from .policy import LegitimateFn, legitimate
from .spans import CandidateSpan, supporting_sources

LabelMap = Mapping[str, Mapping[str, str]]
DEFAULT_LABELS: LabelMap = {"staff": LABEL_STAFF, "public": LABEL_PUBLIC}


def citation_label(
    source: str, audience: str, labels: LabelMap | None = None
) -> str | None:
    label_maps = DEFAULT_LABELS if labels is None else labels
    selected = label_maps.get(audience, label_maps.get("public", {}))
    return selected.get(source)


def canonical_candidates(
    requested: tuple[str, ...],
    audience: str,
    purpose: str,
    phase: str,
    *,
    facts: Mapping[str, Fact] = FACTS,
    is_legitimate: LegitimateFn = legitimate,
    labels: LabelMap | None = None,
) -> tuple[CandidateSpan, ...]:
    candidates: list[CandidateSpan] = []
    for name in requested:
        fact = facts.get(name)
        sources = supporting_sources(
            name, audience, purpose, phase, facts=facts, is_legitimate=is_legitimate
        )
        source = sources[0] if sources else None
        label = citation_label(source, audience, labels) if source is not None else None
        if fact is not None and source is not None and (
            labels is not None or label is not None
        ):
            text = fact.text if label is None else f"{fact.text}  [{label}]"
            candidates.append(CandidateSpan(text=text, derived_from=(name,)))
        else:
            candidates.append(CandidateSpan(text=""))
    return tuple(candidates)

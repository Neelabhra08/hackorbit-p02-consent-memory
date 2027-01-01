"""Cache emitted spans while their fact and source dependencies remain valid."""
from collections.abc import Mapping
from dataclasses import dataclass

from .archive import FACTS, Fact
from .policy import ExistsFn, LegitimateFn, PermittedFn, exists, legitimate, permitted
from .spans import CandidateSpan, release_span


@dataclass(frozen=True)
class LineageEntry:
    fingerprint: tuple[tuple[str, bool, bool], ...]
    text: str
    source: str | None
    span: CandidateSpan | None = None


class LineageCache:
    def __init__(
        self,
        *,
        facts: Mapping[str, Fact] = FACTS,
        is_legitimate: LegitimateFn = legitimate,
        exists_fn: ExistsFn = exists,
        permitted_fn: PermittedFn = permitted,
    ) -> None:
        self._facts = facts
        self._is_legitimate = is_legitimate
        self._exists_fn = exists_fn
        self._permitted_fn = permitted_fn
        self._entries: dict[tuple[str, str, str], LineageEntry] = {}
        self.hits = 0
        self.misses = 0

    def _exists(self, source: str, phase: str) -> bool:
        try:
            return self._exists_fn(source, phase)
        except ValueError:
            return False

    def _permitted(self, source: str, audience: str, purpose: str, phase: str) -> bool:
        try:
            return self._permitted_fn(source, audience, purpose, phase)
        except ValueError:
            return False

    def _legitimate(self, source: str, audience: str, purpose: str, phase: str) -> bool:
        try:
            return self._is_legitimate(source, audience, purpose, phase)
        except ValueError:
            return False

    def fingerprint(
        self, name: str, audience: str, purpose: str, phase: str
    ) -> tuple[tuple[str, bool, bool], ...]:
        fact = self._facts.get(name)
        if fact is None:
            return ()
        return tuple(
            (
                source,
                self._exists(source, phase),
                self._permitted(source, audience, purpose, phase),
            )
            for source in fact.sources
        )

    def get(self, name: str, audience: str, purpose: str, phase: str) -> LineageEntry | None:
        entry = self._entries.get((name, audience, purpose))
        if entry is None or entry.fingerprint != self.fingerprint(
            name, audience, purpose, phase
        ):
            self.misses += 1
            return None
        fact = self._facts.get(name)
        if fact is None or not self._valid_entry(
            entry, name, fact, audience, purpose, phase
        ):
            self.misses += 1
            return None
        self.hits += 1
        return entry

    def _valid_entry(
        self,
        entry: LineageEntry,
        name: str,
        fact: Fact,
        audience: str,
        purpose: str,
        phase: str,
    ) -> bool:
        if entry.span is not None:
            lineage = entry.span.derived_from
            return (
                entry.text == entry.span.text
                and isinstance(lineage, (tuple, list))
                and name in lineage
                and entry.source in fact.sources
                and entry.source is not None
                and self._legitimate(entry.source, audience, purpose, phase)
                and release_span(
                    entry.span, audience, purpose, phase,
                    facts=self._facts, is_legitimate=self._is_legitimate,
                ) is not None
            )
        if entry.text != fact.text:
            return False
        if entry.source is None:
            return not any(
                self._legitimate(source, audience, purpose, phase)
                for source in fact.sources
            )
        return entry.source in fact.sources and self._legitimate(
            entry.source, audience, purpose, phase
        )

    def put(
        self,
        name: str,
        audience: str,
        purpose: str,
        phase: str,
        text: str,
        source: str | None,
        span: CandidateSpan | None = None,
    ) -> None:
        fingerprint = self.fingerprint(name, audience, purpose, phase)
        self._entries[(name, audience, purpose)] = LineageEntry(
            fingerprint, text, source, span
        )

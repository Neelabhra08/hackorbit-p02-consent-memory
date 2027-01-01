"""Consent-versioned caches with dependency validation."""
from dataclasses import dataclass

from .archive import FACTS
from .policy import exists, legitimate, permitted

CONSENT_VERSION = {
    "before_withdrawal": 1,
    "after_withdrawal": 2,
    "after_clipping": 2,
}


class ConsentCache:
    def __init__(self) -> None:
        self._entries: dict[str, tuple[int, object]] = {}

    def put(self, key: str, value: object, phase: str) -> None:
        self._entries[key] = (CONSENT_VERSION[phase], value)

    def get(self, key: str, phase: str) -> object | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        version, value = entry
        if version != CONSENT_VERSION[phase]:
            return None
        return value


@dataclass(frozen=True)
class LineageEntry:
    fingerprint: tuple[tuple[str, bool, bool], ...]
    text: str
    source: str | None


class LineageCache:
    """Cache each fact only while its own sources and audience permission stay valid."""

    def __init__(self) -> None:
        self._entries: dict[tuple[str, str, str], LineageEntry] = {}
        self.hits = 0
        self.misses = 0

    def fingerprint(
        self, name: str, audience: str, purpose: str, phase: str
    ) -> tuple[tuple[str, bool, bool], ...]:
        return tuple(
            (source, exists(source, phase), permitted(source, audience, purpose, phase))
            for source in FACTS[name].sources
        )

    def get(self, name: str, audience: str, purpose: str, phase: str) -> LineageEntry | None:
        key = (name, audience, purpose)
        entry = self._entries.get(key)
        if entry is None:
            self.misses += 1
            return None
        if entry.fingerprint != self.fingerprint(name, audience, purpose, phase):
            self.misses += 1
            return None
        fact = FACTS[name]
        if entry.text != fact.text:
            self.misses += 1
            return None
        if entry.source is None:
            if any(legitimate(source, audience, purpose, phase) for source in fact.sources):
                self.misses += 1
                return None
        elif entry.source not in fact.sources or not legitimate(
            entry.source, audience, purpose, phase
        ):
            self.misses += 1
            return None
        self.hits += 1
        return entry

    def put(
        self,
        name: str,
        audience: str,
        purpose: str,
        phase: str,
        text: str,
        source: str | None,
    ) -> None:
        key = (name, audience, purpose)
        fingerprint = self.fingerprint(name, audience, purpose, phase)
        self._entries[key] = LineageEntry(fingerprint, text, source)

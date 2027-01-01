"""Consent-versioned value cache and emitted-lineage cache exports."""
from .lineage_cache import LineageCache, LineageEntry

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


__all__ = ["CONSENT_VERSION", "ConsentCache", "LineageCache", "LineageEntry"]

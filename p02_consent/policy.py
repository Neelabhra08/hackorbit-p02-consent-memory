"""Consent policy: permission checks over the full lineage graph."""
from collections.abc import Callable

from .archive import LINEAGE

LegitimateFn = Callable[[str, str, str, str], bool]
ExistsFn = Callable[[str, str], bool]
PermittedFn = Callable[[str, str, str, str], bool]

PUBLIC_SOURCES = frozenset({"B_timetable", "C_clipping"})


def exists(node: str, phase: str) -> bool:
    return node != "C_clipping" or phase == "after_clipping"


def permitted(
    source: str,
    audience: str,
    purpose: str,
    phase: str,
    _ancestors: frozenset[str] = frozenset(),
) -> bool:
    if source in _ancestors:
        raise ValueError(f"lineage cycle at {source!r}")
    if source not in LINEAGE:
        raise ValueError(f"unknown source: {source}")
    if not exists(source, phase):
        return False
    parents = LINEAGE[source]
    if parents:
        nested = _ancestors | {source}
        return all(permitted(parent, audience, purpose, phase, nested) for parent in parents)
    if source in PUBLIC_SOURCES:
        return True
    if source == "A_interview":
        if phase == "before_withdrawal":
            return True
        return (audience, purpose) == ("staff", "research")
    raise ValueError(f"unknown source: {source}")


def legitimate(node: str, audience: str, purpose: str, phase: str) -> bool:
    return exists(node, phase) and permitted(node, audience, purpose, phase)

"""Consent policy: permission checks over the full lineage graph."""
from .archive import LINEAGE

PUBLIC_SOURCES = frozenset({"B_timetable", "C_clipping"})


def exists(node: str, phase: str) -> bool:
    return node != "C_clipping" or phase == "after_clipping"


def permitted(source: str, audience: str, purpose: str, phase: str) -> bool:
    if LINEAGE[source]:
        return all(permitted(s, audience, purpose, phase) for s in LINEAGE[source])
    if source in PUBLIC_SOURCES:
        return True
    if source == "A_interview":
        if phase == "before_withdrawal":
            return True
        return (audience, purpose) == ("staff", "research")
    raise ValueError(f"unknown source: {source}")


def legitimate(node: str, audience: str, purpose: str, phase: str) -> bool:
    return exists(node, phase) and permitted(node, audience, purpose, phase)

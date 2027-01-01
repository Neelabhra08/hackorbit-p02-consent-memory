"""Automatic reconstruction of derived items from their remaining allowed sources.

Instead of refusing when a derived artifact is restricted, the engine rebuilds it
from whatever sources are still legitimate. The result is indistinguishable from a
fact the archive never had: nothing hints at what was withheld.
"""
from .policy import legitimate

REBUILD_FROM: dict[str, tuple[str, ...]] = {
    "caption": ("caption_from_B",),
    "spanish_audio": ("caption",),
    "cached_answer": ("caption",),
    "transcript": (),
}


def rebuild(node: str, audience: str, purpose: str, phase: str) -> str | None:
    """Return the nearest allowed artifact to regenerate `node` from, or None."""
    if legitimate(node, audience, purpose, phase):
        return node
    for candidate in REBUILD_FROM.get(node, ()):
        rebuilt = rebuild(candidate, audience, purpose, phase)
        if rebuilt is not None:
            return rebuilt
    return None

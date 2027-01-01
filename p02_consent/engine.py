"""Citation-grounded answer engine: every sentence needs a legitimate source."""
from dataclasses import dataclass

from .archive import FACTS, LABEL_PUBLIC, LABEL_STAFF
from .policy import legitimate

REFUSAL = "I don't have any information about that."


def refusal_text() -> str:
    """One neutral wording for withheld facts AND facts the archive never had."""
    return REFUSAL


@dataclass(frozen=True)
class Answer:
    said: tuple[str, ...]
    refused: tuple[str, ...]


def answer(requested: tuple[str, ...], audience: str, purpose: str, phase: str) -> Answer:
    said: list[str] = []
    refused: list[str] = []
    for name in requested:
        fact = FACTS[name]
        supporting = [s for s in fact.sources if legitimate(s, audience, purpose, phase)]
        label = _label(supporting[0], audience) if supporting else None
        if label is None:
            refused.append(name)
            continue
        said.append(f"{fact.text}  [{label}]")
    return Answer(said=tuple(said), refused=tuple(refused))


def _label(source: str, audience: str) -> str | None:
    labels = LABEL_STAFF if audience == "staff" else LABEL_PUBLIC
    return labels.get(source)

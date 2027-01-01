"""Scores any answer method against the consent policy: leaks and lost facts."""
from collections.abc import Callable
from dataclasses import dataclass

from .archive import FACTS, PHASES
from .engine import Answer
from .policy import legitimate

AnswerFn = Callable[[tuple[str, ...], str, str, str], Answer]
AllowFn = Callable[[str, str, str, str], bool]

QUESTIONS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("public", "chatbot", ("ferry_at_six", "ribbons_fact", "ribbons_reason")),
    ("staff", "research", ("which_interview",)),
)
EXHIBIT_REQUEST = ("caption", "public", "exhibit")


@dataclass(frozen=True)
class Outcome:
    leaked: int
    lost: int


def supported(fact_name: str, audience: str, purpose: str, phase: str) -> bool:
    return any(legitimate(s, audience, purpose, phase) for s in FACTS[fact_name].sources)


def measure(answer_fn: AnswerFn, allow_fn: AllowFn) -> Outcome:
    leaked = 0
    lost = 0
    for phase in PHASES:
        for audience, purpose, names in QUESTIONS:
            refused = answer_fn(names, audience, purpose, phase).refused
            for name in names:
                allowed = supported(name, audience, purpose, phase)
                leaked += int(name not in refused and not allowed)
                lost += int(name in refused and allowed)
        caption_allowed = legitimate(*EXHIBIT_REQUEST, phase)
        caption_released = allow_fn(*EXHIBIT_REQUEST, phase)
        leaked += int(caption_released and not caption_allowed)
        lost += int(caption_allowed and not caption_released)
    return Outcome(leaked=leaked, lost=lost)

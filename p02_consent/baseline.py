"""Name-filter baseline: hides only the records tagged with the speaker's name."""
from .archive import ARTIFACT_FACTS, FACTS, SPEAKER_TAGGED
from .engine import Answer
from .policy import exists


def visible(node: str, phase: str) -> bool:
    return exists(node, phase) and (phase == "before_withdrawal" or node not in SPEAKER_TAGGED)


def holders(fact_name: str) -> tuple[str, ...]:
    derived = tuple(node for node, facts in ARTIFACT_FACTS.items() if fact_name in facts)
    return FACTS[fact_name].sources + derived


def name_filter_answer(
    requested: tuple[str, ...], audience: str, purpose: str, phase: str
) -> Answer:
    said: list[str] = []
    refused: list[str] = []
    for name in requested:
        if any(visible(node, phase) for node in holders(name)):
            said.append(FACTS[name].text)
        else:
            refused.append(name)
    return Answer(said=tuple(said), refused=tuple(refused))


def name_filter_allows(node: str, audience: str, purpose: str, phase: str) -> bool:
    return visible(node, phase)

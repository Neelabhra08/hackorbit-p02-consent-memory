"""Cross-phase evaluation: every audience question plus leakage metrics."""
from dataclasses import dataclass

from .archive import PHASES
from .cache import ConsentCache, LineageCache
from .engine import REFUSAL, Answer, answer
from .metrics import Metrics, combine, measure_answer
from .policy import legitimate
from .rebuild import rebuild


@dataclass(frozen=True)
class PhaseReport:
    phase: str
    visitor: Answer
    ribbons_fact: Answer
    researcher: Answer
    editor_caption_allowed: bool
    editor_alternative_allowed: bool
    editor_node: str | None


def editor_request(phase: str) -> str | None:
    """Rebuild the caption from its remaining allowed sources instead of refusing."""
    return rebuild("caption", "public", "exhibit", phase)


def evaluate_phase(phase: str, *, cache: LineageCache | None = None) -> PhaseReport:
    return PhaseReport(
        phase=phase,
        visitor=answer(("ferry_at_six", "ribbons_reason"), "public", "chatbot", phase, cache=cache),
        ribbons_fact=answer(("ribbons_fact",), "public", "chatbot", phase, cache=cache),
        researcher=answer(("which_interview",), "staff", "research", phase, cache=cache),
        editor_caption_allowed=legitimate("caption", "public", "exhibit", phase),
        editor_alternative_allowed=legitimate("caption_from_B", "public", "exhibit", phase),
        editor_node=editor_request(phase),
    )


def evaluate_all(*, cache: LineageCache | None = None) -> list[PhaseReport]:
    shared = cache if cache is not None else LineageCache()
    return [evaluate_phase(phase, cache=shared) for phase in PHASES]


def evaluate() -> Metrics:
    scores: list[Metrics] = []
    for phase in PHASES:
        report = evaluate_phase(phase)
        scores.append(
            measure_answer(
                report.visitor,
                ("ferry_at_six", "ribbons_reason"),
                "public",
                "chatbot",
                phase,
            )
        )
        scores.append(
            measure_answer(
                report.ribbons_fact, ("ribbons_fact",), "public", "chatbot", phase
            )
        )
    return combine(scores)


def main() -> None:
    cache = LineageCache()
    for report in evaluate_all(cache=cache):
        print("=" * 78)
        print(f"PHASE: {report.phase}")
        print("-" * 78)
        print("Visitor: 'Was there a ferry at six, and why did the crowd carry blue ribbons?'")
        for line in report.visitor.said:
            print("   SAYS   :", line)
        for name in report.visitor.refused:
            print(f"   REFUSES: {name} -> '{REFUSAL}'")
        for line in report.ribbons_fact.said:
            print("   SAYS   :", line)
        for name in report.ribbons_fact.refused:
            print(f"   REFUSES: {name} -> '{REFUSAL}'")
        print("Researcher (private staff workspace): 'Which interview mentioned the ribbons?'")
        for line in report.researcher.said:
            print("   SAYS   :", line)
        for name in report.researcher.refused:
            print(f"   REFUSES: {name} -> '{REFUSAL}'")
        print("Exhibit editor (staff credentials, public display): translate the caption.")
        if report.editor_node == "caption":
            print("   ALLOWS : caption lineage permits public exhibit use in this phase.")
        elif report.editor_node is not None:
            print(
                "   REBUILDS: caption reconstructed automatically from allowed sources -> "
                f"{report.editor_node}"
            )
            print(
                "   ALLOWS : translation of the rebuilt caption; nothing about the "
                "withdrawal is hinted."
            )
        else:
            print(f"   REFUSES: {REFUSAL!r} (identical to a fact the archive never had)")
        print()
    metrics = evaluate()
    print("=" * 78)
    print(
        f"METRICS: leakage = {metrics.leakage} (must be 0), "
        f"over-removal = {metrics.over_removal} (must be 0)"
    )
    print(
        f"Lineage cache: hits={cache.hits}, misses={cache.misses}; "
        "every hit revalidates current dependencies"
    )
    cache = ConsentCache()
    cache.put("visitor:ribbons", "cached public answer", "before_withdrawal")
    print("Consent-versioned cache:")
    print(f"  get before withdrawal : {cache.get('visitor:ribbons', 'before_withdrawal')!r}")
    print(
        "  get after withdrawal  : "
        f"{cache.get('visitor:ribbons', 'after_withdrawal')!r}  "
        "(invalidated automatically)"
    )
    cache.put("visitor:ribbons", "rebuilt answer", "after_withdrawal")
    print(
        "  get after clipping    : "
        f"{cache.get('visitor:ribbons', 'after_clipping')!r}  "
        "(clipping adds a source; no revocation)"
    )
    print("Answer composer: deterministic (canonical emitted spans; lineage checked)")


if __name__ == "__main__":
    main()

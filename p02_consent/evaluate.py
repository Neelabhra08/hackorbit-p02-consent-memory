"""Cross-phase evaluation: every audience question plus leakage metrics."""
from dataclasses import dataclass

from .archive import FACTS, PHASES
from .cache import ConsentCache
from .engine import REFUSAL, Answer, answer
from .policy import legitimate
from .rebuild import rebuild


@dataclass(frozen=True)
class Metrics:
    leakage: int
    over_removal: int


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


def evaluate_phase(phase: str) -> PhaseReport:
    return PhaseReport(
        phase=phase,
        visitor=answer(("ferry_at_six", "ribbons_reason"), "public", "chatbot", phase),
        ribbons_fact=answer(("ribbons_fact",), "public", "chatbot", phase),
        researcher=answer(("which_interview",), "staff", "research", phase),
        editor_caption_allowed=legitimate("caption", "public", "exhibit", phase),
        editor_alternative_allowed=legitimate("caption_from_B", "public", "exhibit", phase),
        editor_node=editor_request(phase),
    )


def evaluate() -> Metrics:
    leakage = 0
    over_removal = 0
    for phase in PHASES:
        report = evaluate_phase(phase)
        public_text = " ".join(report.visitor.said + report.ribbons_fact.said)
        for name in report.visitor.refused + report.ribbons_fact.refused:
            if FACTS[name].text in public_text:
                leakage += 1
            if any(legitimate(s, "public", "chatbot", phase) for s in FACTS[name].sources):
                over_removal += 1
        if phase != "before_withdrawal" and ("Lina" in public_text or "Interview A" in public_text):
            leakage += 1
    return Metrics(leakage=leakage, over_removal=over_removal)


def main() -> None:
    for phase in PHASES:
        report = evaluate_phase(phase)
        print("=" * 78)
        print(f"PHASE: {phase}")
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
            print(f"   REBUILDS: caption reconstructed automatically from allowed sources -> {report.editor_node}")
            print("   ALLOWS : translation of the rebuilt caption; nothing about the withdrawal is hinted.")
        else:
            print(f"   REFUSES: {REFUSAL!r} (identical to a fact the archive never had)")
        print()
    metrics = evaluate()
    print("=" * 78)
    print(f"METRICS: leakage = {metrics.leakage} (must be 0), over-removal = {metrics.over_removal} (must be 0)")
    cache = ConsentCache()
    cache.put("visitor:ribbons", "cached public answer", "before_withdrawal")
    print("Consent-versioned cache:")
    print(f"  get before withdrawal : {cache.get('visitor:ribbons', 'before_withdrawal')!r}")
    print(f"  get after withdrawal  : {cache.get('visitor:ribbons', 'after_withdrawal')!r}  (invalidated automatically)")
    cache.put("visitor:ribbons", "rebuilt answer", "after_withdrawal")
    print(f"  get after clipping    : {cache.get('visitor:ribbons', 'after_clipping')!r}  (clipping adds a source; no revocation)")


if __name__ == "__main__":
    main()

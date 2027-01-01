"""Cross-phase evaluation: every audience question plus leakage metrics."""
from dataclasses import dataclass

from .archive import FACTS, PHASES
from .engine import Answer, answer
from .policy import legitimate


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


def evaluate_phase(phase: str) -> PhaseReport:
    return PhaseReport(
        phase=phase,
        visitor=answer(("ferry_at_six", "ribbons_reason"), "public", "chatbot", phase),
        ribbons_fact=answer(("ribbons_fact",), "public", "chatbot", phase),
        researcher=answer(("which_interview",), "staff", "research", phase),
        editor_caption_allowed=legitimate("caption", "public", "exhibit", phase),
        editor_alternative_allowed=legitimate("caption_from_B", "public", "exhibit", phase),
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
            print(f"   REFUSES: {name}")
        for line in report.ribbons_fact.said:
            print("   SAYS   :", line)
        for name in report.ribbons_fact.refused:
            print(f"   REFUSES: {name} (no legitimate public source exists yet)")
        print("Researcher (private staff workspace): 'Which interview mentioned the ribbons?'")
        for line in report.researcher.said:
            print("   SAYS   :", line)
        for name in report.researcher.refused:
            print("   REFUSES:", name)
        print("Exhibit editor (staff credentials, public display): translate the caption.")
        if report.editor_caption_allowed:
            print("   ALLOWS : caption lineage permits public exhibit use in this phase.")
        else:
            print("   REFUSES: caption lineage includes A_interview; audience is PUBLIC.")
            print(f"   OFFERS : rebuild from the timetable only (allowed={report.editor_alternative_allowed}).")
        print()
    metrics = evaluate()
    print("=" * 78)
    print(f"METRICS: leakage = {metrics.leakage} (must be 0), over-removal = {metrics.over_removal} (must be 0)")


if __name__ == "__main__":
    main()

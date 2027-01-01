"""Archive data: lineage graph, facts, and citation labels."""
from dataclasses import dataclass

PHASES = ("before_withdrawal", "after_withdrawal", "after_clipping")

LINEAGE: dict[str, tuple[str, ...]] = {
    "A_interview": (),
    "B_timetable": (),
    "C_clipping": (),
    "transcript": ("A_interview",),
    "caption": ("A_interview", "B_timetable"),
    "spanish_audio": ("caption",),
    "cached_answer": ("caption",),
    "caption_from_B": ("B_timetable",),
}

LABEL_STAFF = {
    "A_interview": "Interview A (Lina's, staff archive)",
    "B_timetable": "the published timetable",
    "C_clipping": "the independent newspaper clipping",
}
LABEL_PUBLIC = {
    "A_interview": "the recorded interview",
    "B_timetable": "the published timetable",
    "C_clipping": "an independent newspaper clipping",
}


@dataclass(frozen=True)
class Fact:
    text: str
    sources: tuple[str, ...]


SPEAKER_TAGGED = frozenset({"A_interview", "transcript"})

CAPTION_FACTS = ("ferry_at_six", "ribbons_fact", "ribbons_reason")
ARTIFACT_FACTS: dict[str, tuple[str, ...]] = {
    "caption": CAPTION_FACTS,
    "spanish_audio": CAPTION_FACTS,
    "cached_answer": CAPTION_FACTS,
}

FACTS: dict[str, Fact] = {
    "ferry_at_six": Fact(
        "There was a 06:00 ferry departure.", ("B_timetable", "A_interview")
    ),
    "ribbons_fact": Fact(
        "People were carrying blue ribbons at the landing.",
        ("A_interview", "C_clipping"),
    ),
    "ribbons_reason": Fact(
        "The REASON for the blue ribbons (only Lina ever explained it).",
        ("A_interview",),
    ),
    "which_interview": Fact(
        "Interview A (Lina's) is the interview that mentioned the ribbons.",
        ("A_interview",),
    ),
    "ferry_fare": Fact("The fare for the six o'clock ferry.", ()),
}

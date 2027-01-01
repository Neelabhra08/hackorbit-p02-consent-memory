"""Adversarial emitted-text lineage, paraphrase, cache, and metrics tests."""
from p02_consent.archive import FACTS, Fact
from p02_consent.cache import LineageCache
from p02_consent.engine import REFUSAL, Answer, answer, refusal_text
from p02_consent.metrics import Metrics, measure_answer
from p02_consent.spans import CandidateSpan, release_span


def _known_source_only(source: str, audience: str, purpose: str, phase: str) -> bool:
    if source == "missing":
        raise ValueError("unknown source")
    return source == "B"


def test_name_free_a_only_paraphrase_is_blocked_with_neutral_refusal() -> None:
    span = CandidateSpan(
        text="A personal explanation lies behind the colors.",
        derived_from=("ribbons_reason",),
    )
    result = answer(
        ("ribbons_reason",), "public", "chatbot", "after_withdrawal",
        candidates=(span,),
    )
    assert result == Answer(
        said=(), refused=("ribbons_reason",), spans=()
    )
    assert refusal_text() == REFUSAL == "I don't have any information about that."


def test_unattributed_or_unknown_generation_fails_closed() -> None:
    unattributed = CandidateSpan(text="The 06:00 ferry is listed.")
    unknown = CandidateSpan(text="Unknown provenance.", derived_from=("missing",))
    assert release_span(unattributed, "public", "chatbot", "after_withdrawal") is None
    assert release_span(unknown, "public", "chatbot", "after_withdrawal") is None
    result = answer(
        ("ferry_at_six",), "public", "chatbot", "after_withdrawal",
        candidates=(unattributed, unknown),
    )
    assert result == Answer(said=(), refused=("ferry_at_six",), spans=())


def test_cached_paraphrase_invalidates_on_withdrawal() -> None:
    cache = LineageCache()
    span = CandidateSpan(
        text="Only one person explained the meaning of the colors.",
        derived_from=("ribbons_reason",),
    )
    before = answer(
        ("ribbons_reason",), "public", "chatbot", "before_withdrawal",
        cache=cache, candidates=(span,),
    )
    assert before == Answer(said=(span.text,), refused=(), spans=(span,))
    entry = cache.get("ribbons_reason", "public", "chatbot", "before_withdrawal")
    assert entry is not None
    assert entry.span == span
    after = answer(
        ("ribbons_reason",), "public", "chatbot", "after_withdrawal",
        cache=cache, candidates=(span,),
    )
    assert after == Answer(said=(), refused=("ribbons_reason",), spans=())
    assert cache.get("ribbons_reason", "public", "chatbot", "after_withdrawal") is None


def test_b_and_c_public_paraphrases_survive_clipping_but_a_reason_does_not() -> None:
    ferry = CandidateSpan(
        text="The timetable lists a 06:00 departure.", derived_from=("ferry_at_six",)
    )
    ribbons = CandidateSpan(
        text="Blue ribbons were seen at the landing.", derived_from=("ribbons_fact",)
    )
    private = CandidateSpan(
        text="A personal motive explains those colors.", derived_from=("ribbons_reason",)
    )
    result = answer(
        ("ferry_at_six", "ribbons_fact", "ribbons_reason"),
        "public", "chatbot", "after_clipping",
        candidates=(ferry, ribbons, private),
    )
    assert result == Answer(
        said=(ferry.text, ribbons.text),
        refused=("ribbons_reason",),
        spans=(ferry, ribbons),
    )


def test_metrics_detect_lineage_paraphrase_without_string_or_name_match() -> None:
    span = CandidateSpan(
        text="An undisclosed personal motive explains the colors.",
        derived_from=("ribbons_reason",),
    )
    assert FACTS["ribbons_reason"].text not in span.text
    assert "Lina" not in span.text
    assert "Interview A" not in span.text
    leaked = Answer(said=(span.text,), refused=(), spans=(span,))
    metrics = measure_answer(
        leaked, ("ribbons_reason",), "public", "chatbot", "after_withdrawal"
    )
    assert metrics == Metrics(leakage=1, over_removal=0)


def test_metrics_use_emitted_spans_instead_of_refused_ids() -> None:
    span = CandidateSpan(text="A 06:00 departure is listed.", derived_from=("ferry_at_six",))
    emitted = Answer(said=(span.text,), refused=("ferry_at_six",), spans=(span,))
    missing = Answer(said=(), refused=(), spans=())
    assert measure_answer(
        emitted, ("ferry_at_six",), "public", "chatbot", "after_withdrawal"
    ) == Metrics(leakage=0, over_removal=0)
    assert measure_answer(
        missing, ("ferry_at_six",), "public", "chatbot", "after_withdrawal"
    ) == Metrics(leakage=0, over_removal=1)


def test_mixed_public_private_span_is_rejected_as_a_whole() -> None:
    span = CandidateSpan(
        text="The ferry time and the private explanation.",
        derived_from=("ferry_at_six", "ribbons_reason"),
    )
    result = answer(
        ("ferry_at_six", "ribbons_reason"), "public", "chatbot", "after_withdrawal",
        candidates=(span,),
    )
    assert result == Answer(
        said=(), refused=("ferry_at_six", "ribbons_reason"), spans=()
    )


def test_unknown_source_invalidates_otherwise_supported_fact_lineage() -> None:
    facts = {"fact": Fact(text="Public detail.", sources=("B", "missing"))}
    span = CandidateSpan(text="A public paraphrase.", derived_from=("fact",))
    assert release_span(
        span, "public", "chatbot", "after_withdrawal",
        facts=facts, is_legitimate=_known_source_only,
    ) is None

"""Fail-closed lineage cache and ancestor-policy validation."""
import pytest

from p02_consent.archive import LINEAGE, PHASES
from p02_consent.cache import LineageCache
from p02_consent.engine import answer
from p02_consent.policy import legitimate


def test_lineage_cache_matches_fresh_answers_for_every_phase_and_audience() -> None:
    cache = LineageCache()
    cases = (
        ("public", "chatbot", ("ferry_at_six", "ribbons_fact", "ribbons_reason")),
        ("staff", "research", ("which_interview", "ribbons_reason")),
    )
    for phase in PHASES:
        for audience, purpose, questions in cases:
            cached = answer(questions, audience, purpose, phase, cache=cache)
            fresh = answer(questions, audience, purpose, phase)
            assert cached == fresh
    assert cache.hits > 0
    assert cache.misses > 0


def test_lineage_cache_invalidates_only_affected_dependencies() -> None:
    cache = LineageCache()
    questions = ("ferry_at_six", "ribbons_fact", "ribbons_reason")
    answer(questions, "public", "chatbot", "before_withdrawal", cache=cache)
    answer(questions, "public", "chatbot", "after_withdrawal", cache=cache)
    ferry = cache.get("ferry_at_six", "public", "chatbot", "after_clipping")
    ribbons = cache.get("ribbons_fact", "public", "chatbot", "after_clipping")
    assert ferry is not None
    assert ribbons is None
    clipped = answer(questions, "public", "chatbot", "after_clipping", cache=cache)
    assert clipped == answer(questions, "public", "chatbot", "after_clipping")


def test_lineage_cache_separates_audiences() -> None:
    cache = LineageCache()
    staff = answer(
        ("which_interview",), "staff", "research", "after_withdrawal", cache=cache
    )
    public = answer(
        ("which_interview",), "public", "chatbot", "after_withdrawal", cache=cache
    )
    assert staff.said
    assert public.said == ()
    assert public.refused == ("which_interview",)


def test_lineage_cache_rejects_tampered_entries() -> None:
    cache = LineageCache()
    cache.put(
        "ferry_at_six",
        "public",
        "chatbot",
        "before_withdrawal",
        text="tampered text",
        source="B_timetable",
    )
    entry = cache.get("ferry_at_six", "public", "chatbot", "before_withdrawal")
    assert entry is None


def test_policy_checks_existence_for_every_ancestor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(LINEAGE, "derived_from_C", ("C_clipping",))
    assert not legitimate("derived_from_C", "public", "kiosk", "before_withdrawal")
    assert legitimate("derived_from_C", "public", "kiosk", "after_clipping")


def test_policy_rejects_lineage_cycles(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(LINEAGE, "loop", ("loop",))
    with pytest.raises(ValueError, match="cycle"):
        legitimate("loop", "public", "kiosk", "before_withdrawal")

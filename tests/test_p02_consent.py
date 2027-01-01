"""Validation for problem 02: audience-aware answers and leakage metrics."""
from p02_consent.baseline import name_filter_allows, name_filter_answer
from p02_consent.cache import ConsentCache
from p02_consent.comparison import Outcome, measure
from p02_consent.engine import REFUSAL, answer, refusal_text
from p02_consent.evaluate import evaluate
from p02_consent.policy import legitimate
from p02_consent.rebuild import rebuild


def test_visitor_gets_split_answer_after_withdrawal():
    result = answer(("ferry_at_six", "ribbons_reason"), "public", "chatbot", "after_withdrawal")
    assert len(result.said) == 1
    assert "06:00" in result.said[0]
    assert result.refused == ("ribbons_reason",)


def test_visitor_answered_freely_before_withdrawal():
    result = answer(("ferry_at_six", "ribbons_reason"), "public", "chatbot", "before_withdrawal")
    assert result.refused == ()
    assert len(result.said) == 2


def test_researcher_may_consult_original():
    result = answer(("which_interview",), "staff", "research", "after_withdrawal")
    assert result.refused == ()
    assert "Interview A" in result.said[0]


def test_exhibit_editor_refused_despite_credentials():
    assert not legitimate("caption", "public", "exhibit", "after_withdrawal")
    assert legitimate("caption_from_B", "public", "exhibit", "after_withdrawal")


def test_clipping_restores_ribbons_fact_only():
    result = answer(("ribbons_fact", "ribbons_reason"), "public", "chatbot", "after_clipping")
    assert len(result.said) == 1
    assert "newspaper clipping" in result.said[0]
    assert result.refused == ("ribbons_reason",)


def test_no_leakage_and_no_over_removal():
    metrics = evaluate()
    assert metrics.leakage == 0
    assert metrics.over_removal == 0


def test_refusal_is_neutral_and_identical_for_never_had_facts():
    withheld = answer(("ribbons_reason",), "public", "chatbot", "after_withdrawal")
    never_had = answer(("ferry_fare",), "public", "chatbot", "after_withdrawal")
    assert withheld.refused == ("ribbons_reason",)
    assert never_had.refused == ("ferry_fare",)
    assert withheld.said == never_had.said == ()
    assert refusal_text() == REFUSAL == "I don't have any information about that."
    assert not any(word in REFUSAL.lower() for word in ("allow", "source", "withheld", "consent"))


def test_derived_items_are_rebuilt_from_allowed_sources():
    assert rebuild("caption", "public", "exhibit", "before_withdrawal") == "caption"
    assert rebuild("caption", "public", "exhibit", "after_withdrawal") == "caption_from_B"
    assert rebuild("spanish_audio", "public", "exhibit", "after_withdrawal") == "caption_from_B"
    assert rebuild("transcript", "public", "exhibit", "after_withdrawal") is None


def test_consent_versioned_cache_invalidates_on_withdrawal():
    cache = ConsentCache()
    cache.put("visitor:ribbons", "cached answer", "before_withdrawal")
    assert cache.get("visitor:ribbons", "before_withdrawal") == "cached answer"
    assert cache.get("visitor:ribbons", "after_withdrawal") is None
    cache.put("visitor:ribbons", "rebuilt answer", "after_withdrawal")
    assert cache.get("visitor:ribbons", "after_clipping") == "rebuilt answer"


def test_name_filter_leaks_reason_through_untagged_copies():
    result = name_filter_answer(("ribbons_reason",), "public", "chatbot", "after_withdrawal")
    assert result.refused == ()


def test_name_filter_blocks_the_permitted_researcher():
    result = name_filter_answer(("which_interview",), "staff", "research", "after_withdrawal")
    assert result.refused == ("which_interview",)


def test_name_filter_releases_the_mixed_caption_for_public_display():
    assert name_filter_allows("caption", "public", "exhibit", "after_withdrawal")


def test_comparison_totals():
    assert measure(name_filter_answer, name_filter_allows) == Outcome(leaked=5, lost=2)
    assert measure(answer, legitimate) == Outcome(leaked=0, lost=0)

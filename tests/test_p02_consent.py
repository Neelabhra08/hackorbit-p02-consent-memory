"""Validation for problem 02: audience-aware answers and leakage metrics."""
from p02_consent.engine import answer
from p02_consent.evaluate import evaluate
from p02_consent.policy import legitimate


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

"""Versioned P02 case execution with custom facts, lineage, and consent."""
import json
from typing import Any

from hackorbit.case_protocol import parse_case
from p02_consent.cases import RESULT_SCHEMA, SCHEMA, run_case, run_payload
from p02_consent.engine import REFUSAL

PUBLIC_TEXT = "A 06:00 departure is listed."
PRIVATE_TEXT = "A personal explanation accounts for the colors."
CAPTION_TEXT = "A caption derived from two sources."


def case_payload() -> dict[str, Any]:
    return {
        "facts": {
            "public_fact": {"text": "The ferry leaves at 06:00.", "sources": ["B"]},
            "private_fact": {"text": "Lina explained the colors.", "sources": ["A"]},
            "caption_fact": {"text": "The original caption.", "sources": ["caption"]},
        },
        "lineage": {"A": [], "B": [], "caption": ["A", "B"]},
        "consent": [
            {"source": "A", "phase": "before_withdrawal"},
            {
                "source": "A", "audience": "staff", "purpose": "research",
                "phase": "after_withdrawal",
            },
            {"source": "B"},
        ],
        "questions": [
            {
                "audience": "public", "purpose": "chatbot",
                "phase": "after_withdrawal",
                "requested": ["public_fact", "private_fact", "caption_fact"],
            },
            {
                "audience": "public", "purpose": "chatbot",
                "phase": "before_withdrawal", "requested": ["private_fact"],
            },
            {
                "audience": "staff", "purpose": "research",
                "phase": "after_withdrawal", "requested": ["private_fact"],
            },
        ],
        "candidate_spans": [
            {"text": PUBLIC_TEXT, "derived_from": ["public_fact"]},
            {"text": PRIVATE_TEXT, "derived_from": ["private_fact"]},
            {"text": CAPTION_TEXT, "derived_from": ["caption_fact"]},
            {"text": "Unattributed generation.", "derived_from": []},
        ],
    }


def test_versioned_case_releases_only_currently_allowed_custom_lineage() -> None:
    envelope = {"schema": SCHEMA, "case_id": "case-7", "input": case_payload()}
    case = parse_case(json.dumps(envelope), SCHEMA)
    result = run_case(case)
    assert result.schema == RESULT_SCHEMA
    assert result.case_id == "case-7"
    assert result.status == "ok"
    assert result.errors == ()
    answers = result.answer["answers"]
    assert answers[0]["said"] == [PUBLIC_TEXT]
    assert answers[0]["refused"] == ["private_fact", "caption_fact"]
    assert answers[0]["spans"] == [
        {"text": PUBLIC_TEXT, "derived_from": ["public_fact"]}
    ]
    assert answers[0]["refusal_texts"] == [REFUSAL, REFUSAL]
    assert answers[1]["said"] == [PRIVATE_TEXT]
    assert answers[1]["refused"] == []
    assert answers[2]["said"] == [PRIVATE_TEXT]
    assert answers[2]["refused"] == []
    assert result.answer["composer"] == "deterministic-candidates"
    assert result.answer["metrics"] == {"leakage": 0, "over_removal": 0}
    assert [item["question_index"] for item in result.evidence] == [0, 1, 2]


def test_case_with_unattributed_candidate_refuses_without_invalidating_envelope() -> None:
    payload = case_payload()
    payload["questions"] = [payload["questions"][0]]
    payload["candidate_spans"] = [{"text": "No lineage.", "derived_from": []}]
    result = run_payload(payload, "unattributed")
    answer = result.answer["answers"][0]
    assert result.status == "ok"
    assert answer["said"] == []
    assert answer["spans"] == []
    assert answer["refused"] == ["public_fact", "private_fact", "caption_fact"]
    assert answer["refusal_texts"] == [REFUSAL, REFUSAL, REFUSAL]
    assert result.answer["metrics"] == {"leakage": 0, "over_removal": 1}


def test_case_lineage_cycle_is_invalid_input() -> None:
    payload = case_payload()
    payload["lineage"]["A"] = ["caption"]
    result = run_payload(payload, "cycle")
    assert result.status == "invalid_input"
    assert result.case_id == "cycle"
    assert result.answer == {}
    assert result.errors == ("lineage contains a cycle",)

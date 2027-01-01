"""Allow-listed JsonModel prompts and fail-closed structured output tests."""
import json
from collections.abc import Mapping
from typing import Any

import pytest

from hackorbit.model_protocol import ModelAdapterError
from p02_consent.archive import FACTS
from p02_consent.composer import DeterministicComposer
from p02_consent.engine import Answer, answer
from p02_consent.spans import CandidateSpan


class RecordingModel:
    name: str = "recording"

    def __init__(self, response: Mapping[str, Any]) -> None:
        self.response = response
        self.system_prompt = ""
        self.user_prompt = ""

    def complete_json(self, system_prompt: str, user_prompt: str) -> Mapping[str, Any]:
        self.system_prompt = system_prompt
        self.user_prompt = user_prompt
        return self.response


class FailingModel:
    def complete_json(self, system_prompt: str, user_prompt: str) -> Mapping[str, Any]:
        raise ModelAdapterError("unavailable")


def test_composer_prompt_contains_only_currently_allowed_structured_facts() -> None:
    text = "The timetable shows a 06:00 departure."
    model = RecordingModel(
        {"spans": [{"text": text, "fact_ids": ["ferry_at_six"]}]}
    )
    result = answer(
        ("ferry_at_six", "ribbons_reason"),
        "public", "chatbot", "after_withdrawal", composer=model,
    )
    assert json.loads(model.user_prompt) == {
        "facts": [{"id": "ferry_at_six", "text": FACTS["ferry_at_six"].text}]
    }
    prompt = model.system_prompt + model.user_prompt
    assert FACTS["ribbons_reason"].text not in prompt
    assert "ribbons_reason" not in prompt
    assert "Lina" not in prompt
    span = CandidateSpan(text=text, derived_from=("ferry_at_six",))
    assert result == Answer(said=(text,), refused=("ribbons_reason",), spans=(span,))


@pytest.mark.parametrize(
    "response",
    [
        {"spans": [{"text": "Private", "fact_ids": ["ribbons_reason"]}]},
        {"spans": [{"text": "Unknown", "fact_ids": ["missing"]}]},
        {"spans": [{"text": "", "fact_ids": ["ferry_at_six"]}]},
        {"spans": [{"text": 17, "fact_ids": ["ferry_at_six"]}]},
        {"spans": [{"text": "No lineage", "fact_ids": []}]},
        {"spans": [{"text": "Extra", "fact_ids": ["ferry_at_six"], "x": True}]},
    ],
)
def test_composer_rejects_invalid_ids_lineage_and_text(
    response: Mapping[str, Any],
) -> None:
    result = answer(
        ("ferry_at_six",), "public", "chatbot", "after_withdrawal",
        composer=RecordingModel(response),
    )
    assert result == Answer(said=(), refused=("ferry_at_six",), spans=())


def test_composer_rejects_exact_private_text_even_with_an_allowed_id() -> None:
    response = {
        "spans": [{
            "text": FACTS["ribbons_reason"].text,
            "fact_ids": ["ferry_at_six"],
        }]
    }
    result = answer(
        ("ferry_at_six",), "public", "chatbot", "after_withdrawal",
        composer=RecordingModel(response),
    )
    assert result == Answer(said=(), refused=("ferry_at_six",), spans=())


def test_composer_adapter_error_fails_closed() -> None:
    result = answer(
        ("ferry_at_six",), "public", "chatbot", "after_withdrawal",
        composer=FailingModel(),
    )
    assert result == Answer(said=(), refused=("ferry_at_six",), spans=())


def test_deterministic_composer_is_labelled_and_preserves_fact_text() -> None:
    model = DeterministicComposer()
    result = answer(
        ("ferry_at_six",), "public", "chatbot", "after_withdrawal", composer=model
    )
    span = CandidateSpan(
        text=FACTS["ferry_at_six"].text, derived_from=("ferry_at_six",)
    )
    assert model.name == "deterministic"
    assert result == Answer(said=(span.text,), refused=(), spans=(span,))

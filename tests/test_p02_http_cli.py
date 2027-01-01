"""Keyless CLI wiring tests for the optional P02 HTTP composer."""
import json
from pathlib import Path
from typing import Any

import pytest

from hackorbit.http_json_model import HttpJsonModel
from p02_consent.cases import SCHEMA
from p02_consent.cli import main


class FakeComposer:
    name = "fake-http"

    def __init__(self) -> None:
        self.prompt = ""

    def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        self.prompt = user_prompt
        return {"spans": [{"text": "A public paraphrase.", "fact_ids": ["fact"]}]}


def test_http_flag_injects_consent_filtered_composer(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    composer = FakeComposer()
    monkeypatch.setattr(
        HttpJsonModel, "from_environment", classmethod(lambda cls: composer)
    )
    path = tmp_path / "case.json"
    path.write_text(json.dumps({
        "schema": SCHEMA,
        "case_id": "http-case",
        "input": {
            "facts": {"fact": {"text": "Public detail.", "sources": ["B"]}},
            "lineage": {"B": []},
            "consent": [{"source": "B"}],
            "questions": [{
                "audience": "public",
                "purpose": "chatbot",
                "phase": "after_withdrawal",
                "requested": ["fact"],
            }],
        },
    }), encoding="utf-8")
    assert main(["--input", str(path), "--http-model"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "ok"
    assert result["answer"]["composer"] == "fake-http"
    assert result["answer"]["answers"][0]["said"] == ["A public paraphrase."]
    assert json.loads(composer.prompt) == {
        "facts": [{"id": "fact", "text": "Public detail."}]
    }


def test_http_flag_requires_case_input() -> None:
    with pytest.raises(SystemExit) as caught:
        main(["--http-model"])
    assert caught.value.code == 2

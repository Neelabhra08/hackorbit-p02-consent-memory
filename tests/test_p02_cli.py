"""P02 JSON --input CLI and preserved default-report markers."""
import json
from pathlib import Path
from typing import Any

import pytest

from p02_consent.cases import RESULT_SCHEMA, SCHEMA
from p02_consent.cli import main


def payload() -> dict[str, Any]:
    return {
        "facts": {"fact": {"text": "Public detail.", "sources": ["B"]}},
        "lineage": {"B": []},
        "consent": [{"source": "B"}],
        "questions": [{
            "audience": "public",
            "purpose": "chatbot",
            "phase": "after_withdrawal",
            "requested": ["fact"],
        }],
        "candidate_spans": [{"text": "A public paraphrase.", "derived_from": ["fact"]}],
    }


def write_case(path: Path, schema: str = SCHEMA) -> None:
    envelope = {"schema": schema, "case_id": "cli-case", "input": payload()}
    path.write_text(json.dumps(envelope), encoding="utf-8")


def test_input_cli_emits_versioned_json_result(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "case.json"
    write_case(path)
    exit_code = main(["--input", str(path)])
    captured = capsys.readouterr()
    result = json.loads(captured.out)
    assert exit_code == 0
    assert captured.err == ""
    assert result["schema"] == RESULT_SCHEMA
    assert result["case_id"] == "cli-case"
    assert result["status"] == "ok"
    assert result["errors"] == []
    assert result["answer"]["composer"] == "deterministic-candidates"
    assert result["answer"]["answers"][0]["said"] == ["A public paraphrase."]
    assert result["answer"]["answers"][0]["refused"] == []
    assert result["answer"]["metrics"] == {"leakage": 0, "over_removal": 0}


def test_input_cli_reports_invalid_schema_as_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "invalid.json"
    write_case(path, "hackorbit.p02/v2")
    exit_code = main(["--input", str(path)])
    result = json.loads(capsys.readouterr().out)
    assert exit_code == 2
    assert result["schema"] == RESULT_SCHEMA
    assert result["status"] == "invalid_input"
    assert result["errors"] == [
        "expected schema 'hackorbit.p02/v1', got 'hackorbit.p02/v2'"
    ]


def test_no_input_preserves_default_report_and_labels_deterministic(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main([])
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "PHASE: before_withdrawal" in output
    assert "PHASE: after_withdrawal" in output
    assert "PHASE: after_clipping" in output
    assert "METRICS: leakage = 0 (must be 0), over-removal = 0 (must be 0)" in output
    assert "Lineage cache: hits=" in output
    assert "Answer composer: deterministic (canonical emitted spans; lineage checked)" in output

"""Execute validated hackorbit.p02/v1 cases and serialize result data."""
from collections.abc import Mapping
from typing import Any

from hackorbit.case_protocol import Case, CaseFormatError, CaseResult, invalid_result
from hackorbit.model_protocol import JsonModel

from .cache import LineageCache
from .case_data import CaseData, parse_case_data
from .case_policy import CasePolicy
from .case_questions import Question
from .engine import REFUSAL, Answer, answer
from .metrics import Metrics, combine, measure_answer

SCHEMA = "hackorbit.p02/v1"
RESULT_SCHEMA = "hackorbit.p02/result/v1"


def _composer_name(model: JsonModel | None, candidates: object) -> str:
    if model is None:
        return "deterministic" if candidates is None else "deterministic-candidates"
    name = getattr(model, "name", "json-model")
    return name if isinstance(name, str) else "json-model"


def _answer_data(question: Question, result: Answer) -> dict[str, object]:
    return {
        "audience": question.audience,
        "purpose": question.purpose,
        "phase": question.phase,
        "requested": list(question.requested),
        "said": list(result.said),
        "refused": list(result.refused),
        "spans": [span.to_dict() for span in result.spans],
        "refusal_texts": [REFUSAL for _ in result.refused],
    }


def _metrics_data(metrics: Metrics) -> dict[str, int]:
    return {"leakage": metrics.leakage, "over_removal": metrics.over_removal}


def _execute(data: CaseData, model: JsonModel | None) -> tuple[
    list[dict[str, object]], tuple[Mapping[str, Any], ...], Metrics
]:
    policy = CasePolicy(data.lineage, data.consent)
    cache = LineageCache(
        facts=data.facts,
        is_legitimate=policy.legitimate,
        exists_fn=policy.exists,
        permitted_fn=policy.permitted,
    )
    answers: list[dict[str, object]] = []
    evidence: list[Mapping[str, Any]] = []
    scores: list[Metrics] = []
    for index, question in enumerate(data.questions):
        result = answer(
            question.requested,
            question.audience,
            question.purpose,
            question.phase,
            cache=cache,
            candidates=data.candidate_spans,
            composer=model,
            facts=data.facts,
            is_legitimate=policy.legitimate,
            labels={},
        )
        answers.append(_answer_data(question, result))
        evidence.extend(
            {"question_index": index, **span.to_dict()} for span in result.spans
        )
        scores.append(
            measure_answer(
                result,
                question.requested,
                question.audience,
                question.purpose,
                question.phase,
                facts=data.facts,
                is_legitimate=policy.legitimate,
            )
        )
    return answers, tuple(evidence), combine(scores)


def run_case(case: Case, composer: JsonModel | None = None) -> CaseResult:
    if case.schema != SCHEMA:
        return invalid_result(RESULT_SCHEMA, case.case_id, "unexpected case schema")
    try:
        data = parse_case_data(case.payload)
    except CaseFormatError as error:
        return invalid_result(RESULT_SCHEMA, case.case_id, error)
    except RecursionError:
        return invalid_result(RESULT_SCHEMA, case.case_id, "case data is too deep")
    answers, evidence, metrics = _execute(data, composer)
    return CaseResult(
        schema=RESULT_SCHEMA,
        case_id=case.case_id,
        answer={
            "composer": _composer_name(composer, data.candidate_spans),
            "answers": answers,
            "metrics": _metrics_data(metrics),
        },
        evidence=evidence,
    )


def run_payload(
    payload: Mapping[str, Any], case_id: str = "case"
) -> CaseResult:
    return run_case(Case(schema=SCHEMA, case_id=case_id, payload=payload))

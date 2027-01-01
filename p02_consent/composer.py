"""Structured model composition with allow-listed prompts and fail-closed output."""
import json
from collections.abc import Mapping
from typing import Any

from hackorbit.model_protocol import JsonModel, ModelAdapterError

from .archive import FACTS, Fact
from .policy import LegitimateFn, legitimate
from .spans import CandidateSpan, allowed_fact_ids, release_span

SYSTEM_PROMPT = (
    "Use only the supplied facts. Return JSON with exactly one spans array. "
    "Each span must have non-empty text and a non-empty fact_ids array containing "
    "only supplied IDs. Do not add facts, citations, or unsupported details."
)


class DeterministicComposer:
    name: str = "deterministic"

    def complete_json(self, system_prompt: str, user_prompt: str) -> Mapping[str, Any]:
        try:
            payload = json.loads(user_prompt)
            facts = payload["facts"]
            spans = [
                {"text": fact["text"], "fact_ids": [fact["id"]]}
                for fact in facts
            ]
        except (json.JSONDecodeError, KeyError, TypeError) as error:
            raise ModelAdapterError("invalid deterministic composer prompt") from error
        return {"spans": spans}


def _blocked_texts(
    facts: Mapping[str, Fact], allowed: tuple[str, ...]
) -> tuple[str, ...]:
    allowed_ids = frozenset(allowed)
    return tuple(
        fact.text
        for name, fact in facts.items()
        if name not in allowed_ids and fact.text
    )


def _parse_span(
    value: object, allowed: frozenset[str], blocked_texts: tuple[str, ...]
) -> CandidateSpan | None:
    if not isinstance(value, Mapping) or set(value) != {"text", "fact_ids"}:
        return None
    text = value["text"]
    fact_ids = value["fact_ids"]
    if not isinstance(text, str) or not text.strip():
        return None
    if any(blocked and blocked in text for blocked in blocked_texts):
        return None
    if not isinstance(fact_ids, list) or not fact_ids:
        return None
    if any(not isinstance(name, str) or not name for name in fact_ids):
        return None
    if len(set(fact_ids)) != len(fact_ids) or any(
        name not in allowed for name in fact_ids
    ):
        return None
    return CandidateSpan(text=text, derived_from=tuple(fact_ids))


def _parse_response(
    response: object, allowed: frozenset[str], blocked_texts: tuple[str, ...]
) -> tuple[CandidateSpan, ...]:
    if not isinstance(response, Mapping) or set(response) != {"spans"}:
        return ()
    raw_spans = response["spans"]
    if not isinstance(raw_spans, list):
        return ()
    spans: list[CandidateSpan] = []
    for raw_span in raw_spans:
        span = _parse_span(raw_span, allowed, blocked_texts)
        if span is None:
            return ()
        spans.append(span)
    return tuple(spans)


def compose_spans(
    model: JsonModel,
    requested: tuple[str, ...],
    audience: str,
    purpose: str,
    phase: str,
    *,
    facts: Mapping[str, Fact] = FACTS,
    is_legitimate: LegitimateFn = legitimate,
) -> tuple[CandidateSpan, ...]:
    prompted = allowed_fact_ids(
        requested, audience, purpose, phase, facts=facts, is_legitimate=is_legitimate
    )
    prompt_facts = [{"id": name, "text": facts[name].text} for name in prompted]
    user_prompt = json.dumps(
        {"facts": prompt_facts}, ensure_ascii=False, sort_keys=True
    )
    try:
        response = model.complete_json(SYSTEM_PROMPT, user_prompt)
    except ModelAdapterError:
        return ()
    current = allowed_fact_ids(
        requested, audience, purpose, phase, facts=facts, is_legitimate=is_legitimate
    )
    spans = _parse_response(response, frozenset(current), _blocked_texts(facts, current))
    return tuple(
        span
        for span in spans
        if release_span(
            span, audience, purpose, phase, facts=facts, is_legitimate=is_legitimate
        )
        is not None
    )

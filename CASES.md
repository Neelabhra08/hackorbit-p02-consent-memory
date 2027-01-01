# Public JSON cases: The interview that lived on

```bash
python -m p02_consent --input cases/p02_consent/withdrawal-paraphrases.json
```


Run commands from the workspace root. The Python CLI is the authoritative
new-case interface; GitHub Pages does not execute Python.

## Shared envelope and errors

Every case file has exactly three top-level fields:

- `schema`: the problem schema and version, such as `hackorbit.p04/v1`.
- `case_id`: a non-empty string copied to the result.
- `input`: the problem-specific object documented below.

Inputs are UTF-8 JSON, at most 1,000,000 bytes. Duplicate keys, non-finite
numbers, unknown fields, wrong types, and invalid references are rejected.
A valid answer can still be `undetermined` or `contradictory`; that is not an
input error.

Results contain `schema`, `case_id`, `status`, `answer`, `evidence`, and
`errors`. Invalid input returns `status: "invalid_input"` and CLI exit code 2.
Valid execution returns `status: "ok"` and exit code 0. Invalid input never
falls back to a built-in scenario.

## Problem schema and limits

### P02 Consent: `hackorbit.p02/v1`

Required input: `facts`, `lineage`, `consent`, and `questions`. Optional input:
`candidate_spans`. Consent is deny-by-default and checks the full ancestry.
Candidate text is released only with current allowed lineage.

`SemanticAnnotator` is a separate trusted local evaluation API. It can detect a
private paraphrase that falsely declares an allowed fact ID. JSON candidate
lineage is not independent semantic proof, and arbitrary LLM meaning is not
fully solved.


## Optional HTTP model

```bash
python -m p02_consent --input cases/p02_consent/withdrawal-paraphrases.json --http-model
```

Configure `HACKORBIT_LLM_ENDPOINT`, `HACKORBIT_LLM_MODEL`, and optionally
`HACKORBIT_LLM_API_KEY`. The default remains deterministic and keyless.
Do not commit or print credentials. No live provider is required by the tests.

Never send private or withdrawn interview text to an external provider.


## Verify

```bash
python -m pytest tests/ -q
python -m p02_consent --input cases/p02_consent/withdrawal-paraphrases.json
```

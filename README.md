# HackOrbit 2027 Submission: The interview that lived on

**Team:** Team Loopy
**Track:** LLM Memory / Consent and Retrieval
**Problem:** A museum interview propagates into transcripts, translations, captions and cached chatbot answers. The speaker withdraws public use but allows staff research. Stop retelling the private story without erasing the public record.

## Our answer (verified)

Provenance-graph consent with audience-aware, citation-grounded answers: leakage = 0 and over-removal = 0 across every question x audience x phase. Refusals use one neutral wording, identical to facts the archive never had; derived items (captions, translations, cached answers) are rebuilt automatically from their remaining allowed sources; and a consent-versioned cache invalidates itself when consent is withdrawn. The independent newspaper clipping restores the public fact: but not the private reason.

## Quickstart

```bash
pip install -r requirements.txt
python -m p02_consent                 # full report with reasoning trace
python -m pytest tests/ -q    # test suite: all pass
```

## 60-second verification for judges

1. Run `python -m p02_consent`: confirm the key lines: `REBUILDS`, `leakage = 0`, `over-removal = 0`
2. Run `python -m pytest tests/ -q`: every test pins an exact expected answer from the problem statement.
3. Compare against the judging criteria below.

## Judging criteria → where we address them

- Private details surviving (leakage), public facts lost by mistake (over-removal), and differences between audiences, compared before/after withdrawal.
- Executable mapping: every test in `tests/` pins an exact expected answer from the statement.

**Highlight:** Credentials are not purpose: the exhibit editor has staff credentials but acts for a public audience. Instead of a refusal that hints something is withheld, the caption is rebuilt automatically from the timetable, and cached answers invalidate themselves on withdrawal.

## Project structure

```
p02_consent/            # solution package (stdlib-only logic)
  ├── ...         # domain logic separate from reporting
tests/            # pytest suite pinning the exact expected answers
app.py            # Streamlit live demo
DEMO_SCRIPT.md    # demo video script (2-3 min)
```

## Links

- **Live demo:** https://neelabhra08.github.io/hackorbit-p02-consent-memory/
- **Demo video:** _(add YouTube link after recording: see DEMO_SCRIPT.md)_

## Design notes

- Domain logic is pure and importable; `report`/`evaluate` modules are the only I/O edge, so tests exercise logic directly.
- Scenarios and records are data modules: new cases are data changes, not logic changes.
- No unnecessary comments; naming and structure carry the meaning (see team coding rules in the main workspace `AGENTS.md`).

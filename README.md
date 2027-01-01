# HackOrbit 2027 Submission: The interview that lived on

**Team:** Team Loopy
**Track:** LLM Memory / Consent and Retrieval
**Problem:** A museum interview propagates into transcripts, translations, captions and cached chatbot answers. The speaker withdraws public use but allows staff research. Stop retelling the private story without erasing the public record.

## Verified answer

Provenance-graph consent with audience-aware, emitted-span answers: leakage = 0 and over-removal = 0 across every question x audience x phase. Refusals are neutral and identical to facts the archive never had; derived items rebuild from remaining allowed sources. Consent versions invalidate withdrawn answers, while the lineage cache revalidates source existence, ancestors, audience, purpose, and cached text on every hit. Entries are separated by fact, audience, and purpose; tampering or invalid dependencies fail closed. Clipping selectively preserves the ferry answer but invalidates the clipping-dependent ribbons answer. Independent semantic annotation tests mislabelled paraphrases; arbitrary runtime semantic safety is not claimed.

## Run and verify

```bash
pip install -r requirements.txt
python -m p02_consent
python -m pytest tests/ -q
```

Expected report markers: `REBUILDS`, `leakage = 0`, `over-removal = 0`, `Lineage cache`.
Tests pin exact statement answers and independent holdout/differential results.
See `CASES.md` for public JSON input, examples, and supported limits.

## Judging criteria

- Private details surviving (leakage), public facts lost by mistake (over-removal), and differences between audiences, compared before/after withdrawal.

**Highlight:** Credentials are not purpose, and a cache hit is not trusted blindly: every hit revalidates current lineage and permissions, so only affected answers invalidate when the archive changes. Optional model composition receives only currently allowed structured facts, never the private interview context.

## Required links

- **Repository:** https://github.com/Neelabhra08/hackorbit-p02-consent-memory
- **Live project:** https://neelabhra08.github.io/hackorbit-p02-consent-memory/
- **Demo video:** https://drive.google.com/file/d/1RwB4Xn5oLit52va3bGRIq_wFTfH72que/view

# Demo video script: The interview that lived on (2-3 minutes)

Team Loopy · Track: LLM Memory / Consent and Retrieval

## 0:00-0:20: Hook
Say: "A museum interview propagates into transcripts, translations, captions and cached chatbot answers. The speaker withdraws public use but allows staff research. Stop retelling the private story without erasing the public record. Our system's verified answer: zero leakage and zero over-removal, with neutral refusals, automatic rebuilds from allowed sources, and a consent-versioned cache."

## 0:20-1:00: Run the solution
On screen, in the repo root:
```
python -m p02_consent
```
Point at these lines while they scroll: `REBUILDS`, `leakage = 0`, `over-removal = 0`

## 1:00-1:40: The failure mode that matters
Say: "Credentials are not purpose: the exhibit editor has staff credentials but acts for a public audience. Instead of a refusal that hints something is withheld, the caption is rebuilt automatically from the timetable, and cached answers invalidate themselves on withdrawal."
Show the relevant section of the report output.

## 1:40-2:20: Proof, not claims
```
python -m pytest tests/ -q
```
Say: "Every test pins an exact expected answer from the problem statement: all pass. The tests map one-to-one to the judging criteria: Private details surviving (leakage), public facts lost by mistake (over-removal), and differences between audiences, compared before/after withdrawal."

## 2:20-2:40: Close
Show the README's 60-second verification section and the live demo URL.
Say: "Reproduce everything with two commands; links in the README."

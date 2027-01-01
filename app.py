"""Streamlit live demo: The interview that lived on (Team Loopy)."""
import contextlib
import io

import streamlit as st

from p02_consent.evaluate import main as run_report

st.set_page_config(page_title="The interview that lived on", page_icon="🏆")
st.title("The interview that lived on")
st.caption("HackOrbit 2027 · Team Loopy · LLM Memory / Consent and Retrieval")

st.write("**Problem.** A museum interview propagates into transcripts, translations, captions and cached chatbot answers. The speaker withdraws public use but allows staff research. Stop retelling the private story without erasing the public record.")
st.success("**Verified answer.** Provenance-graph consent with audience-aware, emitted-span answers: leakage = 0 and over-removal = 0 across every question x audience x phase. Refusals are neutral and identical to facts the archive never had; derived items rebuild from remaining allowed sources. Consent versions invalidate withdrawn answers, while the lineage cache revalidates source existence, ancestors, audience, purpose, and cached text on every hit. Entries are separated by fact, audience, and purpose; tampering or invalid dependencies fail closed. Clipping selectively preserves the ferry answer but invalidates the clipping-dependent ribbons answer. Independent semantic annotation tests mislabelled paraphrases; arbitrary runtime semantic safety is not claimed.")

if st.button("Run full report", type="primary"):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        run_report()
    st.code(buffer.getvalue(), language="text")

st.info("Verify independently: `python -m pytest tests/ -q` and the JSON example in `CASES.md`.")
st.text("Judging criteria: Private details surviving (leakage), public facts lost by mistake (over-removal), and differences between audiences, compared before/after withdrawal.")

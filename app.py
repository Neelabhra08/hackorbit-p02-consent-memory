"""Streamlit live demo: The interview that lived on (Team Loopy)."""
import contextlib
import io

import streamlit as st

from p02_consent.evaluate import main as run_report

st.set_page_config(page_title="The interview that lived on", page_icon="🏆")
st.title("The interview that lived on")
st.caption("HackOrbit 2027 · Team Loopy · LLM Memory / Consent and Retrieval")

st.write("**Problem.** A museum interview propagates into transcripts, translations, captions and cached chatbot answers. The speaker withdraws public use but allows staff research. Stop retelling the private story without erasing the public record.")
st.success("**Verified answer.** Provenance-graph consent with audience-aware, citation-grounded answers: leakage = 0 and over-removal = 0 across every question x audience x phase. Refusals use one neutral wording, identical to facts the archive never had; derived items (captions, translations, cached answers) are rebuilt automatically from their remaining allowed sources; and a consent-versioned cache invalidates itself when consent is withdrawn. The independent newspaper clipping restores the public fact: but not the private reason.")

if st.button("Run full report", type="primary"):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        run_report()
    st.code(buffer.getvalue(), language="text")

st.info("Verify independently: `python -m pytest tests/ -q`: every test pins an exact expected answer.")
st.text("Judging criteria: Private details surviving (leakage), public facts lost by mistake (over-removal), and differences between audiences, compared before/after withdrawal.")

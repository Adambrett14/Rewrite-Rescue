"""Rewrite Rescue — diagnose and revise pasted text. Session-only, no storage."""

import streamlit as st

from src.providers.byo import BYOAdapter
from src.providers.demo import DemoAdapter
from src.providers.errors import ProviderError
from src.services.diagnostics import diagnose
from src.services.revision import run_revision
from src.ui.output_tabs import render_output
from src.ui.report_view import diagnose_only_result, revision_result

SAMPLE_TEXT = (
    "Certainly! Here is the summary.\n\n"
    "The pivotal initiative reshaped the evolving landscape of modern learning. "
    "See turn0search7 and [Your Name] for details."
)

st.set_page_config(page_title="Rewrite Rescue", page_icon="🛠️", layout="wide")
st.title("Rewrite Rescue")
st.caption(
    "Paste text, get an honest diagnosis and a careful revision. Nothing is stored."
)

with st.sidebar:
    provider_name = st.radio("Provider", ["Demo (offline)", "BYO API endpoint"])
    byo_url = ""
    byo_model = ""
    byo_timeout = 60
    if provider_name == "BYO API endpoint":
        byo_url = st.text_input("Base URL", placeholder="https://api.example-provider.com/v1")
        byo_model = st.text_input("Model name", placeholder="e.g. llama3.1")
        st.text_input(
            "API key (only if the endpoint needs one)",
            type="password",
            key="byo_api_key",
        )
        st.caption(
            "The key lives in this browser session only — sent as a request "
            "header, never written to disk, never logged."
        )
        byo_timeout = st.number_input("Timeout (seconds)", 5, 300, 60)
    output_mode = st.radio(
        "Output", ["Diagnose + revise", "Revise only", "Diagnose only"]
    )
    preserve_quotes = st.toggle("Preserve quoted material", value=True)

text = st.text_area("Text to review", height=240, placeholder="Paste text here…")

if st.button("Run", type="primary"):
    source = text.strip() or SAMPLE_TEXT
    if not text.strip():
        st.info("No text pasted — running the built-in sample through the pipeline.")
    if output_mode == "Diagnose only":
        report = diagnose(source)
        render_output(diagnose_only_result(source, report), [])
    else:
        config = {"output_mode": output_mode, "preserve_quotes": preserve_quotes}
        try:
            if provider_name == "BYO API endpoint":
                adapter = BYOAdapter(
                    base_url=byo_url,
                    model=byo_model,
                    api_key=st.session_state.get("byo_api_key", ""),
                    timeout=float(byo_timeout),
                )
            else:
                adapter = DemoAdapter()
            report, revision = run_revision(source, config, adapter)
        except ProviderError as err:
            st.error(f"Provider error: {err}")
        else:
            result = revision_result(source, report, revision, output_mode)
            render_output(result, revision.changes)

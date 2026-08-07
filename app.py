"""Rewrite Rescue — diagnose and revise pasted text. Session-only, no storage."""

import streamlit as st

from src.providers.byo import BYOAdapter
from src.providers.demo import SAMPLE_TEXT, DemoAdapter
from src.providers.errors import ProviderError
from src.services.diagnostics import diagnose
from src.services.revision import run_revision
from src.ui.output_tabs import render_output
from src.ui.report_view import diagnose_only_result, revision_result

TEXT_TYPES = [
    "General prose",
    "Essay / article",
    "Email / message",
    "Report / memo",
    "Web page text",
    "Script / dialogue",
    "Fiction / narrative",
    "Social post",
    "Technical / explanatory",
    "Custom",
]

REGISTERS = [
    "Plain",
    "Conversational",
    "Formal",
    "Technical",
    "Essayistic",
    "Narrative",
    "Custom",
]

OUTPUT_MODES = ["Diagnose + revise", "Revise only", "Diagnose only"]
REVISION_STRENGTHS = ["Light", "Standard", "Heavy", "Surgical"]

st.set_page_config(page_title="Rewrite Rescue", page_icon="🛠️", layout="wide")
st.title("Rewrite Rescue")
st.caption(
    "Neutral prose naturalization: diagnose linguistic patterns, revise carefully, "
    "preserve meaning, and invent nothing."
)

with st.sidebar:
    st.subheader("Run configuration")

    provider_name = st.radio("Provider", ["Demo (offline)", "BYO API endpoint"])
    byo_url = ""
    byo_model = ""
    byo_timeout = 60

    if provider_name == "BYO API endpoint":
        byo_url = st.text_input(
            "Base URL",
            placeholder="https://api.example-provider.com/v1",
        )
        byo_model = st.text_input("Model name", placeholder="provider-model-name")
        st.text_input(
            "API key",
            type="password",
            key="byo_api_key",
            help="Stored only in this Streamlit session.",
        )
        byo_timeout = st.number_input("Timeout seconds", 5, 300, 60)

    st.divider()

    text_type = st.selectbox("Text type", TEXT_TYPES, index=0)
    custom_text_type = ""
    if text_type == "Custom":
        custom_text_type = st.text_input("Custom text type")

    output_mode = st.radio("Output mode", OUTPUT_MODES, index=0)

    revision_strength = st.radio(
        "Revision strength",
        REVISION_STRENGTHS,
        index=1,
        help=(
            "Light: minimal. Standard: balanced. Heavy: broader reshaping. "
            "Surgical: only flagged spans."
        ),
    )

    register = st.selectbox("Register", REGISTERS, index=0)
    custom_register = ""
    if register == "Custom":
        custom_register = st.text_area("Custom register instruction", height=80)

    style_sample = st.text_area(
        "Style sample",
        height=120,
        placeholder="Optional. Session-only. Leave blank for no style sample.",
    )

    st.divider()

    specificity_mode = st.radio(
        "Missing details",
        ["Prompt me for specifics", "Source-only specificity", "Preserve abstractions"],
        index=0,
    )
    structure_mode = st.radio(
        "Structure",
        ["Preserve structure", "Light restructure", "Free restructure"],
        index=1,
    )
    artifact_cleanup = st.select_slider(
        "Artifact cleanup",
        ["Off", "Safe", "Aggressive"],
        value="Safe",
    )
    audit_mode = st.radio("Audit level", ["Standard", "Strict"], index=0)

    preserve_quotes = st.checkbox("Preserve quoted material", value=True)
    preserve_citations = st.checkbox("Preserve citations and URLs", value=True)
    st.checkbox(
        "Do not invent specifics",
        value=True,
        disabled=True,
        help="Always on. Missing details become prompts, not made-up facts.",
    )

    if st.button("Clear session", use_container_width=True):
        st.session_state.clear()
        st.rerun()

text = st.text_area(
    "Text to review",
    height=280,
    placeholder="Paste English prose here…",
)

char_count = len(text)
if char_count > 30_000:
    st.warning(
        f"{char_count:,} characters. Long-document chunking is not part of v1; "
        "shorter sections will usually produce better results."
    )
elif char_count > 10_000:
    st.info(f"{char_count:,} characters. Consider running long text in sections.")
elif char_count:
    st.caption(f"{char_count:,} characters")
else:
    st.caption("Paste text, or leave blank to run the built-in demo sample.")

config = {
    "provider": provider_name,
    "text_type": custom_text_type or text_type,
    "output_mode": output_mode,
    "revision_strength": revision_strength,
    "register": custom_register or register,
    "style_sample": style_sample,
    "specificity_mode": specificity_mode,
    "structure_mode": structure_mode,
    "artifact_cleanup": artifact_cleanup,
    "audit_mode": audit_mode,
    "preserve_quotes": preserve_quotes,
    "preserve_citations": preserve_citations,
    "do_not_invent_specifics": True,
}

if st.button("Run", type="primary"):
    source = text.strip() or SAMPLE_TEXT

    if not text.strip():
        st.info("No text pasted — running the built-in sample through the pipeline.")

    try:
        if output_mode == "Diagnose only":
            report = diagnose(source)
            result = diagnose_only_result(source, report)
        else:
            if provider_name == "BYO API endpoint":
                if not byo_url.strip() or not byo_model.strip():
                    st.error("Enter a base URL and model name, or switch to Demo.")
                    st.stop()
                adapter = BYOAdapter(
                    base_url=byo_url.strip(),
                    model=byo_model.strip(),
                    api_key=st.session_state.get("byo_api_key", ""),
                    timeout=float(byo_timeout),
                )
            else:
                adapter = DemoAdapter()

            report, revision = run_revision(source, config, adapter)
            result = revision_result(source, report, revision, output_mode)

    except ProviderError as err:
        st.error(f"Provider error: {err}")
    else:
        st.session_state["last_result"] = result

if "last_result" in st.session_state:
    render_output(
        st.session_state["last_result"],
        st.session_state["last_result"].get("changes") or [],
    )
else:
    st.caption("Run the app to see revised text, diagnostics, changes, and audit notes.")

"""Rewrite-Rescue — Streamlit entrypoint.

Thin shell: page setup, style, and wiring only. All logic lives in src/.
"""

import streamlit as st

from src.providers.demo import SAMPLE_TEXT, DemoAdapter
from src.providers.errors import ProviderError
from src.services.diagnostics import diagnose
from src.services.revision import run_revision
from src.ui.help_text import APP_TAGLINE, APP_TITLE
from src.ui.input_panel import render_input
from src.ui.output_tabs import render_outputs
from src.ui.report_view import diagnose_only_result, revision_result
from src.ui.sidebar import render_sidebar
from src.ui.style import apply_style

st.set_page_config(page_title="Rewrite-Rescue", page_icon="✒️", layout="wide")


def _run_demo_revision(text: str, config: dict) -> dict:
    source = text if text.strip() else SAMPLE_TEXT
    report, revision = run_revision(source, config, DemoAdapter())
    result = revision_result(source, report, revision, config["output_mode"])
    if text.strip():
        result["note"] = (
            "Demo provider: deterministic, deletion-only revision of your "
            "text. No model call was made."
        )
    else:
        result["note"] = (
            "No text pasted — the demo ran on a built-in sample so you can "
            "see the full pipeline."
        )
    return result


def main() -> None:
    apply_style()
    st.title(APP_TITLE)
    st.caption(APP_TAGLINE)

    config = render_sidebar()
    text = render_input()

    if st.button("Run", type="primary"):
        if config["output_mode"] == "Diagnose only":
            if text.strip():
                st.session_state["result"] = diagnose_only_result(text, diagnose(text))
            else:
                st.warning("Paste some text first — diagnosis needs prose to read.")
        elif config["provider_mode"] == "Demo mode":
            try:
                st.session_state["result"] = _run_demo_revision(text, config)
            except ProviderError as exc:
                st.error(f"Provider error: {exc}")
        else:
            st.info(
                "Bring-your-own provider is the next M3 step. "
                "Demo mode and Diagnose only work today."
            )

    render_outputs(st.session_state.get("result"))


main()

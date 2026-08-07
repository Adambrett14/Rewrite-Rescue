"""Rewrite-Rescue — Streamlit entrypoint.

Thin shell: page setup, style, and wiring only. All logic lives in src/.
"""

import streamlit as st

from src.services.diagnostics import diagnose
from src.ui.help_text import APP_TAGLINE, APP_TITLE
from src.ui.input_panel import render_input
from src.ui.output_tabs import DEMO_PLACEHOLDER, render_outputs
from src.ui.report_view import diagnose_only_result
from src.ui.sidebar import render_sidebar
from src.ui.style import apply_style

st.set_page_config(page_title="Rewrite-Rescue", page_icon="✒️", layout="wide")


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
            result = dict(DEMO_PLACEHOLDER)
            if text.strip():
                result["note"] = (
                    "Demo mode analyzes a built-in sample; your pasted text is untouched."
                )
            st.session_state["result"] = result
        else:
            st.info(
                "Provider configuration arrives in a later build step (M3). "
                "Demo mode and Diagnose only work now."
            )

    render_outputs(st.session_state.get("result"))


main()

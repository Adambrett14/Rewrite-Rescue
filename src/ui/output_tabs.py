"""Output tabs: revised text, diagnostic report, change summary, audit warnings.

Consumes plain result dicts from the presenters. The M1 canned placeholder
is retired — demo runs now flow through the DemoAdapter like any provider.
"""

import streamlit as st

from src.ui.help_text import EMPTY_STATE


def _severity_dot(severity: str) -> str:
    return {"high": "🔴", "medium": "🟠", "low": "🟡"}.get(severity, "⚪")


def render_outputs(result: dict | None) -> None:
    """Render the four output tabs; gentle empty states before any run."""
    tab_revised, tab_diag, tab_changes, tab_audit = st.tabs(
        ["Revised text", "Diagnostic report", "Change summary", "Audit warnings"]
    )

    with tab_revised:
        if result is None:
            st.caption(EMPTY_STATE["revised"])
        elif result.get("revised") is None:
            st.caption(
                "Diagnose-only run — no revision was produced. "
                "Findings are in the Diagnostic report tab."
            )
        else:
            note = result.get("note")
            if note:
                st.info(note)
            st.markdown("##### Original")
            st.write(result["original"])
            st.markdown("##### Revised")
            st.write(result["revised"])

    with tab_diag:
        if result is None:
            st.caption(EMPTY_STATE["diagnostic"])
        else:
            metrics = result.get("metrics")
            if metrics:
                st.caption(metrics)
            if not result["diagnostics"]:
                skip_note = result.get("diagnostics_note")
                if skip_note:
                    st.caption(skip_note)
                else:
                    st.success(
                        "No findings from the deterministic scan. Model-based "
                        "judgment passes arrive with a bring-your-own provider."
                    )
            for issue in result["diagnostics"]:
                st.markdown(
                    f"{_severity_dot(issue['severity'])} **{issue['category']}** — "
                    f"“{issue['span']}”\n\n"
                    f"{issue['explanation']}  \n"
                    f"Suggested operation: `{issue['action']}`"
                )
            if result.get("prompts"):
                st.markdown("##### Missing specifics — the app asks, it never invents")
                for prompt in result["prompts"]:
                    st.markdown(f"- {prompt}")

    with tab_changes:
        if result is None:
            st.caption(EMPTY_STATE["changes"])
        elif not result["changes"]:
            st.caption("No changes — this run did not modify the text.")
        else:
            for change in result["changes"]:
                st.markdown(f"- {change}")

    with tab_audit:
        if result is None:
            st.caption(EMPTY_STATE["audit"])
        else:
            for warning in result["audit"]:
                st.markdown(f"- {warning}")

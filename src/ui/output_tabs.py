"""Output tabs: revised text, diagnostic report, change summary, audit warnings.

DEMO_PLACEHOLDER is M1 scaffolding: canned output that demonstrates behavior
without any provider call. Replaced by the DemoAdapter in M3.
"""

import streamlit as st

from src.ui.help_text import EMPTY_STATE

DEMO_PLACEHOLDER: dict = {
    "original": (
        "The program plays a pivotal role in the evolving landscape of community "
        "learning. By expanding access to after-school tutoring, it is not just a "
        "service, but a catalyst for engagement, highlighting the importance of "
        "collaboration and fostering a stronger sense of community."
    ),
    "revised": "The program expands access to after-school tutoring.",
    "diagnostics": [
        {
            "category": "Evaluative inflation",
            "severity": "high",
            "span": "plays a pivotal role",
            "explanation": "Announces importance without showing what changed.",
            "action": "DELETE",
        },
        {
            "category": "Semantic smoothing",
            "severity": "high",
            "span": "the evolving landscape of community learning",
            "explanation": "Reusable abstraction; no actor, action, or constraint.",
            "action": "DELETE",
        },
        {
            "category": "Formulaic contrast",
            "severity": "medium",
            "span": "not just a service, but a catalyst for engagement",
            "explanation": "Contrast template that elevates without a real distinction.",
            "action": "SIMPLIFY",
        },
        {
            "category": "Participial interpretation tail",
            "severity": "medium",
            "span": (
                "highlighting the importance of collaboration and fostering a "
                "stronger sense of community"
            ),
            "explanation": "Unsupported interpretive tail attached to a factual clause.",
            "action": "DELETE + ASK_FOR_SPECIFIC",
        },
    ],
    "changes": [
        "Kept the one concrete claim: the program expands access to after-school tutoring.",
        "Removed 'pivotal role' — importance asserted, not shown.",
        "Removed the 'evolving landscape' abstraction — no concrete referent.",
        "Collapsed the 'not just X, but Y' contrast — no real distinction beneath it.",
        "Dropped the 'highlighting … fostering …' tail — outcomes not supported by the source.",
    ],
    "prompts": [
        "What did collaboration produce here? One observable result.",
        "What changed for the community after access expanded? One before/after detail.",
    ],
    "audit": [
        "Meaning audit: no claims added. Unsupported outcome claims were removed, not restated.",
        "No specifics were invented; two missing-specifics prompts were raised instead.",
        "Demo note: canned sample output — no model call was made.",
    ],
}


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
                st.success(
                    "No findings from the deterministic scan. Model-based "
                    "judgment passes arrive in a later milestone."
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

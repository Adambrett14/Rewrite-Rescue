"""Streamlit tab renderers for revision output."""

import streamlit as st


def _rows(diagnostics: list) -> list[dict]:
    out = []
    for item in diagnostics:
        out.append(item if isinstance(item, dict) else dict(vars(item)))
    return out


def render_output(result: dict, changes: list[str]) -> None:
    revised_tab, diag_tab, changes_tab, audit_tab = st.tabs(
        ["Revised", "Diagnostics", "Changes", "Audit"]
    )
    audit = result.get("audit") or []
    with revised_tab:
        if audit:
            st.caption(audit[0])
        left, right = st.columns(2)
        left.text_area(
            "Original", value=result.get("original", ""), height=280, disabled=True
        )
        right.text_area(
            "Revised", value=result.get("revised", ""), height=280, disabled=True
        )
    with diag_tab:
        metrics = result.get("metrics")
        if isinstance(metrics, dict):
            st.caption(" · ".join(f"{key}: {value}" for key, value in metrics.items()))
        elif metrics:
            st.caption(str(metrics))
        note = result.get("diagnostics_note")
        if note:
            st.info(note)
        rows = _rows(result.get("diagnostics") or [])
        if rows:
            st.table(rows)
        elif not note:
            st.caption("No findings.")
    with changes_tab:
        if changes:
            for line in changes:
                st.markdown(f"- {line}")
        else:
            st.caption("No changes were made.")
    with audit_tab:
        for line in audit:
            st.markdown(f"- {line}")

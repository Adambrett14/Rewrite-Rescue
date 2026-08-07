"""Streamlit tab renderers for revision output."""

import streamlit as st


def _rows(diagnostics: list) -> list[dict]:
    out = []
    for item in diagnostics:
        out.append(item if isinstance(item, dict) else dict(vars(item)))
    return out


def render_output(result: dict, changes: list[str]) -> None:
    """Render revised text, diagnostics, changes, and audit notes."""
    revised_tab, diag_tab, changes_tab, audit_tab = st.tabs(
        ["Revised", "Diagnostics", "Changes", "Audit"]
    )

    audit = result.get("audit") or []
    original = result.get("original", "")
    revised = result.get("revised") or ""

    with revised_tab:
        if audit:
            st.caption(audit[0])

        left, right = st.columns(2)

        with left:
            st.markdown("**Original**")
            st.text_area(
                "Original text display",
                value=original,
                height=300,
                label_visibility="collapsed",
                key="original_display_text",
                help="Selectable display field. Editing here does not change the saved run.",
            )

        with right:
            st.markdown("**Revised**")
            if revised:
                st.text_area(
                    "Revised text display",
                    value=revised,
                    height=300,
                    label_visibility="collapsed",
                    key="revised_display_text",
                    help="Selectable display field. You can click, select, and copy from here.",
                )
            else:
                st.info("No revised text was requested for this run.")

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
            st.warning(
                "No findings from the current pattern scan. This does not mean the text is "
                "good or bad; it means the deterministic scanner did not find one of its "
                "known linguistic patterns. Try the built-in sample or use live BYO mode "
                "for model-backed judgment."
            )

        prompts = result.get("prompts") or []
        if prompts:
            st.markdown("**Questions for missing specifics**")
            for prompt in prompts:
                st.markdown(f"- {prompt}")

    with changes_tab:
        if changes:
            for line in changes:
                st.markdown(f"- {line}")
        else:
            st.caption("No changes were made.")

    with audit_tab:
        if audit:
            for line in audit:
                st.markdown(f"- {line}")
        else:
            st.caption("No audit notes for this run.")

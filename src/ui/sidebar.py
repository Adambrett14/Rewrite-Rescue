"""Sidebar controls: run configuration inputs. Session-only, nothing stored."""

import streamlit as st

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

OUTPUT_MODES = ["Diagnose only", "Revise only", "Diagnose + revise"]

REVISION_STRENGTHS = ["Light", "Standard", "Heavy", "Surgical"]

STRENGTH_HELP = (
    "Light: minimal touch. Standard: balanced revision. Heavy: free rewrite of "
    "rhythm and structure. Surgical: micro-edits on flagged spans only — "
    "everything else is left untouched."
)

REGISTERS = [
    "Plain",
    "Conversational",
    "Formal",
    "Technical",
    "Essayistic",
    "Narrative",
    "Custom",
]

PROVIDER_MODES = ["Demo mode", "Bring your own provider"]

STYLE_PROFILES = ["Built-in (register)", "Custom sample", "None (content edits only)"]

SPECIFICITY_MODES = [
    "Prompt me for specifics",
    "Source-only specificity",
    "Preserve abstractions",
]

STRUCTURE_MODES = ["Preserve structure", "Light restructure", "Free restructure"]

ARTIFACT_CLEANUP_MODES = ["Off", "Safe", "Aggressive"]

DIFF_MODES = ["Always", "On request", "Hide"]

AUDIT_MODES = ["Standard", "Strict"]


def render_sidebar() -> dict:
    """Render all sidebar controls and return the current selections."""
    with st.sidebar:
        st.subheader("Run configuration")

        provider_mode = st.radio(
            "Provider",
            PROVIDER_MODES,
            index=0,
            help="Demo mode runs without any API credentials.",
        )

        text_type = st.selectbox("Text type", TEXT_TYPES, index=0)
        custom_text_type = ""
        if text_type == "Custom":
            custom_text_type = st.text_input("Custom text type")

        output_mode = st.radio("Output mode", OUTPUT_MODES, index=2)

        revision_strength = st.radio(
            "Revision strength", REVISION_STRENGTHS, index=1, help=STRENGTH_HELP
        )

        with st.expander("Style & register"):
            register = st.selectbox("Register", REGISTERS, index=0)
            custom_register = ""
            if register == "Custom":
                custom_register = st.text_area("Custom register instruction", height=80)

            style_profile = st.selectbox("Style profile", STYLE_PROFILES, index=0)
            style_sample = ""
            if style_profile == "Custom sample":
                style_sample = st.text_area(
                    "Style sample (session-only)",
                    height=120,
                    help=(
                        "Prose whose rhythm and stance the revision should echo. "
                        "Never stored; cleared when the session ends."
                    ),
                )

        with st.expander("Specificity & structure"):
            specificity_mode = st.radio(
                "Missing details",
                SPECIFICITY_MODES,
                index=0,
                help=(
                    "Prompt: the app asks you for facts. Source-only: sharpen only "
                    "from what the text already contains. Preserve: leave "
                    "abstractions in place."
                ),
            )
            structure_mode = st.radio("Structure", STRUCTURE_MODES, index=1)

        with st.expander("Cleanup & audit"):
            artifact_cleanup = st.select_slider(
                "Artifact cleanup", ARTIFACT_CLEANUP_MODES, value="Safe"
            )
            diff_mode = st.radio("Change visibility", DIFF_MODES, index=0)
            audit_mode = st.radio("Audit level", AUDIT_MODES, index=0)
            preserve_quotes = st.checkbox("Preserve quoted material", value=True)
            preserve_citations = st.checkbox("Preserve citations and URLs", value=True)
            st.checkbox(
                "Do not invent specifics",
                value=True,
                disabled=True,
                help="Always on. Missing details produce prompts, not inventions.",
            )

        st.divider()
        if st.button("Clear session", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        st.caption(
            "Clears pasted text, style sample, outputs, and any session credentials."
        )

    return {
        "provider_mode": provider_mode,
        "text_type": text_type,
        "custom_text_type": custom_text_type,
        "output_mode": output_mode,
        "revision_strength": revision_strength,
        "register": register,
        "custom_register": custom_register,
        "style_profile": style_profile,
        "style_sample": style_sample,
        "specificity_mode": specificity_mode,
        "structure_mode": structure_mode,
        "artifact_cleanup": artifact_cleanup,
        "diff_mode": diff_mode,
        "audit_mode": audit_mode,
        "preserve_quotes": preserve_quotes,
        "preserve_citations": preserve_citations,
    }

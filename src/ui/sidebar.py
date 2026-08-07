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

REVISION_STRENGTHS = ["Light", "Standard", "Heavy"]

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

        revision_strength = st.select_slider(
            "Revision strength", REVISION_STRENGTHS, value="Standard"
        )

        register = st.selectbox("Register", REGISTERS, index=0)
        custom_register = ""
        if register == "Custom":
            custom_register = st.text_area("Custom register instruction", height=80)

        style_sample = st.text_area(
            "Style sample (optional, session-only)",
            height=120,
            help=(
                "A sample of prose whose rhythm and stance the revision should "
                "echo. Never stored; cleared when the session ends."
            ),
        )

        st.divider()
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
        "style_sample": style_sample,
        "preserve_quotes": preserve_quotes,
        "preserve_citations": preserve_citations,
    }

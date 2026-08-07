"""Main input area: pasted prose plus length guidance. Warns, never blocks."""

import streamlit as st

from src.ui.help_text import (
    SOFT_LIMIT_CHARS,
    SOFT_LIMIT_MSG,
    STRONG_LIMIT_CHARS,
    STRONG_LIMIT_MSG,
)


def render_input() -> str:
    """Render the paste area and return the current text."""
    text = st.text_area(
        "Paste your prose",
        height=280,
        placeholder="Paste the English prose you want diagnosed or revised…",
        label_visibility="collapsed",
    )

    count = len(text)
    if count == 0:
        st.caption("English prose · pasted text only · nothing is stored between sessions.")
    elif count > STRONG_LIMIT_CHARS:
        st.warning(f"{count:,} characters. {STRONG_LIMIT_MSG}")
    elif count > SOFT_LIMIT_CHARS:
        st.info(f"{count:,} characters. {SOFT_LIMIT_MSG}")
    else:
        st.caption(f"{count:,} characters")
    return text

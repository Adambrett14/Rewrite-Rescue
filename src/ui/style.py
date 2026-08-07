"""Minimalist typography and spacing for Rewrite-Rescue.

Typographic rules only — no brittle selectors tied to Streamlit internals,
so theme survives version bumps.
"""

import streamlit as st

_CSS = """
<style>
/* Thin, quiet headings */
h1, h2, h3 {
    font-weight: 300 !important;
    letter-spacing: 0.01em;
}

/* Comfortable reading rhythm */
p, li {
    line-height: 1.65;
}

/* Soften widget labels */
label {
    font-weight: 400 !important;
}

/* Generous breathing room around the main column */
.block-container {
    padding-top: 3rem;
    padding-bottom: 4rem;
}
</style>
"""


def apply_style() -> None:
    """Inject the app-wide minimalist stylesheet once per render."""
    st.markdown(_CSS, unsafe_allow_html=True)

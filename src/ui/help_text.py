"""Neutral UI copy and length thresholds. Linguistic framing only."""

APP_TITLE = "Rewrite-Rescue"

APP_TAGLINE = (
    "Diagnoses the linguistic patterns that make prose read as generated, "
    "then revises for semantic specificity, rhythm, and register fit — "
    "preserving meaning and inventing nothing."
)

# Warn-only length guidance (decision D3): the app never blocks input.
SOFT_LIMIT_CHARS = 10_000
STRONG_LIMIT_CHARS = 30_000

SOFT_LIMIT_MSG = (
    "Long input: single-pass quality may dip. Consider running sections "
    "separately. The run is not blocked."
)
STRONG_LIMIT_MSG = (
    "Very long input: a single pass may thin out or truncate. Long-document "
    "chunking is not part of v1. The run is still not blocked, but shorter "
    "sections will give better results."
)

EMPTY_STATE = {
    "revised": "Run a revision to see the revised text here.",
    "diagnostic": "Run a diagnosis to see pattern findings here.",
    "changes": "Change notes appear here after a revision.",
    "audit": "Meaning-preservation and quality warnings appear here after a run.",
}

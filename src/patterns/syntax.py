"""Deterministic syntax signatures mapped to taxonomy categories.

High-precision templates only: each pattern is a strong structural tell by
itself. Broader judgment calls (decorative triads, synonym rotation) belong to
the model passes; this layer never guesses. Category ids are validated against
the taxonomy at import time.
"""

import re
from dataclasses import dataclass

from src.domain.enums import Severity
from src.patterns.taxonomy import CATEGORY_IDS


@dataclass(frozen=True, slots=True)
class SyntaxSignature:
    id: str
    category_id: str
    pattern: str
    explanation: str
    severity: Severity


SIGNATURES: tuple[SyntaxSignature, ...] = (
    SyntaxSignature(
        id="participial_tail",
        category_id="participial_interpretation_tail",
        pattern=(
            r",\s+(?:highlighting|underscoring|emphasizing|ensuring|reflecting|"
            r"demonstrating|showcasing|signaling|fostering|cultivating|"
            r"reinforcing|solidifying|cementing)\b[^.!?\n]*"
        ),
        explanation="Trailing '-ing' clause adds interpretation the sentence does not support.",
        severity=Severity.MEDIUM,
    ),
    SyntaxSignature(
        id="formulaic_contrast",
        category_id="formulaic_contrast",
        pattern=r"\bnot\s+(?:just|only|merely|simply)\b[^.!?\n]{1,100}?\bbut\b[^.!?\n]{0,100}",
        explanation="Contrast template elevates without establishing a real distinction.",
        severity=Severity.MEDIUM,
    ),
    SyntaxSignature(
        id="copula_showcase",
        category_id="copula_showcase",
        pattern=(
            r"\b(?:serves?\s+as|stands?\s+as)\b[^.!?\n]{0,80}"
            r"|\btestament\s+to\b[^.!?\n]{0,60}"
            r"|\bboasts?\b[^.!?\n]{0,60}"
        ),
        explanation="Display verb replaces a plain predicate such as 'is', 'has', or 'shows'.",
        severity=Severity.MEDIUM,
    ),
    SyntaxSignature(
        id="vague_attribution",
        category_id="vague_attribution",
        pattern=(
            r"\b(?:experts|researchers|studies|analysts|critics|observers|many)\s+"
            r"(?:agree|argue|suggest|believe|note|say|show|indicate)s?\b"
            r"|\bit\s+is\s+widely\s+(?:believed|recognized|acknowledged)\b"
            r"|\bresearch\s+(?:shows|suggests|indicates)\b"
        ),
        explanation="Unnamed authority stands in for a citable source.",
        severity=Severity.MEDIUM,
    ),
    SyntaxSignature(
        id="scaffold_opener",
        category_id="scaffold_residue",
        pattern=(
            r"^(?:(?:in\s+conclusion|in\s+summary|to\s+summarize|key\s+takeaways?)\b"
            r"|overall\s*,)[^\n]{0,60}"
        ),
        explanation="Outline connective left visible at a line start.",
        severity=Severity.LOW,
    ),
    SyntaxSignature(
        id="assistant_turn_language",
        category_id="generation_artifacts",
        pattern=(
            r"^(?:(?:here\s+is|here['’]s|i\s+hope\s+this\s+helps|would\s+you\s+like|"
            r"let\s+me\s+know\s+if)\b"
            r"|(?:certainly|of\s+course|sure|absolutely)[,!:])"
            r"[^\n]{0,80}"
        ),
        explanation="Turn-taking language addressed to a requester, not the reader.",
        severity=Severity.HIGH,
    ),
)

_FLAGS = re.IGNORECASE | re.MULTILINE

COMPILED: tuple[tuple[SyntaxSignature, re.Pattern[str]], ...] = tuple(
    (sig, re.compile(sig.pattern, _FLAGS)) for sig in SIGNATURES
)

_unknown = {sig.category_id for sig in SIGNATURES} - set(CATEGORY_IDS)
if _unknown:
    raise ValueError(f"syntax signatures reference unknown categories: {sorted(_unknown)}")


@dataclass(frozen=True, slots=True)
class SyntaxHit:
    """One matched structural template with absolute offsets."""

    signature_id: str
    category_id: str
    explanation: str
    severity: Severity
    matched: str
    start: int
    end: int


def scan(text: str) -> list[SyntaxHit]:
    """Return every syntax-signature match in the text, in document order."""
    hits = [
        SyntaxHit(
            signature_id=sig.id,
            category_id=sig.category_id,
            explanation=sig.explanation,
            severity=sig.severity,
            matched=match.group(0),
            start=match.start(),
            end=match.end(),
        )
        for sig, pattern in COMPILED
        for match in pattern.finditer(text)
    ]
    return sorted(hits, key=lambda hit: hit.start)

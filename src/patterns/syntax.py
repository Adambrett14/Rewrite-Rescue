"""High-precision syntax templates: structure-layer slop with stable shapes.

Only patterns a bounded regex can defend live here. Decorative triads
(rule-of-three) are deliberately excluded: a regex cannot tell ornament
from real hierarchy, so triad judgment stays with the M3 model passes.

Each signature carries its own taxonomy category_id; diagnostics turns
hits into findings and pulls the suggested action from the taxonomy.
"""

import re
from dataclasses import dataclass

from src.domain.enums import Severity


@dataclass(frozen=True)
class SyntaxSignature:
    id: str
    category_id: str
    severity: Severity
    explanation: str
    pattern: re.Pattern[str]


@dataclass(frozen=True)
class SyntaxHit:
    signature_id: str
    category_id: str
    severity: Severity
    explanation: str
    matched: str
    start: int
    end: int


# Trailing "-ing" verbs that bolt interpretation or benefit claims onto a
# factual clause. T3 extended the list with the marketing/benefit set.
_PARTICIPIAL_VERBS = (
    "highlighting",
    "underscoring",
    "demonstrating",
    "showcasing",
    "emphasizing",
    "reflecting",
    "signaling",
    "illustrating",
    "reinforcing",
    "suggesting",
    "revealing",
    "cementing",
    "solidifying",
    "allowing",
    "enabling",
    "empowering",
    "ensuring",
    "helping",
    "positioning",
    "paving",
)

_SHOWCASE_NOUNS = (
    "solution",
    "testament",
    "hub",
    "platform",
    "catalyst",
    "cornerstone",
    "beacon",
    "powerhouse",
    "resource",
    "tool",
)

SIGNATURES: tuple[SyntaxSignature, ...] = (
    SyntaxSignature(
        id="assistant_turn_language",
        category_id="generation_artifacts",
        severity=Severity.HIGH,
        explanation="Chat-turn opener or handoff phrasing left in finished prose.",
        # The [^\n]* tail is load-bearing: the finding must span the WHOLE
        # turn-taking line so revision removes it entirely, not one word.
        # Pinned by tests/test_revision.py::test_opener_line_removed_entirely.
        pattern=re.compile(
            r"^[ \t]*(?:"
            r"(?:certainly|sure|absolutely|of course)[!,:]"
            r"|(?:here's|here is)\s+(?:the|your|a|an)\s+"
            r"(?:revised|updated|final|corrected|requested|complete|polished)\b"
            r")[^\n]*",
            re.IGNORECASE | re.MULTILINE,
        ),
    ),
    SyntaxSignature(
        id="scaffold_openers",
        category_id="scaffold_residue",
        severity=Severity.MEDIUM,
        explanation="Outline skeleton phrase left visible at the start of a line.",
        pattern=re.compile(
            r"^[ \t]*(?:in conclusion|in summary|to summarize|overall)[,:]",
            re.IGNORECASE | re.MULTILINE,
        ),
    ),
    SyntaxSignature(
        id="copula_showcase",
        category_id="copula_showcase",
        severity=Severity.MEDIUM,
        explanation="Display verb stages the subject instead of stating a fact.",
        pattern=re.compile(
            r"\b(?:serves?|stands?|acts?|functions?)\s+as\s+an?\s+"
            r"(?:[\w-]+\s+){0,2}?(?:" + "|".join(_SHOWCASE_NOUNS) + r")\b",
            re.IGNORECASE,
        ),
    ),
    SyntaxSignature(
        id="formulaic_contrast",
        category_id="formulaic_contrast",
        severity=Severity.MEDIUM,
        explanation="'Not just X, but Y' elevation without a real distinction.",
        pattern=re.compile(
            r"\bnot\s+(?:just|merely|simply)\s+an?\s+[^.!?\n]{0,60}?\bbut\b",
            re.IGNORECASE,
        ),
    ),
    SyntaxSignature(
        id="whether_range_template",
        category_id="formulaic_contrast",
        severity=Severity.MEDIUM,
        explanation="'Whether you're X or Y' fake-range template addressing the reader.",
        pattern=re.compile(
            r"\bwhether\s+(?:you're|you\s+are)\s+[^.!?\n]{0,60}?"
            r"\bor\b\s+[^,.!?\n]{1,40}",
            re.IGNORECASE,
        ),
    ),
    SyntaxSignature(
        id="participial_interpretation_tail",
        category_id="participial_interpretation_tail",
        severity=Severity.MEDIUM,
        explanation="Trailing '-ing' clause bolts interpretation onto the clause before it.",
        pattern=re.compile(
            r",\s+(?:" + "|".join(_PARTICIPIAL_VERBS) + r")\s+[^.!?\n]{1,80}",
            re.IGNORECASE,
        ),
    ),
)


def scan(text: str) -> list[SyntaxHit]:
    """Return every signature hit in the text, sorted by position."""
    hits = [
        SyntaxHit(
            signature_id=sig.id,
            category_id=sig.category_id,
            severity=sig.severity,
            explanation=sig.explanation,
            matched=m.group(0),
            start=m.start(),
            end=m.end(),
        )
        for sig in SIGNATURES
        for m in sig.pattern.finditer(text)
    ]
    hits.sort(key=lambda h: (h.start, h.end))
    return hits

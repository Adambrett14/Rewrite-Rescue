"""Overused-lexicon families. Evidence is cluster density, never single hits.

Manifest S5: a lone 'leverage' proves nothing. Flag only dense co-occurrence in
generic context. Terms are lowercase; matching is case-insensitive with light,
family-appropriate inflection (plurals for nouns, -s/-ed/-ing for verbs).
"""

import re
from dataclasses import dataclass

FAMILIES: dict[str, tuple[str, ...]] = {
    "abstraction_nouns": (
        "landscape",
        "tapestry",
        "realm",
        "paradigm",
        "ecosystem",
        "synergy",
        "journey",
    ),
    "inflation_modifiers": (
        "pivotal",
        "crucial",
        "transformative",
        "robust",
        "vibrant",
        "seamless",
        "invaluable",
        "comprehensive",
    ),
    "process_verbs": (
        "delve",
        "leverage",
        "harness",
        "foster",
        "streamline",
        "underscore",
        "showcase",
        "elevate",
        "empower",
        "unlock",
    ),
    "hedge_phrases": (
        "it is important to note",
        "it's worth noting",
        "in today's fast-paced world",
        "at the end of the day",
        "when it comes to",
    ),
    "stock_transitions": (
        "moreover",
        "furthermore",
        "additionally",
        "consequently",
        "ultimately",
        "in essence",
    ),
}

ALL_TERMS: tuple[str, ...] = tuple(t for family in FAMILIES.values() for t in family)

TERM_TO_FAMILY: dict[str, str] = {
    term: family for family, terms in FAMILIES.items() for term in terms
}


def _term_pattern(term: str, family: str) -> str:
    """Regex for one term with light inflection; phrases get flexible gaps."""
    if " " in term:
        parts = [re.escape(part).replace("'", "['’]") for part in term.split()]
        return r"\b" + r"\s+".join(parts) + r"\b"
    escaped = re.escape(term)
    if family == "process_verbs":
        if term.endswith("e"):
            return rf"\b{re.escape(term[:-1])}(?:e[sd]?|ing)\b"
        return rf"\b{escaped}(?:s|es|ed|ing)?\b"
    if family == "abstraction_nouns":
        if term.endswith("y"):
            return rf"\b{re.escape(term[:-1])}(?:y|ies)\b"
        return rf"\b{escaped}s?\b"
    return rf"\b{escaped}\b"


COMPILED_TERMS: tuple[tuple[str, str, re.Pattern[str]], ...] = tuple(
    (term, family, re.compile(_term_pattern(term, family), re.IGNORECASE))
    for family, terms in FAMILIES.items()
    for term in terms
)


@dataclass(frozen=True, slots=True)
class LexiconHit:
    """One matched term occurrence with absolute offsets."""

    term: str
    family: str
    matched: str
    start: int
    end: int


def scan(text: str) -> list[LexiconHit]:
    """Return every lexicon-family match in the text, in document order."""
    hits = [
        LexiconHit(term, family, match.group(0), match.start(), match.end())
        for term, family, pattern in COMPILED_TERMS
        for match in pattern.finditer(text)
    ]
    return sorted(hits, key=lambda hit: hit.start)

"""Lexicon families for the deterministic vocabulary scanner.

Six families, three behaviors (thresholds live in diagnostics):

- Cluster families (abstraction_nouns, inflation_modifiers, process_verbs):
  single words that are only evidence in numbers; they become findings
  when three or more land in one paragraph.
- Standalone families (hedge_phrases, marketing_formulas): fixed formulas
  that flag individually on sight.
- stock_transitions: flagged once three or more appear across the text.

Matching is case-insensitive with light deterministic inflection: process
verbs take s/es/ed/ing, modifiers take -ly/-ally adverbs, nouns take
plurals, and hyphenated terms also match their spaced forms ("cutting
edge"). Base terms stay lowercase and unique across families; tests pin
both invariants.
"""

import re
from dataclasses import dataclass

FAMILIES: dict[str, tuple[str, ...]] = {
    "abstraction_nouns": (
        "beacon",
        "cornerstone",
        "ecosystem",
        "landscape",
        "paradigm",
        "powerhouse",
        "realm",
        "synergy",
        "tapestry",
        "testament",
    ),
    "inflation_modifiers": (
        "actionable",
        "advanced",
        "best-in-class",
        "cutting-edge",
        "dynamic",
        "evolving",
        "game-changing",
        "groundbreaking",
        "innovative",
        "insightful",
        "intelligent",
        "next-generation",
        "pivotal",
        "revolutionary",
        "robust",
        "seamless",
        "state-of-the-art",
        "sustainable",
        "transformative",
        "ultimate",
        "unparalleled",
        "unprecedented",
        "world-class",
    ),
    "process_verbs": (
        "accelerate",
        "delve",
        "elevate",
        "empower",
        "enable",
        "enhance",
        "foster",
        "harness",
        "leverage",
        "maximize",
        "optimize",
        "revolutionize",
        "streamline",
        "supercharge",
        "underscore",
        "unleash",
        "unlock",
    ),
    "hedge_phrases": (
        "it is important to note",
        "it's important to note",
        "it is worth noting",
        "it's worth noting",
        "it should be noted",
        "needless to say",
    ),
    "stock_transitions": (
        "additionally",
        "consequently",
        "furthermore",
        "in addition",
        "in essence",
        "moreover",
    ),
    "marketing_formulas": (
        "ahead of the curve",
        "full potential",
        "game changer",
        "look no further",
        "say goodbye to",
        "say hello to",
        "the possibilities are endless",
    ),
}

ALL_TERMS: tuple[str, ...] = tuple(
    term for terms in FAMILIES.values() for term in terms
)

TERM_TO_FAMILY: dict[str, str] = {
    term: family for family, terms in FAMILIES.items() for term in terms
}

_SIBILANT_ENDINGS = ("s", "sh", "ch", "x", "z")


@dataclass(frozen=True)
class LexiconHit:
    family: str
    matched: str
    start: int
    end: int


def _word_forms(term: str, family: str) -> list[str]:
    """Deterministic inflected forms for a single-word term."""
    if family == "process_verbs":
        if term.endswith("e"):
            stem = term[:-1]
            return [term, term + "s", stem + "ed", stem + "ing"]
        if term.endswith(_SIBILANT_ENDINGS):
            return [term, term + "es", term + "ed", term + "ing"]
        return [term, term + "s", term + "ed", term + "ing"]
    if family == "inflation_modifiers":
        if term.endswith("ic"):
            return [term, term + "ally"]
        if term.endswith("le"):
            return [term, term[:-1] + "y"]
        return [term, term + "ly"]
    if family == "abstraction_nouns":
        if term.endswith("y"):
            return [term, term[:-1] + "ies"]
        if term.endswith(_SIBILANT_ENDINGS):
            return [term, term + "es"]
        return [term, term + "s"]
    return [term]


def _term_regex(term: str, family: str) -> str:
    """Boundary-anchored pattern; phrases allow hyphen/space interchange."""
    words = re.split(r"[-\s]+", term)
    if len(words) > 1:
        body = r"[-\s]+".join(re.escape(word) for word in words)
        return rf"\b{body}\b"
    forms = sorted(_word_forms(term, family), key=len, reverse=True)
    body = "|".join(re.escape(form) for form in forms)
    return rf"\b(?:{body})\b"


_COMPILED: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(_term_regex(term, family), re.IGNORECASE), family)
    for family, terms in FAMILIES.items()
    for term in terms
)


def scan(text: str) -> list[LexiconHit]:
    """Return every family hit in the text, sorted by position."""
    hits = [
        LexiconHit(family=family, matched=m.group(0), start=m.start(), end=m.end())
        for pattern, family in _COMPILED
        for m in pattern.finditer(text)
    ]
    hits.sort(key=lambda h: (h.start, h.end))
    return hits

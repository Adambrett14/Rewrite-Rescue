"""Overused-lexicon families. Evidence is cluster density, never single hits.

Manifest S5: a lone 'leverage' proves nothing. Flag only dense co-occurrence in
generic context. Terms are lowercase; matching is case-insensitive downstream.
"""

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

"""Lexicon family hygiene: lowercase terms, no cross-family duplicates."""

from src.patterns.lexicon import ALL_TERMS, FAMILIES, TERM_TO_FAMILY


def test_families_nonempty():
    assert FAMILIES
    assert all(terms for terms in FAMILIES.values())


def test_terms_lowercase():
    assert all(term == term.lower() for term in ALL_TERMS)


def test_no_duplicates_across_families():
    assert len(ALL_TERMS) == len(set(ALL_TERMS)) == len(TERM_TO_FAMILY)


def test_reverse_map_consistent():
    assert all(term in FAMILIES[family] for term, family in TERM_TO_FAMILY.items())

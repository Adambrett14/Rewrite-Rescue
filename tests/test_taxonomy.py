"""Taxonomy invariants: 16 categories, unique ids, valid layers and actions."""

import pytest

from src.domain.enums import PatternLayer, SuggestedAction
from src.patterns.taxonomy import CATEGORIES, CATEGORY_IDS, get_category, taxonomy_digest


def test_exactly_sixteen_categories():
    assert len(CATEGORIES) == 16


def test_ids_unique_and_snake_case():
    ids = [c.id for c in CATEGORIES]
    assert len(set(ids)) == 16
    assert all(i == i.lower() and i.replace("_", "").isalpha() for i in ids)


def test_layers_and_actions_are_enums():
    assert {c.layer for c in CATEGORIES} == set(PatternLayer)
    assert all(isinstance(c.default_action, SuggestedAction) for c in CATEGORIES)


def test_get_category_roundtrip_and_unknown():
    assert get_category("semantic_smoothing").layer == PatternLayer.SURFACE
    with pytest.raises(KeyError):
        get_category("vibe_check")


def test_digest_lists_every_id():
    digest = taxonomy_digest()
    assert all(category_id in digest for category_id in CATEGORY_IDS)

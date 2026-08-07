"""Tests for the deterministic syntax-signature layer.

Covers the assistant_turn_language fix: punctuation-ending openers
(Certainly! / Sure, / Of course: / Absolutely,) must fire, word-ending
handoffs must keep firing, and near-miss prose must stay silent.

T3 additions: the whether-you're-X-or-Y range template, the extended
participial benefit-tail verb list, and scaffold openers.
"""

import pytest

from src.domain.enums import Severity, SuggestedAction
from src.patterns.syntax import scan
from src.services.diagnostics import diagnose


def _ids(text: str) -> list[str]:
    return [hit.signature_id for hit in scan(text)]


@pytest.mark.parametrize(
    "text",
    [
        "Certainly! Here is the summary.",
        "Sure, I can help with that.",
        "Of course: the details follow.",
        "Absolutely, that approach works.",
        "Here's the revised draft.",
    ],
)
def test_assistant_opener_fires(text: str) -> None:
    assert "assistant_turn_language" in _ids(text)


@pytest.mark.parametrize(
    "text",
    [
        "Sure footing matters on wet rock.",
        "Surely the committee will object.",
        "Of course the data supports this.",
        "The reply said certainly, without hesitation.",
    ],
)
def test_near_miss_stays_silent(text: str) -> None:
    assert "assistant_turn_language" not in _ids(text)


def test_diagnose_routes_opener_to_delete() -> None:
    report = diagnose("Certainly! The report is attached.")
    arts = [f for f in report.findings if f.category_id == "generation_artifacts"]
    assert arts, "expected a generation_artifacts finding"
    assert all(f.action == SuggestedAction.DELETE for f in arts)
    assert any(f.severity == Severity.HIGH for f in arts)
    assert arts[0].span.startswith("Certainly!")


def test_whether_range_template_fires() -> None:
    text = "Whether you're a small startup or a large corporate entity, it fits."
    assert "whether_range_template" in _ids(text)


def test_whether_plain_clause_stays_silent() -> None:
    text = "We asked whether the pump would fail or hold under load."
    assert "whether_range_template" not in _ids(text)


def test_participial_benefit_tail_fires() -> None:
    text = "The dashboard flags stale records, allowing teams to fix them early."
    assert "participial_interpretation_tail" in _ids(text)


def test_scaffold_opener_fires() -> None:
    assert "scaffold_openers" in _ids("In conclusion, the pilot met its goals.")

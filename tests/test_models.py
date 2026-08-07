"""RunConfig and result models: defaults, validation, round-trips."""

import pytest

from src.domain.enums import Severity, SuggestedAction
from src.domain.models import DiagnosticReport, Finding, RevisionResult, RunConfig


def test_runconfig_defaults_are_safe():
    config = RunConfig()
    assert config.provider_mode == "demo"
    assert config.specificity_mode == "prompt_user"
    assert config.preserve_quotes and config.preserve_citations


def test_runconfig_rejects_unknown_strength():
    with pytest.raises(ValueError):
        RunConfig(revision_strength="nuclear")


def test_finding_round_trip():
    finding = Finding(
        category_id="evaluative_inflation",
        severity=Severity.HIGH,
        span="plays a pivotal role",
        explanation="Importance asserted rather than shown.",
        action=SuggestedAction.DELETE,
    )
    assert Finding.model_validate(finding.model_dump()) == finding


def test_revision_result_lists_are_independent():
    first = RevisionResult(original="x", revised="y")
    second = RevisionResult(original="p", revised="q")
    first.changes.append("only first")
    assert second.changes == []


def test_report_defaults():
    report = DiagnosticReport()
    assert report.findings == []
    assert report.overall_density == "low"

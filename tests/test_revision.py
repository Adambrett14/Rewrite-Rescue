"""DemoAdapter and revision pipeline: deletion-only, honest, provider-shaped."""

import re

from src.providers.base import ProviderAdapter
from src.providers.demo import DemoAdapter
from src.services.revision import run_revision
from src.ui.report_view import revision_result

ARTIFACT_PROBE = (
    "Certainly! Here is the summary.\n\n"
    "The pivotal initiative reshaped the evolving landscape of modern learning. "
    "See turn0search7 and [Your Name] for details."
)

CLEAN = "We tested the pump on Tuesday. It failed at 40 psi."

QUOTED = "He said, “check turn0search7 for the data” and left the room."


def _config(**overrides) -> dict:
    config = {"output_mode": "Diagnose + revise", "preserve_quotes": True}
    config.update(overrides)
    return config


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[A-Za-z0-9']+", text))


def test_demo_conforms_to_provider_port():
    assert isinstance(DemoAdapter(), ProviderAdapter)


def test_demo_deletes_artifact_spans():
    _, revision = run_revision(ARTIFACT_PROBE, _config(), DemoAdapter())
    assert "Certainly" not in revision.revised
    assert "turn0search7" not in revision.revised
    assert revision.changes


def test_opener_line_removed_entirely():
    """The fixed signature spans the whole turn-taking line, not one word."""
    _, revision = run_revision(ARTIFACT_PROBE, _config(), DemoAdapter())
    assert "Here is" not in revision.revised
    assert "summary" not in revision.revised
    assert revision.changes[0].startswith("Removed “Certainly!")


def test_deletion_only_never_adds_tokens():
    _, revision = run_revision(ARTIFACT_PROBE, _config(), DemoAdapter())
    assert _tokens(revision.revised) <= _tokens(ARTIFACT_PROBE)


def test_clean_text_returned_unchanged():
    _, revision = run_revision(CLEAN, _config(), DemoAdapter())
    assert revision.revised == CLEAN
    assert revision.changes == []
    assert any("unchanged" in line for line in revision.audit)


def test_preserve_quotes_guards_quoted_spans():
    _, guarded = run_revision(QUOTED, _config(), DemoAdapter())
    _, open_pass = run_revision(
        QUOTED, _config(preserve_quotes=False), DemoAdapter()
    )
    assert "turn0search7" in guarded.revised
    assert any("skipped inside quoted" in line for line in guarded.audit)
    assert "turn0search7" not in open_pass.revised


def test_audit_discloses_offline_pass():
    _, revision = run_revision(ARTIFACT_PROBE, _config(), DemoAdapter())
    assert any("No model call" in line for line in revision.audit)


def test_revise_only_hides_diagnostics():
    report, revision = run_revision(
        ARTIFACT_PROBE, _config(output_mode="Revise only"), DemoAdapter()
    )
    result = revision_result(ARTIFACT_PROBE, report, revision, "Revise only")
    assert result["diagnostics"] == []
    assert result["diagnostics_note"]
    assert result["metrics"] is None
    assert result["revised"] == revision.revised


def test_diagnose_revise_result_is_complete():
    report, revision = run_revision(ARTIFACT_PROBE, _config(), DemoAdapter())
    result = revision_result(ARTIFACT_PROBE, report, revision, "Diagnose + revise")
    assert result["diagnostics"]
    assert result["metrics"]
    assert result["audit"][0].startswith("Provider: Demo")
    assert result["original"] == ARTIFACT_PROBE

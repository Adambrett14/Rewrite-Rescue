"""Presenters: convert domain diagnostic objects into UI-ready dicts.

Pure formatting — no Streamlit calls, no scanning. The output tabs consume
plain dicts, so the domain layer never leaks enums into the view and the
view never imports the scanners.
"""

from src.domain.enums import SuggestedAction
from src.domain.models import DiagnosticReport, Finding
from src.providers.base import RevisionResult


def _category_label(category_id: str) -> str:
    """'evaluative_inflation' -> 'Evaluative inflation'."""
    return category_id.replace("_", " ").capitalize()


def _finding_row(finding: Finding) -> dict:
    return {
        "category": _category_label(finding.category_id),
        "severity": finding.severity.name.lower(),
        "span": finding.span,
        "explanation": finding.explanation,
        "action": finding.action.name,
    }


def _metrics_line(report: DiagnosticReport) -> str:
    parts = [
        f"{report.word_count:,} words",
        f"{report.sentence_count:,} sentences",
        f"{report.lexicon_hits_per_100_words:g} lexicon hits per 100 words",
    ]
    if report.sentence_length_cv is not None:
        parts.append(f"sentence-length variation {report.sentence_length_cv:.2f}")
    parts.append(f"overall density {report.overall_density.name.lower()}")
    return " · ".join(parts)


def diagnose_only_result(text: str, report: DiagnosticReport) -> dict:
    """Build the result dict for a deterministic diagnose-only run."""
    ask_count = sum(
        1 for f in report.findings if f.action is SuggestedAction.ASK_FOR_SPECIFIC
    )
    audit = [
        "Diagnose-only run: deterministic pattern scan. No model call was made.",
        "Your text was not modified.",
    ]
    if ask_count:
        audit.append(
            f"{ask_count} finding(s) are marked ASK_FOR_SPECIFIC — they need a fact "
            "or decision from you rather than an automatic edit."
        )
    return {
        "mode": "diagnose_only",
        "original": text,
        "revised": None,
        "diagnostics": [_finding_row(f) for f in report.findings],
        "changes": [],
        "prompts": [],
        "audit": audit,
        "metrics": _metrics_line(report),
    }


def revision_result(
    text: str,
    report: DiagnosticReport,
    revision: RevisionResult,
    output_mode: str,
) -> dict:
    """Build the result dict for a provider-backed revision run."""
    with_diagnostics = output_mode == "Diagnose + revise"
    result = {
        "mode": "diagnose_revise" if with_diagnostics else "revise_only",
        "original": text,
        "revised": revision.revised,
        "diagnostics": (
            [_finding_row(f) for f in report.findings] if with_diagnostics else []
        ),
        "changes": list(revision.changes),
        "prompts": list(revision.prompts),
        "audit": [f"Provider: {revision.provider_label}."] + list(revision.audit),
        "metrics": _metrics_line(report) if with_diagnostics else None,
    }
    if not with_diagnostics:
        result["diagnostics_note"] = (
            "Revise-only run — findings were not requested. Switch output "
            "mode to “Diagnose + revise” to see them. Missing-specifics "
            "prompts, if any, still appear below."
        )
    return result

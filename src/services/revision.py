"""Revision service: diagnose, hand one pass to a provider, return both halves.

The only place scanners and providers meet. UI code shapes the result via
presenters; providers never see Streamlit.
"""

from src.domain.models import DiagnosticReport
from src.providers.base import ProviderAdapter, RevisionRequest, RevisionResult
from src.services.diagnostics import diagnose


def run_revision(
    text: str, config: dict, adapter: ProviderAdapter
) -> tuple[DiagnosticReport, RevisionResult]:
    """One full pass: deterministic diagnosis guides the provider's revision."""
    report = diagnose(text)
    request = RevisionRequest(
        text=text, config=dict(config), findings=list(report.findings)
    )
    return report, adapter.revise(request)

"""Provider port: the seam between the app and any text-revision backend.

Adapters (demo, bring-your-own) implement ProviderAdapter. Services depend
on this port only — swapping providers never touches UI or service code.
"""

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from src.domain.models import Finding


@dataclass(frozen=True)
class RevisionRequest:
    """Everything a provider needs for one revision pass."""

    text: str
    config: dict
    findings: list[Finding]


@dataclass(frozen=True)
class RevisionResult:
    """What every provider must return — UI-agnostic."""

    revised: str
    changes: list[str]
    prompts: list[str]
    audit: list[str]
    provider_label: str


@runtime_checkable
class ProviderAdapter(Protocol):
    """Any revision backend: expose a name, implement one method."""

    name: str

    def revise(self, request: RevisionRequest) -> RevisionResult:
        ...

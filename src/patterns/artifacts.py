"""Mechanical generation/export artifact signatures and a plain scanner."""

import re
from dataclasses import dataclass

from src.domain.enums import Severity


@dataclass(frozen=True, slots=True)
class ArtifactSignature:
    id: str
    pattern: str
    description: str
    severity: Severity
    safe_cleanup: bool  # False ⟶ the user resolves it; the app never auto-fills


SIGNATURES: tuple[ArtifactSignature, ...] = (
    ArtifactSignature(
        id="citation_residue",
        pattern=r"oaicite|contentReference|citeturn\w+|turn\d+(?:search|news|view)\d+",
        description="Inline citation residue from assistant exports.",
        severity=Severity.HIGH,
        safe_cleanup=True,
    ),
    ArtifactSignature(
        id="tracking_residue",
        pattern=r"utm_source=[\w.-]+",
        description="Share-link tracking parameters.",
        severity=Severity.MEDIUM,
        safe_cleanup=True,
    ),
    ArtifactSignature(
        id="placeholder_token",
        pattern=r"\[(?:your name|name|company|date|insert[^\]]*)\]|20\d{2}-xx-xx",
        description="Unresolved template placeholder; user resolves — never auto-filled.",
        severity=Severity.HIGH,
        safe_cleanup=False,
    ),
    ArtifactSignature(
        id="markdown_bleed",
        pattern=r"^#{1,6}\s\S|\*\*[^*\n]+\*\*",
        description="Markdown scaffolding inside plain-prose text.",
        severity=Severity.LOW,
        safe_cleanup=True,
    ),
    ArtifactSignature(
        id="decorative_emoji_header",
        pattern="^[\U0001f300-\U0001faff\u2600-\u27bf].{0,80}$",
        description="Line opening with a decorative emoji header.",
        severity=Severity.LOW,
        safe_cleanup=True,
    ),
)

_FLAGS = re.IGNORECASE | re.MULTILINE

COMPILED: tuple[tuple[ArtifactSignature, re.Pattern[str]], ...] = tuple(
    (sig, re.compile(sig.pattern, _FLAGS)) for sig in SIGNATURES
)


@dataclass(frozen=True, slots=True)
class ArtifactHit:
    signature_id: str
    matched: str
    start: int
    end: int


def scan(text: str) -> list[ArtifactHit]:
    """Return every artifact match in the text, in document order."""
    hits = [
        ArtifactHit(sig.id, match.group(0), match.start(), match.end())
        for sig, pattern in COMPILED
        for match in pattern.finditer(text)
    ]
    return sorted(hits, key=lambda hit: hit.start)

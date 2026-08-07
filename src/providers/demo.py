"""DemoAdapter: deterministic, offline provider — deletion-only revision.

Retires the M1 canned placeholder. This adapter revises the user's actual
text by applying the diagnostic engine's DELETE findings as span removals,
then tidying the punctuation wake. Deletion-only means nothing can be
invented. Model-backed providers implement the same port and do the
judgment edits this one refuses to guess at.
"""

import re

from src.domain.models import Finding
from src.providers.base import RevisionRequest, RevisionResult

SAMPLE_TEXT = (
    "The program plays a pivotal role in the evolving landscape of community "
    "learning. By expanding access to after-school tutoring, it is not just a "
    "service, but a catalyst for engagement, highlighting the importance of "
    "collaboration and fostering a stronger sense of community."
)

_QUOTE_RE = re.compile(r"\u201c[^\u201d]{0,400}\u201d|\"[^\"\n]{0,400}\"")
_MAX_SPAN_NOTE = 60


def _short(span: str) -> str:
    return span if len(span) <= _MAX_SPAN_NOTE else span[: _MAX_SPAN_NOTE - 1] + "…"


def _quoted_ranges(text: str) -> list[tuple[int, int]]:
    return [m.span() for m in _QUOTE_RE.finditer(text)]


def _inside(span: tuple[int, int], ranges: list[tuple[int, int]]) -> bool:
    start, end = span
    return any(start >= r_start and end <= r_end for r_start, r_end in ranges)


def _locate(
    text: str, needle: str, claimed: list[tuple[int, int]]
) -> tuple[int, int] | None:
    """First occurrence of needle not overlapping an already-claimed span."""
    cursor = 0
    while True:
        idx = text.find(needle, cursor)
        if idx == -1:
            return None
        span = (idx, idx + len(needle))
        if not any(span[0] < c_end and c_start < span[1] for c_start, c_end in claimed):
            return span
        cursor = idx + 1


def _expand(text: str, start: int, end: int) -> tuple[int, int]:
    """Swallow the separator debris a removal would leave behind."""
    if text[end : end + 2] == ", ":
        end += 2
    elif text[end : end + 1] == ",":
        end += 1
    before = text[start - 1] if start else ""
    if before in ("", " ", "\n") and text[end : end + 1] == " ":
        end += 1
    elif before == " " and text[end : end + 1] in ("", "\n"):
        start -= 1
    return start, end


def _tidy(text: str) -> str:
    """Whitespace-and-punctuation normalization only — never touches words."""
    out = re.sub(r"[ \t]{2,}", " ", text)
    out = re.sub(r" +([,.;:!?])", r"\1", out)
    out = re.sub(r",\s*,", ",", out)
    out = "\n".join(line.strip() for line in out.split("\n"))
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


class DemoAdapter:
    """Offline provider: applies DELETE findings literally, edits nothing else."""

    name = "Demo (deterministic, offline)"

    def revise(self, request: RevisionRequest) -> RevisionResult:
        text = request.text
        preserve_quotes = bool(request.config.get("preserve_quotes", True))
        quoted = _quoted_ranges(text)

        deletions: list[tuple[tuple[int, int], Finding]] = []
        claimed: list[tuple[int, int]] = []
        skipped_quoted = 0
        unapplied = 0

        delete_candidates = sorted(
            (f for f in request.findings if f.action.name == "DELETE"),
            key=lambda f: len(f.span),
            reverse=True,
        )
        for finding in delete_candidates:
            located = _locate(text, finding.span, claimed)
            if located is None:
                unapplied += 1
                continue
            if preserve_quotes and _inside(located, quoted):
                skipped_quoted += 1
                continue
            claimed.append(located)
            deletions.append((located, finding))

        prompts: list[str] = []
        flagged_only = unapplied
        for finding in request.findings:
            action = finding.action.name
            if action == "ASK_FOR_SPECIFIC":
                prompts.append(
                    f"“{_short(finding.span)}” — what concrete fact belongs "
                    "here? The demo provider never fills gaps."
                )
            if action != "DELETE":
                flagged_only += 1

        revised = text
        for (start, end), _ in sorted(
            deletions, key=lambda d: d[0][0], reverse=True
        ):
            e_start, e_end = _expand(revised, start, end)
            revised = revised[:e_start] + revised[e_end:]
        revised = _tidy(revised) if deletions else text

        changes = [
            f"Removed “{_short(finding.span)}” — {finding.explanation}"
            for _, finding in sorted(deletions, key=lambda d: d[0][0])
        ]

        audit = [
            "Demo provider: deterministic deletion-only pass. No model call "
            "was made.",
            "Deletions only — no words were added, so nothing could be "
            "invented.",
        ]
        if deletions:
            audit.append(
                f"{len(deletions)} span(s) removed. Deletion can leave seams; "
                "a model-backed provider smooths grammar and rhythm."
            )
        else:
            audit.append(
                "No spans qualified for deterministic deletion; text "
                "returned unchanged."
            )
        if skipped_quoted:
            audit.append(
                f"{skipped_quoted} deletion(s) skipped inside quoted material "
                "(preserve quoted material is on)."
            )
        if flagged_only:
            audit.append(
                f"{flagged_only} finding(s) flagged but not auto-edited — "
                "they need model judgment or a fact from you."
            )
        audit.append(
            "Revision strength, register, and structure controls apply to "
            "model-backed providers; the demo pass ignores them."
        )

        return RevisionResult(
            revised=revised,
            changes=changes,
            prompts=prompts,
            audit=audit,
            provider_label=self.name,
        )

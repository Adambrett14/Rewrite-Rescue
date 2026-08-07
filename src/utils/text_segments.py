"""Deterministic text segmentation: paragraphs, sentences, and rhythm metrics.

Heuristic and English-focused (v1 scope). Sentence boundaries use a
punctuation-then-capital rule guarded by a short abbreviation list — good
enough for pattern diagnostics, not a general tokenizer. All offsets are
absolute character positions in the original text, so they line up with
Finding.start/end in src.domain.models.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from statistics import mean, pstdev

_WORD = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*")

_PARAGRAPH_BREAK = re.compile(r"\n[ \t]*\n+")

_SENTENCE_BOUNDARY = re.compile(r"""[.!?]+["'”’)\]]*(?=\s+["'“‘(\[]?[A-Z0-9])""")

_FINAL_TOKEN = re.compile(r"[A-Za-z][A-Za-z.]*$")

_ABBREVIATIONS = frozenset({
    "dr", "mr", "mrs", "ms", "prof", "rev", "sr", "jr", "st",
    "vs", "etc", "cf", "al", "approx", "dept", "est", "fig",
    "inc", "ltd", "co", "e.g", "i.e", "u.s", "u.k",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug",
    "sep", "sept", "oct", "nov", "dec",
})


@dataclass(frozen=True, slots=True)
class Sentence:
    """One sentence with absolute offsets into the original text."""

    text: str
    start: int
    end: int
    word_count: int


@dataclass(frozen=True, slots=True)
class Paragraph:
    """One paragraph (blank-line delimited) and its sentences."""

    text: str
    start: int
    end: int
    sentences: tuple[Sentence, ...]


@dataclass(frozen=True, slots=True)
class SegmentedText:
    """Full segmentation result plus the metrics DiagnosticReport consumes."""

    text: str
    paragraphs: tuple[Paragraph, ...]
    sentences: tuple[Sentence, ...]
    word_count: int
    sentence_length_cv: float | None

    @property
    def sentence_count(self) -> int:
        return len(self.sentences)


def count_words(text: str) -> int:
    """Count word tokens: runs of letters/digits with internal ' or - joins."""
    return len(_WORD.findall(text))


def length_variation(lengths: Sequence[int]) -> float | None:
    """Coefficient of variation (population stdev / mean). None under 2 items."""
    if len(lengths) < 2:
        return None
    avg = mean(lengths)
    if avg == 0:
        return None
    return pstdev(lengths) / avg


def _stripped_span(text: str, start: int, end: int) -> tuple[int, int] | None:
    """Absolute (start, end) of the trimmed chunk, or None if it is blank."""
    chunk = text[start:end]
    stripped = chunk.strip()
    if not stripped:
        return None
    lead = len(chunk) - len(chunk.lstrip())
    return start + lead, start + lead + len(stripped)


def _is_abbreviation(preceding: str) -> bool:
    """True when the token before a boundary candidate blocks a sentence split."""
    match = _FINAL_TOKEN.search(preceding)
    if match is None:
        return False
    token = match.group(0).rstrip(".")
    if len(token) == 1 and token.isupper():
        return True  # single-letter initial: "Harry S. Truman"
    return token.lower() in _ABBREVIATIONS


def _split_sentences(paragraph_text: str, base: int) -> tuple[Sentence, ...]:
    """Split one paragraph into sentences; offsets are absolute via `base`."""
    boundaries: list[int] = []
    for match in _SENTENCE_BOUNDARY.finditer(paragraph_text):
        if _is_abbreviation(paragraph_text[: match.start()]):
            continue
        boundaries.append(match.end())
    sentences: list[Sentence] = []
    cursor = 0
    for cut in [*boundaries, len(paragraph_text)]:
        span = _stripped_span(paragraph_text, cursor, cut)
        cursor = cut
        if span is None:
            continue
        start, end = span
        piece = paragraph_text[start:end]
        sentences.append(
            Sentence(
                text=piece,
                start=base + start,
                end=base + end,
                word_count=count_words(piece),
            )
        )
    return tuple(sentences)


def split_paragraphs(text: str) -> tuple[Paragraph, ...]:
    """Split text on blank lines into trimmed paragraphs with absolute offsets."""
    blocks: list[tuple[int, int]] = []
    cursor = 0
    for match in _PARAGRAPH_BREAK.finditer(text):
        blocks.append((cursor, match.start()))
        cursor = match.end()
    blocks.append((cursor, len(text)))
    paragraphs: list[Paragraph] = []
    for raw_start, raw_end in blocks:
        span = _stripped_span(text, raw_start, raw_end)
        if span is None:
            continue
        start, end = span
        piece = text[start:end]
        paragraphs.append(
            Paragraph(
                text=piece,
                start=start,
                end=end,
                sentences=_split_sentences(piece, start),
            )
        )
    return tuple(paragraphs)


def segment(text: str) -> SegmentedText:
    """Segment text and compute word count and sentence-length variation."""
    paragraphs = split_paragraphs(text)
    sentences = tuple(s for p in paragraphs for s in p.sentences)
    return SegmentedText(
        text=text,
        paragraphs=paragraphs,
        sentences=sentences,
        word_count=count_words(text),
        sentence_length_cv=length_variation([s.word_count for s in sentences]),
    )

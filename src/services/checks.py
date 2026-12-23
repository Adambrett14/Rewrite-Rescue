"""Compare visible details across drafts. Matching counts cannot establish meaning."""

import re
from calendar import month_name
from collections import Counter
from unicodedata import normalize

from src.patterns.artifacts import COMPILED

# A single quote between letters belongs to the word, including inside a quotation.
_QUOTES = re.compile(
    r'(?<!\w)[“"][^“”"]+[”"](?!\w)|'
    r"(?<!\w)['‘](?!\d{2}s\b)(?:[^'‘’]|(?<=\w)['’](?=\w))+['’](?!\w)"
)
_LINK = re.compile(r"""\b(?:https?://|www\.)[^\s<>"“”‘’']+""", re.I)
_CITATION = re.compile(
    r"\[\s*\^?\d+(?:\s*[,;–—-]\s*\d+)*\s*\]"
    r"|(?:\(|\[)[A-ZÀ-Þ][^()\[\]\n]{0,110}\b(?:18|19|20)\d{2}[a-z]?"
    r"(?:,\s*pp?\.\s*[\d–-]+)?[)\]]"
    r"|\b10\.\d{4,9}/[\w./:;-]+(?<![.,;:])"
)
_TEMPLATE = next(p for s, p in COMPILED if s.id == "placeholder_token")
_PLACEHOLDER = re.compile(
    rf"{_TEMPLATE.pattern}|\b(?:INSERT_URL|TBD|TODO)\b|\{{\{{[^{{}}\n]{{1,80}}\}}\}}",
    re.I,
)
_NEGATIVE = re.compile(
    r"\b(?:no(?!\.\s*\d)|not(?!\s+(?:just|only|merely)\b)|never|none|nobody|"
    r"nothing|nowhere|without|neither|nor|cannot|\w+n['’]t)\b",
    re.I,
)
_MONTHS = {key: name for name in month_name[1:] for key in (name, name[:3])}
_MONTHS["Sept"] = "September"
_MONTH = rf"(?:{'|'.join(_MONTHS)})\.?"
_DAY = r"\d{1,2}(?:st|nd|rd|th)?\b"
_YEAR = r"\d{4}\b"
_DATE = re.compile(
    rf"\b(?:{_MONTH}\s+(?:{_DAY}(?:,?\s+{_YEAR})?|{_YEAR})"
    rf"|{_DAY}\s+{_MONTH}(?:,?\s+{_YEAR})?"
    r"|\d{1,4}[-/]\d{1,2}[-/]\d{1,4}|\d{1,2}:\d{2}(?::\d{2})?(?:\s*[ap]\.?m\.?)?)\b",
    re.I,
)
_CURRENCY = r"(?:[$€£¥₹]|\b(?:USD|EUR|GBP|CAD|AUD|JPY|INR)\b)"
_FIGURE = re.compile(
    rf"(?:(?<!\w)[+−-])?(?:{_CURRENCY}\s*[+−-]?)?"
    r"(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)"
    rf"(?:\s*(?:%|percent\b|(?:thousand|million|billion|trillion|k|m|bn)\b|{_CURRENCY}))?",
    re.I,
)


def _date(match: re.Match) -> str:
    value = match[0].title()
    month = re.search(_MONTH, value)
    if month:
        numbers = [str(int(x)) for x in re.findall(r"\d+", value)]
        return " ".join([_MONTHS[month[0].rstrip(".")], *numbers])
    iso = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", value)
    if iso and 1 <= int(iso[2]) <= 12:
        return f"{month_name[int(iso[2])]} {int(iso[3])} {iso[1]}"
    return value.replace(" ", "").replace(".", "").replace("/", "-")


def _figure(match: re.Match) -> str:
    value = re.sub(r"[\s,]", "", match[0]).replace("−", "-")
    value = re.sub(r"(?<!\d)\.(?=\d)", "0.", value)
    value = re.sub(r"\.\d+", lambda m: m[0].rstrip("0").rstrip("."), value)
    return re.sub(r"percent$", "%", value, flags=re.I)


def _details(text: str) -> dict[str, Counter]:
    text = normalize("NFC", text)
    quotes = Counter(" ".join(m[0][1:-1].split()) for m in _QUOTES.finditer(text))
    links = Counter()

    def link(match: re.Match) -> str:
        url = match[0].rstrip(".,;:!?")
        # Preserve balanced parentheses in paths such as Wikipedia article titles.
        for left, right in ("()", "[]"):
            excess = url.count(right) - url.count(left)
            if excess > 0:
                url = url[: max(len(url.rstrip(right)), len(url) - excess)]
        links[url] += 1
        return " "

    # A year in a reference or a URL path is not a second, independent figure.
    text = _LINK.sub(link, text)
    citations = Counter()

    def citation(match: re.Match) -> str:
        if _DATE.fullmatch(match[0][1:-1]):
            return match[0]
        citations[" ".join(match[0].split())] += 1
        return " "

    text = _CITATION.sub(citation, text)
    placeholders = Counter(m[0] for m in _PLACEHOLDER.finditer(text))
    text = _PLACEHOLDER.sub(" ", text)
    numbers = Counter(_date(m) for m in _DATE.finditer(text))
    numbers.update(_figure(m) for m in _FIGURE.finditer(_DATE.sub(" ", text)))
    # Count negative markers, allowing rewrites like "didn't" to "did not".
    negatives = Counter("negative word" for _ in _NEGATIVE.finditer(text))
    return {
        "Quotes": quotes,
        "Links": links,
        "Citations": citations,
        "Numbers and dates": numbers,
        "Placeholders": placeholders,
        "Negation": negatives,
    }


def _example(items: Counter, label: str) -> str:
    # Never echo a URL, credentials in its query string, markup or control characters.
    if label in {"Links", "Negation"}:
        return ""
    value = _LINK.sub("link", next(iter(items)))
    visible = re.sub(r"[^\w.,?!’' /£$€¥₹%+–—:-]", " ", value)
    visible = " ".join(visible.split())
    if len(visible) > 44:
        visible = visible[:43] + "…"
    return f", including “{visible}”" if visible else ""


def audit_revision(original: str, revised: str) -> list[dict[str, str]]:
    """Compare multisets so reordering is allowed but duplicate losses are visible."""
    before, after = _details(original), _details(revised)
    checks = []
    for label, old in before.items():
        new = after[label]
        notes = []
        if label == "Negation" and old != new:
            notes.append(
                f"Negative word count changed from {old.total()} to {new.total()}. "
                "Check whether the meaning changed."
            )
        elif old != new:
            for side, items in (("draft", old - new), ("rewrite", new - old)):
                if items:
                    notes.append(f"{items.total()} only in the {side}{_example(items, label)}.")
        if label == "Placeholders" and new:
            notes.append(f"{new.total()} unresolved. Supply the missing details.")
        checks.append(
            {
                "label": label,
                "status": "warning" if notes else "ok",
                "note": " ".join(notes) or f"{old.total()} found in both versions.",
            }
        )
    return checks

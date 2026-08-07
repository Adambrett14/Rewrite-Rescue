"""Deterministic diagnostics: text in, structured DiagnosticReport out.

No model calls. This layer reports only what regexes and counts can defend:
artifact residue, lexicon cluster density, high-precision syntax templates,
and sentence-rhythm uniformity. Nuanced judgment belongs to the M3 model
passes. Thresholds are module constants so tests can pin them.
"""

from src.domain.enums import Severity, SuggestedAction
from src.domain.models import DiagnosticReport, Finding
from src.patterns import artifacts, lexicon, syntax
from src.patterns.taxonomy import get_category
from src.utils.text_segments import SegmentedText, segment

CLUSTER_MIN_PARAGRAPH_HITS = 3
CLUSTER_HIGH_PARAGRAPH_HITS = 5
TRANSITION_MIN_TEXT_HITS = 3
RHYTHM_MIN_SENTENCES = 8
RHYTHM_CV_UNIFORM = 0.20
DENSITY_MEDIUM_PER_100 = 1.5
DENSITY_HIGH_PER_100 = 3.0
FINDINGS_MEDIUM = 4
FINDINGS_HIGH = 8

_CLUSTER_FAMILIES = ("abstraction_nouns", "inflation_modifiers", "process_verbs")

_FAMILY_CATEGORY: dict[str, str] = {
    "abstraction_nouns": "semantic_smoothing",
    "inflation_modifiers": "evaluative_inflation",
    "process_verbs": "lexicon_cluster_density",
}

_STANDALONE_FAMILIES: dict[str, str] = {
    "hedge_phrases": "hedge_boilerplate",
    "marketing_formulas": "evaluative_inflation",
}

_ARTIFACT_BY_ID = {sig.id: sig for sig in artifacts.SIGNATURES}


def _artifact_findings(text: str) -> list[Finding]:
    """Artifact hits become findings; unsafe cleanups route to the user."""
    out: list[Finding] = []
    for hit in artifacts.scan(text):
        sig = _ARTIFACT_BY_ID[hit.signature_id]
        action = SuggestedAction.DELETE if sig.safe_cleanup else SuggestedAction.ASK_FOR_SPECIFIC
        out.append(
            Finding(
                category_id="generation_artifacts",
                severity=sig.severity,
                span=hit.matched,
                explanation=sig.description,
                action=action,
                start=hit.start,
                end=hit.end,
            )
        )
    return out


def _syntax_findings(text: str) -> list[Finding]:
    """Structural template hits; action comes from the taxonomy default."""
    return [
        Finding(
            category_id=hit.category_id,
            severity=hit.severity,
            span=hit.matched,
            explanation=hit.explanation,
            action=get_category(hit.category_id).default_action,
            start=hit.start,
            end=hit.end,
        )
        for hit in syntax.scan(text)
    ]


def _lexicon_findings(seg: SegmentedText, hits: list[lexicon.LexiconHit]) -> list[Finding]:
    """Fixed formulas flag alone; single words only flag as paragraph clusters."""
    out: list[Finding] = []
    for hit in hits:
        category_name = _STANDALONE_FAMILIES.get(hit.family)
        if category_name is None:
            continue
        cat = get_category(category_name)
        out.append(
            Finding(
                category_id=cat.id,
                severity=Severity.MEDIUM,
                span=hit.matched,
                explanation=cat.description,
                action=cat.default_action,
                start=hit.start,
                end=hit.end,
            )
        )
    transitions = [h for h in hits if h.family == "stock_transitions"]
    if len(transitions) >= TRANSITION_MIN_TEXT_HITS:
        cat = get_category("transition_overuse")
        out.append(
            Finding(
                category_id=cat.id,
                severity=Severity.MEDIUM,
                span=", ".join(dict.fromkeys(h.matched.lower() for h in transitions)),
                explanation=cat.description,
                action=cat.default_action,
                start=transitions[0].start,
                end=transitions[-1].end,
            )
        )
    single = [h for h in hits if h.family in _CLUSTER_FAMILIES]
    for para in seg.paragraphs:
        in_para = [h for h in single if para.start <= h.start < para.end]
        if len(in_para) < CLUSTER_MIN_PARAGRAPH_HITS:
            continue
        severity = (
            Severity.HIGH if len(in_para) >= CLUSTER_HIGH_PARAGRAPH_HITS else Severity.MEDIUM
        )
        for family in _CLUSTER_FAMILIES:
            fam_hits = [h for h in in_para if h.family == family]
            if not fam_hits:
                continue
            cat = get_category(_FAMILY_CATEGORY[family])
            out.append(
                Finding(
                    category_id=cat.id,
                    severity=severity,
                    span=", ".join(dict.fromkeys(h.matched.lower() for h in fam_hits)),
                    explanation=(
                        f"{cat.description} Part of a cluster of {len(in_para)} "
                        "overused terms in one paragraph."
                    ),
                    action=cat.default_action,
                    start=fam_hits[0].start,
                    end=fam_hits[-1].end,
                )
            )
    return out


def _rhythm_findings(seg: SegmentedText) -> list[Finding]:
    """Flag tight sentence-length clustering once there is enough sample."""
    cv = seg.sentence_length_cv
    if seg.sentence_count < RHYTHM_MIN_SENTENCES or cv is None or cv >= RHYTHM_CV_UNIFORM:
        return []
    cat = get_category("uniform_sentence_rhythm")
    return [
        Finding(
            category_id=cat.id,
            severity=Severity.LOW,
            span=f"{seg.sentence_count} sentences, length variation {cv:.2f}",
            explanation=cat.description,
            action=cat.default_action,
        )
    ]


def _overall_density(per_100: float, finding_count: int) -> Severity:
    if finding_count == 0:
        # Coherence guard: raw hit rate alone never earns a MEDIUM/HIGH
        # badge over an empty findings list.
        return Severity.LOW
    if per_100 >= DENSITY_HIGH_PER_100 or finding_count >= FINDINGS_HIGH:
        return Severity.HIGH
    if per_100 >= DENSITY_MEDIUM_PER_100 or finding_count >= FINDINGS_MEDIUM:
        return Severity.MEDIUM
    return Severity.LOW


def diagnose(text: str) -> DiagnosticReport:
    """Run all deterministic scanners and assemble the report."""
    seg = segment(text)
    lex_hits = lexicon.scan(text)
    findings = [
        *_artifact_findings(text),
        *_syntax_findings(text),
        *_lexicon_findings(seg, lex_hits),
        *_rhythm_findings(seg),
    ]
    findings.sort(key=lambda f: (f.start is None, f.start or 0))
    per_100 = 0.0
    if seg.word_count:
        per_100 = round(len(lex_hits) * 100 / seg.word_count, 2)
    return DiagnosticReport(
        findings=findings,
        word_count=seg.word_count,
        sentence_count=seg.sentence_count,
        lexicon_hits_per_100_words=per_100,
        sentence_length_cv=seg.sentence_length_cv,
        overall_density=_overall_density(per_100, len(findings)),
    )

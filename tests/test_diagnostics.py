"""Deterministic diagnostics: CHP M2 checkpoint probes and metric sanity."""

from src.domain.enums import Severity, SuggestedAction
from src.patterns.taxonomy import CATEGORY_IDS
from src.services.diagnostics import diagnose


def _ids(report):
    return {f.category_id for f in report.findings}


def test_lexicon_cluster_probe():
    text = (
        "The pivotal initiative reshaped the evolving landscape of modern learning, "
        "and its early success underscores the value of the approach."
    )
    ids = _ids(diagnose(text))
    assert "evaluative_inflation" in ids
    assert "semantic_smoothing" in ids
    assert "lexicon_cluster_density" in ids


def test_artifact_probe_citation_residue():
    text = "The results were strong. contentReference and turn0search7 remained in the export."
    report = diagnose(text)
    arts = [f for f in report.findings if f.category_id == "generation_artifacts"]
    assert arts
    assert all(f.action == SuggestedAction.DELETE for f in arts)
    assert any("turn0search7" in f.span for f in arts)


def test_placeholder_token_asks_user():
    report = diagnose("Sincerely, [Your Name]")
    finds = [f for f in report.findings if f.category_id == "generation_artifacts"]
    assert finds
    assert finds[0].action == SuggestedAction.ASK_FOR_SPECIFIC


def test_participial_tail_probe():
    text = (
        "The initiative expanded access to tutoring, highlighting the importance of "
        "collaboration and fostering community."
    )
    assert "participial_interpretation_tail" in _ids(diagnose(text))


def test_copula_showcase_probe():
    text = "The tool serves as a comprehensive solution for scheduling."
    assert "copula_showcase" in _ids(diagnose(text))


def test_formulaic_contrast_probe():
    text = "It is not just a tool, but a catalyst for change."
    assert "formulaic_contrast" in _ids(diagnose(text))


def test_plain_prose_yields_no_findings():
    text = "We tested the pump on Tuesday. It failed at 40 psi. Sarah replaced the seal."
    report = diagnose(text)
    assert report.findings == []
    assert report.overall_density == Severity.LOW
    assert report.lexicon_hits_per_100_words == 0.0


def test_uniform_rhythm_flagged():
    text = " ".join(["The team shipped the fix today."] * 8)
    report = diagnose(text)
    assert "uniform_sentence_rhythm" in _ids(report)
    assert report.sentence_count == 8


def test_report_metrics_populate():
    text = "The pivotal plan grew. The robust team delivered. The seamless launch landed."
    report = diagnose(text)
    assert report.word_count == 12
    assert report.sentence_count == 3
    assert report.lexicon_hits_per_100_words == 25.0


def test_kitchen_sink_categories_are_known_and_dense():
    text = (
        "Certainly! Here is the summary.\n"
        "\n"
        "In conclusion, the pivotal, transformative platform serves as a robust hub, "
        "underscoring its seamless value. Experts agree it will elevate the landscape. "
        "It is not just a tool, but a paradigm. It is important to note that studies "
        "show gains. Moreover, furthermore, additionally, we delve deeper.\n"
        "\n"
        "See turn0search7 and [Your Name] for details."
    )
    report = diagnose(text)
    assert report.findings
    assert {f.category_id for f in report.findings} <= CATEGORY_IDS
    assert report.overall_density == Severity.HIGH

"""Presenter: domain report -> the dict shape the output tabs render."""

from src.services.diagnostics import diagnose
from src.ui.report_view import diagnose_only_result

PROBE = (
    "The pivotal initiative reshaped the evolving landscape of modern learning, "
    "and its early success underscores the value of the approach."
)


def test_diagnose_only_shape():
    result = diagnose_only_result(PROBE, diagnose(PROBE))
    assert result["revised"] is None
    assert result["changes"] == []
    assert result["original"] == PROBE
    assert result["diagnostics"]
    row = result["diagnostics"][0]
    assert set(row) == {"category", "severity", "span", "explanation", "action"}
    assert row["severity"] in {"low", "medium", "high"}
    assert result["metrics"]


def test_category_labels_are_human():
    result = diagnose_only_result(PROBE, diagnose(PROBE))
    cats = {row["category"] for row in result["diagnostics"]}
    assert "Evaluative inflation" in cats
    assert all("_" not in cat for cat in cats)


def test_audit_discloses_no_model_call():
    result = diagnose_only_result(PROBE, diagnose(PROBE))
    assert any("No model call" in line for line in result["audit"])


def test_clean_text_yields_empty_diagnostics():
    text = "We tested the pump on Tuesday. It failed at 40 psi."
    result = diagnose_only_result(text, diagnose(text))
    assert result["diagnostics"] == []
    assert "overall density low" in result["metrics"]

"""Reference checks compare text, never a provider's own assessment of its work."""

import pytest

from src.services.checks import audit_revision


def warnings(original: str, revised: str) -> dict[str, str]:
    rows = audit_revision(original, revised)
    assert len(rows) == 6
    for row in rows:
        assert set(row) == {"label", "status", "note"}
        assert row["status"] in {"ok", "warning"}
        assert 0 < len(row["note"]) <= 220
    return {r["label"]: r["note"] for r in rows if r["status"] == "warning"}


def test_unmodified_and_empty_drafts():
    assert not warnings("", "")
    source = '“Wait,” he said. "We have 23 days." [2] https://example.org'
    assert not warnings(source, source)
    counts = {item["label"]: item["note"] for item in audit_revision(source, source)}
    assert counts["Quotes"].startswith("2 ")
    assert counts["Citations"].startswith("1 ")
    assert counts["Numbers and dates"].startswith("1 ")


def test_quote_content_and_duplicate_counts_matter():
    assert not warnings("“Please wait.”", '"Please wait."')
    assert not warnings("John’s two boys’ coats aren't here.", "The coats are not here.")
    assert not warnings("It's Daniel's book.", "It belongs to Daniel.")
    assert not warnings("""'I'm busy.'""", "‘I'm busy.’")
    assert warnings("“Go” and “Go”", "“Go”").keys() == {"Quotes"}
    note = warnings("‘I didn’t go.’", "'I didn’t stay.'")["Quotes"]
    assert "didn’t go" in note and "didn’t stay" in note


def test_urls_preserve_balanced_parentheses_and_hide_queries():
    url = "https://example.org/wiki/Plant_(fruit)"
    assert not warnings(f"See [article]({url}).", f"See {url}!")
    result = warnings(url + "?token=private987", url + "?token=hidden654")
    assert result.keys() == {"Links"}
    assert "private" not in result["Links"] and "hidden" not in result["Links"]


def test_citation_changes_do_not_create_duplicate_figure_alerts():
    draft = "(Baker et al., 2024, p. 17) [3–5] and 10.1000/xyz123."
    new = "(Baker et al., 2023, p. 17) [3–6] and 10.1000/other."
    result = warnings(draft, new)
    assert result.keys() == {"Citations"}
    assert "3 only in the draft" in result["Citations"]


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("$ 1,200.00", "$1200"),
        ("12.5 percent", "12.5%"),
        ("0.5%", ".5 %"),
        ("(March 2026)", "Mar. 2026"),
        ("July 3rd, 2026", "3 July 2026"),
        ("5th Jan. 2026", "2026-01-05"),
        ("12 in the morning and 10 at night.", "10 at night and 12 in the morning."),
    ],
)
def test_common_formats_and_reordering(before, after):
    assert not warnings(before, after)


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("$700", "£700"),
        ("35%", "35"),
        ("-3", "3"),
        ("3 million", "3 billion"),
        ("6.75", "6.57"),
        ("2025-10-03", "2025-03-10"),
        ("Aug. 15", "June 15"),
        ("6:30 PM", "6:30 AM"),
        ("12 and 12", "12"),
        ("Then we reached home.", "Then we reached home at 5."),
    ],
)
def test_additions_losses_and_changes_to_quantities(before, after):
    result = warnings(before, after)
    assert result.keys() == {"Numbers and dates"}


def test_placeholders_need_attention_even_if_unchanged():
    template = "[Your Name] on 2026-XX-XX, INSERT_URL"
    assert "3 unresolved" in warnings(template, template)["Placeholders"]
    assert warnings("[Name]", "Jordan").keys() == {"Placeholders"}
    assert warnings("By Thursday.", "By {{date}}.").keys() == {"Placeholders"}


def test_negation_checks_skip_nonnegative_phrases_and_allow_contractions():
    assert not warnings("We can’t attend.", "We cannot attend.")
    assert not warnings("It's not only the No. 1 site.", "It's the No. 1 site.")
    assert warnings("She did not agree.", "She agreed.").keys() == {"Negation"}
    assert warnings("He went.", "He never went.").keys() == {"Negation"}


def test_untrusted_quotes_have_short_plain_excerpts():
    draft = "“<script>hello</script>\u202e\n" + ("x" * 4_000) + "”"
    new = "“https://example.org/?secret=private”"
    note = warnings(draft, new)["Quotes"]
    assert not any(x in note for x in ("<", ">", "\u202e", "\n", "secret", "private"))
    assert "…" in note

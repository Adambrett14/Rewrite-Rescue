"""Artifact signatures: compile, hit known residue, ignore clean prose."""

from src.patterns.artifacts import SIGNATURES, scan


def test_signature_ids_unique():
    ids = [s.id for s in SIGNATURES]
    assert len(ids) == len(set(ids))


def test_citation_residue_hits():
    hits = scan("Result confirmed. oaicite:3 and turn0search7 remained in the paste.")
    assert {h.signature_id for h in hits} == {"citation_residue"}
    assert len(hits) == 2


def test_placeholder_is_not_safe_cleanup():
    by_id = {s.id: s for s in SIGNATURES}
    hits = scan("Dear [Your Name], the deadline is 2025-XX-XX.")
    assert {h.signature_id for h in hits} == {"placeholder_token"}
    assert len(hits) == 2
    assert not by_id["placeholder_token"].safe_cleanup


def test_tracking_and_markdown():
    text = "## Summary\nSee https://example.com/?utm_source=chatgpt.com for **details**."
    found = {h.signature_id for h in scan(text)}
    assert {"markdown_bleed", "tracking_residue"} <= found


def test_clean_prose_is_clean():
    assert scan("The tutoring program added forty seats in March.") == []

"""Prompt-builder smoke tests."""

from src.prompts.audit_prompt import build_audit_prompt
from src.prompts.diagnostic_prompt import build_diagnostic_prompt
from src.prompts.revision_prompt import build_revision_prompt
from src.prompts.system_rules import build_system_prompt, load_manifest


def test_manifest_loads() -> None:
    manifest = load_manifest()
    assert "VERITAS PROSE" in manifest
    assert "PreserveMeaning" in manifest
    assert "generate_fake_specifics" in manifest


def test_system_prompt_includes_core_rules() -> None:
    prompt = build_system_prompt()
    assert "Preserve the original meaning." in prompt
    assert "Do not invent facts" in prompt
    assert "VERITAS PROSE" in prompt


def test_diagnostic_prompt_shape() -> None:
    messages = build_diagnostic_prompt("The pivotal initiative shaped the landscape.", {})
    assert [message["role"] for message in messages] == ["system", "user"]
    assert "diagnose_prose_patterns" in messages[1]["content"]


def test_revision_prompt_shape() -> None:
    messages = build_revision_prompt("Text.", {"register": "Plain"}, [])
    assert [message["role"] for message in messages] == ["system", "user"]
    assert "revise_prose_from_diagnostics" in messages[1]["content"]
    assert "Return valid JSON only." in messages[1]["content"]


def test_audit_prompt_shape() -> None:
    messages = build_audit_prompt("Old.", "New.", {"audit_mode": "Standard"})
    assert [message["role"] for message in messages] == ["system", "user"]
    assert "audit_revision" in messages[1]["content"]

"""Exercise the live adapter with recorded requests and synthetic replies only."""

import json

import pytest

from src.prompts.system_rules import load_manifest
from src.providers.base import ProviderAdapter, RevisionRequest
from src.providers.errors import (
    AuthenticationError,
    ProviderError,
    ProviderUnavailableError,
    RateLimitError,
    ResponseFormatError,
)
from src.providers.hosted import HostedAdapter
from src.services.revision import run_revision

DRAFT = "Certainly! The team made a significant impact. [Your Name]"
EXAMPLE = "Think about it. That matters."
KEY = "sk-fake_only_for_unit_testing"
REPLY = {
    "revised": "The team made an impact.",
    "changes": ["Removed the chat opener."],
    "prompts": ["What changed for the team?"],
    "audit": ["The size of the impact remains unclear."],
}
METADATA = {"success": True, "provider": "ollama", "model": "gemma4:31b"}


class Transport:
    def __init__(self, status=200, response=None):
        self.calls = []
        self.status = status
        self.response = response or {"metadata": METADATA, "text": json.dumps(REPLY)}

    def __call__(self, url, body, headers, timeout):
        self.calls.append((url, json.loads(body), headers, timeout))
        return self.status, json.dumps(self.response).encode()


def test_default_keeps_original_manifest_and_scan_with_style_lessons_as_user_data():
    transport = Transport()
    adapter = HostedAdapter(transport=transport)
    assert isinstance(adapter, ProviderAdapter)
    config = {
        "register": "Match the draft",
        "revision_strength": "Surgical",
        "style_sample": EXAMPLE,
        "audit_mode": "Strict",
        "api_key": KEY,
        "endpoint": "https://example.invalid",
    }
    scan, result = run_revision(DRAFT, config, adapter)
    assert len(transport.calls) == 1
    url, payload, headers, timeout = transport.calls[0]
    assert url == "https://metaforge-two.vercel.app/api/llm"
    assert headers == {"Content-Type": "application/json"}
    assert timeout == 90
    assert KEY not in str(payload) and "example.invalid" not in str(payload)
    assert load_manifest() in payload["system"]
    assert EXAMPLE not in payload["system"] and "STYLE PROFILE" in payload["system"]
    plan = json.loads(payload["messages"][0]["content"])
    assert plan["text"] == DRAFT
    assert plan["config"]["style_sample"] == EXAMPLE
    assert plan["config"]["audit_mode"] == "Strict"
    assert plan["config"]["revision_strength"] == "Surgical"
    assert "only the passages identified" in plan["editing_assignment"]
    assert plan["config"]["register"] == "Match the draft"
    assert scan.findings and len(plan["diagnostics"]) == len(scan.findings)
    for row, finding in zip(plan["diagnostics"], scan.findings, strict=True):
        assert row["severity"] == finding.severity.name
        assert row["operation"] == finding.action.name
        assert row["explanation"] == finding.explanation
    assert result.revised == REPLY["revised"]
    assert result.changes == REPLY["changes"]
    assert result.prompts == REPLY["prompts"]
    assert result.audit == REPLY["audit"]


@pytest.mark.parametrize("strength,fragment", [
    ("light", "Copyedit in place"),
    ("standard", "Line-edit the entire draft"),
    ("heavy", "Write the piece afresh"),
    ("surgical", "Leave all other wording intact"),
])
def test_strength_guides_edit_even_when_scanner_is_silent(strength, fragment):
    transport = Transport()
    config = {"revision_strength": strength, "structure_mode": "preserve_structure"}
    report, _ = run_revision("They met at noon.", config, HostedAdapter(transport=transport))
    assert not report.findings
    plan = json.loads(transport.calls[0][1]["messages"][0]["content"])
    assert fragment in plan["editing_assignment"]
    assert "each existing paragraph" in plan["editing_assignment"]


def test_personal_openai_key_goes_only_to_openai_in_the_header():
    transport = Transport(
        response={
            "choices": [
                {
                    "message": {"content": "```json\n" + json.dumps(REPLY) + "\n```"},
                    "finish_reason": "stop",
                }
            ]
        }
    )
    _, result = run_revision(DRAFT, {}, HostedAdapter("openai", KEY, transport))
    assert len(transport.calls) == 1
    url, payload, headers, _ = transport.calls[0]
    assert url == "https://api.openai.com/v1/chat/completions"
    assert headers["Authorization"] == "Bearer " + KEY
    assert KEY not in str(payload) + str(result)
    assert payload["model"] == "gpt-5.4-mini"
    assert payload["store"] is False and payload["stream"] is False
    assert load_manifest() in payload["messages"][0]["content"]
    assert result.prompts == REPLY["prompts"]


@pytest.mark.parametrize("source", ["[Your Name] " * 833, "🌱" * 10000], ids=["dense", "unicode"])
def test_large_inputs_fit_gateway_and_retain_every_source_character(source):
    transport = Transport()
    scan, _ = run_revision(source, {"style_sample": "x" * 2000}, HostedAdapter(transport=transport))
    payload = transport.calls[0][1]
    parts = [message["content"] for message in payload["messages"]]
    sizes = [len(part.encode("utf-16-le")) // 2 for part in parts]
    assert max(sizes) <= 16000 and sum(sizes) <= 24000
    plan = json.loads(parts[0])
    if scan.findings:
        assert sum(r["count"] for r in plan["diagnostics"]) == len(scan.findings)
    assert plan.get("text", "".join(json.loads(p)["draft_part"] for p in parts[1:])) == source


@pytest.mark.parametrize(
    "provider,key",
    [
        ("ollama", KEY),
        ("other", ""),
        ("openai", ""),
        ("openai", KEY + "\n"),
    ],
)
def test_unauthorized_selection_fails_before_network(provider, key):
    transport = Transport()
    with pytest.raises(ProviderError):
        HostedAdapter(provider, key, transport)
    assert not transport.calls


@pytest.mark.parametrize(
    "status,exception",
    [
        (302, ProviderUnavailableError),
        (401, AuthenticationError),
        (429, RateLimitError),
        (502, ProviderUnavailableError),
    ],
)
def test_provider_failures_never_echo_private_data_or_retry(status, exception):
    transport = Transport(status=status, response={"error": KEY + DRAFT})
    with pytest.raises(exception) as raised:
        run_revision(DRAFT, {}, HostedAdapter("openai", KEY, transport))
    assert KEY not in str(raised.value) and DRAFT not in str(raised.value)
    assert len(transport.calls) == 1


@pytest.mark.parametrize(
    "metadata",
    [
        {},
        dict(METADATA, success=False),
        dict(METADATA, provider="openai"),
        dict(METADATA, model="other"),
    ],
)
def test_ollama_rejects_unexpected_identity(metadata):
    transport = Transport(response={"metadata": metadata, "text": json.dumps(REPLY)})
    with pytest.raises(ResponseFormatError):
        run_revision(DRAFT, {}, HostedAdapter(transport=transport))


@pytest.mark.parametrize(
    "reply",
    [
        dict(REPLY, prompts="oops"),
        dict(REPLY, audit=[None]),
        dict(REPLY, revised=""),
        dict(REPLY, changes=[1]),
        dict(REPLY, revised="bad\0input"),
        dict(REPLY, audit=[KEY]),
    ],
)
def test_contract_errors_never_return_broken_or_private_results(reply):
    transport = Transport(
        response={
            "choices": [
                {
                    "message": {"content": json.dumps(reply)},
                    "finish_reason": "stop",
                }
            ]
        }
    )
    with pytest.raises(ResponseFormatError):
        run_revision(DRAFT, {}, HostedAdapter("openai", KEY, transport))


def test_timeouts_are_safe_and_do_not_switch_providers():
    def timeout(*args):
        raise TimeoutError(KEY + DRAFT)

    with pytest.raises(ProviderUnavailableError) as raised:
        HostedAdapter(transport=timeout).revise(RevisionRequest(DRAFT, {}, []))
    assert KEY not in str(raised.value) and DRAFT not in str(raised.value)

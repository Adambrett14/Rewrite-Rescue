"""BYOAdapter: request shape, strict contract, typed failures — all offline."""

import json

import pytest

from src.providers.base import ProviderAdapter, RevisionRequest
from src.providers.byo import BYOAdapter, parse_contract
from src.providers.errors import (
    AuthenticationError,
    ProviderError,
    ProviderUnavailableError,
    RateLimitError,
    ResponseFormatError,
)

INPUT = "Certainly! The pump failed at 40 psi."

CONTRACT_OK = json.dumps(
    {
        "revised": "The pump failed at 40 psi.",
        "changes": ["Removed the chat opener."],
    }
)

QUOTED_INPUT = "He said, “keep this exact” to the team."

QUOTE_DROPPED = json.dumps(
    {"revised": "He spoke to the team.", "changes": ["Shortened."]}
)

QUOTE_KEPT = json.dumps(
    {"revised": "He said, “keep this exact” quietly.", "changes": ["Trimmed."]}
)

STYLE_SAMPLE = "Look, here's the deal. Short sentences. No fluff. Ship it."


def _envelope(content: str) -> bytes:
    return json.dumps({"choices": [{"message": {"content": content}}]}).encode()


class FakeTransport:
    def __init__(self, status=200, content=CONTRACT_OK, raises=None):
        self.status = status
        self.content = content
        self.raises = raises
        self.calls = []

    def __call__(self, url, body, headers, timeout):
        self.calls.append({"url": url, "body": body, "headers": headers})
        if self.raises is not None:
            raise self.raises
        return self.status, _envelope(self.content)


def _adapter(transport, **kwargs) -> BYOAdapter:
    return BYOAdapter(
        "http://localhost:11434/v1", "test-model", transport=transport, **kwargs
    )


def _request(text=INPUT, preserve=True, style_sample="") -> RevisionRequest:
    config = {"output_mode": "Diagnose + revise", "preserve_quotes": preserve}
    if style_sample:
        config["style_sample"] = style_sample
    return RevisionRequest(text=text, config=config, findings=[])


def _system_message(transport) -> str:
    payload = json.loads(transport.calls[0]["body"].decode("utf-8"))
    return payload["messages"][0]["content"]


def test_byo_satisfies_the_provider_port():
    assert isinstance(_adapter(FakeTransport()), ProviderAdapter)


def test_round_trip_revised_changes_and_label():
    result = _adapter(FakeTransport()).revise(_request())
    assert result.revised == "The pump failed at 40 psi."
    assert result.changes == ["Removed the chat opener."]
    assert result.provider_label.startswith("BYO endpoint")


def test_prompts_channel_stays_empty_for_user_questions():
    # `prompts` renders in the UI as "Questions for missing specifics".
    # Wire prompts leaking into it was the M4 report-panel bug.
    result = _adapter(FakeTransport()).revise(_request())
    assert result.prompts == []


def test_request_shape_and_bearer_header():
    transport = FakeTransport()
    _adapter(transport, api_key="sk-fake-for-tests").revise(_request())
    call = transport.calls[0]
    assert call["url"] == "http://localhost:11434/v1/chat/completions"
    assert call["headers"]["Authorization"] == "Bearer sk-fake-for-tests"
    payload = json.loads(call["body"].decode("utf-8"))
    assert payload["model"] == "test-model"
    assert [msg["role"] for msg in payload["messages"]] == ["system", "user"]


def test_style_sample_reaches_system_prompt_and_audit():
    transport = FakeTransport()
    result = _adapter(transport).revise(_request(style_sample=STYLE_SAMPLE))
    system = _system_message(transport)
    assert "STYLE PROFILE" in system
    assert STYLE_SAMPLE in system
    assert any("custom sample active" in line for line in result.audit)


def test_no_style_sample_means_house_style_audit():
    transport = FakeTransport()
    result = _adapter(transport).revise(_request())
    assert "STYLE PROFILE" not in _system_message(transport)
    assert any("Style profile: none" in line for line in result.audit)


def test_no_auth_header_without_key():
    transport = FakeTransport()
    _adapter(transport).revise(_request())
    assert "Authorization" not in transport.calls[0]["headers"]


def test_credential_never_in_body_prompts_or_visible_output():
    transport = FakeTransport()
    result = _adapter(transport, api_key="sk-fake-for-tests").revise(_request())
    visible = " ".join(result.audit + result.changes + result.prompts)
    assert "sk-fake-for-tests" not in visible + result.revised
    assert b"sk-fake-for-tests" not in transport.calls[0]["body"]


def test_fenced_json_reply_is_tolerated():
    fenced = "```json\n" + CONTRACT_OK + "\n```"
    result = _adapter(FakeTransport(content=fenced)).revise(_request())
    assert result.revised == "The pump failed at 40 psi."


def test_non_json_reply_fails_honestly():
    transport = FakeTransport(content="Sure! Here is the revision you wanted.")
    with pytest.raises(ResponseFormatError):
        _adapter(transport).revise(_request())


def test_missing_changes_key_fails():
    transport = FakeTransport(content=json.dumps({"revised": "Fine text."}))
    with pytest.raises(ResponseFormatError):
        _adapter(transport).revise(_request())


def test_http_401_maps_to_authentication_error():
    with pytest.raises(AuthenticationError):
        _adapter(FakeTransport(status=401)).revise(_request())


def test_http_429_maps_to_rate_limit_error():
    with pytest.raises(RateLimitError):
        _adapter(FakeTransport(status=429)).revise(_request())


def test_http_404_maps_to_unavailable_with_v1_hint():
    with pytest.raises(ProviderUnavailableError, match="/v1"):
        _adapter(FakeTransport(status=404)).revise(_request())


def test_transport_failure_propagates_typed():
    transport = FakeTransport(
        raises=ProviderUnavailableError("the endpoint timed out")
    )
    with pytest.raises(ProviderUnavailableError):
        _adapter(transport).revise(_request())


def test_quote_guard_blocks_altered_quotes_when_on():
    transport = FakeTransport(content=QUOTE_DROPPED)
    with pytest.raises(ResponseFormatError):
        _adapter(transport).revise(_request(text=QUOTED_INPUT))


def test_quote_guard_off_allows_the_same_reply():
    transport = FakeTransport(content=QUOTE_DROPPED)
    result = _adapter(transport).revise(_request(text=QUOTED_INPUT, preserve=False))
    assert result.revised == "He spoke to the team."


def test_quote_guard_audits_verified_spans():
    result = _adapter(FakeTransport(content=QUOTE_KEPT)).revise(
        _request(text=QUOTED_INPUT)
    )
    assert any("verified intact" in line for line in result.audit)


def test_constructor_rejects_bad_url_and_missing_model():
    with pytest.raises(ProviderError):
        BYOAdapter("localhost:11434/v1", "m")
    with pytest.raises(ProviderError):
        BYOAdapter("http://localhost:11434/v1", "  ")


def test_parse_contract_rejects_non_string_change_items():
    with pytest.raises(ResponseFormatError):
        parse_contract(json.dumps({"revised": "ok", "changes": [1, 2]}))

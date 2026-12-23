"""Exercise the public WSGI flow with real scanners, prompts, parsing and checks."""

import io
import json

import pytest

from api.rescue import app
from src.domain.models import DiagnosticReport
from src.patterns.taxonomy import get_category
from src.providers import hosted
from src.services.diagnostics import diagnose

DRAFT = "Certainly! [Your Name] said, “Keep this.” The pump failed at 40 psi."
STYLE = "I checked the gauge. Then I waited."
TOKEN = "sk-fake_unit_test_only"
PERSONAL = {"HTTP_X_RESCUE_PROVIDER": "openai", "HTTP_AUTHORIZATION": f"Bearer {TOKEN}"}


@pytest.fixture
def mock_editor(monkeypatch):
    reply = {
        "revised": "“Keep this.” The pump failed at 40 psi.",
        "changes": ["Removed a chat opener."],
        "prompts": ["Who said this?"],
        "audit": ["The speaker is unknown."],
    }
    calls = []

    def post(url, body, headers, timeout):
        calls.append((url, json.loads(body), headers))
        content = json.dumps(reply)
        if url == "https://api.openai.com/v1/chat/completions":
            choice = {"message": {"content": content}, "finish_reason": "stop"}
            return 200, json.dumps({"choices": [choice]}).encode()
        meta = {"success": True, "provider": "ollama", "model": "gemma4:31b"}
        return 200, json.dumps({"metadata": meta, "text": content}).encode()

    monkeypatch.setattr(hosted, "_post", post)
    return calls, reply


def request(data, expected=200, **overrides):
    raw = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
    env = {
        "REQUEST_METHOD": "POST",
        "HTTP_HOST": "rescue.example",
        "HTTP_ORIGIN": "https://rescue.example",
        "HTTP_SEC_FETCH_SITE": "same-origin",
        "CONTENT_TYPE": "application/json; charset=utf-8",
        "CONTENT_LENGTH": str(len(raw)),
        "wsgi.input": io.BytesIO(raw),
        **overrides,
    }
    responses = []
    output = b"".join(app(env, lambda status, headers: responses.append((status, dict(headers)))))
    [(status, headers)] = responses
    assert int(status.split()[0]) == expected
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert int(headers["Content-Length"]) == len(output)
    assert "no-store" in headers["Cache-Control"]
    assert headers["X-Content-Type-Options"] == "nosniff"
    if expected == 405:
        assert headers["Allow"] == "POST"
    result = json.loads(output)
    assert TOKEN not in str(result)
    if expected != 200:
        assert set(result) == {"error"}
        assert DRAFT not in result["error"] and STYLE not in result["error"]
    return result


def assert_same_scan(data, text):
    assert DiagnosticReport.model_validate(data) == diagnose(text)
    for finding in data["findings"]:
        category = get_category(finding["category_id"])
        assert (finding["name"], finding["layer"]) == (category.name, category.layer.value)


def test_scan_returns_original_diagnostics_without_a_model_call(mock_editor):
    calls, _ = mock_editor
    result = request({"mode": "scan", "text": DRAFT})
    assert set(result) == {"before"}
    assert result["before"]["findings"]
    assert_same_scan(result["before"], DRAFT)
    assert calls == []


def test_rewrite_applies_settings_preserves_workflow_and_separates_model_notes(mock_editor):
    calls, reply = mock_editor
    options = {"revision_strength": "surgical", "style_sample": STYLE, "text_type": "report_memo"}
    result = request({"text": DRAFT, **options})
    [(url, body, headers)] = calls
    assert url == "https://metaforge-two.vercel.app/api/llm"
    assert "Authorization" not in headers
    plan = json.loads(body["messages"][0]["content"])
    config = plan["config"]
    assert options.items() <= config.items()
    assert config["register"] == "Match the draft"
    assert config["style_profile"] == "custom_sample"
    assert config["preserve_quotes"] and config["preserve_citations"]
    assert config["do_not_invent_specifics"]
    assert len(plan["diagnostics"]) == len(result["before"]["findings"]) > 0
    assert_same_scan(result["before"], DRAFT)
    assert_same_scan(result["after"], reply["revised"])
    assert result["model"] == "Gemma 4 31B"
    assert result["revised"] == reply["revised"]
    assert result["changes"] == reply["changes"]
    assert result["questions"] == reply["prompts"]
    assert result["notes"] == reply["audit"]
    assert any(c["label"] == "Quotes" and c["status"] == "ok" for c in result["checks"])
    assert STYLE not in str(result)


def test_changed_quote_prevents_delivery_even_if_the_model_says_it_passed(mock_editor):
    calls, reply = mock_editor
    reply.update(revised="“Different words.” The pump failed at 40 psi.", audit=["All good."])
    result = request({"text": DRAFT}, 422)
    assert "quotation" in result["error"].lower()
    assert len(calls) == 1


def test_personal_key_is_isolated_and_changed_numbers_are_flagged(mock_editor):
    calls, reply = mock_editor
    reply["revised"] = reply["revised"].replace("40", "80")
    result = request({"text": DRAFT}, **PERSONAL)
    [(url, body, headers)] = calls
    assert url == "https://api.openai.com/v1/chat/completions"
    assert headers["Authorization"] == PERSONAL["HTTP_AUTHORIZATION"]
    assert TOKEN not in str(body)
    assert result["model"] == "GPT-5.4 mini"
    assert any(
        c["label"] == "Numbers and dates" and c["status"] == "warning" for c in result["checks"]
    )


@pytest.mark.parametrize(
    "status,fields,env",
    [
        (405, {}, {"REQUEST_METHOD": "GET"}),
        (415, {}, {"CONTENT_TYPE": "text/plain"}),
        (403, {}, {"HTTP_ORIGIN": "https://other.example"}),
        (403, {}, {"HTTP_SEC_FETCH_SITE": "cross-site"}),
        (413, {}, {"CONTENT_LENGTH": "131073"}),
        (400, {}, {"HTTP_AUTHORIZATION": PERSONAL["HTTP_AUTHORIZATION"]}),
        (401, {}, {"HTTP_X_RESCUE_PROVIDER": "openai"}),
        (400, {"mode": "scan"}, PERSONAL),
        (400, {"mode": "scan", "style_sample": STYLE}, {}),
        (400, {"text": " "}, {}),
        (413, {"text": "a" * 10001}, {}),
        (400, {"style_sample": TOKEN}, {}),
        (400, {"text": "password=some-secret"}, {}),
        (400, {"preserve_quotes": False}, {}),
        (400, {"endpoint": "https://other.example"}, {}),
    ],
)
def test_invalid_inputs_do_not_consume_credits(mock_editor, status, fields, env):
    calls, _ = mock_editor
    request({"text": DRAFT, **fields}, status, **env)
    assert not calls


@pytest.mark.parametrize("upstream,expected", [(401, 401), (429, 429), (503, 503), (200, 502)])
def test_upstream_errors_never_echo_private_data_or_retry(monkeypatch, upstream, expected):
    calls = []

    def fail(*args):
        calls.append(args[0])
        return upstream, (TOKEN + DRAFT + STYLE).encode()

    monkeypatch.setattr(hosted, "_post", fail)
    request({"text": DRAFT, "style_sample": STYLE}, expected, **PERSONAL)
    assert calls == ["https://api.openai.com/v1/chat/completions"]

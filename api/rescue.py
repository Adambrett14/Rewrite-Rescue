"""One stateless endpoint for the original Python scanners and live editing."""

import json
import re
from http import HTTPStatus
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from src.domain.enums import (
    ArtifactCleanup,
    AuditMode,
    Register,
    RevisionStrength,
    SpecificityMode,
    StructureMode,
    TextType,
)
from src.patterns.taxonomy import get_category
from src.providers.byo import _verify_quotes
from src.providers.errors import (
    AuthenticationError,
    ProviderError,
    ProviderUnavailableError,
    RateLimitError,
    ResponseFormatError,
)
from src.providers.hosted import HostedAdapter
from src.services.checks import audit_revision
from src.services.diagnostics import diagnose
from src.services.revision import run_revision

LIMIT = 128 * 1024
KEY = re.compile(r"Bearer (sk-[\w-]{12,500})", re.ASCII)
SECRET = re.compile(
    r"\b(?:sk-|gh[pousr]_|github_pat_)[\w-]{16,}|\bBearer[ \t]+[\w.~+/=-]{16,}"
    r"|\b(?:api[_ -]?key|access[_ -]?token|password|secret)[ \t]*[:=][ \t]*\S+",
    re.I,
)


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=30_000)
    mode: Literal["scan", "rewrite"] = "rewrite"
    revision_strength: RevisionStrength = RevisionStrength.STANDARD
    style_sample: str = Field(default="", max_length=2_000)
    prose_register: Register | Literal["auto"] = Field(default="auto", alias="register")
    text_type: TextType | Literal["auto"] = "auto"
    structure_mode: StructureMode = StructureMode.LIGHT_RESTRUCTURE
    specificity_mode: SpecificityMode = SpecificityMode.PROMPT_USER
    artifact_cleanup: ArtifactCleanup = ArtifactCleanup.SAFE
    audit_mode: AuditMode = AuditMode.STRICT

    def settings(self):
        config = self.model_dump(mode="json", by_alias=True, exclude={"text", "mode"})
        for key in ("register", "text_type"):
            if config[key] == "auto":
                config[key] = "Match the draft"
        return {
            **config,
            "output_mode": "Diagnose + revise",
            "style_profile": "custom_sample" if self.style_sample else "built_in",
            "preserve_quotes": True,
            "preserve_citations": True,
            "do_not_invent_specifics": True,
        }


def report_data(report):
    data = report.model_dump(mode="json")
    for finding in data["findings"]:
        category = get_category(finding["category_id"])
        finding.update(name=category.name, layer=category.layer.value)
    return data


def problem(code, detail):
    return code, {"error": detail}


def rescue(data, provider="ollama", authorization=""):
    try:
        draft = Draft.model_validate(data)
    except ValidationError:
        return problem(400, "Check the draft, its length and your editing options.")
    if any(
        re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]", value)
        for value in (draft.text, draft.style_sample)
    ):
        return problem(400, "Use plain text for the draft and writing sample.")
    if draft.prose_register == Register.CUSTOM or draft.text_type == TextType.CUSTOM:
        return problem(400, "Choose a listed option or match the draft.")
    if draft.mode == "scan":
        if authorization or draft.style_sample:
            return problem(400, "Only the draft is needed for a scan.")
        return 200, {"before": report_data(diagnose(draft.text))}
    if len(draft.text) > 10_000:
        return problem(413, "Rewrite up to 10,000 characters at a time. Your draft is still here.")
    if SECRET.search(draft.text) or SECRET.search(draft.style_sample):
        return problem(400, "Remove possible passwords or API keys from the draft and sample.")
    key = ""
    if provider == "openai":
        match = KEY.fullmatch(authorization)
        if not match:
            return problem(401, "Check your personal OpenAI key.")
        key = match[1]
    elif provider != "ollama" or authorization:
        return problem(400, "Choose Gemma or use your own OpenAI key.")
    try:
        adapter = HostedAdapter(provider=provider, api_key=key)
        before, result = run_revision(draft.text, draft.settings(), adapter)
    except AuthenticationError:
        if provider == "openai":
            return problem(401, "Check your OpenAI key and access to GPT-5.4 mini.")
        return problem(503, "Hosted editing is unavailable. You can still scan the draft.")
    except RateLimitError:
        if provider == "openai":
            return problem(429, "Check your OpenAI billing and rate limit.")
        return problem(429, "The shared limit was reached. Try later or use your own OpenAI key.")
    except ResponseFormatError:
        return problem(502, "The editor returned an incomplete rewrite. Try a shorter section.")
    except (ProviderUnavailableError, TimeoutError):
        return problem(503, "The editor could not finish. Try a shorter section or scan the draft.")
    except ProviderError:
        return problem(502, "Editing failed. Try a shorter section. Your original is still here.")
    try:
        _verify_quotes(draft.text, result.revised)
    except ResponseFormatError:
        return problem(422, "A quotation changed. We kept your original. Try a lighter edit.")
    return 200, {
        "before": report_data(before),
        "after": report_data(diagnose(result.revised)),
        "revised": result.revised,
        "changes": result.changes,
        "questions": result.prompts,
        "notes": result.audit,
        "checks": audit_revision(draft.text, result.revised),
        "model": "GPT-5.4 mini" if provider == "openai" else "Gemma 4 31B",
    }


def route(env):
    if env["REQUEST_METHOD"] != "POST":
        return problem(405, "Use POST.")
    if env.get("CONTENT_TYPE", "").partition(";")[0].strip().lower() != "application/json":
        return problem(415, "Send JSON.")
    host = env.get("HTTP_X_FORWARDED_HOST") or env.get("HTTP_HOST", "")
    local = env.get("rescue.local") is True
    origin = ("http://" if local else "https://") + host
    if env.get("HTTP_ORIGIN", origin) != origin or env.get(
        "HTTP_SEC_FETCH_SITE", "same-origin"
    ) != "same-origin":
        return problem(403, "Open Rewrite Rescue to submit a draft.")
    try:
        n = int(env.get("CONTENT_LENGTH") or 0)
        if not 0 < n <= LIMIT:
            return problem(413, "Send a draft of up to 10,000 characters for rewriting.")
        data = json.loads(env["wsgi.input"].read(n).decode("utf-8"))
    except (ValueError, RecursionError):
        return problem(400, "Use plain text in a valid JSON request.")
    return rescue(
        data, env.get("HTTP_X_RESCUE_PROVIDER", "ollama"), env.get("HTTP_AUTHORIZATION", "")
    )


def app(environ, start_response):
    try:
        code, data = route(environ)
        body = json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except Exception:
        # Never echo input, request headers, provider responses or validation errors.
        code, body = 500, b'{"error":"Editing failed. Your original is still here."}'
    headers = [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "private, no-store"),
        ("X-Content-Type-Options", "nosniff"),
    ]
    if code == 405:
        headers.append(("Allow", "POST"))
    start_response(f"{code} {HTTPStatus(code).phrase}", headers)
    return [body]

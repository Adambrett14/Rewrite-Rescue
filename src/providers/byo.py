"""BYO adapter: one OpenAI-compatible chat call under a strict JSON contract."""

import json
import re
import urllib.error
import urllib.request
from collections.abc import Callable

from src.prompts.system_rules import build_system_prompt
from src.providers.base import RevisionRequest, RevisionResult
from src.providers.errors import (
    AuthenticationError,
    ProviderError,
    ProviderUnavailableError,
    RateLimitError,
    ResponseFormatError,
)

SYSTEM_CONTRACT = (
    "You are a careful copy editor. Remove generation artifacts (chat "
    "openers, placeholder tokens, citation debris) and tighten wording. "
    "Never invent facts or add new claims. Reply with ONLY this JSON "
    'object, no code fences: {"revised": "<full revised text>", '
    '"changes": ["<one short note per edit>"]}'
)

_QUOTE_RE = re.compile(r'“[^”]+”|"[^"]+"')

Transport = Callable[[str, bytes, dict[str, str], float], tuple[int, bytes]]


def http_transport(
    url: str, body: bytes, headers: dict[str, str], timeout: float
) -> tuple[int, bytes]:
    """Default urllib transport; maps low-level failures to typed errors."""
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()
    except TimeoutError as err:
        raise ProviderUnavailableError("the endpoint timed out") from err
    except urllib.error.URLError as err:
        if isinstance(err.reason, TimeoutError):
            raise ProviderUnavailableError("the endpoint timed out") from err
        raise ProviderUnavailableError(f"connection failed: {err.reason}") from err


def _strip_fences(content: str) -> str:
    text = content.strip()
    if text.startswith("```"):
        first_break = text.find("\n")
        text = text[first_break + 1 :] if first_break != -1 else ""
        text = text.rstrip()
        if text.endswith("```"):
            text = text[:-3]
    return text.strip()


def parse_contract(content: str) -> tuple[str, list[str]]:
    """Strict parse of the reply contract — honest failure over salvage."""
    try:
        data = json.loads(_strip_fences(content))
    except json.JSONDecodeError as err:
        raise ResponseFormatError(
            f"model reply was not the JSON contract ({err.msg})"
        ) from err
    if not isinstance(data, dict):
        raise ResponseFormatError("contract root must be a JSON object")
    revised = data.get("revised")
    changes = data.get("changes")
    if not isinstance(revised, str) or not revised.strip():
        raise ResponseFormatError("contract field 'revised' is missing or empty")
    if not isinstance(changes, list) or any(
        not isinstance(item, str) for item in changes
    ):
        raise ResponseFormatError(
            "contract field 'changes' must be a list of strings"
        )
    return revised, [item.strip() for item in changes if item.strip()]


def _finding_line(finding: object) -> str:
    """Render one advisory finding using the domain model's real fields."""
    severity = getattr(finding, "severity", None)
    severity_name = getattr(severity, "name", "info").lower()
    category = getattr(finding, "category_id", "finding")
    span = getattr(finding, "span", "")
    return f"- [{severity_name}] {category}: {span}"


def _user_prompt(text: str, findings: list, preserve: bool, mode: str) -> str:
    lines = ["Revise the text below."]
    if mode:
        lines.append(f"Requested output mode: {mode}.")
    if preserve:
        lines.append('Reproduce every quoted span (“…” or "…") exactly as written.')
    if findings:
        lines.append("Advisory findings from a rule-based pass:")
        lines.extend(_finding_line(item) for item in findings)
    lines.extend(["", "TEXT:", text])
    return "\n".join(lines)


def _verify_quotes(original: str, revised: str) -> int:
    spans = _QUOTE_RE.findall(original)
    for span in spans:
        if span not in revised:
            raise ResponseFormatError(
                "the revision altered quoted material while preserve quotes "
                "is on — run again or turn the toggle off"
            )
    return len(spans)


def _extract_content(status: int, body: bytes) -> str:
    snippet = body[:200].decode("utf-8", errors="replace")
    if status in (401, 403):
        raise AuthenticationError(f"endpoint rejected the credential (HTTP {status})")
    if status == 404:
        raise ProviderUnavailableError(
            "no chat-completions route here (HTTP 404) — check that the "
            "base URL ends with /v1"
        )
    if status == 429:
        raise RateLimitError("endpoint rate-limited the call (HTTP 429)")
    if status >= 500:
        raise ProviderUnavailableError(f"endpoint error HTTP {status}: {snippet}")
    if status != 200:
        raise ProviderError(
            f"endpoint refused the request (HTTP {status}): {snippet}"
        )
    try:
        envelope = json.loads(body.decode("utf-8"))
        return envelope["choices"][0]["message"]["content"]
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as err:
        raise ResponseFormatError(
            f"unexpected response shape from endpoint: {snippet}"
        ) from err


class BYOAdapter:
    """Session-configured adapter for any OpenAI-compatible endpoint."""

    name = "BYO endpoint"

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str = "",
        timeout: float = 60.0,
        transport: Transport | None = None,
    ) -> None:
        base = (base_url or "").strip().rstrip("/")
        if not base.startswith(("http://", "https://")):
            raise ProviderError("base URL must start with http:// or https://")
        if not (model or "").strip():
            raise ProviderError("model name is required")
        self.base_url = base
        self.model = model.strip()
        self._api_key = (api_key or "").strip()
        self.timeout = float(timeout)
        self._transport = transport or http_transport

    def revise(self, request: RevisionRequest) -> RevisionResult:
        preserve = bool(request.config.get("preserve_quotes", True))
        mode = str(request.config.get("output_mode", "")).strip()
        style_sample = str(request.config.get("style_sample", "")).strip()
        system_prompt = f"{build_system_prompt(style_sample)}\n\n{SYSTEM_CONTRACT}"
        user_prompt = _user_prompt(request.text, request.findings, preserve, mode)
        payload = {
            "model": self.model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        status, body = self._transport(
            f"{self.base_url}/chat/completions",
            json.dumps(payload).encode("utf-8"),
            headers,
            self.timeout,
        )
        revised, changes = parse_contract(_extract_content(status, body))
        label = f"{self.name} ({self.base_url}, model: {self.model})"
        # report_view prepends the provider line; adding one here duplicates it.
        audit = []
        if self._api_key:
            audit.append("Credential: session-only, sent as a header, never stored.")
        else:
            audit.append("Credential: none provided.")
        audit.append(
            "Style rules: manifest-backed system prompt active "
            f"({len(system_prompt)} chars)."
        )
        if style_sample:
            audit.append(
                f"Style profile: custom sample active ({len(style_sample)} chars)."
            )
        else:
            audit.append("Style profile: none — house style rules only.")
        if preserve:
            kept = _verify_quotes(request.text, revised)
            audit.append(f"Preserve quotes: {kept} quoted span(s) verified intact.")
        audit.append(f"Contract: strict JSON parse OK; {len(changes)} change note(s).")
        # `prompts` is the user-facing "questions for missing specifics" channel.
        # Wire prompts never belong in it — that was the report-panel leak.
        return RevisionResult(
            revised=revised,
            changes=changes,
            prompts=[],
            audit=audit,
            provider_label=label,
        )

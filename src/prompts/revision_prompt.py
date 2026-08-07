"""Revision prompt builder."""

import json
from typing import Any

from src.prompts.system_rules import build_system_prompt


def _finding_to_dict(finding: object) -> dict[str, str]:
    """Convert a domain finding object into a compact prompt-safe dict."""
    return {
        "category": str(getattr(finding, "category_id", "finding")),
        "severity": str(getattr(getattr(finding, "severity", None), "name", "unknown")),
        "span": str(getattr(finding, "span", "")),
        "explanation": str(getattr(finding, "explanation", "")),
        "operation": str(getattr(getattr(finding, "action", None), "name", "PRESERVE")),
    }


def build_revision_prompt(
    text: str,
    config: dict[str, Any],
    findings: list[object],
) -> list[dict[str, str]]:
    """Build messages for a model-backed revision pass."""
    payload = {
        "task": "revise_prose_from_diagnostics",
        "config": config,
        "diagnostics": [_finding_to_dict(finding) for finding in findings],
        "contract": {
            "revised": "string; revised prose only",
            "changes": ["short explanation of each meaningful change"],
            "prompts": ["questions for details the model must not invent"],
            "audit": ["meaning preservation and overcorrection notes"],
        },
        "rules": [
            "Use the diagnostics as the revision plan.",
            "Do not add unsupported new claims.",
            "Do not invent specific details.",
            "Keep the selected register.",
            "Use controlled rhythm variation, not randomness.",
            "Return valid JSON only.",
        ],
        "text": text,
    }
    return [
        {"role": "system", "content": build_system_prompt()},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False, indent=2)},
    ]

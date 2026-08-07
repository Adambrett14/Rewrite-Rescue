"""Audit prompt builder."""

import json
from typing import Any

from src.prompts.system_rules import build_system_prompt


def build_audit_prompt(
    original: str,
    revised: str,
    config: dict[str, Any],
) -> list[dict[str, str]]:
    """Build messages for a model-backed audit pass."""
    payload = {
        "task": "audit_revision",
        "config": config,
        "checks": [
            "meaning_preserved",
            "no_invented_facts",
            "names_dates_numbers_preserved",
            "quotes_and_urls_preserved",
            "genericity_reduced",
            "register_preserved",
            "no_overcorrection",
        ],
        "contract": {
            "pass": "boolean",
            "warnings": ["specific warnings"],
            "remaining_patterns": ["patterns that remain"],
            "recommended_actions": ["what the user should do next"],
        },
        "original": original,
        "revised": revised,
    }
    return [
        {"role": "system", "content": build_system_prompt()},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False, indent=2)},
    ]

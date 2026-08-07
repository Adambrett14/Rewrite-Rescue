"""Diagnostic prompt builder."""

import json
from typing import Any

from src.prompts.system_rules import build_system_prompt


def build_diagnostic_prompt(text: str, config: dict[str, Any]) -> list[dict[str, str]]:
    """Build messages for a diagnostic-only model pass."""
    payload = {
        "task": "diagnose_prose_patterns",
        "config": config,
        "required_output_json": {
            "diagnostics": [
                {
                    "category": "semantic_smoothing",
                    "severity": "low|medium|high",
                    "span": "exact text span",
                    "explanation": "why the span weakens semantic load or natural rhythm",
                    "operation": (
                        "PRESERVE|DELETE|SIMPLIFY|RESTRUCTURE|"
                        "ASK_FOR_SPECIFIC|FLAG_ARTIFACT"
                    ),
                }
            ],
            "prompts": ["questions for user-provided specifics"],
            "audit": ["short diagnostic notes"],
        },
        "text": text,
    }
    return [
        {"role": "system", "content": build_system_prompt()},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False, indent=2)},
    ]

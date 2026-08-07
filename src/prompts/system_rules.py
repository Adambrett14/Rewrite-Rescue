"""Shared prompt rules for model-backed prose revision."""

from pathlib import Path

_MANIFEST_PATH = Path(__file__).with_name("transformation_manifest.md")


def load_manifest() -> str:
    """Return the prose transformation manifest."""
    return _MANIFEST_PATH.read_text(encoding="utf-8")


def core_rules() -> str:
    """Rules that every model-backed pass must obey."""
    return "\n".join(
        [
            "Preserve the original meaning.",
            "Do not invent facts, examples, citations, numbers, sources, or experience.",
            "Diagnose linguistic patterns, not origin.",
            "Preserve quoted material unless the user explicitly allows changes.",
            "Preserve URLs and citations unless they are clear artifacts or placeholders.",
            "If specificity is missing, ask for it instead of fabricating it.",
            "Do not force slang, fake errors, or artificial casualness.",
            "Do not replace every flagged word mechanically.",
            "Prefer semantic repair over synonym substitution.",
            "Return only the requested contract.",
        ]
    )


def build_system_prompt() -> str:
    """Build the full system instruction used by prompt builders."""
    return f"{core_rules()}\n\n{load_manifest()}"

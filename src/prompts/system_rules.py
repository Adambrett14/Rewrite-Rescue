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


def style_profile_rules(style_sample: str) -> str:
    """Instructions for matching a user-provided writing sample (manifest S8)."""
    sample = style_sample.strip()
    if not sample:
        return ""
    return "\n".join(
        [
            "STYLE PROFILE — the user supplied this writing sample deliberately:",
            "Match the sample's register, rhythm, diction, and energy in the revision.",
            "The sample governs HOW the revision sounds, never WHAT it claims.",
            "Take no facts, names, or claims from the sample; facts come only from the text.",
            "Because the sample is an explicit user request, matching an informal or",
            "profane register is correct and overrides the default register guard.",
            "If the sample's register cannot carry a claim accurately, keep the claim",
            "accurate and note the tension in a change note.",
            "--- SAMPLE START ---",
            sample,
            "--- SAMPLE END ---",
        ]
    )


def build_system_prompt(style_sample: str = "") -> str:
    """Build the full system instruction used by prompt builders."""
    sections = [core_rules(), load_manifest()]
    profile = style_profile_rules(style_sample)
    if profile:
        sections.append(profile)
    return "\n\n".join(sections)

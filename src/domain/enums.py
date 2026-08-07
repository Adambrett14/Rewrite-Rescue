"""Enumerations shared across the app. Values are stable snake_case strings."""

from enum import StrEnum


class TextType(StrEnum):
    GENERAL = "general"
    ESSAY_ARTICLE = "essay_article"
    EMAIL_MESSAGE = "email_message"
    REPORT_MEMO = "report_memo"
    WEB_TEXT = "web_text"
    SCRIPT_DIALOGUE = "script_dialogue"
    FICTION_NARRATIVE = "fiction_narrative"
    SOCIAL_POST = "social_post"
    TECHNICAL_EXPLANATORY = "technical_explanatory"
    CUSTOM = "custom"


class OutputMode(StrEnum):
    DIAGNOSE_ONLY = "diagnose_only"
    REVISE_ONLY = "revise_only"
    DIAGNOSE_AND_REVISE = "diagnose_and_revise"


class RevisionStrength(StrEnum):
    LIGHT = "light"
    STANDARD = "standard"
    HEAVY = "heavy"
    SURGICAL = "surgical"


class Register(StrEnum):
    PLAIN = "plain"
    CONVERSATIONAL = "conversational"
    FORMAL = "formal"
    TECHNICAL = "technical"
    ESSAYISTIC = "essayistic"
    NARRATIVE = "narrative"
    CUSTOM = "custom"


class SpecificityMode(StrEnum):
    PRESERVE_ABSTRACTIONS = "preserve_abstractions"
    PROMPT_USER = "prompt_user"
    SOURCE_ONLY = "source_only"


class StructureMode(StrEnum):
    PRESERVE_STRUCTURE = "preserve_structure"
    LIGHT_RESTRUCTURE = "light_restructure"
    FREE_RESTRUCTURE = "free_restructure"


class StyleProfile(StrEnum):
    BUILT_IN = "built_in"
    CUSTOM_SAMPLE = "custom_sample"
    NONE = "none"


class ArtifactCleanup(StrEnum):
    OFF = "off"
    SAFE = "safe"
    AGGRESSIVE = "aggressive"


class DiffMode(StrEnum):
    HIDE = "hide"
    ON_REQUEST = "on_request"
    ALWAYS = "always"


class AuditMode(StrEnum):
    STANDARD = "standard"
    STRICT = "strict"


class ProviderMode(StrEnum):
    DEMO = "demo"
    BYO = "byo"


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class PatternLayer(StrEnum):
    SURFACE = "surface"
    STRUCTURE = "structure"
    RHYTHM = "rhythm"
    ARTIFACT = "artifact"


class SuggestedAction(StrEnum):
    DELETE = "delete"
    SIMPLIFY = "simplify"
    SPECIFY = "specify"
    RESTRUCTURE = "restructure"
    PRESERVE = "preserve"
    ASK_FOR_SPECIFIC = "ask_for_specific"

"""Pydantic models: run configuration and analysis results. Nothing is stored."""

from pydantic import BaseModel, Field

from src.domain.enums import (
    ArtifactCleanup,
    AuditMode,
    DiffMode,
    OutputMode,
    ProviderMode,
    Register,
    RevisionStrength,
    Severity,
    SpecificityMode,
    StructureMode,
    StyleProfile,
    SuggestedAction,
    TextType,
)


class RunConfig(BaseModel):
    """One run's full configuration; mirrors the manifest CONFIG block.

    Note: the manifest key `register` is stored here as `prose_register` — a
    field literally named `register` shadows an attribute pydantic's BaseModel
    inherits via its metaclass and triggers a UserWarning at class creation.
    UI-to-model mapping happens in the M3 config mapper.
    """

    provider_mode: ProviderMode = ProviderMode.DEMO
    text_type: TextType = TextType.GENERAL
    custom_text_type: str = ""
    output_mode: OutputMode = OutputMode.DIAGNOSE_AND_REVISE
    revision_strength: RevisionStrength = RevisionStrength.STANDARD
    prose_register: Register = Register.PLAIN
    custom_register: str = ""
    style_profile: StyleProfile = StyleProfile.BUILT_IN
    style_sample: str = ""
    specificity_mode: SpecificityMode = SpecificityMode.PROMPT_USER
    structure_mode: StructureMode = StructureMode.LIGHT_RESTRUCTURE
    artifact_cleanup: ArtifactCleanup = ArtifactCleanup.SAFE
    diff_mode: DiffMode = DiffMode.ALWAYS
    audit_mode: AuditMode = AuditMode.STANDARD
    preserve_quotes: bool = True
    preserve_citations: bool = True


class Finding(BaseModel):
    """A single diagnosed pattern instance, tied to a taxonomy category."""

    category_id: str
    severity: Severity
    span: str
    explanation: str
    action: SuggestedAction
    start: int | None = None
    end: int | None = None


class DiagnosticReport(BaseModel):
    """Deterministic + model findings plus distribution metrics."""

    findings: list[Finding] = Field(default_factory=list)
    word_count: int = 0
    sentence_count: int = 0
    lexicon_hits_per_100_words: float = 0.0
    sentence_length_cv: float | None = None
    overall_density: Severity = Severity.LOW


class RevisionResult(BaseModel):
    """Everything one run returns to the UI."""

    original: str
    revised: str
    changes: list[str] = Field(default_factory=list)
    prompts: list[str] = Field(default_factory=list)
    audit: list[str] = Field(default_factory=list)
    diagnostics: DiagnosticReport | None = None
    note: str = ""

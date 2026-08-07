"""The 16-category diagnostic taxonomy. Single source of truth for pattern names.

Linguistic framing only: categories describe patterns in prose, never authorship.
"""

from dataclasses import dataclass

from src.domain.enums import PatternLayer, SuggestedAction


@dataclass(frozen=True, slots=True)
class PatternCategory:
    id: str
    name: str
    layer: PatternLayer
    description: str
    example: str
    default_action: SuggestedAction


CATEGORIES: tuple[PatternCategory, ...] = (
    PatternCategory(
        id="semantic_smoothing",
        name="Semantic smoothing",
        layer=PatternLayer.SURFACE,
        description="Generic abstraction carrying little meaning; no actor or constraint.",
        example="navigating the evolving landscape of digital innovation",
        default_action=SuggestedAction.SPECIFY,
    ),
    PatternCategory(
        id="evaluative_inflation",
        name="Evaluative inflation",
        layer=PatternLayer.SURFACE,
        description="Importance asserted rather than shown.",
        example="plays a pivotal role in shaping outcomes",
        default_action=SuggestedAction.DELETE,
    ),
    PatternCategory(
        id="vague_attribution",
        name="Vague attribution",
        layer=PatternLayer.SURFACE,
        description="Unnamed authority stands in for evidence.",
        example="experts agree that the approach works",
        default_action=SuggestedAction.SPECIFY,
    ),
    PatternCategory(
        id="hedge_boilerplate",
        name="Hedge boilerplate",
        layer=PatternLayer.SURFACE,
        description="Stock throat-clearing that defers the point.",
        example="it is important to note that",
        default_action=SuggestedAction.DELETE,
    ),
    PatternCategory(
        id="lexicon_cluster_density",
        name="Lexicon cluster density",
        layer=PatternLayer.SURFACE,
        description="Dense co-occurrence of overused word families; one word proves nothing.",
        example="delve, leverage, robust, and vibrant in one paragraph",
        default_action=SuggestedAction.SIMPLIFY,
    ),
    PatternCategory(
        id="copula_showcase",
        name="Copula showcase",
        layer=PatternLayer.STRUCTURE,
        description="Display verbs replace plain predicates.",
        example="stands as a testament to modern engineering",
        default_action=SuggestedAction.SIMPLIFY,
    ),
    PatternCategory(
        id="formulaic_contrast",
        name="Formulaic contrast",
        layer=PatternLayer.STRUCTURE,
        description="Contrast template elevates without a real distinction.",
        example="not just a tool, but a paradigm shift",
        default_action=SuggestedAction.RESTRUCTURE,
    ),
    PatternCategory(
        id="decorative_triad",
        name="Decorative triad",
        layer=PatternLayer.STRUCTURE,
        description="Rule-of-three as ornament rather than hierarchy.",
        example="clear, concise, and compelling",
        default_action=SuggestedAction.RESTRUCTURE,
    ),
    PatternCategory(
        id="participial_interpretation_tail",
        name="Participial interpretation tail",
        layer=PatternLayer.STRUCTURE,
        description="Trailing '-ing' clause bolts interpretation onto a factual clause.",
        example=", highlighting the importance of collaboration",
        default_action=SuggestedAction.DELETE,
    ),
    PatternCategory(
        id="transition_overuse",
        name="Transition overuse",
        layer=PatternLayer.STRUCTURE,
        description="Connective density substitutes for actual logical linkage.",
        example="Moreover... Furthermore... Additionally...",
        default_action=SuggestedAction.SIMPLIFY,
    ),
    PatternCategory(
        id="synonym_rotation",
        name="Synonym rotation",
        layer=PatternLayer.STRUCTURE,
        description="A stable referent cycles through synonyms and loses identity.",
        example="the tool, the solution, the platform, the system",
        default_action=SuggestedAction.RESTRUCTURE,
    ),
    PatternCategory(
        id="uniform_sentence_rhythm",
        name="Uniform sentence rhythm",
        layer=PatternLayer.RHYTHM,
        description="Sentence lengths cluster tightly; no burst, no rest.",
        example="every sentence lands between 18 and 22 words",
        default_action=SuggestedAction.RESTRUCTURE,
    ),
    PatternCategory(
        id="uniform_paragraph_shape",
        name="Uniform paragraph shape",
        layer=PatternLayer.RHYTHM,
        description="Paragraphs repeat at near-identical size and internal shape.",
        example="four paragraphs, four sentences each",
        default_action=SuggestedAction.RESTRUCTURE,
    ),
    PatternCategory(
        id="punctuation_monoculture",
        name="Punctuation monoculture",
        layer=PatternLayer.RHYTHM,
        description="A single punctuation habit carries the whole text.",
        example="an em dash in every second sentence",
        default_action=SuggestedAction.SIMPLIFY,
    ),
    PatternCategory(
        id="scaffold_residue",
        name="Scaffold residue",
        layer=PatternLayer.ARTIFACT,
        description="Outline skeleton left visible in finished prose.",
        example="In conclusion, ... Overall, ...",
        default_action=SuggestedAction.DELETE,
    ),
    PatternCategory(
        id="generation_artifacts",
        name="Generation artifacts",
        layer=PatternLayer.ARTIFACT,
        description="Mechanical residue from generation or export pipelines.",
        example="oaicite tags, turn0search7, [Your Name]",
        default_action=SuggestedAction.DELETE,
    ),
)

CATEGORY_IDS: frozenset[str] = frozenset(c.id for c in CATEGORIES)

_BY_ID = {c.id: c for c in CATEGORIES}


def get_category(category_id: str) -> PatternCategory:
    """Return the category for an id; raise KeyError for unknown ids."""
    try:
        return _BY_ID[category_id]
    except KeyError as exc:
        raise KeyError(f"unknown category '{category_id}'") from exc


def taxonomy_digest() -> str:
    """One line per category: id [layer] — description. Used by prompt builders."""
    return "\n".join(f"{c.id} [{c.layer}] — {c.description}" for c in CATEGORIES)

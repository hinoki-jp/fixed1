"""Immutable Character Composition records and shared output contract."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.game.character_tokens.character_models import CharacterCategory
from src.game.character_tokens.grapheme_segmenter import require_single_grapheme


COMPOSITION_OUTPUT_CONTRACT_VERSION = "1.0"


class CharacterCompositionError(ValueError):
    """Invalid Character Composition or output contract."""


class CompositionMode(str, Enum):
    WORD_FIRST = "WORD_FIRST"
    SENTENCE_FIRST = "SENTENCE_FIRST"


@dataclass(frozen=True)
class CharacterOccurrence:
    occurrence_id: str
    composition_id: str
    character_instance_id: str
    character_definition_id: str
    source_record_id: str
    surface: str
    category: CharacterCategory
    sequence_index: int

    def __post_init__(self) -> None:
        for name in (
            "occurrence_id", "composition_id", "character_instance_id",
            "character_definition_id", "source_record_id",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise CharacterCompositionError(f"{name} must be a non-empty string")
        try:
            require_single_grapheme(self.surface)
        except ValueError as exc:
            raise CharacterCompositionError(str(exc)) from exc
        if not isinstance(self.category, CharacterCategory):
            raise CharacterCompositionError("category must be a CharacterCategory")
        if type(self.sequence_index) is not int or self.sequence_index < 0:
            raise CharacterCompositionError("sequence_index must be a non-negative integer")


@dataclass(frozen=True)
class TextSpan:
    text_span_id: str
    composition_id: str
    occurrence_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.text_span_id, str) or not self.text_span_id.strip():
            raise CharacterCompositionError("text_span_id must be a non-empty string")
        if not isinstance(self.composition_id, str) or not self.composition_id.strip():
            raise CharacterCompositionError("composition_id must be a non-empty string")
        if not isinstance(self.occurrence_ids, tuple) or not self.occurrence_ids:
            raise CharacterCompositionError("occurrence_ids must be a non-empty tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.occurrence_ids):
            raise CharacterCompositionError("occurrence_ids must contain non-empty IDs")
        if len(self.occurrence_ids) != len(set(self.occurrence_ids)):
            raise CharacterCompositionError("a Text Span cannot repeat an occurrence ID")


@dataclass(frozen=True)
class CompositionEdit:
    revision: int
    operation: str
    affected_occurrence_ids: tuple[str, ...]
    before_order: tuple[str, ...]
    after_order: tuple[str, ...]

    def __post_init__(self) -> None:
        if type(self.revision) is not int or self.revision < 1:
            raise CharacterCompositionError("edit revision must be a positive integer")
        if not isinstance(self.operation, str) or not self.operation.strip():
            raise CharacterCompositionError("operation must be a non-empty string")
        for name in ("affected_occurrence_ids", "before_order", "after_order"):
            if not isinstance(getattr(self, name), tuple):
                raise CharacterCompositionError(f"{name} must be a tuple")


@dataclass(frozen=True)
class Composition:
    composition_id: str
    mode: CompositionMode
    occurrences: tuple[CharacterOccurrence, ...] = ()
    text_spans: tuple[TextSpan, ...] = ()
    revision: int = 0
    history: tuple[CompositionEdit, ...] = ()
    scenario_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.composition_id, str) or not self.composition_id.strip():
            raise CharacterCompositionError("composition_id must be a non-empty string")
        if not isinstance(self.mode, CompositionMode):
            raise CharacterCompositionError("mode must be a CompositionMode")
        if not isinstance(self.occurrences, tuple) or not isinstance(self.text_spans, tuple):
            raise CharacterCompositionError("occurrences and text_spans must be tuples")
        if not isinstance(self.history, tuple):
            raise CharacterCompositionError("history must be a tuple")
        if type(self.revision) is not int or self.revision < 0:
            raise CharacterCompositionError("revision must be a non-negative integer")
        if self.scenario_id is not None and (
            not isinstance(self.scenario_id, str) or not self.scenario_id.strip()
        ):
            raise CharacterCompositionError("scenario_id must be a non-empty string when provided")
        if any(not isinstance(item, CharacterOccurrence) for item in self.occurrences):
            raise CharacterCompositionError("occurrences must contain CharacterOccurrence records")
        if any(not isinstance(item, TextSpan) for item in self.text_spans):
            raise CharacterCompositionError("text_spans must contain TextSpan records")
        occurrence_ids = [item.occurrence_id for item in self.occurrences]
        instance_ids = [item.character_instance_id for item in self.occurrences]
        if len(occurrence_ids) != len(set(occurrence_ids)):
            raise CharacterCompositionError("occurrence IDs must be unique")
        if len(instance_ids) != len(set(instance_ids)):
            raise CharacterCompositionError("a Character Instance may occur only once per Composition")
        if any(item.composition_id != self.composition_id for item in self.occurrences):
            raise CharacterCompositionError("every occurrence must belong to this Composition")
        if [item.sequence_index for item in self.occurrences] != list(range(len(self.occurrences))):
            raise CharacterCompositionError("occurrence sequence_index must be contiguous and ordered")
        span_ids = [span.text_span_id for span in self.text_spans]
        if len(span_ids) != len(set(span_ids)):
            raise CharacterCompositionError("Text Span IDs must be unique")
        if any(span.composition_id != self.composition_id for span in self.text_spans):
            raise CharacterCompositionError("every Text Span must belong to this Composition")
        self._validate_spans()
        if self.revision != len(self.history):
            raise CharacterCompositionError("revision must equal the number of recorded edits")
        if [edit.revision for edit in self.history] != list(range(1, self.revision + 1)):
            raise CharacterCompositionError("history revisions must be contiguous")

    @property
    def ordered_occurrence_ids(self) -> tuple[str, ...]:
        return tuple(item.occurrence_id for item in self.occurrences)

    @property
    def raw_text(self) -> str:
        return "".join(item.surface for item in self.occurrences)

    @property
    def is_empty(self) -> bool:
        return not self.occurrences

    def span_text(self, text_span_id: str) -> str:
        span = next((item for item in self.text_spans if item.text_span_id == text_span_id), None)
        if span is None:
            raise CharacterCompositionError("unknown text_span_id")
        by_id = {item.occurrence_id: item for item in self.occurrences}
        return "".join(by_id[item].surface for item in span.occurrence_ids)

    def _validate_spans(self) -> None:
        positions = {item.occurrence_id: index for index, item in enumerate(self.occurrences)}
        claimed: set[str] = set()
        for span in self.text_spans:
            if any(item not in positions for item in span.occurrence_ids):
                raise CharacterCompositionError("Text Span references an unknown occurrence")
            if any(item in claimed for item in span.occurrence_ids):
                raise CharacterCompositionError("Text Spans cannot overlap")
            indices = [positions[item] for item in span.occurrence_ids]
            if indices != list(range(indices[0], indices[0] + len(indices))):
                raise CharacterCompositionError("Text Span occurrences must be contiguous and ordered")
            claimed.update(span.occurrence_ids)


@dataclass(frozen=True)
class CompositionOutput:
    contract_version: str
    composition_id: str
    composition_revision: int
    scenario_id: str | None
    composition_mode: CompositionMode
    ordered_occurrences: tuple[CharacterOccurrence, ...]
    text_spans: tuple[TextSpan, ...]
    raw_text: str
    punctuation_occurrence_ids: tuple[str, ...]
    provenance: tuple[CompositionEdit, ...]

    def __post_init__(self) -> None:
        if self.contract_version != COMPOSITION_OUTPUT_CONTRACT_VERSION:
            raise CharacterCompositionError("unsupported Composition Output contract version")
        if not isinstance(self.composition_id, str) or not self.composition_id.strip():
            raise CharacterCompositionError("composition_id must be a non-empty string")
        if type(self.composition_revision) is not int or self.composition_revision < 0:
            raise CharacterCompositionError("composition_revision must be a non-negative integer")
        if not isinstance(self.composition_mode, CompositionMode):
            raise CharacterCompositionError("composition_mode must be a CompositionMode")
        if not isinstance(self.ordered_occurrences, tuple) or not isinstance(self.text_spans, tuple):
            raise CharacterCompositionError("ordered_occurrences and text_spans must be tuples")
        if not isinstance(self.provenance, tuple):
            raise CharacterCompositionError("provenance must be a tuple")
        if any(item.composition_id != self.composition_id for item in self.ordered_occurrences):
            raise CharacterCompositionError("output contains an occurrence from another Composition")
        if [item.sequence_index for item in self.ordered_occurrences] != list(range(len(self.ordered_occurrences))):
            raise CharacterCompositionError("output occurrence sequence is not contiguous")
        if self.raw_text != "".join(item.surface for item in self.ordered_occurrences):
            raise CharacterCompositionError("raw_text does not match ordered occurrence surfaces")
        Composition(
            composition_id=self.composition_id,
            mode=self.composition_mode,
            occurrences=self.ordered_occurrences,
            text_spans=self.text_spans,
            revision=self.composition_revision,
            history=self.provenance,
            scenario_id=self.scenario_id,
        )
        expected_punctuation = tuple(
            item.occurrence_id for item in self.ordered_occurrences
            if item.category is CharacterCategory.PUNCTUATION
        )
        if self.punctuation_occurrence_ids != expected_punctuation:
            raise CharacterCompositionError("punctuation_occurrence_ids do not match occurrence categories")

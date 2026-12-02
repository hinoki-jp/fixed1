"""Immutable Character Composition records and shared output contract."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import json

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


    def to_dict(self) -> dict[str, object]:
        """Return the strict JSON-compatible v1.0 representation."""
        return {
            "contract_version": self.contract_version,
            "composition_id": self.composition_id,
            "composition_revision": self.composition_revision,
            "scenario_id": self.scenario_id,
            "composition_mode": self.composition_mode.value,
            "ordered_occurrences": [
                {
                    "occurrence_id": item.occurrence_id,
                    "composition_id": item.composition_id,
                    "character_instance_id": item.character_instance_id,
                    "character_definition_id": item.character_definition_id,
                    "source_record_id": item.source_record_id,
                    "surface": item.surface,
                    "category": item.category.value,
                    "sequence_index": item.sequence_index,
                }
                for item in self.ordered_occurrences
            ],
            "text_spans": [
                {
                    "text_span_id": item.text_span_id,
                    "composition_id": item.composition_id,
                    "occurrence_ids": list(item.occurrence_ids),
                }
                for item in self.text_spans
            ],
            "raw_text": self.raw_text,
            "punctuation_occurrence_ids": list(self.punctuation_occurrence_ids),
            "provenance": [
                {
                    "revision": item.revision,
                    "operation": item.operation,
                    "affected_occurrence_ids": list(item.affected_occurrence_ids),
                    "before_order": list(item.before_order),
                    "after_order": list(item.after_order),
                }
                for item in self.provenance
            ],
        }

    def to_json(self) -> str:
        """Serialize deterministically without ASCII-escaping Japanese surfaces."""
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> "CompositionOutput":
        """Parse a strict v1.0 mapping; unknown/missing fields are rejected."""
        top_keys = {
            "contract_version", "composition_id", "composition_revision", "scenario_id",
            "composition_mode", "ordered_occurrences", "text_spans", "raw_text",
            "punctuation_occurrence_ids", "provenance",
        }
        _require_exact_keys(payload, top_keys, "CompositionOutput")
        occurrences = []
        for item in _require_list(payload["ordered_occurrences"], "ordered_occurrences"):
            keys = {
                "occurrence_id", "composition_id", "character_instance_id",
                "character_definition_id", "source_record_id", "surface", "category",
                "sequence_index",
            }
            _require_exact_keys(item, keys, "CharacterOccurrence")
            occurrences.append(CharacterOccurrence(
                occurrence_id=_require_string(item["occurrence_id"], "occurrence_id"),
                composition_id=_require_string(item["composition_id"], "composition_id"),
                character_instance_id=_require_string(item["character_instance_id"], "character_instance_id"),
                character_definition_id=_require_string(item["character_definition_id"], "character_definition_id"),
                source_record_id=_require_string(item["source_record_id"], "source_record_id"),
                surface=_require_string(item["surface"], "surface"),
                category=CharacterCategory(_require_string(item["category"], "category")),
                sequence_index=_require_integer(item["sequence_index"], "sequence_index"),
            ))
        spans = []
        for item in _require_list(payload["text_spans"], "text_spans"):
            _require_exact_keys(item, {"text_span_id", "composition_id", "occurrence_ids"}, "TextSpan")
            spans.append(TextSpan(
                text_span_id=_require_string(item["text_span_id"], "text_span_id"),
                composition_id=_require_string(item["composition_id"], "composition_id"),
                occurrence_ids=tuple(_require_string(x, "occurrence_id") for x in _require_list(item["occurrence_ids"], "occurrence_ids")),
            ))
        edits = []
        for item in _require_list(payload["provenance"], "provenance"):
            _require_exact_keys(
                item,
                {"revision", "operation", "affected_occurrence_ids", "before_order", "after_order"},
                "CompositionEdit",
            )
            edits.append(CompositionEdit(
                revision=_require_integer(item["revision"], "revision"),
                operation=_require_string(item["operation"], "operation"),
                affected_occurrence_ids=tuple(_require_string(x, "occurrence_id") for x in _require_list(item["affected_occurrence_ids"], "affected_occurrence_ids")),
                before_order=tuple(_require_string(x, "occurrence_id") for x in _require_list(item["before_order"], "before_order")),
                after_order=tuple(_require_string(x, "occurrence_id") for x in _require_list(item["after_order"], "after_order")),
            ))
        scenario_id = payload["scenario_id"]
        if scenario_id is not None:
            scenario_id = _require_string(scenario_id, "scenario_id")
        return cls(
            contract_version=_require_string(payload["contract_version"], "contract_version"),
            composition_id=_require_string(payload["composition_id"], "composition_id"),
            composition_revision=_require_integer(payload["composition_revision"], "composition_revision"),
            scenario_id=scenario_id,
            composition_mode=CompositionMode(_require_string(payload["composition_mode"], "composition_mode")),
            ordered_occurrences=tuple(occurrences),
            text_spans=tuple(spans),
            raw_text=_require_string(payload["raw_text"], "raw_text", allow_empty=True),
            punctuation_occurrence_ids=tuple(
                _require_string(x, "punctuation_occurrence_id")
                for x in _require_list(payload["punctuation_occurrence_ids"], "punctuation_occurrence_ids")
            ),
            provenance=tuple(edits),
        )

    @classmethod
    def from_json(cls, value: str) -> "CompositionOutput":
        if not isinstance(value, str):
            raise CharacterCompositionError("JSON input must be a string")
        try:
            payload = json.loads(value)
        except json.JSONDecodeError as exc:
            raise CharacterCompositionError("invalid Composition Output JSON") from exc
        if not isinstance(payload, dict):
            raise CharacterCompositionError("Composition Output JSON must contain an object")
        return cls.from_dict(payload)


def _require_exact_keys(value: object, expected: set[str], label: str) -> None:
    if not isinstance(value, dict) or set(value) != expected:
        raise CharacterCompositionError(f"{label} fields do not match the v1.0 contract")


def _require_list(value: object, label: str) -> list:
    if not isinstance(value, list):
        raise CharacterCompositionError(f"{label} must be a JSON array")
    return value


def _require_string(value: object, label: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise CharacterCompositionError(f"{label} must be a string")
    return value


def _require_integer(value: object, label: str) -> int:
    if type(value) is not int:
        raise CharacterCompositionError(f"{label} must be an integer")
    return value

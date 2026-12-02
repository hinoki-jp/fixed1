"""Explicit, player-authored Character Construction mapping records."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.game.character_tokens.grapheme_segmenter import split_graphemes
from src.game.language_evaluation.c2_contracts import (
    ParticleHostAssignment,
    PunctuationMark,
    TileMode,
    TokenOccurrence,
)


class CharacterConstructionError(ValueError):
    """Invalid Character-to-Construction mapping with a stable issue code."""

    def __init__(self, issue_code: str, message: str) -> None:
        super().__init__(message)
        self.issue_code = issue_code


class MappingStatus(str, Enum):
    READY = "READY"
    INCOMPLETE = "INCOMPLETE"


@dataclass(frozen=True)
class CharacterParticleSlot:
    slot_id: str
    allowed_surfaces: tuple[str, ...]
    required: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.slot_id, str) or not self.slot_id.strip():
            raise CharacterConstructionError("PARTICLE_SLOT_UNKNOWN", "slot_id must be non-empty")
        if not isinstance(self.allowed_surfaces, tuple) or not self.allowed_surfaces:
            raise CharacterConstructionError(
                "PARTICLE_NOT_ALLOWED_FOR_SLOT", "allowed_surfaces must be a non-empty tuple"
            )
        if any(not isinstance(x, str) or not x.strip() for x in self.allowed_surfaces):
            raise CharacterConstructionError(
                "PARTICLE_NOT_ALLOWED_FOR_SLOT", "allowed particle surfaces must be non-empty text"
            )
        if len(self.allowed_surfaces) != len(set(self.allowed_surfaces)):
            raise CharacterConstructionError(
                "PARTICLE_NOT_ALLOWED_FOR_SLOT", "allowed particle surfaces must be unique"
            )
        for surface in self.allowed_surfaces:
            try:
                clusters = split_graphemes(surface)
            except ValueError as exc:
                raise CharacterConstructionError(
                    "PARTICLE_NOT_ALLOWED_FOR_SLOT", "particle surface is not valid grapheme text"
                ) from exc
            if any(cluster.isspace() for cluster in clusters):
                raise CharacterConstructionError(
                    "PARTICLE_NOT_ALLOWED_FOR_SLOT", "particle surface cannot contain whitespace"
                )
        if type(self.required) is not bool:
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "required must be bool")


@dataclass(frozen=True)
class CharacterConstructionProfile:
    scenario_id: str
    profile_version: str
    particle_slots: tuple[CharacterParticleSlot, ...] = ()

    def __post_init__(self) -> None:
        for name in ("scenario_id", "profile_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise CharacterConstructionError("ADAPTER_INPUT_INVALID", f"{name} must be non-empty")
        if not isinstance(self.particle_slots, tuple) or any(
            not isinstance(x, CharacterParticleSlot) for x in self.particle_slots
        ):
            raise CharacterConstructionError(
                "ADAPTER_INPUT_INVALID", "particle_slots must contain CharacterParticleSlot records"
            )
        ids = [x.slot_id for x in self.particle_slots]
        if len(ids) != len(set(ids)):
            raise CharacterConstructionError("PARTICLE_SLOT_UNKNOWN", "particle slot IDs must be unique")

    @property
    def slots_by_id(self) -> dict[str, CharacterParticleSlot]:
        return {item.slot_id: item for item in self.particle_slots}


@dataclass(frozen=True)
class LexicalOccurrenceDraft:
    lexical_occurrence_id: str
    character_occurrence_ids: tuple[str, ...]
    source_text_span_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.lexical_occurrence_id, str) or not self.lexical_occurrence_id.strip():
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "lexical_occurrence_id must be non-empty")
        _validate_id_tuple(self.character_occurrence_ids, "lexical character_occurrence_ids")
        if self.source_text_span_id is not None and (
            not isinstance(self.source_text_span_id, str) or not self.source_text_span_id.strip()
        ):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "source_text_span_id must be non-empty")


@dataclass(frozen=True)
class ParticleOccurrenceDraft:
    particle_occurrence_id: str
    character_occurrence_ids: tuple[str, ...]
    slot_id: str
    host_lexical_occurrence_id: str
    source_text_span_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.particle_occurrence_id, str) or not self.particle_occurrence_id.strip():
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "particle_occurrence_id must be non-empty")
        _validate_id_tuple(self.character_occurrence_ids, "particle character_occurrence_ids")
        for name in ("slot_id", "host_lexical_occurrence_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise CharacterConstructionError("ADAPTER_INPUT_INVALID", f"{name} must be non-empty")
        if self.source_text_span_id is not None and (
            not isinstance(self.source_text_span_id, str) or not self.source_text_span_id.strip()
        ):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "source_text_span_id must be non-empty")


@dataclass(frozen=True)
class CharacterConstructionDraft:
    composition_id: str
    composition_revision: int
    scenario_id: str
    lexical_occurrences: tuple[LexicalOccurrenceDraft, ...]
    particle_occurrences: tuple[ParticleOccurrenceDraft, ...]
    construction_order: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("composition_id", "scenario_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise CharacterConstructionError("ADAPTER_INPUT_INVALID", f"{name} must be non-empty")
        if type(self.composition_revision) is not int or self.composition_revision < 0:
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "composition_revision must be non-negative")
        if not isinstance(self.lexical_occurrences, tuple) or any(
            not isinstance(x, LexicalOccurrenceDraft) for x in self.lexical_occurrences
        ):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "lexical_occurrences has invalid records")
        if not isinstance(self.particle_occurrences, tuple) or any(
            not isinstance(x, ParticleOccurrenceDraft) for x in self.particle_occurrences
        ):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "particle_occurrences has invalid records")
        if not isinstance(self.construction_order, tuple) or any(
            not isinstance(x, str) or not x.strip() for x in self.construction_order
        ):
            raise CharacterConstructionError(
                "ADAPTER_INPUT_INVALID", "construction_order must be a tuple of non-empty IDs"
            )
        if len(self.construction_order) != len(set(self.construction_order)):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "construction_order IDs must be unique")
        construction_ids = [
            x.lexical_occurrence_id for x in self.lexical_occurrences
        ] + [x.particle_occurrence_id for x in self.particle_occurrences]
        if len(construction_ids) != len(set(construction_ids)):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "construction occurrence IDs must be unique")


@dataclass(frozen=True)
class CharacterConstructionTrace:
    construction_occurrence_id: str
    kind: str
    character_occurrence_ids: tuple[str, ...]
    character_instance_ids: tuple[str, ...]
    character_definition_ids: tuple[str, ...]
    source_record_ids: tuple[str, ...]
    source_types: tuple[str, ...]
    source_text_span_id: str | None = None


@dataclass(frozen=True)
class CharacterConstructionOutput:
    contract_version: str
    composition_id: str
    composition_revision: int
    scenario_id: str
    composition_mode: str
    profile_version: str
    tile_mode: TileMode
    source_raw_text: str
    constructed_surface_text: str
    source_composition_order: tuple[str, ...]
    construction_order: tuple[str, ...]
    token_occurrences: tuple[TokenOccurrence, ...]
    particle_assignments: tuple[ParticleHostAssignment, ...]
    punctuation: tuple[PunctuationMark, ...]
    missing_required_slot_ids: tuple[str, ...]
    provenance: tuple[CharacterConstructionTrace, ...]

    def __post_init__(self) -> None:
        if self.contract_version != "character-construction-output-v1":
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "unsupported output contract version")
        for name in ("composition_id", "scenario_id", "profile_version"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise CharacterConstructionError("ADAPTER_INPUT_INVALID", f"{name} must be non-empty")
        if type(self.composition_revision) is not int or self.composition_revision < 0:
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "composition_revision must be non-negative")
        if not isinstance(self.composition_mode, str) or self.composition_mode not in {"WORD_FIRST", "SENTENCE_FIRST"}:
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "unsupported composition_mode")
        if not isinstance(self.source_raw_text, str) or not isinstance(self.constructed_surface_text, str):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "source and constructed text must be strings")
        if self.tile_mode is not TileMode.SEPARATE:
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "CT-4 v1 supports SEPARATE TileMode only")
        if not isinstance(self.source_composition_order, tuple) or not isinstance(self.construction_order, tuple):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "order fields must be tuples")
        if any(not isinstance(x, str) or not x.strip() for x in (*self.source_composition_order, *self.construction_order)):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "order fields must contain non-empty IDs")
        if len(self.source_composition_order) != len(set(self.source_composition_order)):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "source composition order IDs must be unique")
        if len(self.construction_order) != len(set(self.construction_order)):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "construction order IDs must be unique")
        if not isinstance(self.token_occurrences, tuple) or any(
            not isinstance(x, TokenOccurrence) for x in self.token_occurrences
        ):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "token_occurrences are invalid")
        if not isinstance(self.particle_assignments, tuple) or any(
            not isinstance(x, ParticleHostAssignment) for x in self.particle_assignments
        ):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "particle_assignments are invalid")
        if not isinstance(self.punctuation, tuple) or any(
            not isinstance(x, PunctuationMark) for x in self.punctuation
        ):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "punctuation is invalid")
        if not isinstance(self.provenance, tuple) or any(
            not isinstance(x, CharacterConstructionTrace) for x in self.provenance
        ):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "provenance is invalid")
        if not isinstance(self.missing_required_slot_ids, tuple) or any(
            not isinstance(x, str) or not x.strip() for x in self.missing_required_slot_ids
        ) or len(self.missing_required_slot_ids) != len(set(self.missing_required_slot_ids)):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "missing_required_slot_ids must be unique non-empty IDs")
        if [x.sequence_index for x in self.token_occurrences] != list(range(len(self.token_occurrences))):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "token occurrence indices must be contiguous")
        token_by_id = {x.occurrence_id: x for x in self.token_occurrences}
        punctuation_by_id = {x.punctuation_id: x for x in self.punctuation}
        if len(token_by_id) != len(self.token_occurrences) or len(punctuation_by_id) != len(self.punctuation):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "construction occurrence IDs must be unique")
        if set(token_by_id) & set(punctuation_by_id):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "token and punctuation IDs must not overlap")
        if set(self.construction_order) != set(token_by_id) | set(punctuation_by_id):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "construction order must cover all output occurrences")
        ordered_tokens = [item for item in self.construction_order if item in token_by_id]
        if ordered_tokens != [item.occurrence_id for item in self.token_occurrences]:
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "token occurrences do not follow Construction Order")
        parts = []
        boundary = 0
        ordinal_by_boundary: dict[int, int] = {}
        for item_id in self.construction_order:
            if item_id in token_by_id:
                parts.append(token_by_id[item_id].text)
                boundary += 1
            else:
                mark = punctuation_by_id[item_id]
                expected_ordinal = ordinal_by_boundary.get(boundary, 0)
                if mark.boundary_index != boundary or mark.ordinal != expected_ordinal:
                    raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "punctuation boundary/ordinal mismatch")
                ordinal_by_boundary[boundary] = expected_ordinal + 1
                parts.append(mark.mark)
        if "".join(parts) != self.constructed_surface_text:
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "constructed surface does not match Construction Order")
        if tuple(x.construction_occurrence_id for x in self.provenance) != self.construction_order:
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "provenance must follow Construction Order")
        assignment_slots = [x.slot_id for x in self.particle_assignments]
        assignment_particles = [x.particle_occurrence_id for x in self.particle_assignments]
        if len(assignment_slots) != len(set(assignment_slots)) or len(assignment_particles) != len(set(assignment_particles)):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "particle assignments must have unique slots and occurrences")
        for assignment in self.particle_assignments:
            particle = token_by_id.get(assignment.particle_occurrence_id)
            host = token_by_id.get(assignment.host_occurrence_id)
            if particle is None or particle.kind.value != "PARTICLE" or particle.text != assignment.particle:
                raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "particle assignment does not resolve to a particle occurrence")
            if host is None or host.kind.value != "LEXICAL":
                raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "particle host must resolve to a lexical occurrence")

    @property
    def requirements_complete(self) -> bool:
        return not self.missing_required_slot_ids


@dataclass(frozen=True)
class CharacterConstructionResult:
    status: MappingStatus
    output: CharacterConstructionOutput | None = None
    missing_character_occurrence_ids: tuple[str, ...] = ()
    issue_codes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.status, MappingStatus):
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "status must be MappingStatus")
        if self.status is MappingStatus.READY:
            if self.output is None or self.missing_character_occurrence_ids or self.issue_codes:
                raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "READY result must contain only output")
        elif self.output is not None:
            raise CharacterConstructionError("ADAPTER_INPUT_INVALID", "INCOMPLETE result cannot contain output")


def _validate_id_tuple(values: tuple[str, ...], field_name: str) -> None:
    if not isinstance(values, tuple) or not values:
        raise CharacterConstructionError("ADAPTER_INPUT_INVALID", f"{field_name} must be a non-empty tuple")
    if any(not isinstance(x, str) or not x.strip() for x in values):
        raise CharacterConstructionError("ADAPTER_INPUT_INVALID", f"{field_name} must contain non-empty IDs")
    if len(values) != len(set(values)):
        raise CharacterConstructionError("ADAPTER_INPUT_INVALID", f"{field_name} must not contain duplicate IDs")

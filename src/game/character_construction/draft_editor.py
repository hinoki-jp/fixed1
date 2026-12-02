"""Immutable editing operations for explicit Character Construction drafts."""
from __future__ import annotations

from dataclasses import replace

from src.game.character_construction.models import (
    CharacterConstructionDraft,
    CharacterConstructionError,
    LexicalOccurrenceDraft,
    ParticleOccurrenceDraft,
)
from src.game.character_tokens.character_models import CharacterCategory
from src.game.character_tokens.composition_models import CompositionOutput


class CharacterConstructionDraftEditor:
    """Edit player-authored role/host/order mappings without changing Composition."""

    def create(self, composition: CompositionOutput) -> CharacterConstructionDraft:
        self._require_composition(composition)
        if composition.scenario_id is None:
            self._fail("ADAPTER_INPUT_INVALID", "Construction Draft requires a Scenario ID")
        return CharacterConstructionDraft(
            composition_id=composition.composition_id,
            composition_revision=composition.composition_revision,
            scenario_id=composition.scenario_id,
            lexical_occurrences=(),
            particle_occurrences=(),
            construction_order=(),
        )

    def rebind_revision(
        self,
        draft: CharacterConstructionDraft,
        composition: CompositionOutput,
    ) -> CharacterConstructionDraft:
        """Preserve an explicit draft across a mode-only Composition revision."""
        if not isinstance(draft, CharacterConstructionDraft):
            raise TypeError("draft must be CharacterConstructionDraft")
        self._require_composition(composition)
        if (
            draft.composition_id != composition.composition_id
            or draft.scenario_id != composition.scenario_id
        ):
            self._fail("ADAPTER_INPUT_INVALID", "draft and Composition identity must match")
        if draft.composition_revision == composition.composition_revision:
            return draft
        if composition.composition_revision != draft.composition_revision + 1:
            self._fail("ADAPTER_INPUT_INVALID", "only the immediately following mode-only revision can be rebound")
        if not composition.provenance:
            self._fail("ADAPTER_INPUT_INVALID", "mode-only revision must have edit provenance")
        last_edit = composition.provenance[-1]
        current_ids = tuple(item.occurrence_id for item in composition.ordered_occurrences)
        if (
            not last_edit.operation.startswith("set_mode:")
            or last_edit.before_order != current_ids
            or last_edit.after_order != current_ids
            or last_edit.affected_occurrence_ids != current_ids
        ):
            self._fail("ADAPTER_INPUT_INVALID", "draft can only be rebound after a mode-only Composition edit")
        rebound = replace(draft, composition_revision=composition.composition_revision)
        self._validate_draft_source(rebound, composition)
        return rebound

    def add_lexical(
        self,
        draft: CharacterConstructionDraft,
        composition: CompositionOutput,
        lexical_occurrence_id: str,
        character_occurrence_ids: tuple[str, ...],
        source_text_span_id: str | None = None,
    ) -> CharacterConstructionDraft:
        self._validate_draft_source(draft, composition)
        self._require_new_id(draft, lexical_occurrence_id)
        self._validate_character_range(
            composition, character_occurrence_ids, draft, source_text_span_id
        )
        item = LexicalOccurrenceDraft(
            lexical_occurrence_id, character_occurrence_ids, source_text_span_id
        )
        return replace(draft, lexical_occurrences=(*draft.lexical_occurrences, item))

    def add_particle(
        self,
        draft: CharacterConstructionDraft,
        composition: CompositionOutput,
        particle_occurrence_id: str,
        character_occurrence_ids: tuple[str, ...],
        slot_id: str,
        host_lexical_occurrence_id: str,
        source_text_span_id: str | None = None,
    ) -> CharacterConstructionDraft:
        self._validate_draft_source(draft, composition)
        self._require_new_id(draft, particle_occurrence_id)
        if host_lexical_occurrence_id not in {
            item.lexical_occurrence_id for item in draft.lexical_occurrences
        }:
            self._fail("PARTICLE_HOST_MISSING", "particle host must reference an existing lexical occurrence")
        if any(item.slot_id == slot_id for item in draft.particle_occurrences):
            self._fail("DUPLICATE_PARTICLE_SLOT", f"particle slot {slot_id!r} is already assigned")
        self._validate_character_range(
            composition, character_occurrence_ids, draft, source_text_span_id
        )
        item = ParticleOccurrenceDraft(
            particle_occurrence_id,
            character_occurrence_ids,
            slot_id,
            host_lexical_occurrence_id,
            source_text_span_id,
        )
        return replace(draft, particle_occurrences=(*draft.particle_occurrences, item))

    def remove_group(
        self,
        draft: CharacterConstructionDraft,
        composition: CompositionOutput,
        construction_occurrence_id: str,
    ) -> CharacterConstructionDraft:
        self._validate_draft_source(draft, composition)
        lexical = tuple(
            item for item in draft.lexical_occurrences
            if item.lexical_occurrence_id != construction_occurrence_id
        )
        particles = tuple(
            item for item in draft.particle_occurrences
            if item.particle_occurrence_id != construction_occurrence_id
        )
        if len(lexical) == len(draft.lexical_occurrences) and len(particles) == len(draft.particle_occurrences):
            self._fail("CHARACTER_OCCURRENCE_UNKNOWN", "unknown construction occurrence ID")
        removed_host_ids = {
            item.lexical_occurrence_id for item in draft.lexical_occurrences
            if item.lexical_occurrence_id == construction_occurrence_id
        }
        if removed_host_ids:
            particles = tuple(
                item for item in particles
                if item.host_lexical_occurrence_id not in removed_host_ids
            )
        surviving_ids = {
            *(item.lexical_occurrence_id for item in lexical),
            *(item.particle_occurrence_id for item in particles),
        }
        order = tuple(
            item for item in draft.construction_order
            if item in surviving_ids or item in composition.punctuation_occurrence_ids
        )
        return replace(
            draft,
            lexical_occurrences=lexical,
            particle_occurrences=particles,
            construction_order=order,
        )

    def set_particle_host(
        self,
        draft: CharacterConstructionDraft,
        composition: CompositionOutput,
        particle_occurrence_id: str,
        host_lexical_occurrence_id: str,
    ) -> CharacterConstructionDraft:
        self._validate_draft_source(draft, composition)
        lexical_ids = {item.lexical_occurrence_id for item in draft.lexical_occurrences}
        if host_lexical_occurrence_id not in lexical_ids:
            self._fail("PARTICLE_HOST_MISSING", "new particle host must reference an existing lexical occurrence")
        found = False
        updated = []
        for item in draft.particle_occurrences:
            if item.particle_occurrence_id == particle_occurrence_id:
                found = True
                updated.append(replace(item, host_lexical_occurrence_id=host_lexical_occurrence_id))
            else:
                updated.append(item)
        if not found:
            self._fail("CHARACTER_OCCURRENCE_UNKNOWN", "unknown particle occurrence ID")
        return replace(draft, particle_occurrences=tuple(updated))

    def set_particle_slot(
        self,
        draft: CharacterConstructionDraft,
        composition: CompositionOutput,
        particle_occurrence_id: str,
        slot_id: str,
    ) -> CharacterConstructionDraft:
        self._validate_draft_source(draft, composition)
        if any(
            item.slot_id == slot_id and item.particle_occurrence_id != particle_occurrence_id
            for item in draft.particle_occurrences
        ):
            self._fail("DUPLICATE_PARTICLE_SLOT", f"particle slot {slot_id!r} is already assigned")
        found = False
        updated = []
        for item in draft.particle_occurrences:
            if item.particle_occurrence_id == particle_occurrence_id:
                found = True
                updated.append(replace(item, slot_id=slot_id))
            else:
                updated.append(item)
        if not found:
            self._fail("CHARACTER_OCCURRENCE_UNKNOWN", "unknown particle occurrence ID")
        return replace(draft, particle_occurrences=tuple(updated))

    def set_construction_order(
        self,
        draft: CharacterConstructionDraft,
        composition: CompositionOutput,
        ordered_construction_ids: tuple[str, ...],
    ) -> CharacterConstructionDraft:
        self._validate_draft_source(draft, composition)
        if not isinstance(ordered_construction_ids, tuple):
            self._fail("ADAPTER_INPUT_INVALID", "ordered_construction_ids must be a tuple")
        allowed = {
            *(item.lexical_occurrence_id for item in draft.lexical_occurrences),
            *(item.particle_occurrence_id for item in draft.particle_occurrences),
            *composition.punctuation_occurrence_ids,
        }
        if any(not isinstance(item, str) or not item.strip() for item in ordered_construction_ids):
            self._fail("ADAPTER_INPUT_INVALID", "construction order IDs must be non-empty strings")
        if len(ordered_construction_ids) != len(set(ordered_construction_ids)):
            self._fail("ADAPTER_INPUT_INVALID", "construction order cannot repeat an ID")
        unknown = set(ordered_construction_ids) - allowed
        if unknown:
            self._fail("ADAPTER_INPUT_INVALID", f"unknown construction order IDs: {sorted(unknown)}")
        # A subset is allowed while the player is still arranging the draft.
        return replace(draft, construction_order=ordered_construction_ids)

    def _validate_character_range(
        self,
        composition: CompositionOutput,
        occurrence_ids: tuple[str, ...],
        draft: CharacterConstructionDraft,
        source_text_span_id: str | None,
    ) -> None:
        if not isinstance(occurrence_ids, tuple) or not occurrence_ids:
            self._fail("ADAPTER_INPUT_INVALID", "character_occurrence_ids must be a non-empty tuple")
        if len(occurrence_ids) != len(set(occurrence_ids)):
            self._fail("CHARACTER_OCCURRENCE_DUPLICATED", "a group cannot repeat a Character Occurrence")
        by_id = {item.occurrence_id: item for item in composition.ordered_occurrences}
        if any(item not in by_id for item in occurrence_ids):
            self._fail("CHARACTER_OCCURRENCE_UNKNOWN", "group references an unknown Character Occurrence")
        positions = {item.occurrence_id: index for index, item in enumerate(composition.ordered_occurrences)}
        indices = [positions[item] for item in occurrence_ids]
        if indices != list(range(indices[0], indices[0] + len(indices))):
            self._fail("CHARACTER_RANGE_NOT_CONTIGUOUS", "group must be contiguous in source Composition order")
        if any(by_id[item].category is CharacterCategory.PUNCTUATION for item in occurrence_ids):
            self._fail("PUNCTUATION_BOUNDARY_INVALID", "punctuation must remain a standalone construction item")
        already_used = {
            item for group in (*draft.lexical_occurrences, *draft.particle_occurrences)
            for item in group.character_occurrence_ids
        }
        if any(item in already_used for item in occurrence_ids):
            self._fail("CHARACTER_RANGE_OVERLAP", "Character Occurrence is already assigned to another group")
        if source_text_span_id is not None:
            span = next(
                (item for item in composition.text_spans if item.text_span_id == source_text_span_id),
                None,
            )
            if span is None or span.occurrence_ids != occurrence_ids:
                self._fail("ADAPTER_INPUT_INVALID", "source Text Span must exactly match the explicit character range")

    @staticmethod
    def _validate_draft_source(
        draft: CharacterConstructionDraft,
        composition: CompositionOutput,
    ) -> None:
        if not isinstance(draft, CharacterConstructionDraft):
            raise TypeError("draft must be CharacterConstructionDraft")
        if not isinstance(composition, CompositionOutput):
            raise TypeError("composition must be CompositionOutput")
        if (
            draft.composition_id != composition.composition_id
            or draft.composition_revision != composition.composition_revision
            or draft.scenario_id != composition.scenario_id
        ):
            CharacterConstructionDraftEditor._fail(
                "ADAPTER_INPUT_INVALID", "draft must target the exact Composition ID, revision, and Scenario"
            )

    @staticmethod
    def _require_composition(composition: CompositionOutput) -> None:
        if not isinstance(composition, CompositionOutput):
            raise TypeError("composition must be CompositionOutput")

    @staticmethod
    def _require_new_id(draft: CharacterConstructionDraft, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            CharacterConstructionDraftEditor._fail("ADAPTER_INPUT_INVALID", "construction occurrence ID must be non-empty")
        used = {
            *(item.lexical_occurrence_id for item in draft.lexical_occurrences),
            *(item.particle_occurrence_id for item in draft.particle_occurrences),
        }
        if value in used:
            CharacterConstructionDraftEditor._fail("ADAPTER_INPUT_INVALID", "construction occurrence ID already exists")

    @staticmethod
    def _fail(issue_code: str, message: str) -> None:
        raise CharacterConstructionError(issue_code, message)

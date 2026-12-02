"""Pure adapter from Character Composition to explicit S5 construction components."""
from __future__ import annotations

from collections.abc import Mapping

from src.game.character_tokens.character_models import (
    CharacterDefinition,
    CharacterSourceRecord,
    TokenSourceType,
)
from src.game.character_tokens.composition_models import CompositionOutput
from src.game.language_evaluation.c2_contracts import (
    ParticleHostAssignment,
    PunctuationMark,
    TileMode,
    TokenKind,
    TokenOccurrence,
)
from src.game.character_construction.models import (
    CharacterConstructionDraft,
    CharacterConstructionError,
    CharacterConstructionOutput,
    CharacterConstructionProfile,
    CharacterConstructionResult,
    CharacterConstructionTrace,
    LexicalOccurrenceDraft,
    MappingStatus,
    ParticleOccurrenceDraft,
)


class CharacterConstructionAdapter:
    """Map explicit character ranges and roles; never infer words or particle hosts."""

    def build(
        self,
        composition: CompositionOutput,
        draft: CharacterConstructionDraft,
        profile: CharacterConstructionProfile,
        definitions: Mapping[str, CharacterDefinition],
        source_records: Mapping[str, CharacterSourceRecord],
    ) -> CharacterConstructionResult:
        if not isinstance(composition, CompositionOutput):
            self._fail("ADAPTER_INPUT_INVALID", "composition must be CompositionOutput")
        if not isinstance(draft, CharacterConstructionDraft):
            self._fail("ADAPTER_INPUT_INVALID", "draft must be CharacterConstructionDraft")
        if not isinstance(profile, CharacterConstructionProfile):
            self._fail("ADAPTER_INPUT_INVALID", "profile must be CharacterConstructionProfile")
        if not isinstance(definitions, Mapping) or not isinstance(source_records, Mapping):
            self._fail("ADAPTER_INPUT_INVALID", "definitions and source_records must be mappings")
        if (
            draft.composition_id != composition.composition_id
            or draft.composition_revision != composition.composition_revision
            or draft.scenario_id != composition.scenario_id
            or profile.scenario_id != composition.scenario_id
        ):
            self._fail("ADAPTER_INPUT_INVALID", "Composition, draft, and profile identities must match")
        if composition.scenario_id is None:
            self._fail("ADAPTER_INPUT_INVALID", "Character Construction requires a Scenario ID")

        occurrences = composition.ordered_occurrences
        by_id = {item.occurrence_id: item for item in occurrences}
        positions = {item.occurrence_id: index for index, item in enumerate(occurrences)}
        punctuation_ids = tuple(
            item.occurrence_id for item in occurrences
            if item.category.value == "PUNCTUATION"
        )
        if punctuation_ids != composition.punctuation_occurrence_ids:
            self._fail("ADAPTER_INPUT_INVALID", "punctuation occurrence references disagree with source occurrences")

        for item in occurrences:
            definition = definitions.get(item.character_definition_id)
            source = source_records.get(item.source_record_id)
            if not isinstance(definition, CharacterDefinition) or not isinstance(source, CharacterSourceRecord):
                self._fail("SCENARIO_SOURCE_MISMATCH", f"missing definition/source for {item.occurrence_id}")
            if (
                definition.character_definition_id != item.character_definition_id
                or definition.surface != item.surface
                or definition.category is not item.category
                or source.character_definition_id != item.character_definition_id
                or source.scenario_id != composition.scenario_id
            ):
                self._fail("SCENARIO_SOURCE_MISMATCH", f"source identity mismatch for {item.occurrence_id}")

        lexical_by_id = {x.lexical_occurrence_id: x for x in draft.lexical_occurrences}
        particle_by_id = {x.particle_occurrence_id: x for x in draft.particle_occurrences}
        if len(lexical_by_id) != len(draft.lexical_occurrences) or len(particle_by_id) != len(draft.particle_occurrences):
            self._fail("ADAPTER_INPUT_INVALID", "construction occurrence IDs must be unique")
        if set(lexical_by_id) & set(particle_by_id):
            self._fail("ADAPTER_INPUT_INVALID", "lexical and particle occurrence IDs must not overlap")

        assigned: dict[str, str] = {}
        surfaces: dict[str, str] = {}
        group_drafts: dict[str, LexicalOccurrenceDraft | ParticleOccurrenceDraft] = {}
        for lexical in draft.lexical_occurrences:
            surface = self._validate_group(
                lexical.lexical_occurrence_id, lexical.character_occurrence_ids,
                lexical.source_text_span_id, composition, by_id, positions, require_punctuation=False,
            )
            self._assign_group(lexical.lexical_occurrence_id, lexical.character_occurrence_ids, assigned)
            surfaces[lexical.lexical_occurrence_id] = surface
            group_drafts[lexical.lexical_occurrence_id] = lexical

        slots = profile.slots_by_id
        used_slot_ids: set[str] = set()
        for particle in draft.particle_occurrences:
            surface = self._validate_group(
                particle.particle_occurrence_id, particle.character_occurrence_ids,
                particle.source_text_span_id, composition, by_id, positions, require_punctuation=False,
            )
            if particle.slot_id not in slots:
                self._fail("PARTICLE_SLOT_UNKNOWN", f"unknown particle slot {particle.slot_id!r}")
            if particle.slot_id in used_slot_ids:
                self._fail("DUPLICATE_PARTICLE_SLOT", f"particle slot {particle.slot_id!r} is used more than once")
            if surface not in slots[particle.slot_id].allowed_surfaces:
                self._fail("PARTICLE_NOT_ALLOWED_FOR_SLOT", f"{surface!r} is not allowed for slot {particle.slot_id!r}")
            if particle.host_lexical_occurrence_id not in lexical_by_id:
                self._fail("PARTICLE_HOST_MISSING", f"unknown lexical host {particle.host_lexical_occurrence_id!r}")
            used_slot_ids.add(particle.slot_id)
            self._assign_group(particle.particle_occurrence_id, particle.character_occurrence_ids, assigned)
            surfaces[particle.particle_occurrence_id] = surface
            group_drafts[particle.particle_occurrence_id] = particle

        for item in occurrences:
            if item.category.value == "PUNCTUATION" and item.occurrence_id in assigned:
                self._fail("PUNCTUATION_BOUNDARY_INVALID", "punctuation cannot be inside a lexical or particle group")

        missing_chars = tuple(
            item.occurrence_id for item in occurrences
            if item.category.value != "PUNCTUATION" and item.occurrence_id not in assigned
        )
        expected_order_ids = set(group_drafts) | set(punctuation_ids)
        supplied_order_ids = set(draft.construction_order)
        if len(draft.construction_order) != len(supplied_order_ids):
            self._fail("ADAPTER_INPUT_INVALID", "construction_order contains duplicate IDs")
        unknown_order_ids = supplied_order_ids - expected_order_ids
        if unknown_order_ids:
            self._fail("ADAPTER_INPUT_INVALID", f"construction_order contains unknown IDs: {sorted(unknown_order_ids)}")
        missing_order_ids = expected_order_ids - supplied_order_ids
        if missing_chars or missing_order_ids or not draft.lexical_occurrences:
            missing_from_order: list[str] = []
            for item_id in sorted(missing_order_ids):
                if item_id in group_drafts:
                    missing_from_order.extend(group_drafts[item_id].character_occurrence_ids)
                elif item_id in punctuation_ids:
                    missing_from_order.append(item_id)
            missing = tuple(dict.fromkeys((*missing_chars, *missing_from_order)))
            codes = []
            if missing_chars:
                codes.append("CHARACTER_OCCURRENCE_UNMAPPED")
            if missing_order_ids:
                codes.append("CONSTRUCTION_ORDER_INCOMPLETE")
            if not draft.lexical_occurrences:
                codes.append("LEXICAL_OCCURRENCE_REQUIRED")
            return CharacterConstructionResult(
                status=MappingStatus.INCOMPLETE,
                missing_character_occurrence_ids=missing,
                issue_codes=tuple(codes),
            )

        if set(assigned) != {
            item.occurrence_id for item in occurrences if item.category.value != "PUNCTUATION"
        }:
            self._fail("ADAPTER_INPUT_INVALID", "construction mapping does not cover source characters exactly once")

        token_occurrences: list[TokenOccurrence] = []
        particle_assignments: list[ParticleHostAssignment] = []
        punctuation: list[PunctuationMark] = []
        trace: list[CharacterConstructionTrace] = []
        boundary_index = 0
        ordinal_by_boundary: dict[int, int] = {}
        constructed_parts: list[str] = []

        for construction_id in draft.construction_order:
            if construction_id in punctuation_ids:
                occurrence = by_id[construction_id]
                ordinal = ordinal_by_boundary.get(boundary_index, 0)
                punctuation.append(PunctuationMark(
                    punctuation_id=construction_id,
                    boundary_index=boundary_index,
                    ordinal=ordinal,
                    mark=occurrence.surface,
                ))
                ordinal_by_boundary[boundary_index] = ordinal + 1
                constructed_parts.append(occurrence.surface)
                trace.append(self._trace(construction_id, "PUNCTUATION", (construction_id,), None, by_id, source_records))
                continue

            group = group_drafts[construction_id]
            surface = surfaces[construction_id]
            if construction_id in lexical_by_id:
                token_occurrences.append(TokenOccurrence(
                    occurrence_id=construction_id,
                    sequence_index=len(token_occurrences),
                    text=surface,
                    lexical_key=surface,
                    kind=TokenKind.LEXICAL,
                ))
                kind = "LEXICAL"
            else:
                particle = particle_by_id[construction_id]
                particle_assignments.append(ParticleHostAssignment(
                    slot_id=particle.slot_id,
                    particle_occurrence_id=construction_id,
                    particle=surface,
                    host_occurrence_id=particle.host_lexical_occurrence_id,
                ))
                token_occurrences.append(TokenOccurrence(
                    occurrence_id=construction_id,
                    sequence_index=len(token_occurrences),
                    text=surface,
                    lexical_key=surface,
                    kind=TokenKind.PARTICLE,
                ))
                kind = "PARTICLE"
            constructed_parts.append(surface)
            trace.append(self._trace(
                construction_id, kind, group.character_occurrence_ids,
                group.source_text_span_id, by_id, source_records,
            ))
            boundary_index += 1

        missing_required_slots = tuple(
            slot.slot_id for slot in profile.particle_slots
            if slot.required and slot.slot_id not in used_slot_ids
        )
        output = CharacterConstructionOutput(
            contract_version="character-construction-output-v1",
            composition_id=composition.composition_id,
            composition_revision=composition.composition_revision,
            scenario_id=composition.scenario_id,
            composition_mode=composition.composition_mode.value,
            profile_version=profile.profile_version,
            tile_mode=TileMode.SEPARATE,
            source_raw_text=composition.raw_text,
            constructed_surface_text="".join(constructed_parts),
            source_composition_order=tuple(item.occurrence_id for item in composition.ordered_occurrences),
            construction_order=draft.construction_order,
            token_occurrences=tuple(token_occurrences),
            particle_assignments=tuple(particle_assignments),
            punctuation=tuple(punctuation),
            missing_required_slot_ids=missing_required_slots,
            provenance=tuple(trace),
        )
        return CharacterConstructionResult(status=MappingStatus.READY, output=output)

    def _validate_group(
        self,
        group_id: str,
        occurrence_ids: tuple[str, ...],
        source_span_id: str | None,
        composition: CompositionOutput,
        by_id: dict,
        positions: dict[str, int],
        *,
        require_punctuation: bool,
    ) -> str:
        if any(item not in by_id for item in occurrence_ids):
            self._fail("CHARACTER_OCCURRENCE_UNKNOWN", f"group {group_id!r} references an unknown Character Occurrence")
        indices = [positions[item] for item in occurrence_ids]
        if indices != list(range(indices[0], indices[0] + len(indices))):
            self._fail("CHARACTER_RANGE_NOT_CONTIGUOUS", f"group {group_id!r} is not contiguous in Composition Order")
        surfaces = []
        for occurrence_id in occurrence_ids:
            occurrence = by_id[occurrence_id]
            is_punctuation = occurrence.category.value == "PUNCTUATION"
            if is_punctuation != require_punctuation:
                self._fail("PUNCTUATION_BOUNDARY_INVALID", "punctuation must remain a standalone construction occurrence")
            surfaces.append(occurrence.surface)
        if source_span_id is not None:
            span = next((x for x in composition.text_spans if x.text_span_id == source_span_id), None)
            if span is None or span.occurrence_ids != occurrence_ids:
                self._fail("ADAPTER_INPUT_INVALID", f"source Text Span {source_span_id!r} does not match the explicit group")
        return "".join(surfaces)

    @staticmethod
    def _assign_group(group_id: str, occurrence_ids: tuple[str, ...], assigned: dict[str, str]) -> None:
        for occurrence_id in occurrence_ids:
            if occurrence_id in assigned:
                CharacterConstructionAdapter._fail(
                    "CHARACTER_RANGE_OVERLAP",
                    f"Character Occurrence {occurrence_id!r} is already assigned to {assigned[occurrence_id]!r}",
                )
            assigned[occurrence_id] = group_id

    @staticmethod
    def _trace(
        construction_id: str,
        kind: str,
        occurrence_ids: tuple[str, ...],
        span_id: str | None,
        by_id: dict,
        source_records: Mapping[str, CharacterSourceRecord],
    ) -> CharacterConstructionTrace:
        items = tuple(by_id[item] for item in occurrence_ids)
        sources = tuple(source_records[item.source_record_id] for item in items)
        return CharacterConstructionTrace(
            construction_occurrence_id=construction_id,
            kind=kind,
            character_occurrence_ids=occurrence_ids,
            character_instance_ids=tuple(item.character_instance_id for item in items),
            character_definition_ids=tuple(item.character_definition_id for item in items),
            source_record_ids=tuple(item.source_record_id for item in items),
            source_types=tuple(source.source_type.value for source in sources),
            source_text_span_id=span_id,
        )

    @staticmethod
    def _fail(issue_code: str, message: str) -> None:
        raise CharacterConstructionError(issue_code, message)

"""Pure operations for editing Character Compositions and Inventory reservations."""
from __future__ import annotations

from dataclasses import replace

from src.game.character_tokens.character_models import (
    CharacterDefinition,
    CharacterInstance,
    CharacterSourceRecord,
    InventoryStatus,
)
from src.game.character_tokens.composition_models import (
    COMPOSITION_OUTPUT_CONTRACT_VERSION,
    CharacterCompositionError,
    CharacterOccurrence,
    Composition,
    CompositionEdit,
    CompositionMode,
    CompositionOutput,
    TextSpan,
)
from src.game.character_tokens.inventory import CharacterInventory, CharacterInventoryError


class CompositionEngineError(ValueError):
    """Invalid Character Composition operation."""


class CharacterCompositionEngine:
    """Create and edit compositions without assigning linguistic roles."""

    def start(
        self,
        composition_id: str,
        mode: CompositionMode,
        *,
        scenario_id: str | None = None,
    ) -> Composition:
        try:
            return Composition(composition_id, mode, scenario_id=scenario_id)
        except CharacterCompositionError as exc:
            raise CompositionEngineError(str(exc)) from exc

    def select_instance(
        self,
        composition: Composition,
        inventory: CharacterInventory,
        character_instance_id: str,
        definition: CharacterDefinition,
        source_record: CharacterSourceRecord,
        occurrence_id: str,
    ) -> tuple[Composition, CharacterInventory]:
        self._require_composition(composition)
        self._require_inventory(inventory)
        if not isinstance(definition, CharacterDefinition):
            raise TypeError("definition must be a CharacterDefinition")
        if not isinstance(source_record, CharacterSourceRecord):
            raise TypeError("source_record must be a CharacterSourceRecord")
        instance = inventory.get(character_instance_id)
        if instance is None:
            raise CompositionEngineError("unknown character_instance_id")
        if instance.character_definition_id != definition.character_definition_id:
            raise CompositionEngineError("Character Instance and Definition do not match")
        if (
            instance.source_record_id != source_record.source_record_id
            or source_record.character_definition_id != definition.character_definition_id
        ):
            raise CompositionEngineError("Character Instance, Source Record, and Definition do not match")
        if instance.lifecycle_status is not InventoryStatus.AVAILABLE:
            raise CompositionEngineError("only AVAILABLE Character Instances can be selected")
        if any(item.character_instance_id == character_instance_id for item in composition.occurrences):
            raise CompositionEngineError("Character Instance is already used in this Composition")
        occurrence = CharacterOccurrence(
            occurrence_id=occurrence_id,
            composition_id=composition.composition_id,
            character_instance_id=instance.character_instance_id,
            character_definition_id=definition.character_definition_id,
            source_record_id=instance.source_record_id,
            surface=definition.surface,
            category=definition.category,
            sequence_index=len(composition.occurrences),
        )
        if occurrence_id in composition.ordered_occurrence_ids:
            raise CompositionEngineError("occurrence_id already exists")
        next_inventory = inventory.reserve(character_instance_id, composition.composition_id)
        next_composition = self._evolve(
            composition,
            "select_instance",
            (occurrence_id,),
            occurrences=(*composition.occurrences, occurrence),
        )
        return next_composition, next_inventory

    def remove_occurrence(
        self,
        composition: Composition,
        inventory: CharacterInventory,
        occurrence_id: str,
    ) -> tuple[Composition, CharacterInventory]:
        self._require_composition(composition)
        self._require_inventory(inventory)
        target = next((item for item in composition.occurrences if item.occurrence_id == occurrence_id), None)
        if target is None:
            raise CompositionEngineError("unknown occurrence_id")
        remaining = tuple(item for item in composition.occurrences if item.occurrence_id != occurrence_id)
        resequenced = tuple(replace(item, sequence_index=index) for index, item in enumerate(remaining))
        spans = []
        for span in composition.text_spans:
            ids = tuple(item for item in span.occurrence_ids if item != occurrence_id)
            if ids:
                spans.append(TextSpan(span.text_span_id, span.composition_id, ids))
        next_inventory = inventory.release(target.character_instance_id, composition.composition_id)
        next_composition = self._evolve(
            composition,
            "remove_occurrence",
            (occurrence_id,),
            occurrences=resequenced,
            text_spans=tuple(spans),
        )
        return next_composition, next_inventory

    def clear(
        self,
        composition: Composition,
        inventory: CharacterInventory,
    ) -> tuple[Composition, CharacterInventory]:
        self._require_composition(composition)
        self._require_inventory(inventory)
        if composition.is_empty:
            return composition, inventory
        next_inventory = inventory
        for occurrence in composition.occurrences:
            next_inventory = next_inventory.release(
                occurrence.character_instance_id, composition.composition_id
            )
        next_composition = self._evolve(
            composition,
            "clear",
            composition.ordered_occurrence_ids,
            occurrences=(),
            text_spans=(),
        )
        return next_composition, next_inventory

    def reorder_occurrences(
        self,
        composition: Composition,
        ordered_occurrence_ids: tuple[str, ...],
    ) -> Composition:
        self._require_composition(composition)
        if not isinstance(ordered_occurrence_ids, tuple):
            raise CompositionEngineError("ordered_occurrence_ids must be a tuple")
        current_ids = composition.ordered_occurrence_ids
        if len(ordered_occurrence_ids) != len(current_ids) or set(ordered_occurrence_ids) != set(current_ids):
            raise CompositionEngineError("reorder must contain every occurrence exactly once")
        by_id = {item.occurrence_id: item for item in composition.occurrences}
        reordered = tuple(
            replace(by_id[occurrence_id], sequence_index=index)
            for index, occurrence_id in enumerate(ordered_occurrence_ids)
        )
        new_positions = {item.occurrence_id: index for index, item in enumerate(reordered)}
        reordered_spans = tuple(
            TextSpan(
                span.text_span_id,
                span.composition_id,
                tuple(sorted(span.occurrence_ids, key=new_positions.__getitem__)),
            )
            for span in composition.text_spans
        )
        return self._evolve(
            composition,
            "reorder_occurrences",
            ordered_occurrence_ids,
            occurrences=reordered,
            text_spans=reordered_spans,
        )

    def create_span(
        self,
        composition: Composition,
        text_span_id: str,
        occurrence_ids: tuple[str, ...],
    ) -> Composition:
        self._require_composition(composition)
        if any(span.text_span_id == text_span_id for span in composition.text_spans):
            raise CompositionEngineError("text_span_id already exists")
        self._require_contiguous_occurrences(composition, occurrence_ids)
        claimed = {item for span in composition.text_spans for item in span.occurrence_ids}
        if any(item in claimed for item in occurrence_ids):
            raise CompositionEngineError("one or more occurrences already belong to a Text Span")
        span = TextSpan(text_span_id, composition.composition_id, occurrence_ids)
        return self._evolve(
            composition,
            "create_span",
            occurrence_ids,
            text_spans=(*composition.text_spans, span),
        )

    def split_span(
        self,
        composition: Composition,
        text_span_id: str,
        split_after: int,
        new_text_span_id: str,
    ) -> Composition:
        self._require_composition(composition)
        span = self._get_span(composition, text_span_id)
        if type(split_after) is not int or not 1 <= split_after < len(span.occurrence_ids):
            raise CompositionEngineError("split_after must split the span into two non-empty parts")
        if any(item.text_span_id == new_text_span_id for item in composition.text_spans):
            raise CompositionEngineError("new_text_span_id already exists")
        first = TextSpan(span.text_span_id, composition.composition_id, span.occurrence_ids[:split_after])
        second = TextSpan(new_text_span_id, composition.composition_id, span.occurrence_ids[split_after:])
        spans = tuple(item for item in composition.text_spans if item.text_span_id != text_span_id)
        spans = (*spans, first, second)
        return self._evolve(
            composition,
            "split_span",
            span.occurrence_ids,
            text_spans=spans,
        )

    def merge_spans(
        self,
        composition: Composition,
        left_text_span_id: str,
        right_text_span_id: str,
        merged_text_span_id: str,
    ) -> Composition:
        self._require_composition(composition)
        left = self._get_span(composition, left_text_span_id)
        right = self._get_span(composition, right_text_span_id)
        if left_text_span_id == right_text_span_id:
            raise CompositionEngineError("cannot merge a Text Span with itself")
        if any(item.text_span_id == merged_text_span_id for item in composition.text_spans):
            raise CompositionEngineError("merged_text_span_id already exists")
        positions = {item.occurrence_id: index for index, item in enumerate(composition.occurrences)}
        left_positions = [positions[item] for item in left.occurrence_ids]
        right_positions = [positions[item] for item in right.occurrence_ids]
        if max(left_positions) + 1 != min(right_positions):
            raise CompositionEngineError("Text Spans must be adjacent and in left-to-right order")
        merged = TextSpan(
            merged_text_span_id,
            composition.composition_id,
            (*left.occurrence_ids, *right.occurrence_ids),
        )
        spans = tuple(
            item for item in composition.text_spans
            if item.text_span_id not in (left_text_span_id, right_text_span_id)
        )
        return self._evolve(
            composition,
            "merge_spans",
            merged.occurrence_ids,
            text_spans=(*spans, merged),
        )

    def ungroup_span(self, composition: Composition, text_span_id: str) -> Composition:
        self._require_composition(composition)
        span = self._get_span(composition, text_span_id)
        spans = tuple(item for item in composition.text_spans if item.text_span_id != text_span_id)
        return self._evolve(
            composition,
            "ungroup_span",
            span.occurrence_ids,
            text_spans=spans,
        )

    def set_mode(self, composition: Composition, mode: CompositionMode) -> Composition:
        self._require_composition(composition)
        if not isinstance(mode, CompositionMode):
            raise CompositionEngineError("mode must be a CompositionMode")
        if mode is composition.mode:
            return composition
        return self._evolve(
            composition,
            f"set_mode:{composition.mode.value}->{mode.value}",
            composition.ordered_occurrence_ids,
            mode=mode,
        )

    def to_output(self, composition: Composition) -> CompositionOutput:
        self._require_composition(composition)
        punctuation_ids = tuple(
            item.occurrence_id for item in composition.occurrences
            if item.category.value == "PUNCTUATION"
        )
        return CompositionOutput(
            contract_version=COMPOSITION_OUTPUT_CONTRACT_VERSION,
            composition_id=composition.composition_id,
            composition_revision=composition.revision,
            scenario_id=composition.scenario_id,
            composition_mode=composition.mode,
            ordered_occurrences=composition.occurrences,
            text_spans=composition.text_spans,
            raw_text=composition.raw_text,
            punctuation_occurrence_ids=punctuation_ids,
            provenance=composition.history,
        )

    @staticmethod
    def _evolve(
        composition: Composition,
        operation: str,
        affected_ids: tuple[str, ...],
        *,
        occurrences: tuple[CharacterOccurrence, ...] | None = None,
        text_spans: tuple[TextSpan, ...] | None = None,
        mode: CompositionMode | None = None,
    ) -> Composition:
        next_occurrences = composition.occurrences if occurrences is None else occurrences
        next_spans = composition.text_spans if text_spans is None else text_spans
        next_mode = composition.mode if mode is None else mode
        next_revision = composition.revision + 1
        edit = CompositionEdit(
            revision=next_revision,
            operation=operation,
            affected_occurrence_ids=affected_ids,
            before_order=composition.ordered_occurrence_ids,
            after_order=tuple(item.occurrence_id for item in next_occurrences),
        )
        try:
            return Composition(
                composition_id=composition.composition_id,
                mode=next_mode,
                occurrences=next_occurrences,
                text_spans=next_spans,
                revision=next_revision,
                history=(*composition.history, edit),
                scenario_id=composition.scenario_id,
            )
        except CharacterCompositionError as exc:
            raise CompositionEngineError(str(exc)) from exc

    @staticmethod
    def _require_composition(composition: Composition) -> None:
        if not isinstance(composition, Composition):
            raise TypeError("composition must be a Composition")

    @staticmethod
    def _require_inventory(inventory: CharacterInventory) -> None:
        if not isinstance(inventory, CharacterInventory):
            raise TypeError("inventory must be a CharacterInventory")

    @staticmethod
    def _get_span(composition: Composition, text_span_id: str) -> TextSpan:
        span = next((item for item in composition.text_spans if item.text_span_id == text_span_id), None)
        if span is None:
            raise CompositionEngineError("unknown text_span_id")
        return span

    @staticmethod
    def _require_contiguous_occurrences(
        composition: Composition,
        occurrence_ids: tuple[str, ...],
    ) -> None:
        if not isinstance(occurrence_ids, tuple) or not occurrence_ids:
            raise CompositionEngineError("occurrence_ids must be a non-empty tuple")
        positions = {item.occurrence_id: index for index, item in enumerate(composition.occurrences)}
        if any(item not in positions for item in occurrence_ids):
            raise CompositionEngineError("Text Span references an unknown occurrence")
        indices = [positions[item] for item in occurrence_ids]
        if indices != list(range(indices[0], indices[0] + len(indices))):
            raise CompositionEngineError("Text Span must use contiguous occurrences in current order")

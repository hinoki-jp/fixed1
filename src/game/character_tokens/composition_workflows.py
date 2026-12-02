"""Mode-specific workflows over the shared Character Composition model.

This module gives Word-first and Sentence-first distinct editing operations while
keeping one Composition model and one Composition Output Contract.
"""
from __future__ import annotations

from src.game.character_tokens.composition_engine import (
    CharacterCompositionEngine,
    CompositionEngineError,
)
from src.game.character_tokens.composition_models import (
    Composition,
    CompositionMode,
    CompositionOutput,
)


class CompositionWorkflowError(ValueError):
    """Raised when an operation does not belong to the active composition mode."""


class CharacterCompositionWorkflow:
    """Mode-aware use-case facade; contains no linguistic or UI logic."""

    def __init__(self, engine: CharacterCompositionEngine | None = None) -> None:
        self._engine = engine or CharacterCompositionEngine()

    def reorder_sentence_characters(
        self,
        composition: Composition,
        ordered_occurrence_ids: tuple[str, ...],
    ) -> Composition:
        """Sentence-first: arrange individual character occurrences directly."""
        self._require_mode(composition, CompositionMode.SENTENCE_FIRST)
        try:
            return self._engine.reorder_occurrences(composition, ordered_occurrence_ids)
        except CompositionEngineError as exc:
            raise CompositionWorkflowError(str(exc)) from exc

    def reorder_word_characters(
        self,
        composition: Composition,
        ordered_occurrence_ids: tuple[str, ...],
    ) -> Composition:
        """Word-first: arrange characters while preserving the order of existing spans.

        Before any spans exist, this arranges characters into prospective groups.
        Once spans exist, characters may be reordered within their own span, but
        moving whole groups is handled by reorder_word_spans().
        """
        self._require_mode(composition, CompositionMode.WORD_FIRST)
        self._require_id_tuple(ordered_occurrence_ids, "ordered_occurrence_ids")
        current_ids = composition.ordered_occurrence_ids
        if len(ordered_occurrence_ids) != len(current_ids) or set(ordered_occurrence_ids) != set(current_ids):
            raise CompositionWorkflowError("reorder must contain every occurrence exactly once")

        if composition.text_spans:
            current_positions = {
                item.occurrence_id: index
                for index, item in enumerate(composition.occurrences)
            }
            next_positions = {
                occurrence_id: index
                for index, occurrence_id in enumerate(ordered_occurrence_ids)
            }
            current_span_order = tuple(
                span.text_span_id
                for span in sorted(
                    composition.text_spans,
                    key=lambda span: min(current_positions[item] for item in span.occurrence_ids),
                )
            )
            next_span_order = tuple(
                span.text_span_id
                for span in sorted(
                    composition.text_spans,
                    key=lambda span: min(next_positions[item] for item in span.occurrence_ids),
                )
            )
            if next_span_order != current_span_order:
                raise CompositionWorkflowError(
                    "Word-first character rearrangement cannot reorder whole Text Spans; use reorder_word_spans"
                )

        try:
            return self._engine.reorder_occurrences(composition, ordered_occurrence_ids)
        except CompositionEngineError as exc:
            raise CompositionWorkflowError(str(exc)) from exc

    def reorder_word_spans(
        self,
        composition: Composition,
        ordered_text_span_ids: tuple[str, ...],
    ) -> Composition:
        """Word-first: arrange completed Text Spans as sentence-level units.

        Every occurrence must belong to exactly one span. Single-character spans
        are valid and let particles/punctuation remain explicit without assigning
        them linguistic roles.
        """
        self._require_mode(composition, CompositionMode.WORD_FIRST)
        self._require_id_tuple(ordered_text_span_ids, "ordered_text_span_ids")
        if composition.is_empty and not composition.text_spans and not ordered_text_span_ids:
            return composition
        spans_by_id = {span.text_span_id: span for span in composition.text_spans}
        if (
            len(ordered_text_span_ids) != len(spans_by_id)
            or set(ordered_text_span_ids) != set(spans_by_id)
        ):
            raise CompositionWorkflowError(
                "span order must contain every existing Text Span exactly once"
            )
        flattened = tuple(
            occurrence_id
            for span_id in ordered_text_span_ids
            for occurrence_id in spans_by_id[span_id].occurrence_ids
        )
        if len(flattened) != len(composition.occurrences) or set(flattened) != set(
            composition.ordered_occurrence_ids
        ):
            raise CompositionWorkflowError(
                "Word-first span ordering requires every occurrence to belong to exactly one Text Span"
            )
        try:
            return self._engine.reorder_occurrences(composition, flattened)
        except CompositionEngineError as exc:
            raise CompositionWorkflowError(str(exc)) from exc

    def switch_mode(
        self,
        composition: Composition,
        target_mode: CompositionMode,
    ) -> Composition:
        """Switch modes without changing occurrence identity, text, or span membership."""
        try:
            return self._engine.set_mode(composition, target_mode)
        except CompositionEngineError as exc:
            raise CompositionWorkflowError(str(exc)) from exc

    def to_output(self, composition: Composition) -> CompositionOutput:
        """Emit the same versioned output envelope for either composition mode."""
        try:
            return self._engine.to_output(composition)
        except CompositionEngineError as exc:
            raise CompositionWorkflowError(str(exc)) from exc

    @staticmethod
    def _require_id_tuple(values: tuple[str, ...], field_name: str) -> None:
        if not isinstance(values, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in values
        ):
            raise CompositionWorkflowError(
                f"{field_name} must be a tuple of non-empty string IDs"
            )

    @staticmethod
    def _require_mode(composition: Composition, required: CompositionMode) -> None:
        if not isinstance(composition, Composition):
            raise TypeError("composition must be a Composition")
        if composition.mode is not required:
            raise CompositionWorkflowError(
                f"operation requires {required.value}, current mode is {composition.mode.value}"
            )

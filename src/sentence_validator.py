"""Structural validation and chunking workflow for Sentence Engine records."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from src.chunking import ChunkingError, JapaneseChunker
from src.sentence_model import SentenceData, SentenceDataError

SUPPORTED_LEVELS = frozenset({"N1", "N2", "N3", "N4", "N5"})
SUPPORTED_CHUNK_STRATEGIES = frozenset({"ginza", "sudachi", "learning"})

# Preserve all labels already used by the N5 curated dataset. New labels should
# be added deliberately to this registry; no linguistic correctness is implied.
GRAMMAR_POINT_CATALOG = frozenset({
    "NはNです", "NのN", "question words", "time + object + verb",
    "time + place + action", "います", "か question", "が particle",
    "これ/それ/あれ", "で particle", "と particle", "に particle",
    "へ particle", "ました past", "ます form", "ません negative", "を particle",
})


@dataclass(frozen=True)
class ValidationResult:
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    sentence_data: SentenceData | None = None

    @property
    def is_valid(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
            "sentence_data": self.sentence_data.to_dict() if self.sentence_data else None,
        }


class SentenceValidator:
    def __init__(self, chunker=None):
        self.chunker = chunker or JapaneseChunker("ginza")

    def validate(self, value: SentenceData | Mapping[str, Any]) -> ValidationResult:
        """Check a SentenceData instance or serialized record without chunking."""
        warnings: list[str] = []
        try:
            if isinstance(value, SentenceData):
                data = value
            else:
                if not isinstance(value, Mapping):
                    raise SentenceDataError("sentence data must be an object")
                if value.get("schema_version", 1) == 1:
                    warnings.append("Schema version 1 was migrated; new output uses version 2.")
                data = SentenceData.from_dict(value)
        except (SentenceDataError, TypeError, ValueError) as exc:
            return ValidationResult(errors=(str(exc),), warnings=tuple(warnings))

        errors = self._semantic_errors(data)
        warnings.extend(self._grammar_warnings(data.grammar_points))
        return ValidationResult(tuple(errors), tuple(warnings), data if not errors else None)

    def process(
        self,
        sentence: str,
        *,
        level: str | None = None,
        grammar_points: list[str] | tuple[str, ...] = (),
        sentence_type: str = "fixed",
        translation: str = "",
        source: str = "manual",
        metadata: Mapping[str, Any] | None = None,
    ) -> ValidationResult:
        """Validate input fields, run the existing chunker, and return SentenceData."""
        try:
            draft = SentenceData(
                sentence=sentence,
                translation=translation,
                level=level,
                grammar_points=grammar_points,
                sentence_type=sentence_type,
                source=source,
                metadata={} if metadata is None else dict(metadata),
            )
        except (SentenceDataError, TypeError, ValueError) as exc:
            return ValidationResult(errors=(str(exc),))

        semantic_errors = self._semantic_errors(draft)
        warnings = self._grammar_warnings(draft.grammar_points)
        if semantic_errors:
            return ValidationResult(tuple(semantic_errors), tuple(warnings))

        try:
            chunking_result = self.chunker.chunk(draft.sentence)
            processed = SentenceData.from_chunking_result(
                chunking_result,
                translation=draft.translation,
                level=draft.level,
                grammar_points=draft.grammar_points,
                sentence_type=draft.sentence_type,
                source=draft.source,
                metadata=draft.metadata,
            )
        except (ChunkingError, SentenceDataError, TypeError, ValueError) as exc:
            return ValidationResult(errors=(f"Sentence processing failed: {exc}",), warnings=tuple(warnings))

        final = self.validate(processed)
        return ValidationResult(final.errors, tuple(warnings) + final.warnings,
                                final.sentence_data if final.is_valid else None)

    def _semantic_errors(self, data: SentenceData) -> list[str]:
        errors = []
        if data.level not in SUPPORTED_LEVELS:
            errors.append(f"level must be one of {', '.join(sorted(SUPPORTED_LEVELS))}")
        if not isinstance(data.grammar_points, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in data.grammar_points
        ):
            errors.append("grammar_points must be an array of non-empty strings")
        if data.sentence_type not in ("fixed", "dynamic", "hybrid"):
            errors.append("sentence_type must be fixed, dynamic, or hybrid")
        if data.chunks and data.chunk_strategy is None:
            errors.append("chunk_strategy is required when chunks are present")
        if data.chunk_strategy is not None and data.chunk_strategy not in SUPPORTED_CHUNK_STRATEGIES:
            errors.append(f"unsupported chunking strategy: {data.chunk_strategy}")
        # SentenceData validates chunk reconstruction and offsets on construction.
        return errors

    @staticmethod
    def _grammar_warnings(grammar_points: tuple[str, ...]) -> list[str]:
        warnings = []
        for point in grammar_points:
            if point not in GRAMMAR_POINT_CATALOG:
                warnings.append(
                    f"Grammar point {point!r} is not in the current catalog; review its label. "
                    "This check does not determine grammatical correctness."
                )
        return warnings


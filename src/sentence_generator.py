"""Create chunked SentenceData from a pluggable sentence candidate source."""
from __future__ import annotations

import random
from typing import Iterable

from src.chunking import JapaneseChunker
from src.sentence_model import SentenceData
from src.sentence_repository import CuratedSentenceSource, SentenceSource


class NoMatchingSentencesError(LookupError):
    """No candidate matched the requested level, grammar, and sentence type."""


class InsufficientSentencesError(ValueError):
    """Fewer unique matching candidates exist than the requested count."""

    def __init__(self, requested: int, available: int):
        self.requested = requested
        self.available = available
        super().__init__(f"Requested {requested} unique sentence(s), but only {available} match.")


class SentenceGenerator:
    """Filter and process source candidates independently from their storage."""

    def __init__(self, source: SentenceSource | None = None, chunker=None, *, rng=None):
        self.source = source or CuratedSentenceSource()
        self.chunker = chunker or JapaneseChunker("ginza")
        self.rng = rng or random.SystemRandom()

    def generate(
        self,
        *,
        level: str,
        grammar_points: Iterable[str] = (),
        sentence_type: str = "fixed",
        count: int = 1,
    ) -> list[SentenceData]:
        if not isinstance(level, str) or not level.strip():
            raise ValueError("level must be a non-empty string")
        if type(count) is not int or count < 1:
            raise ValueError("count must be a positive integer")
        if sentence_type not in ("fixed", "dynamic", "hybrid"):
            raise ValueError("sentence_type must be fixed, dynamic, or hybrid")
        if isinstance(grammar_points, str):
            raise ValueError("grammar_points must be an iterable of strings, not a string")
        required_grammar = tuple(grammar_points)
        if any(not isinstance(point, str) or not point.strip() for point in required_grammar):
            raise ValueError("each grammar point must be a non-empty string")

        matching = self._matching_candidates(level, set(required_grammar), sentence_type)
        if not matching:
            raise NoMatchingSentencesError(
                f"No sentences match level={level!r}, grammar_points={list(required_grammar)!r}, "
                f"sentence_type={sentence_type!r}."
            )
        # Duplicate rows in source data are treated as one selectable sentence.
        unique = list({record.sentence: record for record in reversed(matching)}.values())
        if len(unique) < count:
            raise InsufficientSentencesError(count, len(unique))

        selected = self.rng.sample(unique, count)
        results = []
        for candidate in selected:
            chunking_result = self.chunker.chunk(candidate.sentence)
            results.append(SentenceData.from_chunking_result(
                chunking_result,
                translation=candidate.translation,
                level=candidate.level,
                grammar_points=candidate.grammar_points,
                sentence_type=candidate.sentence_type,
                source=candidate.source,
                metadata=candidate.metadata,
            ))
        return results

    def generate_one(self, **conditions) -> SentenceData:
        """Convenience wrapper for callers requesting exactly one sentence."""
        conditions["count"] = 1
        return self.generate(**conditions)[0]

    def _matching_candidates(self, level: str, grammar: set[str], sentence_type: str) -> list[SentenceData]:
        return [record for record in self.source.load()
                if record.level == level
                and record.sentence_type == sentence_type
                and grammar.issubset(record.grammar_points)]


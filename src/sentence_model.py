"""Validated, JSON-friendly data model for Japanese sentence records."""
from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Any, Literal, Mapping

from src.chunking import Chunk, ChunkingResult

SentenceType = Literal["fixed", "dynamic", "hybrid"]


class SentenceDataError(ValueError):
    """Raised when sentence data is missing required fields or is malformed."""


@dataclass(frozen=True)
class SentenceData:
    sentence: str
    level: str
    source: str
    translation: str = ""
    grammar_points: tuple[str, ...] = ()
    chunks: tuple[Chunk, ...] = ()
    chunk_strategy: str | None = None
    sentence_type: SentenceType = "fixed"
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _required_text(self.sentence, "sentence")
        _required_text(self.level, "level")
        _required_text(self.source, "source")
        _optional_text(self.translation, "translation")
        if self.sentence_type not in ("fixed", "dynamic", "hybrid"):
            raise SentenceDataError("sentence_type must be fixed, dynamic, or hybrid")
        if self.chunk_strategy is not None:
            _required_text(self.chunk_strategy, "chunk_strategy")

        grammar = _string_tuple(self.grammar_points, "grammar_points")
        chunks = tuple(_chunk(item) for item in _sequence(self.chunks, "chunks"))
        object.__setattr__(self, "grammar_points", grammar)
        object.__setattr__(self, "chunks", chunks)

        if chunks:
            reconstructed = "".join(item.text + item.punctuation for item in chunks)
            if reconstructed != self.sentence:
                raise SentenceDataError("chunks must reconstruct the sentence exactly")
            cursor = 0
            for item in chunks:
                if item.start != cursor or item.end > len(self.sentence):
                    raise SentenceDataError("chunk offsets must cover the sentence in order")
                if self.sentence[item.start:item.end] != item.text + item.punctuation:
                    raise SentenceDataError("chunk text and offsets do not match the sentence")
                cursor = item.end
            if cursor != len(self.sentence):
                raise SentenceDataError("chunk offsets must cover the complete sentence")
        if self.chunk_strategy and not chunks:
            raise SentenceDataError("chunk_strategy requires non-empty chunks")
        if not isinstance(self.metadata, Mapping):
            raise SentenceDataError("metadata must be an object")
        try:
            # Copy and validate the complete metadata tree as JSON data.
            metadata = json.loads(json.dumps(self.metadata, ensure_ascii=False, allow_nan=False))
        except (TypeError, ValueError) as exc:
            raise SentenceDataError("metadata must contain only JSON-compatible values") from exc
        object.__setattr__(self, "metadata", metadata)

    @classmethod
    def from_chunking_result(cls, result: ChunkingResult, **fields: Any) -> "SentenceData":
        """Create a sentence record using a result from ``JapaneseChunker.chunk``."""
        if not isinstance(result, ChunkingResult):
            raise SentenceDataError("result must be a ChunkingResult")
        if "sentence" in fields and fields["sentence"] != result.sentence:
            raise SentenceDataError("sentence does not match the chunking result")
        return cls(sentence=result.sentence, chunks=result.chunks,
                   chunk_strategy=result.strategy, **fields)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": 2,
            "sentence_type": self.sentence_type,
            "sentence": self.sentence,
            "translation": self.translation,
            "level": self.level,
            "grammar_points": list(self.grammar_points),
            "chunks": [item.__dict__.copy() for item in self.chunks],
            "chunk_strategy": self.chunk_strategy,
            "source": self.source,
            "metadata": self.metadata.copy(),
        }

    def to_json(self, *, indent: int | None = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent, allow_nan=False)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "SentenceData":
        if not isinstance(value, Mapping):
            raise SentenceDataError("Sentence data must be a JSON object")
        version = value.get("schema_version", 1)
        if type(version) is not int or version not in (1, 2):
            raise SentenceDataError(f"Unsupported schema_version: {version!r}")
        allowed = {"schema_version", "sentence_type", "sentence", "translation", "level",
                   "grammar_points", "chunks", "chunk_strategy", "source", "metadata"}
        # Version 1 stored dictionary-owned vocabulary. Accept it for migration,
        # but never load it into or emit it from the Sentence Engine model.
        if version == 1:
            allowed.add("vocabulary")
        _reject_unknown(value, allowed, "sentence data")
        return cls(
            sentence=value.get("sentence"), level=value.get("level"), source=value.get("source"),
            translation=value.get("translation", ""),
            grammar_points=value.get("grammar_points", ()),
            chunks=value.get("chunks", ()),
            chunk_strategy=value.get("chunk_strategy"),
            sentence_type=value.get("sentence_type", "fixed"), metadata=value.get("metadata", {}),
        )

    @classmethod
    def from_json(cls, value: str) -> "SentenceData":
        if not isinstance(value, str):
            raise SentenceDataError("JSON input must be text")
        try:
            decoded = json.loads(value)
        except json.JSONDecodeError as exc:
            raise SentenceDataError(f"Invalid JSON: {exc.msg}") from exc
        return cls.from_dict(decoded)


def _required_text(value: Any, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise SentenceDataError(f"{name} must be a non-empty string")


def _optional_text(value: Any, name: str) -> None:
    if not isinstance(value, str):
        raise SentenceDataError(f"{name} must be a string")


def _sequence(value: Any, name: str) -> tuple:
    if not isinstance(value, (list, tuple)):
        raise SentenceDataError(f"{name} must be an array")
    return tuple(value)


def _string_tuple(value: Any, name: str) -> tuple[str, ...]:
    items = _sequence(value, name)
    for index, item in enumerate(items):
        _required_text(item, f"{name}[{index}]")
    return items


def _chunk(value: Any) -> Chunk:
    if isinstance(value, Chunk):
        chunk = value
    elif isinstance(value, Mapping):
        _reject_unknown(value, {"text", "punctuation", "start", "end"}, "chunk")
        if not {"text", "punctuation", "start", "end"}.issubset(value):
            raise SentenceDataError("Chunk must include text, punctuation, start, and end")
        try:
            chunk = Chunk(**value)
        except TypeError as exc:
            raise SentenceDataError("Chunk must include text and valid chunk fields") from exc
    else:
        raise SentenceDataError("Each chunk must be a Chunk or object")
    _required_text(chunk.text, "chunk.text")
    _optional_text(chunk.punctuation, "chunk.punctuation")
    if type(chunk.start) is not int or type(chunk.end) is not int or chunk.start < 0 or chunk.end < chunk.start:
        raise SentenceDataError("Chunk offsets must be non-negative integers with end >= start")
    return chunk


def _reject_unknown(value: Mapping[str, Any], allowed: set[str], name: str) -> None:
    extra = set(value) - allowed
    if extra:
        raise SentenceDataError(f"Unknown {name} field(s): {', '.join(sorted(map(str, extra)))}")


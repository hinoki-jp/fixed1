"""Load curated sentence candidates from a versioned JSON dataset."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol

from src.sentence_model import SentenceData, SentenceDataError

DEFAULT_DATASET = Path(__file__).resolve().parent.parent / "data" / "sentences" / "n5_fixed.json"


class SentenceSource(Protocol):
    """Source interface that can later be implemented by generated candidates."""

    def load(self) -> list[SentenceData]: ...


class SentenceDatasetError(ValueError):
    """Raised when the curated dataset cannot be loaded or validated."""


class CuratedSentenceSource:
    def __init__(self, path: str | Path = DEFAULT_DATASET):
        self.path = Path(path)

    def load(self) -> list[SentenceData]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise SentenceDatasetError(f"Could not read sentence dataset: {self.path}") from exc
        except json.JSONDecodeError as exc:
            raise SentenceDatasetError(f"Invalid JSON in sentence dataset: {self.path}") from exc
        if not isinstance(raw, list):
            raise SentenceDatasetError("Sentence dataset root must be an array")
        records = []
        for index, item in enumerate(raw):
            try:
                record = SentenceData.from_dict(item)
            except (SentenceDataError, TypeError) as exc:
                raise SentenceDatasetError(f"Invalid sentence dataset entry at index {index}: {exc}") from exc
            if record.chunks or record.chunk_strategy:
                raise SentenceDatasetError(
                    f"Dataset entry {index} must be an unchunked sentence candidate"
                )
            records.append(record)
        return records


"""Create game challenges by calling the existing SentenceGenerator."""
from __future__ import annotations

from dataclasses import dataclass
import random

from src.chunking import ChunkingError
from src.sentence_generator import (
    InsufficientSentencesError,
    NoMatchingSentencesError,
    SentenceGenerator,
)
from src.sentence_model import SentenceData
from src.game.grammar_catalog import BY_DATASET_LABEL
from src.game.game_tile import GameTileSet
from src.game.tile_builder import GameTileBuilder


class NoAvailableChallengeError(LookupError):
    """No matching unused sentence remains for the current session filter."""


class _SingleCandidateSource:
    def __init__(self, candidate: SentenceData):
        self.candidate = candidate

    def load(self) -> list[SentenceData]:
        return [self.candidate]


@dataclass(frozen=True)
class GameChallenge:
    challenge_id: str
    sentence_data: SentenceData
    tile_set: GameTileSet


class ChallengeManager:
    def __init__(self, generator: SentenceGenerator | None = None, *, rng=None, tile_builder=None):
        self.generator = generator or SentenceGenerator()
        self.rng = rng or random.SystemRandom()
        self.tile_builder = tile_builder or GameTileBuilder(rng=self.rng)
        self._used_sentences: set[str] = set()
        self._challenge_number = 0

    def available_grammar_labels(self) -> tuple[str, ...]:
        records = self.generator.source.load()
        labels = {label for record in records for label in record.grammar_points}
        return tuple(sorted(labels.intersection(BY_DATASET_LABEL)))

    def reset(self) -> None:
        self._used_sentences.clear()
        self._challenge_number = 0

    def next_challenge(self, grammar_point_label: str | None = None) -> GameChallenge:
        if grammar_point_label is not None and grammar_point_label not in BY_DATASET_LABEL:
            raise NoAvailableChallengeError("Grammar Point filter is not in the approved catalog.")

        candidates = [record for record in self.generator.source.load()
                      if record.level == "N5"
                      and record.sentence_type == "fixed"
                      and (grammar_point_label is None or grammar_point_label in record.grammar_points)
                      and record.sentence not in self._used_sentences]
        if not candidates:
            if grammar_point_label is None:
                raise NoAvailableChallengeError("No more unused N5 challenges remain in this session.")
            matching_any = any(
                record.level == "N5" and record.sentence_type == "fixed"
                and grammar_point_label in record.grammar_points
                for record in self.generator.source.load()
            )
            if matching_any:
                raise NoAvailableChallengeError("No more unused sentences match this Grammar Point.")
            raise NoAvailableChallengeError("No N5 sentence matches this Grammar Point.")

        candidate = self.rng.choice(candidates)
        self._challenge_number += 1
        challenge_id = f"challenge-{self._challenge_number}"
        try:
            # Reuse the existing generator and its configured chunker, scoped to
            # one already-selected dataset candidate; do not modify the engine.
            selected_generator = SentenceGenerator(
                source=_SingleCandidateSource(candidate),
                chunker=self.generator.chunker,
                rng=self.rng,
            )
            data = selected_generator.generate_one(
                level="N5",
                grammar_points=[grammar_point_label] if grammar_point_label else (),
                sentence_type="fixed",
            )
            tile_set = self.tile_builder.build(data, challenge_id=challenge_id)
        except (NoMatchingSentencesError, InsufficientSentencesError, ChunkingError, ValueError) as exc:
            raise NoAvailableChallengeError(f"Could not create challenge: {exc}") from exc

        self._used_sentences.add(data.sentence)
        return GameChallenge(challenge_id, data, tile_set)


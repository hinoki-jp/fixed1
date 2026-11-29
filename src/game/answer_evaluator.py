"""Exact tile-ID answer checking, separate from SentenceValidator."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from src.game.game_tile import GameTile


@dataclass(frozen=True)
class AnswerEvaluation:
    is_correct: bool
    reason: str | None
    assembled_text: str


class AnswerEvaluator:
    def evaluate(
        self,
        expected_tile_ids: Sequence[str],
        submitted_tile_ids: Sequence[str],
        tiles_by_id: Mapping[str, GameTile],
    ) -> AnswerEvaluation:
        expected = tuple(expected_tile_ids)
        submitted = tuple(submitted_tile_ids)
        assembled = "".join(tiles_by_id[tile_id].display_text
                            for tile_id in submitted if tile_id in tiles_by_id)

        unknown = [tile_id for tile_id in submitted if tile_id not in tiles_by_id]
        if unknown:
            return AnswerEvaluation(False, "unknown_tile", assembled)
        if len(set(submitted)) != len(submitted):
            return AnswerEvaluation(False, "duplicate_tile", assembled)
        if set(submitted) != set(expected):
            return AnswerEvaluation(False, "missing_tile", assembled)
        if submitted != expected:
            return AnswerEvaluation(False, "incorrect_order", assembled)
        return AnswerEvaluation(True, None, assembled)


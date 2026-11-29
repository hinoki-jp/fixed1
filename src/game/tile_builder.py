"""Project immutable SentenceData chunks into separately owned game tiles."""
from __future__ import annotations

import random
from uuid import uuid4

from src.sentence_model import SentenceData
from src.game.game_tile import GameTile, GameTileSet


class TileBuildError(ValueError):
    """Raised when SentenceData cannot be represented as a tile sequence."""


class GameTileBuilder:
    def __init__(self, rng=None):
        self.rng = rng or random.SystemRandom()

    def build(self, sentence_data: SentenceData, *, challenge_id: str | None = None) -> GameTileSet:
        if not isinstance(sentence_data, SentenceData):
            raise TypeError("sentence_data must be SentenceData")
        if not sentence_data.chunks:
            raise TileBuildError("SentenceData must contain chunks before tile building")

        prefix = challenge_id or uuid4().hex
        answer_tiles: list[GameTile] = []
        for chunk_index, chunk in enumerate(sentence_data.chunks):
            order_index = len(answer_tiles)
            answer_tiles.append(GameTile(
                tile_id=f"{prefix}-chunk-{chunk_index}",
                display_text=chunk.text,
                kind="chunk",
                correct_order_index=order_index,
                source_chunk_index=chunk_index,
            ))
            if chunk.punctuation:
                answer_tiles.append(GameTile(
                    tile_id=f"{prefix}-punctuation-{chunk_index}",
                    display_text=chunk.punctuation,
                    kind="punctuation",
                    correct_order_index=len(answer_tiles),
                    source_chunk_index=chunk_index,
                ))

        answer_ids = tuple(tile.tile_id for tile in answer_tiles)
        if len(set(answer_ids)) != len(answer_ids):
            raise TileBuildError("Game tile IDs must be unique")
        reconstructed = "".join(tile.display_text for tile in answer_tiles)
        if reconstructed != sentence_data.sentence:
            raise TileBuildError("Game tiles did not reconstruct the original sentence")

        shuffled = list(answer_tiles)
        self.rng.shuffle(shuffled)
        return GameTileSet(tuple(shuffled), answer_ids, sentence_data.sentence)


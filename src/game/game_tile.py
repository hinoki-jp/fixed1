"""Game-owned tile types; deliberately separate from linguistic Chunk objects."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

TileKind = Literal["chunk", "punctuation"]


@dataclass(frozen=True)
class GameTile:
    tile_id: str
    display_text: str
    kind: TileKind
    correct_order_index: int
    source_chunk_index: int | None = None


@dataclass(frozen=True)
class GameTileSet:
    shuffled_tiles: tuple[GameTile, ...]
    answer_tile_ids: tuple[str, ...]
    sentence: str

    @property
    def tiles_by_id(self) -> dict[str, GameTile]:
        return {tile.tile_id: tile for tile in self.shuffled_tiles}

    def reconstruct_answer_key(self) -> str:
        by_id = self.tiles_by_id
        return "".join(by_id[tile_id].display_text for tile_id in self.answer_tile_ids)


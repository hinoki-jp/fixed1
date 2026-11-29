"""Build answer-neutral tile banks from Phase B1 ParticleCompositions."""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Literal

from src.game.particle_composer import ComposedTile, ParticleChoice, ParticleComposition

CompositionMode = Literal["challenge", "guided"]
TileKind = Literal["vocabulary", "particle", "guided"]


class ScenarioTileBuildError(ValueError):
    """Raised when a ParticleComposition cannot form a unique Tile Bank."""


@dataclass(frozen=True)
class ScenarioGameTile:
    """A Scenario-owned tile with no expected answer position or correctness flag."""

    tile_id: str
    display_text: str
    kind: TileKind
    token_id: str
    slot_ids: tuple[str, ...]
    particle_choices: tuple[ParticleChoice, ...]


@dataclass(frozen=True)
class ScenarioTileBank:
    """A shuffled or ordered bank of selectable tiles, without an answer key."""

    scenario_id: str
    mode: CompositionMode
    tiles: tuple[ScenarioGameTile, ...]

    @property
    def tiles_by_id(self) -> dict[str, ScenarioGameTile]:
        return {tile.tile_id: tile for tile in self.tiles}


class ScenarioTileBuilder:
    """Convert B1 composition data into a v0.2 tile bank."""

    def __init__(self, rng=None):
        self.rng = rng if rng is not None else random.SystemRandom()

    def build(self, composition: ParticleComposition, *, shuffle: bool = True) -> ScenarioTileBank:
        if not isinstance(composition, ParticleComposition):
            raise TypeError("composition must be a ParticleComposition")
        if composition.mode not in ("challenge", "guided"):
            raise ScenarioTileBuildError("composition mode must be 'challenge' or 'guided'")
        if type(shuffle) is not bool:
            raise TypeError("shuffle must be a boolean")

        source_tiles = composition.tiles
        ids = [tile.tile_id for tile in source_tiles]
        if any(not isinstance(tile_id, str) or not tile_id for tile_id in ids):
            raise ScenarioTileBuildError("every composed tile must have a non-empty tile_id")
        if len(ids) != len(set(ids)):
            raise ScenarioTileBuildError("ParticleComposition contains duplicate tile IDs")

        tiles = [self._copy_tile(tile) for tile in source_tiles]
        if shuffle:
            self.rng.shuffle(tiles)
        if len({tile.tile_id for tile in tiles}) != len(tiles):
            raise ScenarioTileBuildError("Scenario Tile Bank contains duplicate tile IDs")
        return ScenarioTileBank(composition.scenario_id, composition.mode, tuple(tiles))

    @staticmethod
    def _copy_tile(tile: ComposedTile) -> ScenarioGameTile:
        return ScenarioGameTile(
            tile_id=tile.tile_id,
            display_text=tile.display_text,
            kind=tile.kind,
            token_id=tile.token_id,
            slot_ids=tuple(tile.slot_ids),
            particle_choices=tuple(tile.particle_choices),
        )

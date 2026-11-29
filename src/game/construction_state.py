"""Immutable player construction records; deliberately no language verdicts."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.game.particle_composer import ParticleChoice


class ConstructionStatus(str, Enum):
    EMPTY = "EMPTY"
    BUILDING = "BUILDING"
    PARTIAL = "PARTIAL"
    COMPLETE = "COMPLETE"


@dataclass(frozen=True)
class SelectedTile:
    """One selected tile and the particle-slot assignment made by the player."""

    tile_id: str
    display_text: str
    kind: str
    token_id: str
    slot_ids: tuple[str, ...]
    assigned_slot_ids: tuple[str, ...]
    particle_choices: tuple[ParticleChoice, ...]


@dataclass(frozen=True)
class ConstructionState:
    """The current ordered attempt and its construction-only status."""

    selected_tiles: tuple[SelectedTile, ...] = ()
    status: ConstructionStatus = ConstructionStatus.EMPTY

    @property
    def selected_tile_ids(self) -> tuple[str, ...]:
        return tuple(tile.tile_id for tile in self.selected_tiles)


@dataclass(frozen=True)
class CompletionRequirements:
    required_token_ids: tuple[str, ...]
    required_particle_slot_ids: tuple[str, ...]

    @property
    def required_count(self) -> int:
        return len(self.required_token_ids) + len(self.required_particle_slot_ids)


@dataclass(frozen=True)
class ConstructionProgress:
    missing_token_ids: tuple[str, ...]
    missing_particle_slot_ids: tuple[str, ...]
    completed_count: int
    required_count: int

    @property
    def is_complete(self) -> bool:
        return not self.missing_token_ids and not self.missing_particle_slot_ids


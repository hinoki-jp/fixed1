"""World Pickup Entity boundary, separate from acquired Character Instances.

This contract stores a discrete 2D Cell only. The World simulation owns movement,
timing, spawning, despawning, and board bounds. Future continuous/3D spatial models
must be separate contracts rather than widening this current Cell-based model.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from collections.abc import Mapping

from src.game.character_tokens.character_models import (
    CharacterDefinition,
    CharacterInstance,
    CharacterSourceRecord,
)


class WorldPickupError(ValueError):
    """Invalid World Pickup Entity or collection handoff."""


class WorldPickupStatus(str, Enum):
    ACTIVE = "ACTIVE"
    COLLECTED = "COLLECTED"
    EXPIRED = "EXPIRED"
    DESPAWNED = "DESPAWNED"


def _validate_cell(cell: tuple[int, int], field_name: str) -> None:
    if (
        not isinstance(cell, tuple)
        or len(cell) != 2
        or any(type(value) is not int for value in cell)
    ):
        raise WorldPickupError(f"{field_name} must be a tuple of two integer Cell coordinates")


@dataclass(frozen=True)
class WorldPickupEntity:
    world_pickup_id: str
    character_definition_id: str
    source_record_id: str
    cell: tuple[int, int]
    spawn_sequence: int
    spawned_at_tick: int
    expires_at_tick: int | None = None
    status: WorldPickupStatus = WorldPickupStatus.ACTIVE

    def __post_init__(self) -> None:
        for name in ("world_pickup_id", "character_definition_id", "source_record_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise WorldPickupError(f"{name} must be non-empty")
        _validate_cell(self.cell, "cell")
        if type(self.spawn_sequence) is not int or self.spawn_sequence < 1:
            raise WorldPickupError("spawn_sequence must be a positive integer")
        if type(self.spawned_at_tick) is not int or self.spawned_at_tick < 0:
            raise WorldPickupError("spawned_at_tick must be a non-negative integer")
        if self.expires_at_tick is not None and (
            type(self.expires_at_tick) is not int or self.expires_at_tick <= self.spawned_at_tick
        ):
            raise WorldPickupError("expires_at_tick must be later than spawned_at_tick")
        if not isinstance(self.status, WorldPickupStatus):
            raise WorldPickupError("status must be WorldPickupStatus")


@dataclass(frozen=True)
class CharacterPickupResult:
    entity: WorldPickupEntity
    instance: CharacterInstance

    def __post_init__(self) -> None:
        if not isinstance(self.entity, WorldPickupEntity):
            raise WorldPickupError("entity must be WorldPickupEntity")
        if self.entity.status is not WorldPickupStatus.COLLECTED:
            raise WorldPickupError("collection result entity must be COLLECTED")
        if not isinstance(self.instance, CharacterInstance):
            raise WorldPickupError("instance must be CharacterInstance")
        if (
            self.instance.character_definition_id != self.entity.character_definition_id
            or self.instance.source_record_id != self.entity.source_record_id
        ):
            raise WorldPickupError("collected Character Instance must preserve pickup source references")


class CharacterPickupAdapter:
    """Convert one exact-cell World Pickup into a new Character Instance."""

    def collect(
        self,
        entity: WorldPickupEntity,
        player_cell: tuple[int, int],
        definitions: Mapping[str, CharacterDefinition],
        source_records: Mapping[str, CharacterSourceRecord],
        character_instance_id: str,
        acquisition_sequence: int,
    ) -> CharacterPickupResult:
        if not isinstance(entity, WorldPickupEntity):
            raise WorldPickupError("entity must be WorldPickupEntity")
        _validate_cell(player_cell, "player_cell")
        if entity.status is not WorldPickupStatus.ACTIVE:
            raise WorldPickupError("only ACTIVE World Pickup Entities can be collected")
        if player_cell != entity.cell:
            raise WorldPickupError("PICKUP_NOT_ON_EXACT_CELL")
        if not isinstance(definitions, Mapping) or not isinstance(source_records, Mapping):
            raise WorldPickupError("definitions and source_records must be mappings")
        definition = definitions.get(entity.character_definition_id)
        source = source_records.get(entity.source_record_id)
        if not isinstance(definition, CharacterDefinition) or not isinstance(source, CharacterSourceRecord):
            raise WorldPickupError("pickup Character Definition or Source Record is missing")
        if (
            definition.character_definition_id != entity.character_definition_id
            or source.source_record_id != entity.source_record_id
            or source.character_definition_id != definition.character_definition_id
        ):
            raise WorldPickupError("pickup definition/source references disagree")
        if not isinstance(character_instance_id, str) or not character_instance_id.strip():
            raise WorldPickupError("character_instance_id must be non-empty")
        if type(acquisition_sequence) is not int or acquisition_sequence < 1:
            raise WorldPickupError("acquisition_sequence must be a positive integer")

        collected = replace(entity, status=WorldPickupStatus.COLLECTED)
        instance = CharacterInstance(
            character_instance_id=character_instance_id,
            character_definition_id=entity.character_definition_id,
            source_record_id=entity.source_record_id,
            acquisition_sequence=acquisition_sequence,
        )
        return CharacterPickupResult(collected, instance)

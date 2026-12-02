"""Immutable inventory and reservation operations for acquired Character Instances."""
from __future__ import annotations

from dataclasses import dataclass, replace

from src.game.character_tokens.character_models import (
    CharacterInstance,
    CharacterTokenError,
    InventoryStatus,
)


class CharacterInventoryError(ValueError):
    """Invalid inventory operation or state."""


@dataclass(frozen=True)
class CharacterInventory:
    instances: tuple[CharacterInstance, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.instances, tuple):
            raise CharacterInventoryError("instances must be a tuple")
        if any(not isinstance(item, CharacterInstance) for item in self.instances):
            raise CharacterInventoryError("instances must contain CharacterInstance records")
        ids = [item.character_instance_id for item in self.instances]
        if len(ids) != len(set(ids)):
            raise CharacterInventoryError("character_instance_id values must be unique")
        sequences = [item.acquisition_sequence for item in self.instances]
        if sequences != list(range(1, len(sequences) + 1)):
            raise CharacterInventoryError("acquisition_sequence must be contiguous in acquisition order")

    @property
    def available_instances(self) -> tuple[CharacterInstance, ...]:
        return tuple(item for item in self.instances if item.lifecycle_status is InventoryStatus.AVAILABLE)

    @property
    def reserved_instances(self) -> tuple[CharacterInstance, ...]:
        return tuple(item for item in self.instances if item.lifecycle_status is InventoryStatus.RESERVED)

    def get(self, character_instance_id: str) -> CharacterInstance | None:
        return next(
            (item for item in self.instances if item.character_instance_id == character_instance_id),
            None,
        )

    def acquire(self, instance: CharacterInstance) -> "CharacterInventory":
        if not isinstance(instance, CharacterInstance):
            raise TypeError("instance must be a CharacterInstance")
        if self.get(instance.character_instance_id) is not None:
            raise CharacterInventoryError("character_instance_id already exists")
        if instance.acquisition_sequence != len(self.instances) + 1:
            raise CharacterInventoryError("new instance acquisition_sequence must be the next contiguous value")
        if instance.lifecycle_status is not InventoryStatus.AVAILABLE:
            raise CharacterInventoryError("newly acquired instance must be AVAILABLE")
        return CharacterInventory((*self.instances, instance))

    def reserve(self, character_instance_id: str, composition_id: str) -> "CharacterInventory":
        if not isinstance(composition_id, str) or not composition_id.strip():
            raise CharacterInventoryError("composition_id must be a non-empty string")
        target = self.get(character_instance_id)
        if target is None:
            raise CharacterInventoryError("unknown character_instance_id")
        if target.lifecycle_status is not InventoryStatus.AVAILABLE:
            raise CharacterInventoryError("only AVAILABLE instances can be reserved")
        updated = replace(
            target,
            lifecycle_status=InventoryStatus.RESERVED,
            reserved_by_composition_id=composition_id,
        )
        return self._replace_instance(updated)

    def release(self, character_instance_id: str, composition_id: str) -> "CharacterInventory":
        target = self.get(character_instance_id)
        if target is None:
            raise CharacterInventoryError("unknown character_instance_id")
        if target.lifecycle_status is not InventoryStatus.RESERVED:
            raise CharacterInventoryError("only RESERVED instances can be released")
        if target.reserved_by_composition_id != composition_id:
            raise CharacterInventoryError("composition_id does not own this reservation")
        updated = replace(
            target,
            lifecycle_status=InventoryStatus.AVAILABLE,
            reserved_by_composition_id=None,
        )
        return self._replace_instance(updated)

    def consume(self, character_instance_id: str) -> "CharacterInventory":
        """Explicit primitive only; Submit never calls this automatically."""
        target = self.get(character_instance_id)
        if target is None:
            raise CharacterInventoryError("unknown character_instance_id")
        if target.lifecycle_status is not InventoryStatus.AVAILABLE:
            raise CharacterInventoryError("only AVAILABLE instances can be consumed")
        updated = replace(target, lifecycle_status=InventoryStatus.CONSUMED)
        return self._replace_instance(updated)

    def _replace_instance(self, updated: CharacterInstance) -> "CharacterInventory":
        return CharacterInventory(tuple(
            updated if item.character_instance_id == updated.character_instance_id else item
            for item in self.instances
        ))

"""Immutable game-session actions for building and preserving player attempts."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Mapping

from src.game.construction_state import (
    CompletionRequirements,
    ConstructionProgress,
    ConstructionState,
    ConstructionStatus,
    SelectedTile,
)
from src.game.particle_composer import CompositionMode, ParticleChoice
from src.game.scenario_model import GameScenario, ScenarioDataError
from src.game.scenario_tile_builder import ScenarioGameTile, ScenarioTileBank


class GameSessionError(ValueError):
    """Raised when a requested session action cannot be represented."""


class ParticleSlotAssignmentRequired(GameSessionError):
    """Raised when one particle tile can target more than one slot."""


@dataclass(frozen=True)
class GameSession:
    scenario_id: str
    mode: CompositionMode
    tile_bank: ScenarioTileBank
    completion_requirements: CompletionRequirements
    valid_particle_slot_ids: tuple[str, ...]
    construction: ConstructionState = ConstructionState()
    is_submitted: bool = False
    last_progress: ConstructionProgress | None = None

    @property
    def selected_tile_ids(self) -> tuple[str, ...]:
        return self.construction.selected_tile_ids

    @property
    def construction_status(self) -> ConstructionStatus:
        return self.construction.status

    @classmethod
    def start(cls, scenario: GameScenario | Mapping, tile_bank: ScenarioTileBank) -> "GameSession":
        try:
            record = scenario if isinstance(scenario, GameScenario) else GameScenario.from_dict(scenario)
        except (ScenarioDataError, TypeError, ValueError) as exc:
            raise GameSessionError(f"Invalid scenario: {exc}") from exc
        if not isinstance(tile_bank, ScenarioTileBank):
            raise TypeError("tile_bank must be a ScenarioTileBank")
        if record.scenario_id != tile_bank.scenario_id:
            raise GameSessionError("scenario_id does not match the Tile Bank")
        if tile_bank.mode not in ("challenge", "guided"):
            raise GameSessionError("Tile Bank mode must be 'challenge' or 'guided'")
        _validate_unique_bank_ids(tile_bank)

        data = record.data
        _validate_bank_links(data, tile_bank)
        required_tokens = tuple(
            token["token_id"] for token in data["vocabulary"] if token["required"]
        )
        required_token_set = set(required_tokens)
        required_slots = tuple(
            slot["slot_id"] for slot in data["particle_slots"]
            if slot["required"] and slot["token_id"] in required_token_set
        )
        requirements = CompletionRequirements(required_tokens, required_slots)
        _validate_requirements_available(tile_bank, requirements)
        return cls(
            record.scenario_id, tile_bank.mode, tile_bank, requirements,
            tuple(slot["slot_id"] for slot in data["particle_slots"]),
        )

    def select_tile(self, tile_id: str, *, slot_id: str | None = None) -> "GameSession":
        tile = self.tile_bank.tiles_by_id.get(tile_id)
        if tile is None:
            raise GameSessionError(f"Unknown tile_id: {tile_id!r}")
        if tile_id in self.selected_tile_ids:
            raise GameSessionError(f"Tile {tile_id!r} is already selected")

        selection = self._selection_for(tile, slot_id)
        return self._after_edit((*self.construction.selected_tiles, selection))

    def remove_tile(self, tile_id: str) -> "GameSession":
        if tile_id not in self.selected_tile_ids:
            raise GameSessionError(f"Tile {tile_id!r} is not selected")
        remaining = tuple(item for item in self.construction.selected_tiles if item.tile_id != tile_id)
        return self._after_edit(remaining)

    def reorder_tile(self, tile_id: str, new_index: int) -> "GameSession":
        current = self.selected_tile_ids
        if tile_id not in current:
            raise GameSessionError(f"Tile {tile_id!r} is not selected")
        if type(new_index) is not int or not 0 <= new_index < len(current):
            raise GameSessionError(f"new_index must be between 0 and {len(current) - 1}")
        old_index = current.index(tile_id)
        if old_index == new_index:
            return self
        items = list(self.construction.selected_tiles)
        moved = items.pop(old_index)
        items.insert(new_index, moved)
        return self._after_edit(tuple(items))

    def clear_construction(self) -> "GameSession":
        return replace(self, construction=ConstructionState(), last_progress=None)

    def check_completion(self) -> tuple["GameSession", ConstructionProgress]:
        progress = self._progress_for(self.construction.selected_tiles)
        status = ConstructionStatus.COMPLETE if progress.is_complete else ConstructionStatus.PARTIAL
        checked = replace(
            self,
            construction=replace(self.construction, status=status),
            last_progress=progress,
        )
        return checked, progress

    def _selection_for(self, tile: ScenarioGameTile, slot_id: str | None) -> SelectedTile:
        if tile.kind == "particle":
            if not tile.slot_ids:
                raise GameSessionError(f"Particle tile {tile.tile_id!r} is not linked to a slot")
            if len(tile.slot_ids) > 1 and slot_id is None:
                raise ParticleSlotAssignmentRequired(
                    f"Tile {tile.tile_id!r} can target several slots; specify slot_id"
                )
            target_slot = slot_id if slot_id is not None else tile.slot_ids[0]
            if target_slot not in self.valid_particle_slot_ids:
                raise GameSessionError(f"Unknown particle slot_id: {target_slot!r}")
            if target_slot not in tile.slot_ids:
                raise GameSessionError(f"Particle tile {tile.tile_id!r} is not linked to slot {target_slot!r}")
            choices = tuple(choice for choice in tile.particle_choices if choice.slot_id == target_slot)
            if len(choices) != 1:
                raise GameSessionError(
                    f"Particle tile {tile.tile_id!r} must have exactly one choice for slot {target_slot!r}"
                )
            return SelectedTile(
                tile.tile_id, tile.display_text, tile.kind, tile.token_id,
                tuple(tile.slot_ids), (target_slot,), choices,
            )
        if slot_id is not None:
            raise GameSessionError("slot_id can only be provided when selecting a particle tile")
        return SelectedTile(
            tile.tile_id, tile.display_text, tile.kind, tile.token_id,
            tuple(tile.slot_ids), tuple(choice.slot_id for choice in tile.particle_choices),
            tuple(tile.particle_choices),
        )

    def _after_edit(self, selections: tuple[SelectedTile, ...]) -> "GameSession":
        if not selections:
            status = ConstructionStatus.EMPTY
        elif self.construction.status in (ConstructionStatus.EMPTY, ConstructionStatus.BUILDING, ConstructionStatus.PARTIAL):
            status = ConstructionStatus.BUILDING
        else:
            # A complete attempt stays complete for harmless extra/reordered
            # tiles, but dropping a required element must be checked again.
            status = (
                ConstructionStatus.COMPLETE
                if self._progress_for(selections).is_complete
                else ConstructionStatus.BUILDING
            )
        return replace(
            self,
            construction=ConstructionState(tuple(selections), status),
            last_progress=None,
        )

    def _progress_for(self, selections: tuple[SelectedTile, ...]) -> ConstructionProgress:
        present_tokens = {item.token_id for item in selections if item.kind != "particle"}
        present_slots = {choice.slot_id for item in selections for choice in item.particle_choices}
        missing_tokens = tuple(x for x in self.completion_requirements.required_token_ids if x not in present_tokens)
        missing_slots = tuple(x for x in self.completion_requirements.required_particle_slot_ids if x not in present_slots)
        completed = (
            len(self.completion_requirements.required_token_ids) - len(missing_tokens)
            + len(self.completion_requirements.required_particle_slot_ids) - len(missing_slots)
        )
        return ConstructionProgress(
            missing_tokens, missing_slots, completed, self.completion_requirements.required_count,
        )


def _validate_unique_bank_ids(tile_bank: ScenarioTileBank) -> None:
    ids = [tile.tile_id for tile in tile_bank.tiles]
    if len(ids) != len(set(ids)):
        raise GameSessionError("Tile Bank contains duplicate tile IDs")


def _validate_bank_links(data: dict, tile_bank: ScenarioTileBank) -> None:
    tokens = {token["token_id"] for token in data["vocabulary"]}
    slots = {slot["slot_id"]: slot for slot in data["particle_slots"]}
    for tile in tile_bank.tiles:
        if tile.token_id not in tokens:
            raise GameSessionError(f"Tile {tile.tile_id!r} references unknown token {tile.token_id!r}")
        if tile.kind not in ("vocabulary", "particle", "guided"):
            raise GameSessionError(f"Tile {tile.tile_id!r} has unsupported kind {tile.kind!r}")
        if tile.kind == "particle" and tile_bank.mode != "challenge":
            raise GameSessionError("particle tiles are only valid in Challenge mode")
        if tile.kind == "vocabulary" and tile_bank.mode != "challenge":
            raise GameSessionError("vocabulary tiles are only valid in Challenge mode")
        if tile.kind == "guided" and tile_bank.mode != "guided":
            raise GameSessionError("guided tiles are only valid in Guided mode")
        for slot_id in tile.slot_ids:
            slot = slots.get(slot_id)
            if slot is None:
                raise GameSessionError(f"Tile {tile.tile_id!r} references unknown slot {slot_id!r}")
            if slot["token_id"] != tile.token_id:
                raise GameSessionError(
                    f"Tile {tile.tile_id!r} links slot {slot_id!r} to the wrong token"
                )
        choice_slot_ids: set[str] = set()
        for choice in tile.particle_choices:
            if choice.slot_id not in tile.slot_ids:
                raise GameSessionError(
                    f"Tile {tile.tile_id!r} has a particle choice outside its slot_ids"
                )
            if choice.slot_id in choice_slot_ids:
                raise GameSessionError(
                    f"Tile {tile.tile_id!r} has multiple particle choices for one slot"
                )
            choice_slot_ids.add(choice.slot_id)
            if slots[choice.slot_id]["token_id"] != tile.token_id:
                raise GameSessionError(
                    f"Tile {tile.tile_id!r} particle choice points to the wrong token"
                )


def _validate_requirements_available(
    tile_bank: ScenarioTileBank,
    requirements: CompletionRequirements,
) -> None:
    tiles = tile_bank.tiles
    available_tokens = {tile.token_id for tile in tiles if tile.kind != "particle"}
    missing_tokens = set(requirements.required_token_ids) - available_tokens
    if missing_tokens:
        raise GameSessionError(f"Tile Bank omits required token(s): {', '.join(sorted(missing_tokens))}")

    required_slots = set(requirements.required_particle_slot_ids)
    if not required_slots:
        return
    if tile_bank.mode == "guided":
        available_slots = {
            choice.slot_id for tile in tiles for choice in tile.particle_choices
        }
        missing_slots = required_slots - available_slots
        if missing_slots:
            raise GameSessionError(f"Tile Bank omits required particle slot(s): {', '.join(sorted(missing_slots))}")
        return

    # In Challenge mode a particle tile can only be selected once. Ensure all
    # required slots can be assigned distinct available tiles.
    choices_by_slot = {
        slot_id: {tile.tile_id for tile in tiles if tile.kind == "particle"
                  and any(choice.slot_id == slot_id for choice in tile.particle_choices)}
        for slot_id in required_slots
    }
    assigned: dict[str, str] = {}
    for slot_id in sorted(required_slots, key=lambda item: len(choices_by_slot[item])):
        if not _assign_slot(slot_id, choices_by_slot, assigned, set()):
            raise GameSessionError(f"Tile Bank cannot fill required particle slot {slot_id!r}")


def _assign_slot(
    slot_id: str,
    choices_by_slot: dict[str, set[str]],
    assigned: dict[str, str],
    visited_tiles: set[str],
) -> bool:
    for tile_id in choices_by_slot[slot_id]:
        if tile_id in visited_tiles:
            continue
        visited_tiles.add(tile_id)
        other_slot = assigned.get(tile_id)
        if other_slot is None or _assign_slot(other_slot, choices_by_slot, assigned, visited_tiles):
            assigned[tile_id] = slot_id
            return True
    return False

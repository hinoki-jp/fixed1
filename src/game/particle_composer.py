"""Compose Scenario vocabulary and particle choices into game-ready tiles.

This module prepares tile data only. It does not evaluate Japanese or manage
player construction state.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
import json
from typing import Literal, Mapping

from src.game.scenario_model import GameScenario, ScenarioDataError

CompositionMode = Literal["challenge", "guided"]
TileKind = Literal["vocabulary", "particle", "guided"]


class ParticleCompositionError(ValueError):
    """Raised when a Scenario cannot be represented without ambiguity."""


@dataclass(frozen=True)
class ParticleChoice:
    slot_id: str
    particle: str


@dataclass(frozen=True)
class ComposedTile:
    tile_id: str
    display_text: str
    kind: TileKind
    token_id: str
    slot_ids: tuple[str, ...] = ()
    particle_choices: tuple[ParticleChoice, ...] = ()


@dataclass(frozen=True)
class ParticleComposition:
    scenario_id: str
    mode: CompositionMode
    tiles: tuple[ComposedTile, ...]

    @property
    def tiles_by_id(self) -> dict[str, ComposedTile]:
        return {tile.tile_id: tile for tile in self.tiles}


class ParticleComposer:
    """Build distinct particle tiles or combined guided tiles from one Scenario."""

    def compose(
        self,
        scenario: GameScenario | Mapping,
        mode: CompositionMode,
    ) -> ParticleComposition:
        if mode not in ("challenge", "guided"):
            raise ParticleCompositionError("mode must be 'challenge' or 'guided'")
        try:
            record = scenario if isinstance(scenario, GameScenario) else GameScenario.from_dict(scenario)
        except (ScenarioDataError, TypeError, ValueError) as exc:
            raise ParticleCompositionError(f"Invalid scenario: {exc}") from exc

        data = record.data
        blueprint = data[f"{mode}_blueprint"]
        tokens = {item["token_id"]: item for item in data["vocabulary"]}
        slots = {item["slot_id"]: item for item in data["particle_slots"]}
        token_ids = blueprint["token_ids"]
        slot_ids = blueprint["particle_slot_ids"]
        _reject_duplicates(token_ids, f"{mode} blueprint token_ids")
        _reject_duplicates(slot_ids, f"{mode} blueprint particle_slot_ids")
        for token_id in token_ids:
            if token_id not in tokens:
                raise ParticleCompositionError(f"{mode} blueprint references unknown token {token_id!r}")
        for slot_id in slot_ids:
            if slot_id not in slots:
                raise ParticleCompositionError(f"{mode} blueprint references unknown particle slot {slot_id!r}")
            if slots[slot_id]["token_id"] not in token_ids:
                raise ParticleCompositionError(
                    f"{mode} blueprint includes slot {slot_id!r} whose token is not in token_ids"
                )

        slots_by_token: dict[str, list[dict]] = {token_id: [] for token_id in token_ids}
        for slot_id in slot_ids:
            slot = slots[slot_id]
            _reject_duplicates(slot["allowed_particles"], f"particle slot {slot_id!r} allowed_particles")
            if slot["required"] and not slot["allowed_particles"]:
                raise ParticleCompositionError(f"Required particle slot {slot_id!r} has no allowed particles")
            slots_by_token[slot["token_id"]].append(slot)

        tiles: list[ComposedTile] = []
        for token_id in token_ids:
            token = tokens[token_id]
            token_slots = slots_by_token[token_id]
            if mode == "challenge":
                tiles.append(_tile(record.scenario_id, mode, token_id, "vocabulary", token["text"]))
                # One selectable tile per token/particle pair. If the Scenario
                # links that same choice to multiple slots, retain all links.
                choices: dict[str, list[str]] = {}
                for slot in token_slots:
                    for particle in slot["allowed_particles"]:
                        choices.setdefault(particle, []).append(slot["slot_id"])
                for particle, linked_slot_ids in choices.items():
                    tiles.append(_tile(
                        record.scenario_id, mode, token_id, "particle", particle,
                        slot_ids=tuple(linked_slot_ids),
                        particle_choices=tuple(ParticleChoice(slot_id, particle) for slot_id in linked_slot_ids),
                    ))
                continue

            candidates: list[list[str | None]] = []
            for slot in token_slots:
                options: list[str | None] = list(slot["allowed_particles"])
                if not slot["required"]:
                    options.insert(0, None)
                candidates.append(options)
            combinations = product(*candidates) if candidates else [()]
            for combination in combinations:
                particle_choices = tuple(
                    ParticleChoice(slot["slot_id"], particle)
                    for slot, particle in zip(token_slots, combination)
                    if particle is not None
                )
                display_text = token["text"] + "".join(choice.particle for choice in particle_choices)
                tiles.append(_tile(
                    record.scenario_id, mode, token_id, "guided", display_text,
                    slot_ids=tuple(slot["slot_id"] for slot in token_slots),
                    particle_choices=particle_choices,
                ))

        ids = [tile.tile_id for tile in tiles]
        if len(ids) != len(set(ids)):
            raise ParticleCompositionError("Particle Composer produced duplicate tile IDs")
        return ParticleComposition(record.scenario_id, mode, tuple(tiles))


def _tile(
    scenario_id: str,
    mode: CompositionMode,
    token_id: str,
    kind: TileKind,
    display_text: str,
    *,
    slot_ids: tuple[str, ...] = (),
    particle_choices: tuple[ParticleChoice, ...] = (),
) -> ComposedTile:
    # JSON tuple encoding is deterministic and unambiguous, even when IDs
    # contain punctuation that a delimiter-based ID could otherwise collide on.
    identity = json.dumps(
        [scenario_id, mode, kind, token_id, slot_ids, [(x.slot_id, x.particle) for x in particle_choices]],
        ensure_ascii=False, separators=(",", ":"),
    )
    return ComposedTile(identity, display_text, kind, token_id, slot_ids, particle_choices)


def _reject_duplicates(values: list[str], label: str) -> None:
    if len(values) != len(set(values)):
        raise ParticleCompositionError(f"{label} contains duplicate entries")

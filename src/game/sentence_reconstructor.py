"""Rebuild surface text from the player's selected Scenario Tiles.

This module preserves the attempt and adds only explicit Scenario punctuation.
It does not consult accepted answers or evaluate Japanese.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from src.game.game_session import GameSession
from src.game.scenario_model import GameScenario, ScenarioDataError


@dataclass(frozen=True)
class ParticleAssignment:
    tile_id: str
    token_id: str
    slot_id: str
    particle: str


@dataclass(frozen=True)
class ReconstructionResult:
    scenario_id: str
    mode: str
    selected_tile_ids: tuple[str, ...]
    surface_text: str
    token_sequence: tuple[str, ...]
    particle_assignments: tuple[ParticleAssignment, ...]
    is_empty: bool
    warnings: tuple[str, ...] = ()
    applied_punctuation_rule_ids: tuple[str, ...] = ()


class SentenceReconstructionError(ValueError):
    """Raised when the supplied Session and Scenario cannot be matched."""


class SentenceReconstructor:
    """Convert selected tiles into display text while preserving the attempt."""

    def reconstruct(
        self,
        session: GameSession,
        scenario: GameScenario | Mapping,
    ) -> ReconstructionResult:
        if not isinstance(session, GameSession):
            raise TypeError("session must be a GameSession")
        try:
            record = scenario if isinstance(scenario, GameScenario) else GameScenario.from_dict(scenario)
        except (ScenarioDataError, TypeError, ValueError) as exc:
            raise SentenceReconstructionError(f"Invalid scenario: {exc}") from exc
        if session.scenario_id != record.scenario_id:
            raise SentenceReconstructionError("scenario_id does not match the Game Session")

        selected = session.construction.selected_tiles
        selected_ids = tuple(item.tile_id for item in selected)
        token_sequence = tuple(item.token_id for item in selected if item.kind != "particle")
        assignments = tuple(
            ParticleAssignment(item.tile_id, item.token_id, choice.slot_id, choice.particle)
            for item in selected for choice in item.particle_choices
        )
        warnings: list[str] = []
        applied_rules: list[str] = []
        data = record.data
        if not data["punctuation_rules"]:
            warnings.append("Scenario has no punctuation rules; no punctuation was inferred.")

        first_token_index: dict[str, int] = {}
        token_occurrence_count: dict[str, int] = {}
        for index, item in enumerate(selected):
            if item.kind != "particle":
                first_token_index.setdefault(item.token_id, index)
                token_occurrence_count[item.token_id] = token_occurrence_count.get(item.token_id, 0) + 1

        ambiguous_token_ids = {
            token_id for token_id, count in token_occurrence_count.items() if count > 1
        }
        challenge_particles: dict[str, list[tuple[int, str]]] = {}
        orphan_particle_text: dict[int, str] = {}
        ambiguous_particle_text: dict[int, str] = {}
        for index, item in enumerate(selected):
            if item.kind != "particle":
                continue
            if item.token_id not in first_token_index:
                # Keep the selected tile visible even if its Vocabulary tile
                # has not been selected; the warning explains the loose link.
                orphan_particle_text[index] = item.display_text
                warnings.append(
                    f"Particle tile {item.tile_id!r} has no selected Token {item.token_id!r}; kept at its selected position."
                )
                continue
            if item.token_id in ambiguous_token_ids:
                # A Token ID is not an occurrence identity. Never attach a
                # particle to an arbitrary occurrence when the host is ambiguous.
                ambiguous_particle_text[index] = item.display_text
                warnings.append(
                    f"Particle tile {item.tile_id!r} has an ambiguous host because multiple selected Tokens use ID "
                    f"{item.token_id!r}; kept at its selected position without assigning a host."
                )
                continue
            target_index = first_token_index[item.token_id]
            if index != target_index + 1:
                warnings.append(
                    f"Particle tile {item.tile_id!r} was rendered beside Token {item.token_id!r} by its explicit reference."
                )
            challenge_particles.setdefault(item.token_id, []).extend(
                (index, choice.particle) for choice in item.particle_choices
            )

        punctuation_by_token: dict[str, list[dict]] = {}
        for rule in data["punctuation_rules"]:
            punctuation_by_token.setdefault(rule["after_token_id"], []).append(rule)

        pieces: list[str] = []
        for index, item in enumerate(selected):
            if item.kind == "particle":
                pieces.append(orphan_particle_text.get(index, ambiguous_particle_text.get(index, "")))
                continue

            text = item.display_text
            if item.kind == "vocabulary":
                particles = sorted(challenge_particles.get(item.token_id, ()), key=lambda value: value[0])
                text += "".join(particle for _, particle in particles)
            elif item.kind != "guided":
                warnings.append(f"Unknown tile kind {item.kind!r}; preserved its display_text.")

            for rule in punctuation_by_token.get(item.token_id, ()):
                if item.token_id in ambiguous_token_ids:
                    warnings.append(
                        f"Punctuation rule {rule['rule_id']!r} has an ambiguous Token occurrence for "
                        f"{item.token_id!r}; no punctuation was inferred or applied."
                    )
                    continue
                mark = rule["text"]
                if not text.endswith(mark):
                    text += mark
                    applied_rules.append(rule["rule_id"])
            pieces.append(text)

        return ReconstructionResult(
            scenario_id=session.scenario_id,
            mode=session.mode,
            selected_tile_ids=selected_ids,
            surface_text="".join(pieces),
            token_sequence=token_sequence,
            particle_assignments=assignments,
            is_empty=not selected,
            warnings=tuple(dict.fromkeys(warnings)),
            applied_punctuation_rule_ids=tuple(applied_rules),
        )

"""Versioned JSON repository for Character Construction profile sidecars.

Profiles are intentionally separate from Scenario Schema v1. Lookup is exact:
this repository never guesses a profile version or falls back to another Scenario.
"""
from __future__ import annotations

import json
from pathlib import Path

from src.game.character_construction.models import (
    CharacterConstructionError,
    CharacterConstructionProfile,
    CharacterParticleSlot,
)

DEFAULT_PROFILE_DATASET = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "character_construction_profiles"
    / "profiles.json"
)


class CharacterConstructionProfileRepositoryError(ValueError):
    """Raised when a profile sidecar cannot be loaded or validated."""


class CharacterConstructionProfileRepository:
    ROOT_KEYS = {"schema_version", "profiles"}
    PROFILE_KEYS = {"scenario_id", "profile_version", "particle_slots"}
    SLOT_KEYS = {"slot_id", "allowed_surfaces", "required"}

    def __init__(self, path: str | Path = DEFAULT_PROFILE_DATASET) -> None:
        self.path = Path(path)
        self._profiles: tuple[CharacterConstructionProfile, ...] | None = None

    def load(self) -> tuple[CharacterConstructionProfile, ...]:
        if self._profiles is not None:
            return self._profiles
        try:
            root = json.loads(self.path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise CharacterConstructionProfileRepositoryError(
                f"Could not read Character Construction profiles: {self.path}"
            ) from exc
        except json.JSONDecodeError as exc:
            raise CharacterConstructionProfileRepositoryError(
                f"Invalid profile JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
            ) from exc

        if not isinstance(root, dict) or set(root) != self.ROOT_KEYS:
            raise CharacterConstructionProfileRepositoryError(
                "Profile dataset root must contain exactly schema_version and profiles"
            )
        if type(root["schema_version"]) is not int or root["schema_version"] != 1:
            raise CharacterConstructionProfileRepositoryError(
                f"Unsupported profile dataset schema_version: {root.get('schema_version')!r}"
            )
        if not isinstance(root["profiles"], list):
            raise CharacterConstructionProfileRepositoryError("profiles must be an array")

        profiles: list[CharacterConstructionProfile] = []
        identities: set[tuple[str, str]] = set()
        for index, record in enumerate(root["profiles"]):
            try:
                profile = self._parse_profile(record)
            except (CharacterConstructionError, TypeError, ValueError, KeyError) as exc:
                raise CharacterConstructionProfileRepositoryError(
                    f"Invalid Character Construction profile at index {index}: {exc}"
                ) from exc
            identity = (profile.scenario_id, profile.profile_version)
            if identity in identities:
                raise CharacterConstructionProfileRepositoryError(
                    f"Duplicate Scenario/profile version at index {index}: {identity!r}"
                )
            identities.add(identity)
            profiles.append(profile)

        self._profiles = tuple(profiles)
        return self._profiles

    def get(self, scenario_id: str, profile_version: str) -> CharacterConstructionProfile | None:
        """Return only the exact Scenario + version; never fall back."""
        if not isinstance(scenario_id, str) or not scenario_id.strip():
            raise CharacterConstructionProfileRepositoryError("scenario_id must be non-empty")
        if not isinstance(profile_version, str) or not profile_version.strip():
            raise CharacterConstructionProfileRepositoryError("profile_version must be non-empty")
        return next(
            (
                item for item in self.load()
                if item.scenario_id == scenario_id and item.profile_version == profile_version
            ),
            None,
        )

    def versions_for(self, scenario_id: str) -> tuple[str, ...]:
        if not isinstance(scenario_id, str) or not scenario_id.strip():
            raise CharacterConstructionProfileRepositoryError("scenario_id must be non-empty")
        return tuple(
            item.profile_version for item in self.load()
            if item.scenario_id == scenario_id
        )

    @classmethod
    def _parse_profile(cls, record: object) -> CharacterConstructionProfile:
        if not isinstance(record, dict) or set(record) != cls.PROFILE_KEYS:
            raise CharacterConstructionProfileRepositoryError(
                "profile record must contain exactly scenario_id, profile_version, and particle_slots"
            )
        slots_data = record["particle_slots"]
        if not isinstance(slots_data, list):
            raise CharacterConstructionProfileRepositoryError("particle_slots must be an array")
        slots = []
        for slot_index, slot in enumerate(slots_data):
            if not isinstance(slot, dict) or set(slot) != cls.SLOT_KEYS:
                raise CharacterConstructionProfileRepositoryError(
                    f"particle slot at index {slot_index} must contain exactly slot_id, allowed_surfaces, and required"
                )
            if not isinstance(slot["allowed_surfaces"], list):
                raise CharacterConstructionProfileRepositoryError(
                    f"allowed_surfaces at slot index {slot_index} must be an array"
                )
            slots.append(CharacterParticleSlot(
                slot_id=slot["slot_id"],
                allowed_surfaces=tuple(slot["allowed_surfaces"]),
                required=slot["required"],
            ))
        return CharacterConstructionProfile(
            scenario_id=record["scenario_id"],
            profile_version=record["profile_version"],
            particle_slots=tuple(slots),
        )

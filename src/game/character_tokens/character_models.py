"""Immutable Character Token domain models.

These records are intentionally separate from World WordToken and Game Tile models.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.game.character_tokens.grapheme_segmenter import (
    UNICODE_EGC_POLICY_VERSION,
    require_single_grapheme,
)


class CharacterTokenError(ValueError):
    """Invalid Character Token model or identity."""


class CharacterCategory(str, Enum):
    HIRAGANA = "HIRAGANA"
    KATAKANA = "KATAKANA"
    KANJI = "KANJI"
    SMALL_KANA = "SMALL_KANA"
    LONG_VOWEL_MARK = "LONG_VOWEL_MARK"
    PUNCTUATION = "PUNCTUATION"
    OTHER = "OTHER"


class TokenSourceType(str, Enum):
    REQUIRED = "REQUIRED"
    ALTERNATIVE = "ALTERNATIVE"
    DECOY = "DECOY"


class InventoryStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    RESERVED = "RESERVED"
    CONSUMED = "CONSUMED"


def _require_id(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise CharacterTokenError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True)
class CharacterDefinition:
    character_definition_id: str
    surface: str
    category: CharacterCategory
    unicode_policy_version: str = UNICODE_EGC_POLICY_VERSION

    def __post_init__(self) -> None:
        _require_id(self.character_definition_id, "character_definition_id")
        if not isinstance(self.category, CharacterCategory):
            raise CharacterTokenError("category must be a CharacterCategory")
        try:
            require_single_grapheme(self.surface)
        except ValueError as exc:
            raise CharacterTokenError(str(exc)) from exc
        if self.unicode_policy_version != UNICODE_EGC_POLICY_VERSION:
            raise CharacterTokenError("unsupported unicode_policy_version")


@dataclass(frozen=True)
class CharacterSourceRecord:
    source_record_id: str
    scenario_id: str
    character_definition_id: str
    source_type: TokenSourceType
    scenario_version: str | None = None

    def __post_init__(self) -> None:
        _require_id(self.source_record_id, "source_record_id")
        _require_id(self.scenario_id, "scenario_id")
        _require_id(self.character_definition_id, "character_definition_id")
        if not isinstance(self.source_type, TokenSourceType):
            raise CharacterTokenError("source_type must be a TokenSourceType")
        if self.scenario_version is not None:
            _require_id(self.scenario_version, "scenario_version")


@dataclass(frozen=True)
class CharacterInstance:
    character_instance_id: str
    character_definition_id: str
    source_record_id: str
    acquisition_sequence: int
    lifecycle_status: InventoryStatus = InventoryStatus.AVAILABLE
    reserved_by_composition_id: str | None = None

    def __post_init__(self) -> None:
        _require_id(self.character_instance_id, "character_instance_id")
        _require_id(self.character_definition_id, "character_definition_id")
        _require_id(self.source_record_id, "source_record_id")
        if type(self.acquisition_sequence) is not int or self.acquisition_sequence < 1:
            raise CharacterTokenError("acquisition_sequence must be a positive integer")
        if not isinstance(self.lifecycle_status, InventoryStatus):
            raise CharacterTokenError("lifecycle_status must be an InventoryStatus")
        if self.lifecycle_status is InventoryStatus.RESERVED:
            _require_id(self.reserved_by_composition_id, "reserved_by_composition_id")
        elif self.reserved_by_composition_id is not None:
            raise CharacterTokenError("reserved_by_composition_id is only valid for RESERVED instances")


def validate_character_instance_references(
    instance: CharacterInstance,
    definitions: dict[str, CharacterDefinition],
    source_records: dict[str, CharacterSourceRecord],
) -> None:
    """Validate an acquired instance against its definition and Scenario source."""
    if not isinstance(instance, CharacterInstance):
        raise TypeError("instance must be a CharacterInstance")
    if not isinstance(definitions, dict) or not isinstance(source_records, dict):
        raise TypeError("definitions and source_records must be dictionaries")
    definition = definitions.get(instance.character_definition_id)
    if not isinstance(definition, CharacterDefinition):
        raise CharacterTokenError("instance references an unknown character_definition_id")
    source = source_records.get(instance.source_record_id)
    if not isinstance(source, CharacterSourceRecord):
        raise CharacterTokenError("instance references an unknown source_record_id")
    if source.character_definition_id != instance.character_definition_id:
        raise CharacterTokenError("source record and instance reference different Character Definitions")

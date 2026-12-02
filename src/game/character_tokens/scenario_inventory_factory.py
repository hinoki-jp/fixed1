"""Deterministic Character Inventory fixtures derived from Scenario Schema v1.

This factory expands authored Scenario vocabulary surfaces into grapheme-level
Character Instances for isolated Character Workspace testing. It does not create
decoys, infer grammatical roles, or modify the source Scenario.
"""
from __future__ import annotations

from collections.abc import Mapping

from src.game.character_tokens.character_models import (
    CharacterCategory,
    CharacterDefinition,
    CharacterInstance,
    CharacterSourceRecord,
    TokenSourceType,
)
from src.game.character_tokens.grapheme_segmenter import split_graphemes
from src.game.character_tokens.inventory import CharacterInventory


class ScenarioCharacterInventoryError(ValueError):
    """Invalid Scenario-v1 input for deterministic Character inventory expansion."""


def classify_character(surface: str) -> CharacterCategory:
    clusters = split_graphemes(surface)
    if len(clusters) != 1:
        raise ScenarioCharacterInventoryError("surface must be exactly one grapheme cluster")
    codepoint = ord(surface[0])
    if surface in "ぁぃぅぇぉっゃゅょゎゕゖァィゥェォッャュョヮヵヶ":
        return CharacterCategory.SMALL_KANA
    if surface == "ー":
        return CharacterCategory.LONG_VOWEL_MARK
    if surface in "、。？！：；「」『』（）［］【】・":
        return CharacterCategory.PUNCTUATION
    if 0x3040 <= codepoint <= 0x309F:
        return CharacterCategory.HIRAGANA
    if 0x30A0 <= codepoint <= 0x30FF:
        return CharacterCategory.KATAKANA
    if (
        0x3400 <= codepoint <= 0x4DBF
        or 0x4E00 <= codepoint <= 0x9FFF
        or 0xF900 <= codepoint <= 0xFAFF
        or 0x20000 <= codepoint <= 0x2FA1F
    ):
        return CharacterCategory.KANJI
    return CharacterCategory.OTHER


class ScenarioCharacterInventoryFactory:
    """Expand only authored vocabulary and punctuation into a stable test inventory."""

    def build(
        self,
        scenario: Mapping[str, object],
    ) -> tuple[CharacterInventory, dict[str, CharacterDefinition], dict[str, CharacterSourceRecord]]:
        if not isinstance(scenario, Mapping):
            raise ScenarioCharacterInventoryError("scenario must be a mapping")
        identity = scenario.get("identity")
        scenario_id = identity.get("scenario_id") if isinstance(identity, Mapping) else None
        if not isinstance(scenario_id, str) or not scenario_id.strip():
            raise ScenarioCharacterInventoryError("Scenario identity.scenario_id is required")
        if type(scenario.get("schema_version")) is not int or scenario["schema_version"] != 1:
            raise ScenarioCharacterInventoryError("only Scenario Schema v1 is supported")
        vocabulary = scenario.get("vocabulary")
        if not isinstance(vocabulary, list):
            raise ScenarioCharacterInventoryError("Scenario vocabulary must be an array")
        punctuation_rules = scenario.get("punctuation_rules", [])
        if not isinstance(punctuation_rules, list):
            raise ScenarioCharacterInventoryError("punctuation_rules must be an array")
        particle_slots = scenario.get("particle_slots", [])
        if not isinstance(particle_slots, list):
            raise ScenarioCharacterInventoryError("particle_slots must be an array")

        definitions: dict[str, CharacterDefinition] = {}
        sources: dict[str, CharacterSourceRecord] = {}
        inventory = CharacterInventory()
        acquisition = 0

        def add_surface(surface: str, source_id: str, source_type: TokenSourceType) -> None:
            nonlocal inventory, acquisition
            for index, grapheme in enumerate(split_graphemes(surface)):
                category = classify_character(grapheme)
                codepoints = "-".join(f"{ord(char):x}" for char in grapheme)
                definition_id = f"character:{codepoints}:{category.value}"
                definition = definitions.get(definition_id)
                if definition is None:
                    definition = CharacterDefinition(definition_id, grapheme, category)
                    definitions[definition_id] = definition
                record_id = f"source:{scenario_id}:{source_id}:{index}"
                record = CharacterSourceRecord(
                    record_id,
                    scenario_id,
                    definition_id,
                    source_type,
                    "scenario-schema-v1",
                )
                if record_id in sources:
                    raise ScenarioCharacterInventoryError(f"duplicate source record ID: {record_id}")
                sources[record_id] = record
                acquisition += 1
                inventory = inventory.acquire(CharacterInstance(
                    character_instance_id=f"instance:{scenario_id}:{source_id}:{index}",
                    character_definition_id=definition_id,
                    source_record_id=record_id,
                    acquisition_sequence=acquisition,
                ))

        for entry_index, entry in enumerate(vocabulary):
            if not isinstance(entry, Mapping):
                raise ScenarioCharacterInventoryError(f"vocabulary[{entry_index}] must be an object")
            token_id = entry.get("token_id")
            text = entry.get("text")
            required = entry.get("required")
            if not isinstance(token_id, str) or not token_id.strip():
                raise ScenarioCharacterInventoryError(f"vocabulary[{entry_index}].token_id is required")
            if not isinstance(text, str) or not text:
                raise ScenarioCharacterInventoryError(f"vocabulary[{entry_index}].text is required")
            if type(required) is not bool:
                raise ScenarioCharacterInventoryError(f"vocabulary[{entry_index}].required must be bool")
            source_type = TokenSourceType.REQUIRED if required else TokenSourceType.ALTERNATIVE
            add_surface(text, f"vocabulary:{token_id}", source_type)

        for slot_index, slot in enumerate(particle_slots):
            if not isinstance(slot, Mapping):
                raise ScenarioCharacterInventoryError(f"particle_slots[{slot_index}] must be an object")
            slot_id = slot.get("slot_id")
            allowed_particles = slot.get("allowed_particles")
            if not isinstance(slot_id, str) or not slot_id.strip():
                raise ScenarioCharacterInventoryError(f"particle_slots[{slot_index}].slot_id is required")
            if not isinstance(allowed_particles, list) or not allowed_particles:
                raise ScenarioCharacterInventoryError(
                    f"particle_slots[{slot_index}].allowed_particles must be a non-empty array"
                )
            for choice_index, particle_surface in enumerate(allowed_particles):
                if not isinstance(particle_surface, str) or not particle_surface:
                    raise ScenarioCharacterInventoryError(
                        f"particle slot {slot_id!r} contains an invalid particle surface"
                    )
                add_surface(
                    particle_surface,
                    f"particle-slot:{slot_id}:choice:{choice_index}",
                    TokenSourceType.ALTERNATIVE,
                )

        for rule_index, rule in enumerate(punctuation_rules):
            if not isinstance(rule, Mapping):
                raise ScenarioCharacterInventoryError(f"punctuation_rules[{rule_index}] must be an object")
            rule_id = rule.get("rule_id")
            text = rule.get("text")
            if not isinstance(rule_id, str) or not rule_id.strip():
                raise ScenarioCharacterInventoryError(f"punctuation_rules[{rule_index}].rule_id is required")
            if not isinstance(text, str) or not text:
                raise ScenarioCharacterInventoryError(f"punctuation_rules[{rule_index}].text is required")
            if any(
                classify_character(cluster) is not CharacterCategory.PUNCTUATION
                for cluster in split_graphemes(text)
            ):
                raise ScenarioCharacterInventoryError(
                    f"punctuation rule {rule_id!r} contains non-punctuation text"
                )
            add_surface(text, f"punctuation:{rule_id}", TokenSourceType.ALTERNATIVE)

        return inventory, definitions, sources

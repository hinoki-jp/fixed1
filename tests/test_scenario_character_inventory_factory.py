from __future__ import annotations

import json
from pathlib import Path
import unittest

from src.game.character_tokens.grapheme_segmenter import split_graphemes

from src.game.character_tokens.character_models import CharacterCategory, TokenSourceType
from src.game.character_tokens.scenario_inventory_factory import (
    ScenarioCharacterInventoryError,
    ScenarioCharacterInventoryFactory,
    classify_character,
)


class ScenarioCharacterInventoryFactoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"
        cls.scenarios = json.loads(path.read_text(encoding="utf-8"))["scenarios"]

    def test_every_n5_scenario_expands_authored_vocabulary_to_graphemes(self):
        factory = ScenarioCharacterInventoryFactory()
        for scenario in self.scenarios:
            with self.subTest(scenario=scenario["identity"]["scenario_id"]):
                inventory, definitions, sources = factory.build(scenario)
                expected_count = sum(
                    len(split_graphemes(item["text"]))
                    for item in scenario["vocabulary"]
                ) + sum(
                    len(split_graphemes(item["text"]))
                    for item in scenario.get("punctuation_rules", [])
                ) + sum(
                    len(split_graphemes(surface))
                    for slot in scenario.get("particle_slots", [])
                    for surface in slot["allowed_particles"]
                )
                self.assertEqual(len(inventory.instances), expected_count)
                self.assertEqual(len(sources), expected_count)
                self.assertTrue(all(item.character_definition_id in definitions for item in inventory.instances))

    def test_required_and_optional_vocabulary_map_to_source_provenance_only(self):
        scenario = self.scenarios[0]
        inventory, _, sources = ScenarioCharacterInventoryFactory().build(scenario)
        required_ids = {
            item.source_record_id for item in inventory.instances
            if item.source_record_id.startswith(f"source:{scenario['identity']['scenario_id']}:vocabulary:pronoun:")
        }
        optional_ids = {
            item.source_record_id for item in inventory.instances
            if item.source_record_id.startswith(f"source:{scenario['identity']['scenario_id']}:vocabulary:greeting:")
        }
        self.assertTrue(required_ids)
        self.assertTrue(optional_ids)
        self.assertTrue(all(sources[item].source_type is TokenSourceType.REQUIRED for item in required_ids))
        self.assertTrue(all(sources[item].source_type is TokenSourceType.ALTERNATIVE for item in optional_ids))

    def test_allowed_particle_choices_are_acquired_as_separate_alternative_sources(self):
        scenario = next(
            item for item in self.scenarios
            if item["identity"]["scenario_id"] == "n5_going_somewhere"
        )
        inventory, definitions, sources = ScenarioCharacterInventoryFactory().build(scenario)
        particle_instances = [
            item for item in inventory.instances
            if ":particle-slot:destination_particle:choice:" in item.source_record_id
        ]
        self.assertEqual(
            {
                definitions[item.character_definition_id].surface
                for item in particle_instances
            },
            {"に", "へ"},
        )
        self.assertTrue(
            all(sources[item.source_record_id].source_type is TokenSourceType.ALTERNATIVE
                for item in particle_instances)
        )

    def test_punctuation_is_always_a_separate_character_category(self):
        scenario = self.scenarios[0]
        inventory, definitions, _ = ScenarioCharacterInventoryFactory().build(scenario)
        punctuation = [
            item for item in inventory.instances
            if definitions[item.character_definition_id].category is CharacterCategory.PUNCTUATION
        ]
        self.assertTrue(punctuation)

    def test_character_classifier_uses_small_kana_and_long_vowel_categories(self):
        self.assertIs(classify_character("ゃ"), CharacterCategory.SMALL_KANA)
        self.assertIs(classify_character("ー"), CharacterCategory.LONG_VOWEL_MARK)
        self.assertIs(classify_character("学"), CharacterCategory.KANJI)
        self.assertIs(classify_character("あ"), CharacterCategory.HIRAGANA)

    def test_factory_rejects_non_v1_scenario(self):
        with self.assertRaises(ScenarioCharacterInventoryError):
            ScenarioCharacterInventoryFactory().build({"schema_version": 2, "identity": {"scenario_id": "x"}, "vocabulary": []})

    def test_factory_rejects_invalid_punctuation_rule_content(self):
        scenario = dict(self.scenarios[0])
        scenario["punctuation_rules"] = [{"rule_id": "bad", "text": "あ"}]
        with self.assertRaises(ScenarioCharacterInventoryError):
            ScenarioCharacterInventoryFactory().build(scenario)


if __name__ == "__main__":
    unittest.main()

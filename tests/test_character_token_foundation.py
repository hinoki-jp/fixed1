from __future__ import annotations

import unittest

from src.game.character_tokens import (
    CharacterCategory,
    CharacterDefinition,
    CharacterInstance,
    CharacterInventory,
    CharacterInventoryError,
    CharacterSourceRecord,
    CharacterTokenError,
    InventoryStatus,
    TokenSourceType,
    UNICODE_EGC_POLICY_VERSION,
    split_graphemes,
    validate_character_instance_references,
)


class GraphemeSegmentationTests(unittest.TestCase):
    def test_precomposed_and_decomposed_dakuten_are_each_one_grapheme(self):
        self.assertEqual(split_graphemes("が"), ("が",))
        self.assertEqual(split_graphemes("か\u3099"), ("か\u3099",))

    def test_small_kana_remains_separate_grapheme(self):
        self.assertEqual(split_graphemes("きゃ"), ("き", "ゃ"))

    def test_katakana_and_long_vowel_mark_are_separate_graphemes(self):
        self.assertEqual(split_graphemes("パー"), ("パ", "ー"))

    def test_zwj_emoji_is_one_extended_grapheme(self):
        self.assertEqual(split_graphemes("👨‍👩‍👧‍👦"), ("👨‍👩‍👧‍👦",))

    def test_empty_text_has_no_graphemes(self):
        self.assertEqual(split_graphemes(""), ())

    def test_character_definition_requires_one_non_whitespace_grapheme(self):
        CharacterDefinition("char-ga", "が", CharacterCategory.HIRAGANA)
        with self.assertRaises(CharacterTokenError):
            CharacterDefinition("two", "きゃ", CharacterCategory.HIRAGANA)
        with self.assertRaises(CharacterTokenError):
            CharacterDefinition("space", " ", CharacterCategory.OTHER)

    def test_definition_preserves_decomposed_surface_and_policy(self):
        definition = CharacterDefinition("decomposed", "か\u3099", CharacterCategory.HIRAGANA)
        self.assertEqual(definition.surface, "か\u3099")
        self.assertEqual(definition.unicode_policy_version, UNICODE_EGC_POLICY_VERSION)


class CharacterTokenModelTests(unittest.TestCase):
    def setUp(self):
        self.definition = CharacterDefinition("char-gaku", "学", CharacterCategory.KANJI)
        self.source = CharacterSourceRecord(
            "source-required", "scenario-n5-01", "char-gaku", TokenSourceType.REQUIRED, "1"
        )

    def test_source_type_is_scenario_metadata(self):
        self.assertEqual(self.source.source_type, TokenSourceType.REQUIRED)
        alternate = CharacterSourceRecord(
            "source-alternative", "scenario-n5-02", "char-gaku", TokenSourceType.ALTERNATIVE
        )
        self.assertEqual(alternate.character_definition_id, self.definition.character_definition_id)

    def test_repeated_surfaces_can_have_distinct_instances(self):
        first = CharacterInstance("instance-1", "char-gaku", "source-required", 1)
        second = CharacterInstance("instance-2", "char-gaku", "source-required", 2)
        inventory = CharacterInventory().acquire(first).acquire(second)
        self.assertEqual(len(inventory.instances), 2)
        self.assertNotEqual(
            inventory.instances[0].character_instance_id,
            inventory.instances[1].character_instance_id,
        )

    def test_inventory_reserve_and_release_preserve_identity_and_order(self):
        instance = CharacterInstance("instance-1", "char-gaku", "source-required", 1)
        inventory = CharacterInventory().acquire(instance)
        reserved = inventory.reserve("instance-1", "composition-1")
        self.assertEqual(reserved.get("instance-1").lifecycle_status, InventoryStatus.RESERVED)
        self.assertEqual(reserved.get("instance-1").reserved_by_composition_id, "composition-1")
        released = reserved.release("instance-1", "composition-1")
        self.assertEqual(released.get("instance-1").lifecycle_status, InventoryStatus.AVAILABLE)
        self.assertEqual(released.get("instance-1").character_instance_id, "instance-1")
        self.assertEqual(released.get("instance-1").acquisition_sequence, 1)

    def test_wrong_composition_cannot_release_reservation(self):
        instance = CharacterInstance("instance-1", "char-gaku", "source-required", 1)
        inventory = CharacterInventory().acquire(instance).reserve("instance-1", "composition-1")
        with self.assertRaises(CharacterInventoryError):
            inventory.release("instance-1", "composition-2")

    def test_instance_cannot_be_reserved_twice(self):
        instance = CharacterInstance("instance-1", "char-gaku", "source-required", 1)
        inventory = CharacterInventory().acquire(instance).reserve("instance-1", "composition-1")
        with self.assertRaises(CharacterInventoryError):
            inventory.reserve("instance-1", "composition-2")

    def test_consume_is_explicit_and_consumed_instance_cannot_be_reserved(self):
        instance = CharacterInstance("instance-1", "char-gaku", "source-required", 1)
        consumed = CharacterInventory().acquire(instance).consume("instance-1")
        self.assertEqual(consumed.get("instance-1").lifecycle_status, InventoryStatus.CONSUMED)
        with self.assertRaises(CharacterInventoryError):
            consumed.reserve("instance-1", "composition-1")

    def test_inventory_rejects_duplicate_ids_and_non_contiguous_acquisition_order(self):
        first = CharacterInstance("instance-1", "char-gaku", "source-required", 1)
        duplicate = CharacterInstance("instance-1", "char-gaku", "source-required", 2)
        with self.assertRaises(CharacterInventoryError):
            CharacterInventory((first, duplicate))
        gap = CharacterInstance("instance-2", "char-gaku", "source-required", 3)
        with self.assertRaises(CharacterInventoryError):
            CharacterInventory((first, gap))

    def test_instance_reservation_fields_must_be_consistent(self):
        with self.assertRaises(CharacterTokenError):
            CharacterInstance(
                "instance-1", "char-gaku", "source-required", 1,
                lifecycle_status=InventoryStatus.RESERVED,
            )


    def test_instance_references_must_resolve_to_same_definition(self):
        instance = CharacterInstance("instance-1", "char-gaku", "source-required", 1)
        definitions = {"char-gaku": self.definition}
        sources = {"source-required": self.source}
        validate_character_instance_references(instance, definitions, sources)

        wrong_source = CharacterSourceRecord(
            "source-wrong", "scenario-n5-02", "char-school", TokenSourceType.DECOY
        )
        with self.assertRaises(CharacterTokenError):
            validate_character_instance_references(
                instance, definitions, {"source-wrong": wrong_source}
            )

    def test_punctuation_and_long_vowel_mark_are_separate_categories(self):
        punctuation = CharacterDefinition("period", "。", CharacterCategory.PUNCTUATION)
        long_vowel = CharacterDefinition("long-vowel", "ー", CharacterCategory.LONG_VOWEL_MARK)
        self.assertNotEqual(punctuation.category, long_vowel.category)


if __name__ == "__main__":
    unittest.main()

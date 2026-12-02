from __future__ import annotations

import unittest

from src.game.character_tokens import (
    CharacterCategory,
    CharacterCompositionEngine,
    CharacterCompositionError,
    CharacterDefinition,
    CharacterInstance,
    CharacterInventory,
    CharacterSourceRecord,
    CompositionMode,
    CompositionEngineError,
    InventoryStatus,
    TokenSourceType,
)


class CharacterCompositionTests(unittest.TestCase):
    def setUp(self):
        self.engine = CharacterCompositionEngine()
        self.composition = self.engine.start(
            "composition-1", CompositionMode.WORD_FIRST, scenario_id="scenario-1"
        )
        self.definitions = {
            "char-watashi": CharacterDefinition("char-watashi", "私", CharacterCategory.KANJI),
            "char-wa": CharacterDefinition("char-wa", "は", CharacterCategory.HIRAGANA),
            "char-gaku": CharacterDefinition("char-gaku", "学", CharacterCategory.KANJI),
            "char-kou": CharacterDefinition("char-kou", "校", CharacterCategory.KANJI),
            "char-period": CharacterDefinition("char-period", "。", CharacterCategory.PUNCTUATION),
        }
        self.sources = {
            key: CharacterSourceRecord(
                f"source-{key}", "scenario-1", key, TokenSourceType.REQUIRED, "1"
            )
            for key in self.definitions
        }
        self.inventory = CharacterInventory()
        for index, key in enumerate(self.definitions, start=1):
            self.inventory = self.inventory.acquire(
                CharacterInstance(
                    f"instance-{key}", key, self.sources[key].source_record_id, index
                )
            )

    def select(self, definition_key, occurrence_id):
        self.composition, self.inventory = self.engine.select_instance(
            self.composition,
            self.inventory,
            f"instance-{definition_key}",
            self.definitions[definition_key],
            self.sources[definition_key],
            occurrence_id,
        )

    def test_selecting_characters_reconstructs_raw_text_and_reserves_instances(self):
        self.select("char-watashi", "occ-1")
        self.select("char-wa", "occ-2")
        self.assertEqual(self.composition.raw_text, "私は")
        self.assertEqual(self.composition.ordered_occurrence_ids, ("occ-1", "occ-2"))
        self.assertEqual(
            self.inventory.get("instance-char-watashi").lifecycle_status,
            InventoryStatus.RESERVED,
        )

    def test_word_first_and_sentence_first_share_the_same_output_contract(self):
        for key, occurrence in (
            ("char-watashi", "occ-1"),
            ("char-wa", "occ-2"),
            ("char-gaku", "occ-3"),
            ("char-kou", "occ-4"),
        ):
            self.select(key, occurrence)
        self.composition = self.engine.create_span(
            self.composition, "span-school", ("occ-3", "occ-4")
        )
        word_output = self.engine.to_output(self.composition)
        switched = self.engine.set_mode(self.composition, CompositionMode.SENTENCE_FIRST)
        sentence_output = self.engine.to_output(switched)
        self.assertEqual(word_output.raw_text, sentence_output.raw_text)
        self.assertEqual(word_output.ordered_occurrences, sentence_output.ordered_occurrences)
        self.assertEqual(word_output.text_spans, sentence_output.text_spans)
        self.assertEqual(word_output.contract_version, sentence_output.contract_version)
        self.assertEqual(switched.ordered_occurrence_ids, self.composition.ordered_occurrence_ids)

    def test_text_span_creation_split_merge_and_ungroup(self):
        for key, occurrence in (
            ("char-watashi", "occ-1"),
            ("char-wa", "occ-2"),
            ("char-gaku", "occ-3"),
            ("char-kou", "occ-4"),
        ):
            self.select(key, occurrence)
        self.composition = self.engine.create_span(
            self.composition, "span-school", ("occ-3", "occ-4")
        )
        self.assertEqual(self.composition.span_text("span-school"), "学校")
        self.composition = self.engine.split_span(self.composition, "span-school", 1, "span-kou")
        self.assertEqual(self.composition.span_text("span-school"), "学")
        self.assertEqual(self.composition.span_text("span-kou"), "校")
        self.composition = self.engine.merge_spans(
            self.composition, "span-school", "span-kou", "span-school-merged"
        )
        self.assertEqual(self.composition.span_text("span-school-merged"), "学校")
        self.composition = self.engine.ungroup_span(self.composition, "span-school-merged")
        self.assertEqual(self.composition.text_spans, ())

    def test_text_span_rejects_noncontiguous_or_overlapping_occurrences(self):
        for key, occurrence in (
            ("char-watashi", "occ-1"),
            ("char-wa", "occ-2"),
            ("char-gaku", "occ-3"),
            ("char-kou", "occ-4"),
        ):
            self.select(key, occurrence)
        with self.assertRaises(CompositionEngineError):
            self.engine.create_span(self.composition, "bad-span", ("occ-1", "occ-3"))
        self.composition = self.engine.create_span(
            self.composition, "span-one", ("occ-1", "occ-2")
        )
        with self.assertRaises(CompositionEngineError):
            self.engine.create_span(self.composition, "span-two", ("occ-2", "occ-3"))

    def test_reordering_within_span_updates_span_order_and_preserves_identity(self):
        self.select("char-gaku", "occ-1")
        self.select("char-kou", "occ-2")
        self.composition = self.engine.create_span(
            self.composition, "span-word", ("occ-1", "occ-2")
        )
        self.composition = self.engine.reorder_occurrences(
            self.composition, ("occ-2", "occ-1")
        )
        self.assertEqual(self.composition.raw_text, "校学")
        self.assertEqual(self.composition.text_spans[0].occurrence_ids, ("occ-2", "occ-1"))
        self.assertEqual(
            {item.character_instance_id for item in self.composition.occurrences},
            {"instance-char-gaku", "instance-char-kou"},
        )

    def test_reordering_that_breaks_a_span_is_rejected(self):
        for key, occurrence in (
            ("char-watashi", "occ-1"),
            ("char-wa", "occ-2"),
            ("char-gaku", "occ-3"),
            ("char-kou", "occ-4"),
        ):
            self.select(key, occurrence)
        self.composition = self.engine.create_span(
            self.composition, "span-middle", ("occ-2", "occ-3")
        )
        with self.assertRaises(CompositionEngineError):
            self.engine.reorder_occurrences(
                self.composition, ("occ-1", "occ-2", "occ-4", "occ-3")
            )

    def test_remove_occurrence_releases_inventory_and_updates_span(self):
        self.select("char-gaku", "occ-1")
        self.select("char-kou", "occ-2")
        self.composition = self.engine.create_span(
            self.composition, "span-word", ("occ-1", "occ-2")
        )
        self.composition, self.inventory = self.engine.remove_occurrence(
            self.composition, self.inventory, "occ-1"
        )
        self.assertEqual(self.composition.raw_text, "校")
        self.assertEqual(self.composition.text_spans[0].occurrence_ids, ("occ-2",))
        self.assertEqual(
            self.inventory.get("instance-char-gaku").lifecycle_status,
            InventoryStatus.AVAILABLE,
        )

    def test_clear_releases_every_instance_without_deleting_identity(self):
        self.select("char-watashi", "occ-1")
        self.select("char-wa", "occ-2")
        self.composition, self.inventory = self.engine.clear(self.composition, self.inventory)
        self.assertTrue(self.composition.is_empty)
        self.assertEqual(self.composition.raw_text, "")
        self.assertEqual(len(self.inventory.instances), 5)
        self.assertTrue(all(x.lifecycle_status is InventoryStatus.AVAILABLE for x in self.inventory.instances))

    def test_instance_cannot_be_used_twice_or_in_another_active_composition(self):
        self.select("char-watashi", "occ-1")
        with self.assertRaises(CompositionEngineError):
            self.engine.select_instance(
                self.composition,
                self.inventory,
                "instance-char-watashi",
                self.definitions["char-watashi"],
                self.sources["char-watashi"],
                "occ-2",
            )
        other = self.engine.start("composition-2", CompositionMode.SENTENCE_FIRST)
        with self.assertRaises(CompositionEngineError):
            self.engine.select_instance(
                other,
                self.inventory,
                "instance-char-watashi",
                self.definitions["char-watashi"],
                self.sources["char-watashi"],
                "occ-other",
            )

    def test_source_definition_mismatch_is_rejected(self):
        self.inventory = self.inventory.reserve("instance-char-watashi", "composition-1")
        with self.assertRaises(CompositionEngineError):
            self.engine.select_instance(
                self.composition,
                self.inventory,
                "instance-char-watashi",
                self.definitions["char-watashi"],
                self.sources["char-wa"],
                "occ-1",
            )

    def test_output_preserves_punctuation_position_and_provenance(self):
        self.select("char-watashi", "occ-1")
        self.select("char-wa", "occ-2")
        self.select("char-period", "occ-3")
        output = self.engine.to_output(self.composition)
        self.assertEqual(output.raw_text, "私は。")
        self.assertEqual(output.punctuation_occurrence_ids, ("occ-3",))
        self.assertEqual(output.composition_revision, 3)
        self.assertEqual(len(output.provenance), 3)

    def test_output_contract_rejects_mismatched_raw_text(self):
        self.select("char-watashi", "occ-1")
        output = self.engine.to_output(self.composition)
        with self.assertRaises(CharacterCompositionError):
            type(output)(
                contract_version=output.contract_version,
                composition_id=output.composition_id,
                composition_revision=output.composition_revision,
                scenario_id=output.scenario_id,
                composition_mode=output.composition_mode,
                ordered_occurrences=output.ordered_occurrences,
                text_spans=output.text_spans,
                raw_text="改ざん",
                punctuation_occurrence_ids=output.punctuation_occurrence_ids,
                provenance=output.provenance,
            )

    def test_mode_switch_does_not_change_raw_text_or_identity(self):
        self.select("char-watashi", "occ-1")
        before = self.composition
        after = self.engine.set_mode(before, CompositionMode.SENTENCE_FIRST)
        self.assertEqual(after.raw_text, before.raw_text)
        self.assertEqual(after.ordered_occurrence_ids, before.ordered_occurrence_ids)
        self.assertEqual(
            after.occurrences[0].character_instance_id,
            before.occurrences[0].character_instance_id,
        )


    def test_composition_output_json_round_trip_preserves_japanese_and_provenance(self):
        self.select("char-watashi", "occ-1")
        self.select("char-wa", "occ-2")
        self.select("char-period", "occ-3")
        self.composition = self.engine.create_span(
            self.composition, "span-prefix", ("occ-1", "occ-2")
        )
        output = self.engine.to_output(self.composition)
        encoded = output.to_json()
        self.assertIn("私は。", encoded)
        decoded = type(output).from_json(encoded)
        self.assertEqual(decoded, output)
        self.assertEqual(decoded.raw_text, "私は。")
        self.assertEqual(decoded.text_spans[0].occurrence_ids, ("occ-1", "occ-2"))

    def test_composition_output_json_rejects_unknown_fields(self):
        self.select("char-watashi", "occ-1")
        payload = self.engine.to_output(self.composition).to_dict()
        payload["unrecognized"] = True
        from src.game.character_tokens import CharacterCompositionError
        with self.assertRaises(CharacterCompositionError):
            type(self.engine.to_output(self.composition)).from_dict(payload)

    def test_composition_output_json_rejects_invalid_json_and_wrong_raw_text(self):
        self.select("char-watashi", "occ-1")
        output = self.engine.to_output(self.composition)
        from src.game.character_tokens import CharacterCompositionError
        with self.assertRaises(CharacterCompositionError):
            type(output).from_json("{not-json")
        payload = output.to_dict()
        payload["raw_text"] = "違う"
        with self.assertRaises(CharacterCompositionError):
            type(output).from_dict(payload)


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import unittest

from src.game.character_tokens import (
    CharacterCategory,
    CharacterCompositionEngine,
    CharacterDefinition,
    CharacterInstance,
    CharacterInventory,
    CharacterSourceRecord,
    CompositionMode,
    TokenSourceType,
)
from src.game.character_tokens.composition_workflows import (
    CharacterCompositionWorkflow,
    CompositionWorkflowError,
)


class CharacterCompositionModeTests(unittest.TestCase):
    def setUp(self):
        self.engine = CharacterCompositionEngine()
        self.workflow = CharacterCompositionWorkflow(self.engine)
        self.definitions = {
            "watashi": CharacterDefinition("def-watashi", "私", CharacterCategory.KANJI),
            "wa": CharacterDefinition("def-wa", "は", CharacterCategory.HIRAGANA),
            "gaku": CharacterDefinition("def-gaku", "学", CharacterCategory.KANJI),
            "kou": CharacterDefinition("def-kou", "校", CharacterCategory.KANJI),
            "ni": CharacterDefinition("def-ni", "に", CharacterCategory.HIRAGANA),
            "i": CharacterDefinition("def-i", "行", CharacterCategory.KANJI),
            "ki": CharacterDefinition("def-ki", "き", CharacterCategory.HIRAGANA),
            "ma": CharacterDefinition("def-ma", "ま", CharacterCategory.HIRAGANA),
            "su": CharacterDefinition("def-su", "す", CharacterCategory.HIRAGANA),
            "period": CharacterDefinition("def-period", "。", CharacterCategory.PUNCTUATION),
        }
        self.sources = {
            key: CharacterSourceRecord(
                f"source-{key}", "scenario-ct3", definition.character_definition_id,
                TokenSourceType.REQUIRED, "objective-1",
            )
            for key, definition in self.definitions.items()
        }
        self.inventory = CharacterInventory()
        for index, (key, definition) in enumerate(self.definitions.items(), start=1):
            self.inventory = self.inventory.acquire(
                CharacterInstance(
                    f"instance-{key}", definition.character_definition_id,
                    self.sources[key].source_record_id, index,
                )
            )

    def select_all(self, composition, keys):
        for index, key in enumerate(keys, start=1):
            composition, self.inventory = self.engine.select_instance(
                composition, self.inventory, f"instance-{key}",
                self.definitions[key], self.sources[key], f"occ-{index}",
            )
        return composition

    def test_sentence_first_reorders_characters_directly(self):
        composition = self.engine.start("sentence-first", CompositionMode.SENTENCE_FIRST)
        composition = self.select_all(composition, ("i", "ki", "ma", "su", "watashi", "wa"))
        composition = self.workflow.reorder_sentence_characters(
            composition, ("occ-5", "occ-6", "occ-1", "occ-2", "occ-3", "occ-4")
        )
        self.assertEqual(composition.raw_text, "私は行きます")
        self.assertEqual(composition.ordered_occurrence_ids,
                         ("occ-5", "occ-6", "occ-1", "occ-2", "occ-3", "occ-4"))

    def test_word_first_groups_characters_then_reorders_spans(self):
        composition = self.engine.start("word-first", CompositionMode.WORD_FIRST)
        composition = self.select_all(composition, ("i", "ki", "ma", "su", "gaku", "kou", "ni", "watashi", "wa"))
        composition = self.workflow.reorder_word_characters(
            composition, tuple(f"occ-{i}" for i in range(1, 10))
        )
        composition = self.engine.create_span(composition, "span-verb", ("occ-1", "occ-2", "occ-3", "occ-4"))
        composition = self.engine.create_span(composition, "span-school", ("occ-5", "occ-6"))
        composition = self.engine.create_span(composition, "span-ni", ("occ-7",))
        composition = self.engine.create_span(composition, "span-watashi", ("occ-8",))
        composition = self.engine.create_span(composition, "span-wa", ("occ-9",))
        composition = self.workflow.reorder_word_spans(
            composition, ("span-watashi", "span-wa", "span-school", "span-ni", "span-verb")
        )
        self.assertEqual(composition.raw_text, "私は学校に行きます")
        self.assertEqual(
            tuple(span.text_span_id for span in sorted(
                composition.text_spans,
                key=lambda span: min(composition.ordered_occurrence_ids.index(x) for x in span.occurrence_ids),
            )),
            ("span-watashi", "span-wa", "span-school", "span-ni", "span-verb"),
        )

    def test_word_first_rejects_span_reorder_until_all_occurrences_are_grouped(self):
        composition = self.engine.start("word-first-partial", CompositionMode.WORD_FIRST)
        composition = self.select_all(composition, ("gaku", "kou", "wa"))
        composition = self.engine.create_span(composition, "span-school", ("occ-1", "occ-2"))
        with self.assertRaises(CompositionWorkflowError):
            self.workflow.reorder_word_spans(composition, ("span-school",))

    def test_word_first_can_reorder_characters_inside_a_span(self):
        composition = self.engine.start("word-first-inner", CompositionMode.WORD_FIRST)
        composition = self.select_all(composition, ("kou", "gaku", "watashi"))
        composition = self.engine.create_span(composition, "span-school", ("occ-1", "occ-2"))
        composition = self.workflow.reorder_word_characters(
            composition, ("occ-2", "occ-1", "occ-3")
        )
        self.assertEqual(composition.raw_text, "学校私")
        self.assertEqual(composition.text_spans[0].occurrence_ids, ("occ-2", "occ-1"))

    def test_word_first_character_reorder_cannot_change_span_order(self):
        composition = self.engine.start("word-first-order", CompositionMode.WORD_FIRST)
        composition = self.select_all(composition, ("gaku", "kou", "watashi", "wa"))
        composition = self.engine.create_span(composition, "span-school", ("occ-1", "occ-2"))
        composition = self.engine.create_span(composition, "span-pronoun", ("occ-3", "occ-4"))
        with self.assertRaises(CompositionWorkflowError):
            self.workflow.reorder_word_characters(
                composition, ("occ-3", "occ-4", "occ-1", "occ-2")
            )

    def test_mode_specific_operations_reject_the_wrong_mode(self):
        sentence = self.engine.start("sentence", CompositionMode.SENTENCE_FIRST)
        with self.assertRaises(CompositionWorkflowError):
            self.workflow.reorder_word_characters(sentence, ())
        word = self.engine.start("word", CompositionMode.WORD_FIRST)
        with self.assertRaises(CompositionWorkflowError):
            self.workflow.reorder_sentence_characters(word, ())

    def test_switching_mode_preserves_raw_text_and_instance_identity(self):
        composition = self.engine.start("switch", CompositionMode.WORD_FIRST)
        composition = self.select_all(composition, ("watashi", "wa", "gaku", "kou", "period"))
        composition = self.engine.create_span(composition, "span-subject", ("occ-1", "occ-2"))
        before = self.workflow.to_output(composition)
        switched = self.workflow.switch_mode(composition, CompositionMode.SENTENCE_FIRST)
        after = self.workflow.to_output(switched)
        self.assertEqual(before.raw_text, after.raw_text)
        self.assertEqual(before.ordered_occurrences, after.ordered_occurrences)
        self.assertEqual(before.text_spans, after.text_spans)
        self.assertEqual(before.contract_version, after.contract_version)
        self.assertEqual(before.composition_mode, CompositionMode.WORD_FIRST)
        self.assertEqual(after.composition_mode, CompositionMode.SENTENCE_FIRST)
        self.assertEqual(
            tuple(item.character_instance_id for item in before.ordered_occurrences),
            tuple(item.character_instance_id for item in after.ordered_occurrences),
        )

    def test_both_modes_emit_same_contract_shape_without_linguistic_roles(self):
        word = self.engine.start("word-contract", CompositionMode.WORD_FIRST)
        sentence = self.engine.start("sentence-contract", CompositionMode.SENTENCE_FIRST)
        word_output = self.workflow.to_output(word)
        sentence_output = self.workflow.to_output(sentence)
        self.assertEqual(word_output.contract_version, sentence_output.contract_version)
        self.assertEqual(
            set(word_output.to_dict()),
            set(sentence_output.to_dict()),
        )
        self.assertNotIn("grammar_role", word_output.to_dict())
        self.assertNotIn("particle_role", word_output.to_dict())


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import unittest

from src.game.character_construction.draft_editor import CharacterConstructionDraftEditor
from src.game.character_construction.models import CharacterConstructionError
from src.game.character_tokens.character_models import CharacterCategory
from src.game.character_tokens.composition_engine import CharacterCompositionEngine
from src.game.character_tokens.composition_models import (
    COMPOSITION_OUTPUT_CONTRACT_VERSION,
    CharacterOccurrence,
    Composition,
    CompositionMode,
    CompositionOutput,
    TextSpan,
)


class CharacterConstructionDraftEditorTests(unittest.TestCase):
    def setUp(self):
        self.composition = CompositionOutput(
            contract_version=COMPOSITION_OUTPUT_CONTRACT_VERSION,
            composition_id="composition-editor",
            composition_revision=0,
            scenario_id="scenario-editor",
            composition_mode=CompositionMode.SENTENCE_FIRST,
            ordered_occurrences=(
                CharacterOccurrence("c1", "composition-editor", "i1", "d1", "s1", "学", CharacterCategory.KANJI, 0),
                CharacterOccurrence("c2", "composition-editor", "i2", "d2", "s2", "校", CharacterCategory.KANJI, 1),
                CharacterOccurrence("c3", "composition-editor", "i3", "d3", "s3", "に", CharacterCategory.HIRAGANA, 2),
                CharacterOccurrence("c4", "composition-editor", "i4", "d4", "s4", "私", CharacterCategory.KANJI, 3),
                CharacterOccurrence("c5", "composition-editor", "i5", "d5", "s5", "は", CharacterCategory.HIRAGANA, 4),
                CharacterOccurrence("c6", "composition-editor", "i6", "d6", "s6", "行", CharacterCategory.KANJI, 5),
                CharacterOccurrence("c7", "composition-editor", "i7", "d7", "s7", "き", CharacterCategory.HIRAGANA, 6),
                CharacterOccurrence("c8", "composition-editor", "i8", "d8", "s8", "ま", CharacterCategory.HIRAGANA, 7),
                CharacterOccurrence("c9", "composition-editor", "i9", "d9", "s9", "す", CharacterCategory.HIRAGANA, 8),
                CharacterOccurrence("p1", "composition-editor", "ip", "dp", "sp", "。", CharacterCategory.PUNCTUATION, 9),
            ),
            text_spans=(
                TextSpan("span-school", "composition-editor", ("c1", "c2")),
                TextSpan("span-verb", "composition-editor", ("c6", "c7", "c8", "c9")),
            ),
            raw_text="学校に私は行きます。",
            punctuation_occurrence_ids=("p1",),
            provenance=(),
        )
        self.editor = CharacterConstructionDraftEditor()
        self.draft = self.editor.create(self.composition)
        self.draft = self.editor.add_lexical(
            self.draft, self.composition, "lex-school", ("c1", "c2"), "span-school"
        )
        self.draft = self.editor.add_lexical(
            self.draft, self.composition, "lex-watashi", ("c4",)
        )
        self.draft = self.editor.add_lexical(
            self.draft, self.composition, "lex-verb", ("c6", "c7", "c8", "c9"), "span-verb"
        )
        self.draft = self.editor.add_particle(
            self.draft, self.composition, "particle-ni", ("c3",), "slot-destination", "lex-school"
        )
        self.draft = self.editor.add_particle(
            self.draft, self.composition, "particle-wa", ("c5",), "slot-topic", "lex-watashi"
        )

    def test_create_draft_captures_exact_composition_revision(self):
        draft = self.editor.create(self.composition)
        self.assertEqual(draft.composition_id, "composition-editor")
        self.assertEqual(draft.composition_revision, 0)
        self.assertEqual(draft.scenario_id, "scenario-editor")

    def test_explicit_lexical_and_particle_groups_are_created(self):
        self.assertEqual(
            tuple(x.lexical_occurrence_id for x in self.draft.lexical_occurrences),
            ("lex-school", "lex-watashi", "lex-verb"),
        )
        self.assertEqual(
            tuple(x.particle_occurrence_id for x in self.draft.particle_occurrences),
            ("particle-ni", "particle-wa"),
        )

    def test_particle_requires_existing_explicit_lexical_host(self):
        with self.assertRaises(CharacterConstructionError) as error:
            self.editor.add_particle(
                self.editor.create(self.composition), self.composition,
                "p", ("c3",), "slot-destination", "missing-host",
            )
        self.assertEqual(error.exception.issue_code, "PARTICLE_HOST_MISSING")

    def test_overlapping_character_range_is_rejected(self):
        with self.assertRaises(CharacterConstructionError) as error:
            self.editor.add_lexical(self.draft, self.composition, "lex-overlap", ("c2", "c3"))
        self.assertEqual(error.exception.issue_code, "CHARACTER_RANGE_OVERLAP")

    def test_noncontiguous_character_range_is_rejected(self):
        with self.assertRaises(CharacterConstructionError) as error:
            self.editor.add_lexical(self.draft, self.composition, "lex-gap", ("c1", "c3"))
        self.assertEqual(error.exception.issue_code, "CHARACTER_RANGE_NOT_CONTIGUOUS")

    def test_punctuation_cannot_be_grouped_as_lexical(self):
        with self.assertRaises(CharacterConstructionError) as error:
            self.editor.add_lexical(self.draft, self.composition, "lex-punct", ("p1",))
        self.assertEqual(error.exception.issue_code, "PUNCTUATION_BOUNDARY_INVALID")

    def test_text_span_does_not_create_a_lexical_role_automatically(self):
        fresh = self.editor.create(self.composition)
        self.assertEqual(fresh.lexical_occurrences, ())
        self.assertEqual(len(self.composition.text_spans), 2)
        designated = self.editor.add_lexical(
            fresh, self.composition, "lex-school-explicit", ("c1", "c2"), "span-school"
        )
        self.assertEqual(len(designated.lexical_occurrences), 1)
        self.assertEqual(designated.lexical_occurrences[0].source_text_span_id, "span-school")

    def test_construction_order_is_player_authored_and_may_be_incomplete(self):
        draft = self.editor.set_construction_order(
            self.draft, self.composition, ("lex-watashi", "particle-wa")
        )
        self.assertEqual(draft.construction_order, ("lex-watashi", "particle-wa"))
        self.assertNotIn("p1", draft.construction_order)

    def test_unknown_or_duplicate_construction_order_ids_are_rejected(self):
        with self.assertRaises(CharacterConstructionError):
            self.editor.set_construction_order(self.draft, self.composition, ("lex-watashi", "unknown"))
        with self.assertRaises(CharacterConstructionError):
            self.editor.set_construction_order(self.draft, self.composition, ("lex-watashi", "lex-watashi"))

    def test_remove_lexical_group_removes_dependent_particle_and_order_reference(self):
        ordered = self.editor.set_construction_order(
            self.draft, self.composition,
            ("lex-watashi", "particle-wa", "lex-school", "particle-ni", "lex-verb", "p1"),
        )
        updated = self.editor.remove_group(ordered, self.composition, "lex-watashi")
        self.assertNotIn("lex-watashi", {x.lexical_occurrence_id for x in updated.lexical_occurrences})
        self.assertNotIn("particle-wa", {x.particle_occurrence_id for x in updated.particle_occurrences})
        self.assertNotIn("particle-wa", updated.construction_order)
        self.assertEqual(self.composition.raw_text, "学校に私は行きます。")

    def test_particle_host_and_slot_can_be_explicitly_reassigned(self):
        updated = self.editor.set_particle_host(
            self.draft, self.composition, "particle-ni", "lex-verb"
        )
        updated = self.editor.set_particle_slot(
            updated, self.composition, "particle-ni", "slot-other"
        )
        particle = updated.particle_occurrences[0]
        self.assertEqual(particle.host_lexical_occurrence_id, "lex-verb")
        self.assertEqual(particle.slot_id, "slot-other")

    def test_duplicate_slot_assignment_is_rejected(self):
        with self.assertRaises(CharacterConstructionError) as error:
            self.editor.set_particle_slot(
                self.draft, self.composition, "particle-ni", "slot-topic"
            )
        self.assertEqual(error.exception.issue_code, "DUPLICATE_PARTICLE_SLOT")

    def test_mode_only_revision_rebinds_and_preserves_explicit_mapping(self):
        engine = CharacterCompositionEngine()
        base = Composition(
            composition_id="composition-editor",
            mode=CompositionMode.SENTENCE_FIRST,
            occurrences=self.composition.ordered_occurrences,
            text_spans=self.composition.text_spans,
            revision=0,
            history=(),
            scenario_id="scenario-editor",
        )
        switched = engine.set_mode(base, CompositionMode.WORD_FIRST)
        switched_output = engine.to_output(switched)
        rebound = self.editor.rebind_revision(self.draft, switched_output)
        self.assertEqual(rebound.composition_revision, 1)
        self.assertEqual(rebound.lexical_occurrences, self.draft.lexical_occurrences)
        self.assertEqual(rebound.particle_occurrences, self.draft.particle_occurrences)
        self.assertEqual(rebound.construction_order, self.draft.construction_order)

    def test_non_mode_composition_edit_cannot_rebind_existing_mapping(self):
        engine = CharacterCompositionEngine()
        base = Composition(
            composition_id="composition-editor",
            mode=CompositionMode.SENTENCE_FIRST,
            occurrences=self.composition.ordered_occurrences,
            text_spans=self.composition.text_spans,
            revision=0,
            history=(),
            scenario_id="scenario-editor",
        )
        reordered = engine.reorder_occurrences(
            base, tuple(reversed(base.ordered_occurrence_ids))
        )
        with self.assertRaises(CharacterConstructionError) as error:
            self.editor.rebind_revision(self.draft, engine.to_output(reordered))
        self.assertEqual(error.exception.issue_code, "ADAPTER_INPUT_INVALID")

    def test_stale_composition_revision_is_rejected(self):
        from dataclasses import replace
        stale_draft = replace(self.draft, composition_revision=5)
        with self.assertRaises(CharacterConstructionError) as error:
            self.editor.set_construction_order(stale_draft, self.composition, ())
        self.assertEqual(error.exception.issue_code, "ADAPTER_INPUT_INVALID")


if __name__ == "__main__":
    unittest.main()

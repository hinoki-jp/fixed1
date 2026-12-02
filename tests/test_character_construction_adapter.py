from __future__ import annotations

import unittest
from dataclasses import replace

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
from src.game.character_construction import (
    CharacterConstructionAdapter,
    CharacterConstructionDraft,
    CharacterConstructionError,
    CharacterConstructionProfile,
    CharacterParticleSlot,
    LexicalOccurrenceDraft,
    MappingStatus,
    ParticleOccurrenceDraft,
)


class CharacterConstructionAdapterTests(unittest.TestCase):
    def setUp(self):
        self.engine = CharacterCompositionEngine()
        self.adapter = CharacterConstructionAdapter()
        surfaces = (
            ("gaku", "学", CharacterCategory.KANJI),
            ("kou", "校", CharacterCategory.KANJI),
            ("ni", "に", CharacterCategory.HIRAGANA),
            ("watashi", "私", CharacterCategory.KANJI),
            ("wa", "は", CharacterCategory.HIRAGANA),
            ("i", "行", CharacterCategory.KANJI),
            ("ki", "き", CharacterCategory.HIRAGANA),
            ("ma", "ま", CharacterCategory.HIRAGANA),
            ("su", "す", CharacterCategory.HIRAGANA),
            ("period", "。", CharacterCategory.PUNCTUATION),
        )
        self.definitions = {}
        self.sources = {}
        inventory = CharacterInventory()
        for index, (key, surface, category) in enumerate(surfaces, start=1):
            definition = CharacterDefinition(f"def-{key}", surface, category)
            source = CharacterSourceRecord(
                f"source-{key}", "scenario-ct4", definition.character_definition_id,
                TokenSourceType.REQUIRED if key != "period" else TokenSourceType.ALTERNATIVE,
                "profile-v1",
            )
            self.definitions[definition.character_definition_id] = definition
            self.sources[source.source_record_id] = source
            inventory = inventory.acquire(CharacterInstance(
                f"instance-{key}", definition.character_definition_id,
                source.source_record_id, index,
            ))
        self.inventory = inventory
        composition = self.engine.start(
            "composition-ct4", CompositionMode.WORD_FIRST, scenario_id="scenario-ct4"
        )
        self.keys = tuple(key for key, _, _ in surfaces)
        for index, key in enumerate(self.keys, start=1):
            definition = next(x for x in self.definitions.values() if x.character_definition_id == f"def-{key}")
            source = self.sources[f"source-{key}"]
            composition, self.inventory = self.engine.select_instance(
                composition, self.inventory, f"instance-{key}", definition, source, f"occ-{index}"
            )
        self.composition = composition
        self.output = self.engine.to_output(composition)
        self.profile = CharacterConstructionProfile(
            "scenario-ct4",
            "character-construction-profile-v1",
            (
                CharacterParticleSlot("slot-topic", ("は",), required=True),
                CharacterParticleSlot("slot-destination", ("に",), required=True),
                CharacterParticleSlot("slot-ga", ("が",), required=True),
            ),
        )
        self.draft = CharacterConstructionDraft(
            composition_id="composition-ct4",
            composition_revision=self.output.composition_revision,
            scenario_id="scenario-ct4",
            lexical_occurrences=(
                LexicalOccurrenceDraft("lex-school", ("occ-1", "occ-2")),
                LexicalOccurrenceDraft("lex-watashi", ("occ-4",)),
                LexicalOccurrenceDraft("lex-verb", ("occ-6", "occ-7", "occ-8", "occ-9")),
            ),
            particle_occurrences=(
                ParticleOccurrenceDraft("particle-ni", ("occ-3",), "slot-destination", "lex-school"),
                ParticleOccurrenceDraft("particle-wa", ("occ-5",), "slot-topic", "lex-watashi"),
            ),
            construction_order=(
                "lex-watashi", "particle-wa", "lex-school", "particle-ni",
                "lex-verb", "occ-10",
            ),
        )

    def build(self, draft=None, profile=None, composition=None):
        return self.adapter.build(
            composition or self.output,
            draft or self.draft,
            profile or self.profile,
            self.definitions,
            self.sources,
        )

    def test_adapter_preserves_composition_and_construction_order_separately(self):
        result = self.build()
        self.assertIs(result.status, MappingStatus.READY)
        output = result.output
        self.assertEqual(output.source_raw_text, "学校に私は行きます。")
        self.assertEqual(output.constructed_surface_text, "私は学校に行きます。")
        self.assertEqual(
            output.source_composition_order,
            tuple(f"occ-{i}" for i in range(1, 11)),
        )
        self.assertEqual(
            output.construction_order,
            ("lex-watashi", "particle-wa", "lex-school", "particle-ni", "lex-verb", "occ-10"),
        )

    def test_s5_occurrences_and_particle_hosts_use_explicit_stable_ids(self):
        output = self.build().output
        self.assertEqual(
            [(x.occurrence_id, x.text, x.kind.value, x.sequence_index) for x in output.token_occurrences],
            [
                ("lex-watashi", "私", "LEXICAL", 0),
                ("particle-wa", "は", "PARTICLE", 1),
                ("lex-school", "学校", "LEXICAL", 2),
                ("particle-ni", "に", "PARTICLE", 3),
                ("lex-verb", "行きます", "LEXICAL", 4),
            ],
        )
        self.assertEqual(
            [(x.slot_id, x.particle_occurrence_id, x.host_occurrence_id) for x in output.particle_assignments],
            [("slot-topic", "particle-wa", "lex-watashi"),
             ("slot-destination", "particle-ni", "lex-school")],
        )

    def test_punctuation_boundary_counts_construction_occurrences(self):
        output = self.build().output
        self.assertEqual(
            [(x.punctuation_id, x.boundary_index, x.ordinal, x.mark) for x in output.punctuation],
            [("occ-10", 5, 0, "。")],
        )

    def test_character_source_trace_preserves_instance_and_source_type(self):
        output = self.build().output
        lexical = next(x for x in output.provenance if x.construction_occurrence_id == "lex-school")
        self.assertEqual(lexical.character_occurrence_ids, ("occ-1", "occ-2"))
        self.assertEqual(lexical.character_instance_ids, ("instance-gaku", "instance-kou"))
        self.assertEqual(lexical.source_record_ids, ("source-gaku", "source-kou"))
        self.assertEqual(lexical.source_types, ("REQUIRED", "REQUIRED"))

    def test_missing_character_mapping_returns_editable_incomplete_result(self):
        incomplete = replace(
            self.draft,
            lexical_occurrences=(
                self.draft.lexical_occurrences[0],
                self.draft.lexical_occurrences[1],
                LexicalOccurrenceDraft("lex-verb", ("occ-6", "occ-7", "occ-8")),
            ),
        )
        result = self.build(draft=incomplete)
        self.assertIs(result.status, MappingStatus.INCOMPLETE)
        self.assertIsNone(result.output)
        self.assertEqual(result.missing_character_occurrence_ids, ("occ-9",))
        self.assertIn("CHARACTER_OCCURRENCE_UNMAPPED", result.issue_codes)

    def test_missing_required_scenario_slot_is_not_a_structural_mapping_error(self):
        profile = CharacterConstructionProfile(
            "scenario-ct4",
            "character-construction-profile-v1",
            (*self.profile.particle_slots, CharacterParticleSlot("slot-object", ("を",), required=True)),
        )
        result = self.build(profile=profile)
        self.assertIs(result.status, MappingStatus.READY)
        self.assertEqual(result.output.missing_required_slot_ids, ("slot-ga", "slot-object"))
        self.assertTrue(result.output.requirements_complete is False)

    def test_overlapping_character_ranges_are_rejected(self):
        draft = replace(
            self.draft,
            lexical_occurrences=(
                LexicalOccurrenceDraft("lex-school", ("occ-1", "occ-2")),
                LexicalOccurrenceDraft("lex-watashi", ("occ-2", "occ-3")),
                self.draft.lexical_occurrences[2],
            ),
        )
        with self.assertRaises(CharacterConstructionError) as error:
            self.build(draft=draft)
        self.assertEqual(error.exception.issue_code, "CHARACTER_RANGE_OVERLAP")

    def test_noncontiguous_character_group_is_rejected(self):
        draft = replace(
            self.draft,
            lexical_occurrences=(
                LexicalOccurrenceDraft("lex-school", ("occ-1", "occ-3")),
                self.draft.lexical_occurrences[1],
                self.draft.lexical_occurrences[2],
            ),
        )
        with self.assertRaises(CharacterConstructionError) as error:
            self.build(draft=draft)
        self.assertEqual(error.exception.issue_code, "CHARACTER_RANGE_NOT_CONTIGUOUS")

    def test_particle_host_must_resolve_to_explicit_lexical_occurrence(self):
        particle = replace(self.draft.particle_occurrences[0], host_lexical_occurrence_id="unknown-host")
        draft = replace(self.draft, particle_occurrences=(particle, self.draft.particle_occurrences[1]))
        with self.assertRaises(CharacterConstructionError) as error:
            self.build(draft=draft)
        self.assertEqual(error.exception.issue_code, "PARTICLE_HOST_MISSING")

    def test_particle_surface_must_be_allowed_by_character_profile_slot(self):
        profile = CharacterConstructionProfile(
            "scenario-ct4", "character-construction-profile-v1",
            (CharacterParticleSlot("slot-topic", ("が",)), CharacterParticleSlot("slot-destination", ("に",))),
        )
        with self.assertRaises(CharacterConstructionError) as error:
            self.build(profile=profile)
        self.assertEqual(error.exception.issue_code, "PARTICLE_NOT_ALLOWED_FOR_SLOT")

    def test_duplicate_particle_slot_is_rejected(self):
        particle2 = replace(
            self.draft.particle_occurrences[0],
            particle_occurrence_id="particle-ni-2",
            character_occurrence_ids=("occ-5",),
        )
        draft = replace(
            self.draft,
            particle_occurrences=(self.draft.particle_occurrences[0], particle2),
            construction_order=("lex-watashi", "lex-school", "particle-ni", "particle-ni-2", "lex-verb", "occ-10"),
        )
        with self.assertRaises(CharacterConstructionError) as error:
            self.build(draft=draft)
        self.assertEqual(error.exception.issue_code, "DUPLICATE_PARTICLE_SLOT")

    def test_character_category_does_not_automatically_assign_particle_role(self):
        draft = replace(
            self.draft,
            particle_occurrences=(),
            construction_order=("lex-watashi", "lex-school", "lex-verb", "occ-10"),
        )
        result = self.build(draft=draft)
        self.assertIs(result.status, MappingStatus.INCOMPLETE)
        self.assertIn("occ-3", result.missing_character_occurrence_ids)
        self.assertIn("occ-5", result.missing_character_occurrence_ids)

    def test_construction_order_must_include_punctuation(self):
        draft = replace(self.draft, construction_order=self.draft.construction_order[:-1])
        result = self.build(draft=draft)
        self.assertIs(result.status, MappingStatus.INCOMPLETE)
        self.assertIn("occ-10", result.missing_character_occurrence_ids)
        self.assertIn("CONSTRUCTION_ORDER_INCOMPLETE", result.issue_codes)

    def test_punctuation_cannot_be_embedded_in_a_lexical_group(self):
        draft = replace(
            self.draft,
            lexical_occurrences=(
                self.draft.lexical_occurrences[0],
                self.draft.lexical_occurrences[1],
                LexicalOccurrenceDraft("lex-verb", ("occ-6", "occ-7", "occ-8", "occ-9", "occ-10")),
            ),
            construction_order=("lex-watashi", "particle-wa", "lex-school", "particle-ni", "lex-verb"),
        )
        with self.assertRaises(CharacterConstructionError) as error:
            self.build(draft=draft)
        self.assertEqual(error.exception.issue_code, "PUNCTUATION_BOUNDARY_INVALID")

    def test_unknown_construction_order_id_is_rejected(self):
        draft = replace(
            self.draft,
            construction_order=(*self.draft.construction_order[:-1], "not-a-source-occurrence"),
        )
        with self.assertRaises(CharacterConstructionError) as error:
            self.build(draft=draft)
        self.assertEqual(error.exception.issue_code, "ADAPTER_INPUT_INVALID")

    def test_wrong_scenario_profile_is_rejected(self):
        profile = CharacterConstructionProfile("other-scenario", "profile-v1", ())
        with self.assertRaises(CharacterConstructionError) as error:
            self.build(profile=profile)
        self.assertEqual(error.exception.issue_code, "ADAPTER_INPUT_INVALID")

    def test_text_span_is_only_provenance_and_must_match_explicit_group(self):
        draft = replace(
            self.draft,
            lexical_occurrences=(
                LexicalOccurrenceDraft("lex-school", ("occ-1", "occ-2"), "wrong-span"),
                *self.draft.lexical_occurrences[1:],
            ),
        )
        with self.assertRaises(CharacterConstructionError) as error:
            self.build(draft=draft)
        self.assertEqual(error.exception.issue_code, "ADAPTER_INPUT_INVALID")

    def test_composition_mode_does_not_change_tile_mode(self):
        switched = self.engine.set_mode(self.composition, CompositionMode.SENTENCE_FIRST)
        switched_output = self.engine.to_output(switched)
        switched_draft = replace(self.draft, composition_revision=switched_output.composition_revision)
        result = self.build(draft=switched_draft, composition=switched_output)
        self.assertEqual(result.output.tile_mode.value, "SEPARATE")
        self.assertEqual(result.output.composition_mode, "SENTENCE_FIRST")


if __name__ == "__main__":
    unittest.main()

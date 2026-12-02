from __future__ import annotations

import unittest

from src.game.character_construction.models import (
    CharacterConstructionOutput,
    CharacterConstructionResult,
    CharacterConstructionTrace,
    MappingStatus,
)
from src.game.character_construction.scope_binding import (
    CharacterScenarioScopeResolver,
    ScenarioScopeRegistryRecord,
    ScopeProfileBinding,
    canonical_scenario_object_digest,
)
from src.game.character_construction.snapshot_adapter import (
    CharacterSnapshotAssemblyError,
    CharacterSnapshotAssemblyStatus if False else SnapshotAssemblyStatus,
    CharacterSubmissionSnapshotAdapter,
)
from src.game.language_evaluation.c2_contracts import (
    ParticleHostAssignment,
    PunctuationMark,
    ProfileCompleteness,
    TileMode,
    TokenKind,
    TokenOccurrence,
)


class CharacterSubmissionSnapshotAdapterTests(unittest.TestCase):
    def setUp(self):
        self.context = {"setting": "station", "participants": ["player", "friend"]}
        self.intent = {"goal": "say destination", "required_information": ["destination"]}
        self.scenario_id = "n5-destination"
        self.scope = CharacterScenarioScopeResolver().resolve(
            self.scenario_id, self.context, self.intent, None
        )
        self.output = CharacterConstructionOutput(
            contract_version="character-construction-output-v1",
            composition_id="composition-1",
            composition_revision=7,
            scenario_id=self.scenario_id,
            composition_mode="SENTENCE_FIRST",
            profile_version="character-profile-v1",
            tile_mode=TileMode.SEPARATE,
            source_raw_text="学。",
            constructed_surface_text="学。",
            source_composition_order=("char-1", "punct-1"),
            construction_order=("lex-1", "punct-1"),
            token_occurrences=(
                TokenOccurrence("lex-1", 0, "学", "学", TokenKind.LEXICAL),
            ),
            particle_assignments=(),
            punctuation=(PunctuationMark("punct-1", 1, 0, "。"),),
            missing_required_slot_ids=(),
            provenance=(
                CharacterConstructionTrace(
                    "lex-1", "LEXICAL", ("char-1",), ("instance-1",),
                    ("definition-1",), ("source-1",), ("REQUIRED",),
                ),
                CharacterConstructionTrace(
                    "punct-1", "PUNCTUATION", ("punct-1",), ("instance-punct",),
                    ("definition-punct",), ("source-punct",), ("ALTERNATIVE",),
                ),
            ),
        )
        self.result = CharacterConstructionResult(MappingStatus.READY, self.output)
        self.adapter = CharacterSubmissionSnapshotAdapter()

    def test_ready_mapping_builds_immutable_s5_snapshot(self):
        result = self.adapter.build(self.result, self.scope)
        self.assertIs(result.status, SnapshotAssemblyStatus.READY)
        snapshot = result.envelope.snapshot
        self.assertEqual(snapshot.surface_text, "学。")
        self.assertIs(snapshot.tile_mode, TileMode.SEPARATE)
        self.assertEqual(snapshot.construction.state.value, "COMPLETE")
        self.assertEqual(snapshot.construction.structural_outcome.value, "VALID")
        self.assertIs(snapshot.source_trust.value, "LIVE_SUBMISSION")

    def test_snapshot_uses_constructed_surface_not_source_composition_text(self):
        changed = CharacterConstructionOutput(
            **{
                **self.output.__dict__,
                "source_raw_text": "校学。",
                "source_composition_order": ("char-2", "char-1", "punct-1"),
            }
        )
        result = self.adapter.build(CharacterConstructionResult(MappingStatus.READY, changed), self.scope)
        self.assertEqual(result.envelope.snapshot.surface_text, "学。")
        self.assertEqual(result.envelope.trace.source_raw_text, "校学。")
        self.assertEqual(result.envelope.trace.construction_order, ("lex-1", "punct-1"))

    def test_trace_digest_is_bound_to_snapshot(self):
        result = self.adapter.build(self.result, self.scope)
        self.assertEqual(result.envelope.trace.snapshot_digest, result.envelope.snapshot.digest)

    def test_missing_scope_remains_not_defined_without_fabrication(self):
        result = self.adapter.build(self.result, self.scope)
        snapshot = result.envelope.snapshot
        self.assertIs(snapshot.context_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertIs(snapshot.intent_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertIsNone(snapshot.context_id)
        self.assertIsNone(snapshot.intent_id)
        self.assertEqual(snapshot.construction.structural_outcome.value, "VALID")

    def test_explicit_scope_binding_is_copied_into_snapshot(self):
        record = ScenarioScopeRegistryRecord(
            "scope-1", self.scenario_id, "registry-v1",
            canonical_scenario_object_digest(self.context),
            canonical_scenario_object_digest(self.intent),
            ScopeProfileBinding("context-1", "ctx-v1", ProfileCompleteness.COMPLETE),
            ScopeProfileBinding("intent-1", "intent-v2", ProfileCompleteness.COMPLETE),
            "reviewed-test-fixture",
        )
        scope = CharacterScenarioScopeResolver().resolve(
            self.scenario_id, self.context, self.intent, record
        )
        result = self.adapter.build(self.result, scope)
        snapshot = result.envelope.snapshot
        self.assertEqual(snapshot.context_id, "context-1")
        self.assertEqual(snapshot.intent_id, "intent-1")
        self.assertTrue(snapshot.context_profile_version.startswith("scope-binding-version-v1:"))
        self.assertTrue(snapshot.intent_profile_version.startswith("scope-binding-version-v1:"))

    def test_stale_context_scope_does_not_discard_valid_intent_scope(self):
        record = ScenarioScopeRegistryRecord(
            "scope-1", self.scenario_id, "registry-v1",
            canonical_scenario_object_digest(self.context),
            canonical_scenario_object_digest(self.intent),
            ScopeProfileBinding("context-1", "ctx-v1", ProfileCompleteness.COMPLETE),
            ScopeProfileBinding("intent-1", "intent-v2", ProfileCompleteness.COMPLETE),
            "reviewed-test-fixture",
        )
        changed_context = {"setting": "different", "participants": ["player", "friend"]}
        scope = CharacterScenarioScopeResolver().resolve(
            self.scenario_id, changed_context, self.intent, record
        )
        result = self.adapter.build(self.result, scope)
        snapshot = result.envelope.snapshot
        self.assertIs(snapshot.context_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertIsNone(snapshot.context_id)
        self.assertIs(snapshot.intent_completeness, ProfileCompleteness.COMPLETE)
        self.assertEqual(snapshot.intent_id, "intent-1")

    def test_missing_required_slot_creates_partial_not_evaluated_snapshot(self):
        partial_output = CharacterConstructionOutput(
            **{
                **self.output.__dict__,
                "missing_required_slot_ids": ("destination",),
            }
        )
        result = self.adapter.build(
            CharacterConstructionResult(MappingStatus.READY, partial_output),
            self.scope,
        )
        snapshot = result.envelope.snapshot
        self.assertEqual(snapshot.construction.state.value, "PARTIAL")
        self.assertEqual(snapshot.construction.structural_outcome.value, "NOT_EVALUATED")

    def test_incomplete_character_mapping_never_creates_snapshot(self):
        construction = CharacterConstructionResult(
            MappingStatus.INCOMPLETE,
            output=None,
            missing_character_occurrence_ids=("char-2",),
            issue_codes=("CHARACTER_OCCURRENCE_UNMAPPED",),
        )
        result = self.adapter.build(construction, self.scope)
        self.assertIs(result.status, SnapshotAssemblyStatus.NOT_READY)
        self.assertIsNone(result.envelope)
        self.assertEqual(result.missing_character_occurrence_ids, ("char-2",))

    def test_scenario_mismatch_is_rejected(self):
        wrong_scope = CharacterScenarioScopeResolver().resolve(
            "other-scenario", self.context, self.intent, None
        )
        with self.assertRaises(CharacterSnapshotAssemblyError):
            self.adapter.build(self.result, wrong_scope)


if __name__ == "__main__":
    unittest.main()

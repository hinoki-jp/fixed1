from __future__ import annotations

import unittest

from src.game.character_construction.models import (
    CharacterConstructionDraft,
    CharacterConstructionProfile,
    CharacterParticleSlot,
    LexicalOccurrenceDraft,
    ParticleOccurrenceDraft,
)
from src.game.character_construction.scope_binding import CharacterScenarioScopeResolver
from src.game.character_construction.submission_capture import (
    CharacterSubmissionCaptureAdapter,
    CharacterSubmissionCaptureError,
    CharacterSubmissionPipeline,
)
from src.game.character_tokens.character_models import (
    CharacterCategory,
    CharacterDefinition,
    CharacterSourceRecord,
    TokenSourceType,
)
from src.game.character_tokens.composition_models import CompositionMode, CompositionOutput
from src.game.character_tokens.composition_engine import CharacterCompositionEngine
from src.game.character_tokens.character_models import CharacterInstance\nfrom src.game.character_tokens.inventory import CharacterInventory


class CharacterSubmissionCaptureTests(unittest.TestCase):
    def setUp(self):
        self.engine = CharacterCompositionEngine()
        self.definition = CharacterDefinition("def-a", "学", CharacterCategory.KANJI)
        self.source = CharacterSourceRecord(
            "source-a", "scenario-a", "def-a", TokenSourceType.REQUIRED, "scenario-v1"
        )
        inventory = CharacterInventory().acquire(
            CharacterInstance("instance-a", "def-a", "source-a", 1)
        )
        composition = self.engine.start(
            "composition-a", CompositionMode.SENTENCE_FIRST, scenario_id="scenario-a"
        )
        composition, inventory = self.engine.select_instance(
            composition, inventory, "instance-a", self.definition, self.source, "occ-a"
        )
        self.composition = self.engine.to_output(composition)
        self.draft = CharacterConstructionDraft(
            "composition-a", self.composition.composition_revision, "scenario-a",
            (LexicalOccurrenceDraft("lex-a", ("occ-a",)),), (), ("lex-a",),
        )
        self.profile = CharacterConstructionProfile("scenario-a", "profile-v1", ())
        self.scope = CharacterScenarioScopeResolver().resolve(
            "scenario-a", {"context": "x"}, {"intent": "y"}, None
        )
        self.definitions = {"def-a": self.definition}
        self.sources = {"source-a": self.source}
        self.capture_adapter = CharacterSubmissionCaptureAdapter()

    def capture(self, **kwargs):
        return self.capture_adapter.capture(
            kwargs.get("composition", self.composition),
            kwargs.get("draft", self.draft),
            kwargs.get("profile", self.profile),
            kwargs.get("definitions", self.definitions),
            kwargs.get("source_records", self.sources),
            kwargs.get("scope", self.scope),
        )

    def test_capture_freezes_mapping_inputs_and_is_deterministic(self):
        first = self.capture()
        reordered = self.capture(
            definitions={"def-a": self.definition},
            source_records={"source-a": self.source},
        )
        self.assertEqual(first.capture_digest, reordered.capture_digest)
        self.assertEqual(first.definitions, (self.definition,))
        self.assertEqual(first.source_records, (self.source,))

    def test_caller_mapping_mutation_after_capture_does_not_change_capture(self):
        definitions = dict(self.definitions)
        sources = dict(self.sources)
        capture = self.capture(definitions=definitions, source_records=sources)
        definitions.clear()
        sources.clear()
        self.assertEqual(capture.definitions_by_id["def-a"], self.definition)
        self.assertEqual(capture.source_records_by_id["source-a"], self.source)

    def test_stale_composition_revision_is_rejected_before_snapshot(self):
        wrong_draft = CharacterConstructionDraft(
            "composition-a", self.composition.composition_revision + 1, "scenario-a",
            self.draft.lexical_occurrences, (), ("lex-a",),
        )
        with self.assertRaises(CharacterSubmissionCaptureError):
            self.capture(draft=wrong_draft)

    def test_cross_scenario_scope_is_rejected(self):
        wrong_scope = CharacterScenarioScopeResolver().resolve(
            "other-scenario", {"context": "x"}, {"intent": "y"}, None
        )
        with self.assertRaises(CharacterSubmissionCaptureError):
            self.capture(scope=wrong_scope)

    def test_mapping_keys_must_match_frozen_record_identity(self):
        with self.assertRaises(CharacterSubmissionCaptureError):
            self.capture(definitions={"wrong-key": self.definition})

    def test_capture_digest_detects_tampered_capture(self):
        capture = self.capture()
        with self.assertRaises(CharacterSubmissionCaptureError):
            type(capture)(
                capture.composition, capture.draft, capture.profile, capture.definitions,
                capture.source_records, capture.scope, "0" * 64,
            )

    def test_pipeline_assembles_s5_snapshot_from_one_capture(self):
        capture = self.capture()
        result = CharacterSubmissionPipeline().execute(capture)
        self.assertEqual(result.capture_digest, capture.capture_digest)
        self.assertEqual(result.construction.status.value, "READY")
        self.assertEqual(result.snapshot.status.value, "READY")
        self.assertEqual(result.snapshot.envelope.snapshot.surface_text, "学")
        self.assertEqual(result.snapshot.envelope.trace.composition_revision, self.composition.composition_revision)

    def test_pipeline_does_not_create_snapshot_for_incomplete_mapping(self):
        incomplete = CharacterConstructionDraft(
            "composition-a", self.composition.composition_revision, "scenario-a",
            (), (), (),
        )
        capture = self.capture(draft=incomplete)
        result = CharacterSubmissionPipeline().execute(capture)
        self.assertEqual(result.construction.status.value, "INCOMPLETE")
        self.assertEqual(result.snapshot.status.value, "NOT_READY")
        self.assertIsNone(result.snapshot.envelope)

    def test_capture_rejects_mutable_mapping_value_type(self):
        with self.assertRaises(CharacterSubmissionCaptureError):
            self.capture(definitions={"def-a": object()})


if __name__ == "__main__":
    unittest.main()

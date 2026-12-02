from __future__ import annotations

import unittest

from src.game.character_construction.scope_binding import (
    CharacterScenarioScopeResolver,
    CharacterScopeBindingError,
    ScenarioScopeRegistryRecord,
    ScopeProfileBinding,
    canonical_scenario_object_digest,
    qualify_scope_profile_version,
)
from src.game.language_evaluation.c2_contracts import ProfileCompleteness


class CharacterScenarioScopeResolverTests(unittest.TestCase):
    def setUp(self):
        self.scenario_id = "n5-destination"
        self.context = {
            "setting": "At the station",
            "description": "A friend asks where the player will go",
            "participants": ["player", "friend"],
        }
        self.intent = {
            "goal": "Say that the player is going to school",
            "required_information": ["destination"],
            "optional_information": [],
            "completion_criteria": ["destination communicated"],
        }
        self.record = ScenarioScopeRegistryRecord(
            record_id="scope-n5-destination-v1",
            scenario_id=self.scenario_id,
            registry_schema_version="scope-registry-v1",
            context_digest=canonical_scenario_object_digest(self.context),
            intent_digest=canonical_scenario_object_digest(self.intent),
            context=ScopeProfileBinding("context-station", "context-profile-v3", ProfileCompleteness.COMPLETE),
            intent=ScopeProfileBinding("intent-school-destination", "intent-profile-v2", ProfileCompleteness.COMPLETE),
            provenance="reviewed-test-fixture",
        )
        self.resolver = CharacterScenarioScopeResolver()

    def test_exact_digests_resolve_both_profiles_and_qualified_versions(self):
        result = self.resolver.resolve(self.scenario_id, self.context, self.intent, self.record)
        self.assertEqual(result.context_id, "context-station")
        self.assertEqual(result.intent_id, "intent-school-destination")
        self.assertIs(result.context_completeness, ProfileCompleteness.COMPLETE)
        self.assertIs(result.intent_completeness, ProfileCompleteness.COMPLETE)
        self.assertEqual(
            result.context_profile_version,
            qualify_scope_profile_version("scope-registry-v1", "context-profile-v3"),
        )
        self.assertEqual(
            result.intent_profile_version,
            qualify_scope_profile_version("scope-registry-v1", "intent-profile-v2"),
        )

    def test_object_key_order_does_not_change_canonical_digest(self):
        left = {"a": 1, "b": {"x": 2, "y": 3}}
        right = {"b": {"y": 3, "x": 2}, "a": 1}
        self.assertEqual(canonical_scenario_object_digest(left), canonical_scenario_object_digest(right))

    def test_array_order_changes_canonical_digest(self):
        self.assertNotEqual(
            canonical_scenario_object_digest({"participants": ["player", "friend"]}),
            canonical_scenario_object_digest({"participants": ["friend", "player"]}),
        )

    def test_exact_string_codepoints_are_preserved(self):
        self.assertNotEqual(
            canonical_scenario_object_digest({"text": "が"}),
            canonical_scenario_object_digest({"text": "か\u3099"}),
        )

    def test_context_digest_mismatch_invalidates_only_context_binding(self):
        changed_context = {**self.context, "description": "A different situation"}
        result = self.resolver.resolve(self.scenario_id, changed_context, self.intent, self.record)
        self.assertIs(result.context_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertIsNone(result.context_id)
        self.assertIsNone(result.context_profile_version)
        self.assertIs(result.intent_completeness, ProfileCompleteness.COMPLETE)
        self.assertEqual(result.intent_id, "intent-school-destination")
        self.assertFalse(result.context_digest_matched)
        self.assertTrue(result.intent_digest_matched)

    def test_intent_digest_mismatch_invalidates_only_intent_binding(self):
        changed_intent = {**self.intent, "goal": "Say that the player is going home"}
        result = self.resolver.resolve(self.scenario_id, self.context, changed_intent, self.record)
        self.assertIs(result.context_completeness, ProfileCompleteness.COMPLETE)
        self.assertIs(result.intent_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertIsNone(result.intent_id)
        self.assertTrue(result.context_digest_matched)
        self.assertFalse(result.intent_digest_matched)

    def test_missing_registry_record_returns_not_defined_scope(self):
        result = self.resolver.resolve(self.scenario_id, self.context, self.intent, None)
        self.assertIs(result.context_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertIs(result.intent_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertIsNone(result.registry_record_id)

    def test_wrong_scenario_record_never_binds(self):
        wrong = ScenarioScopeRegistryRecord(
            record_id=self.record.record_id,
            scenario_id="different-scenario",
            registry_schema_version=self.record.registry_schema_version,
            context_digest=self.record.context_digest,
            intent_digest=self.record.intent_digest,
            context=self.record.context,
            intent=self.record.intent,
            provenance=self.record.provenance,
        )
        result = self.resolver.resolve(self.scenario_id, self.context, self.intent, wrong)
        self.assertIs(result.context_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertIs(result.intent_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertIsNone(result.registry_record_id)

    def test_registry_schema_version_changes_qualified_profile_version(self):
        one = qualify_scope_profile_version("registry-v1", "profile-v1")
        two = qualify_scope_profile_version("registry-v2", "profile-v1")
        self.assertNotEqual(one, two)

    def test_non_finite_json_number_is_rejected(self):
        with self.assertRaises(CharacterScopeBindingError):
            canonical_scenario_object_digest({"bad": float("nan")})

    def test_complete_profile_requires_id_and_version(self):
        with self.assertRaises(CharacterScopeBindingError):
            ScopeProfileBinding(None, None, ProfileCompleteness.COMPLETE)


if __name__ == "__main__":
    unittest.main()

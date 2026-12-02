from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.game.character_construction.scope_registry_repository import (
    ScenarioScopeRegistryRepository,
    ScenarioScopeRegistryRepositoryError,
)
from src.game.language_evaluation.c2_contracts import ProfileCompleteness


class ScenarioScopeRegistryRepositoryTests(unittest.TestCase):
    def write_dataset(self, root):
        handle = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".json", delete=False)
        json.dump(root, handle, ensure_ascii=False)
        handle.close()
        self.addCleanup(Path(handle.name).unlink, missing_ok=True)
        return Path(handle.name)

    @staticmethod
    def valid_root():
        return {
            "schema_version": 1,
            "registry_schema_version": "scope-registry-v1",
            "records": [
                {
                    "record_id": "scope-n5-destination",
                    "scenario_id": "n5-destination",
                    "context_digest": "a" * 64,
                    "intent_digest": "b" * 64,
                    "context": {
                        "profile_id": "context-station",
                        "raw_profile_version": "context-v2",
                        "completeness": "COMPLETE",
                    },
                    "intent": {
                        "profile_id": "intent-destination",
                        "raw_profile_version": "intent-v1",
                        "completeness": "COMPLETE",
                    },
                    "provenance": "reviewed-fixture",
                }
            ],
        }

    def test_exact_scenario_lookup_and_registry_version(self):
        repo = ScenarioScopeRegistryRepository(self.write_dataset(self.valid_root()))
        record = repo.get("n5-destination")
        self.assertEqual(record.record_id, "scope-n5-destination")
        self.assertEqual(record.registry_schema_version, "scope-registry-v1")
        self.assertIs(record.context.completeness, ProfileCompleteness.COMPLETE)
        self.assertIsNone(repo.get("n5-other"))

    def test_empty_registry_is_valid_and_has_no_fallback(self):
        repo = ScenarioScopeRegistryRepository(self.write_dataset({
            "schema_version": 1,
            "registry_schema_version": "scope-registry-v1",
            "records": [],
        }))
        self.assertEqual(repo.load(), ())
        self.assertIsNone(repo.get("n5-destination"))

    def test_duplicate_record_id_is_rejected(self):
        root = self.valid_root()
        root["records"].append(dict(root["records"][0], scenario_id="n5-other"))
        repo = ScenarioScopeRegistryRepository(self.write_dataset(root))
        with self.assertRaises(ScenarioScopeRegistryRepositoryError):
            repo.load()

    def test_duplicate_active_scenario_record_is_rejected(self):
        root = self.valid_root()
        root["records"].append(dict(root["records"][0], record_id="another-record"))
        repo = ScenarioScopeRegistryRepository(self.write_dataset(root))
        with self.assertRaises(ScenarioScopeRegistryRepositoryError):
            repo.load()

    def test_unknown_record_fields_are_rejected(self):
        root = self.valid_root()
        root["records"][0]["goal_text"] = "must not leak into registry payload"
        repo = ScenarioScopeRegistryRepository(self.write_dataset(root))
        with self.assertRaises(ScenarioScopeRegistryRepositoryError):
            repo.load()

    def test_unknown_profile_fields_are_rejected(self):
        root = self.valid_root()
        root["records"][0]["context"]["display_text"] = "hidden"
        repo = ScenarioScopeRegistryRepository(self.write_dataset(root))
        with self.assertRaises(ScenarioScopeRegistryRepositoryError):
            repo.load()

    def test_complete_scope_requires_profile_id_and_version(self):
        root = self.valid_root()
        root["records"][0]["context"]["profile_id"] = None
        root["records"][0]["context"]["raw_profile_version"] = None
        repo = ScenarioScopeRegistryRepository(self.write_dataset(root))
        with self.assertRaises(ScenarioScopeRegistryRepositoryError):
            repo.load()

    def test_incomplete_scope_can_be_explicitly_recorded_without_profile(self):
        root = self.valid_root()
        root["records"][0]["intent"] = {
            "profile_id": None,
            "raw_profile_version": None,
            "completeness": "INCOMPLETE",
        }
        repo = ScenarioScopeRegistryRepository(self.write_dataset(root))
        self.assertIs(repo.get("n5-destination").intent.completeness, ProfileCompleteness.INCOMPLETE)

    def test_unknown_root_fields_are_rejected(self):
        root = self.valid_root()
        root["schema_version"] = 1
        root["scenario_schema_version"] = 1
        repo = ScenarioScopeRegistryRepository(self.write_dataset(root))
        with self.assertRaises(ScenarioScopeRegistryRepositoryError):
            repo.load()

    def test_boolean_schema_version_is_rejected(self):
        root = self.valid_root()
        root["schema_version"] = True
        repo = ScenarioScopeRegistryRepository(self.write_dataset(root))
        with self.assertRaises(ScenarioScopeRegistryRepositoryError):
            repo.load()


if __name__ == "__main__":
    unittest.main()

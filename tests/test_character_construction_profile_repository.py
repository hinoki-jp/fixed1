from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.game.character_construction.profile_repository import (
    CharacterConstructionProfileRepository,
    CharacterConstructionProfileRepositoryError,
)


class CharacterConstructionProfileRepositoryTests(unittest.TestCase):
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
            "profiles": [
                {
                    "scenario_id": "n5-destination",
                    "profile_version": "v1",
                    "particle_slots": [
                        {"slot_id": "destination", "allowed_surfaces": ["に", "へ"], "required": True},
                        {"slot_id": "topic", "allowed_surfaces": ["は"], "required": False},
                    ],
                },
                {
                    "scenario_id": "n5-destination",
                    "profile_version": "v2",
                    "particle_slots": [
                        {"slot_id": "destination", "allowed_surfaces": ["に"], "required": True},
                    ],
                },
            ],
        }

    def test_load_and_exact_version_lookup(self):
        repo = CharacterConstructionProfileRepository(self.write_dataset(self.valid_root()))
        profile = repo.get("n5-destination", "v1")
        self.assertEqual(profile.profile_version, "v1")
        self.assertEqual(profile.slots_by_id["destination"].allowed_surfaces, ("に", "へ"))
        self.assertEqual(repo.versions_for("n5-destination"), ("v1", "v2"))

    def test_missing_version_does_not_fall_back_to_another_version(self):
        repo = CharacterConstructionProfileRepository(self.write_dataset(self.valid_root()))
        self.assertIsNone(repo.get("n5-destination", "v3"))

    def test_missing_scenario_does_not_fall_back_to_another_scenario(self):
        repo = CharacterConstructionProfileRepository(self.write_dataset(self.valid_root()))
        self.assertIsNone(repo.get("n5-other", "v1"))

    def test_duplicate_scenario_version_is_rejected(self):
        root = self.valid_root()
        root["profiles"].append(root["profiles"][0])
        repo = CharacterConstructionProfileRepository(self.write_dataset(root))
        with self.assertRaises(CharacterConstructionProfileRepositoryError):
            repo.load()

    def test_unknown_profile_fields_are_rejected(self):
        root = self.valid_root()
        root["profiles"][0]["context_id"] = "must-not-be-smuggled-here"
        repo = CharacterConstructionProfileRepository(self.write_dataset(root))
        with self.assertRaises(CharacterConstructionProfileRepositoryError):
            repo.load()

    def test_unknown_slot_fields_are_rejected(self):
        root = self.valid_root()
        root["profiles"][0]["particle_slots"][0]["grammar_role"] = "destination"
        repo = CharacterConstructionProfileRepository(self.write_dataset(root))
        with self.assertRaises(CharacterConstructionProfileRepositoryError):
            repo.load()

    def test_duplicate_slot_ids_are_rejected_by_profile_contract(self):
        root = self.valid_root()
        root["profiles"][0]["particle_slots"].append(
            {"slot_id": "destination", "allowed_surfaces": ["へ"], "required": False}
        )
        repo = CharacterConstructionProfileRepository(self.write_dataset(root))
        with self.assertRaises(CharacterConstructionProfileRepositoryError):
            repo.load()

    def test_invalid_particle_surface_is_rejected(self):
        root = self.valid_root()
        root["profiles"][0]["particle_slots"][0]["allowed_surfaces"] = ["に "]
        repo = CharacterConstructionProfileRepository(self.write_dataset(root))
        with self.assertRaises(CharacterConstructionProfileRepositoryError):
            repo.load()

    def test_root_schema_version_is_strict(self):
        root = self.valid_root()
        root["schema_version"] = True
        repo = CharacterConstructionProfileRepository(self.write_dataset(root))
        with self.assertRaises(CharacterConstructionProfileRepositoryError):
            repo.load()

    def test_empty_profile_catalog_is_valid_but_has_no_implicit_defaults(self):
        repo = CharacterConstructionProfileRepository(
            self.write_dataset({"schema_version": 1, "profiles": []})
        )
        self.assertEqual(repo.load(), ())
        self.assertIsNone(repo.get("n5-destination", "v1"))


if __name__ == "__main__":
    unittest.main()

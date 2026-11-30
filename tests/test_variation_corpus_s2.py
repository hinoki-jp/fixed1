"""Regression tests for the S2 data-only variation corpus fixture."""
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from scripts.validate_variation_corpus import validate_corpus

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data/variation_corpus/pilot_v1_1.json"
SCHEMA_PATH = ROOT / "data/variation_corpus/pilot_v1_1.schema.json"


class VariationCorpusS2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    def test_semantic_and_referential_integrity(self):
        self.assertEqual(validate_corpus(self.data), [])

    def test_json_schema_validates_the_actual_corpus(self):
        Draft202012Validator.check_schema(self.schema)
        Draft202012Validator(self.schema).validate(self.data)

    def test_schema_declares_every_required_property(self):
        def walk(node, where="$"):
            if not isinstance(node, dict):
                return
            types = node.get("type", [])
            if isinstance(types, str):
                types = [types]
            if "object" in types:
                properties = node.get("properties", {})
                for name in node.get("required", []):
                    self.assertIn(name, properties, f"{where}: required property {name!r} is undeclared")
                for name, child in properties.items():
                    walk(child, f"{where}.{name}")
            if "array" in types:
                walk(node.get("items", {}), f"{where}[]")
        self.assertEqual(self.schema.get("$schema"), "https://json-schema.org/draft/2020-12/schema")
        walk(self.schema)

    def test_unresolved_particle_assignment_keeps_null_host(self):
        targets = [x for x in self.data["instances"] if x["variation_id"] == "IM-05"]
        self.assertEqual(len(targets), 2)
        for instance in targets:
            unresolved = [x for x in instance["particle_assignments"] if x["assignment_status"] == "unresolved"]
            self.assertTrue(unresolved)
            for assignment in unresolved:
                self.assertIsNone(assignment["host_occurrence_id"])
                self.assertIsNone(assignment["host_text"])

    def test_tf06_comma_after_time_assignment_is_particle_to_lexical_host(self):
        tf06 = next(x for x in self.data["tile_integrity_fixtures"] if x["fixture_id"] == "TF-06")
        records = [x for x in tf06["mode_instances"] if x["variant"] == "COMMA_AFTER_TIME"]
        self.assertEqual({x["tile_mode"] for x in records}, {"ATTACHED", "SEPARATE"})
        for record in records:
            assignment = record["particle_assignments"][0]
            tokens = {x["occurrence_id"]: x for x in record["token_occurrences"]}
            particle = tokens[assignment["particle_occurrence_id"]]
            host = tokens[assignment["host_occurrence_id"]]
            self.assertEqual((particle["text"], particle["token_kind"]), ("に", "particle"))
            self.assertEqual((host["text"], host["token_kind"]), ("学校", "lexical"))

    def test_all_records_remain_non_player_facing(self):
        self.assertFalse(self.data["safety_contract"]["player_facing_eligible"])
        for instance in self.data["instances"]:
            self.assertFalse(instance["player_facing_eligible"])
            self.assertEqual(instance["evidence_ids"], [])


if __name__ == "__main__":
    unittest.main()
